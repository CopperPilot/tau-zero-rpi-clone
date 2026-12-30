"""Every switching converter has its output capacitance at the inductor and its input capacitance at the chip.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/converter_caps.py [board.kicad_pcb]

The converters come from the netlist, not from a list of names: every inductor of which at least one side is a switch node, a net with a pin of a chip
and without a capacitor. The other side is the output. With a switch node on both sides (buck-boost) the output is the VOUT pin of the chip.
An inductor that fits neither, and a chip without figures in MAKERS, is an error: nothing is left out in silence.

Counted is a capacitor to GND whose way through the refilled copper is at most MAX_MM, from land centre to land centre, with a GND via at most
bulk_place.MAX_VIA_MM from its GND land, joined to it by copper on its own face (1.0 mm, the project's limit at bulk capacitors and clamps; two parts may share one). MAX_MM is our own choice: the makers write "near" or "as close as possible", without a figure. The smallest
capacitance is the maker's, nominal or effective as his sheet says. One capacitor near several input pins of a chip must cover the sum of the pins.
Effective: tolerance and bias, heat 15 %, ageing 5 %. Those are the losses that the makers name (CYW43438 p74 note 2; TPS63802 SLVSEU9D p17 note 2 names
tolerance and bias only). The bias curves are typical, not guaranteed. The further loss at a small signal is not in it: pdn.py has that, for impedance.
"""
import argparse
from collections import namedtuple
from functools import cache
from itertools import combinations
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import numpy as np
from shapely import Point

from rea_hardware import decap, routing

if __package__:
    from . import bulk_place
else:
    import bulk_place

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
MAX_MM = 3.
HEAT, AGE = .15, .05
CHIP, INPUT, OUTPUT = re.compile(r"UW?\d+"), re.compile(r"(P?VIN\d*|IN|VBAT)"), re.compile(r"VOUT\d*")
# least uF, "nominal" or "effective", bias in V for effective ones, source
Need = namedtuple("Need", "uF kind volt source more", defaults=(False,))      # more: the sheet says "greater than", so the value itself is too little
MAKERS = {
    "AXP313A": dict(out=Need(10, "nominal", None, "AXP313A v1.0 p26: at least 10 uF. p28: near the inductor"),
                    inp=Need(4.7, "nominal", None, "AXP313A v1.0 p27 figure 7-1: 4.7 uF at each VIN. p28: near the input pin")),
    "SY8089AAC": dict(out=Need(22, "nominal", None, "SY8089 Rev. 0.9A p7: greater than 22 uF, p1: 2 x 22 uF", True),
                      inp=Need(22, "nominal", None, "SY8089 Rev. 0.9A p1: 22 uF drawn, p2: at least 10 uF. p8: close to IN and GND")),
    "TPS63802DLAR": dict(out=Need(7, "effective", 5.25, "TPS63802 SLVSEU9D p5 table 8.3, p28: as close as possible"),
                         inp=Need(4, "effective", 5.36, "TPS63802 SLVSEU9D p5 table 8.3, p28: as close as possible")),
    "AP6212": dict(out=Need(2.02, "effective", 1.45, "CYW43438 002-14796 p74 table 35. The sheet of the AP6212 gives no value"),
                   inp=Need(.672, "effective", 3.6, "CYW43438 002-14796 p74 table 35")),
}
Netlist = namedtuple("Netlist", "nets parts")                                 # {net: [(ref, pin, name)]}, {ref: (value, LCSC)}
Converter = namedtuple("Converter", "name chip inductor output starts inputs")


def netlist(sch):
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "net.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, sch], check=True, capture_output=True, timeout=300)
        root = ElementTree.parse(out).getroot()
    lcsc = lambda c: next((p.get("value") for p in c.iter("property") if p.get("name") == "LCSC"), "")  # noqa: E731
    return Netlist({n.get("name"): [(x.get("ref"), x.get("pin"), x.get("pinfunction") or "") for x in n.iter("node")] for n in root.iter("net")},
                   {c.get("ref"): (c.findtext("value") or "", lcsc(c)) for c in root.iter("comp")})


def inductors(design):
    """{inductor: [its nets]}. A ferrite bead is no inductor of a converter and has its own letters (FB)."""
    out = {}
    for net, pins in design.nets.items():
        for ref, _, _ in pins:
            if re.fullmatch(r"L[A-Z]?\d+", ref):
                out.setdefault(ref, []).append(net)
    return out


def converters(design):
    """The converters of the netlist. An inductor that is none has chip None."""
    found = []
    for ref, nets in inductors(design).items():
        kinds = {net: {r for r, _, _ in design.nets[net]} for net in nets}
        switch = [n for n in nets if any(CHIP.fullmatch(r) for r in kinds[n]) and not any(r.startswith("C") for r in kinds[n])]
        chips = {r for n in switch for r in kinds[n] if CHIP.fullmatch(r)}
        name = lambda text: text.rpartition("_")[0] or text  # noqa: E731
        ends = lambda pattern, chip: sorted((f"{r}.{num}" for pins in design.nets.values() for r, num, text in pins  # noqa: E731
                                             if r == chip and pattern.fullmatch(name(text))), key=lambda p: int(re.sub(r"\D", "", p.partition(".")[2]) or 0))
        if len(chips) != 1 or len(nets) != 2:
            found.append(Converter(ref, None, ref, None, [], []))
            continue
        chip, = chips
        if len(switch) == 2:
            starts = ends(OUTPUT, chip)
        else:
            out, = set(nets) - set(switch)
            starts = [f"{ref}.{num}" for r, num, _ in design.nets[out] if r == ref]
        on = {net for net, pins in design.nets.items() for r, num, _ in pins if f"{r}.{num}" in starts}
        found.append(Converter(f"{ref} of {chip}", chip, ref, on.pop() if len(on) == 1 else None, starts, ends(INPUT, chip)))
    return found


@cache
def curves():
    """{LCSC: part} with the bias curves of rea/critical.json, section mlcc."""
    return json.loads((ROOT / "rea/critical.json").read_text())["mlcc"]["parts"]


def effective(value, lcsc, volt, parts):
    """uF left after tolerance, bias, heat and ageing, or None without a curve."""
    if not (part := parts.get(lcsc)):
        return None
    return part["nominal_uF"] * (1 - part["tolerance"]) * float(np.interp(volt, *zip(*part["bias"]))) * (1 - HEAT) * (1 - AGE)


def ground_via(board, ground, land):
    """mm from the GND land to the nearest GND via that copper on the same face joins to it, or None."""
    face = next(layer for layer in board.copper if land.on(layer))
    joined = [g for g in getattr(ground[face], "geoms", [ground[face]]) if g.intersects(land.geom())]
    return min((math.dist((v.x, v.y), (land.x, land.y)) for v in board.vias if v.net == "GND" and any(g.covers(Point(v.x, v.y)) for g in joined)), default=None)


def check(board, fills, design, parts):
    """([one row per output and per input pin], [what is wrong])."""
    rows, bad, pads = [], [], {f"{p.ref}.{p.num}": p for p in board.pads}
    net_of = {f"{r}.{num}": net for net, pins in design.nets.items() for r, num, _ in pins}
    grounded = {r: num for r, num, _ in design.nets.get("GND", []) if r.startswith("C")}
    ground, copper, done = bulk_place.copper(board, fills, "GND"), {}, set()
    for con in converters(design):
        if con.chip is None:
            bad.append(f"{con.inductor}: is it the inductor of a converter? Its nets do not show a switch node of one chip")
            continue
        if not (maker := MAKERS.get(value := design.parts[con.chip][0])):
            bad.append(f"{con.name}: no figures of the maker for {value} ({con.chip}). Read its sheet and add them to MAKERS")
            continue
        if con.output is None or not con.inputs:
            bad.append(f"{con.name}: no output land or no input pin found in the netlist")
            continue
        for side, need, at in [("out", maker["out"], p) for p in con.starts] + [("in", maker["inp"], p) for p in con.inputs]:
            if at in done:
                continue
            done.add(at)
            net = net_of[at]
            row = dict(converter=con.name if side == "out" else con.chip, side=side, at=at, net=net, near=[], far=None, uF=0., need=need)
            rows.append(row)
            if at not in pads or pads[at].net != net:
                bad.append(f"{at}: not on {net} on the board")
                continue
            shapes = copper.setdefault(net, bulk_place.copper(board, fills, net))
            lands = [p for p in board.pads if p.ref in grounded and p.net == net]
            for pin, mm in sorted(bulk_place.distances(board, shapes, net, pads[at], lands).items(), key=lambda q: q[1]):
                ref = pin.partition(".")[0]
                text, lcsc = design.parts[ref]
                if mm > MAX_MM:
                    row["far"] = row["far"] or (ref, mm, text)
                    continue
                via = ground_via(board, ground, pads[f"{ref}.{grounded[ref]}"])
                uF = decap.microfarads(text) if need.kind == "nominal" else effective(text, lcsc, need.volt, parts)
                if via is None or via > bulk_place.MAX_VIA_MM + 1e-6:
                    row.setdefault("not_counted", []).append(f"{ref} {text} at {mm:.2f} mm has " + (f"its GND via {via:.2f} mm away, over {bulk_place.MAX_VIA_MM:g}" if via else "no GND via"))
                elif not uF:
                    row.setdefault("not_counted", []).append(f"{ref} {text} at {mm:.2f} mm has no bias curve in rea/critical.json")
                else:
                    row["near"].append((ref, mm, uF))
                    row["uF"] += uF
            if row["uF"] < need.uF - 1e-9 or need.more and row["uF"] <= need.uF + 1e-9:
                bad.append(line(row))
    return rows, bad + shared(rows)


def shared(rows):
    """A capacitor near several input pins of one chip serves them together, so it has to cover the sum of what they ask. For any group of pins the
    capacitors near at least one of them must reach that sum. A pin that already fails alone is not told twice."""
    bad, chips = [], {}
    for row in rows:
        if row["side"] == "in" and row["uF"] >= row["need"].uF - 1e-9:
            chips.setdefault(row["converter"], []).append(row)
    for chip, pins in chips.items():
        for group in (g for n in range(2, len(pins) + 1) for g in combinations(pins, n)):
            have, asked = {ref: uF for row in group for ref, _, uF in row["near"]}, sum(row["need"].uF for row in group)
            if sum(have.values()) < asked - 1e-9:
                bad.append(f"{chip}, inputs {', '.join(row['at'] for row in group)} together: {sum(have.values()):.3g} uF within {MAX_MM:g} mm, at least {asked:.3g} uF asked, "
                           f"the sum of the pins ({group[0]['need'].source}). {', '.join(f'{ref} {uF:.3g} uF' for ref, uF in have.items())}")
                break       # the smallest group that falls short says it
    return bad


def line(row):
    need, near = row["need"], ", ".join(f"{ref} {uF:.3g} uF {mm:.2f} mm" for ref, mm, uF in row["near"]) or "none"
    far = f". Next: {row['far'][0]} {row['far'][2]} at {row['far'][1]:.1f} mm" if row["far"] else ""
    return (f"{row['converter']}, {'output' if row['side'] == 'out' else 'input'} {row['at']} on {row['net']}: {row['uF']:.3g} uF {need.kind} within {MAX_MM:g} mm, "
            f"{'over' if need.more else 'at least'} {need.uF:g} asked ({need.source}). {near}{far}" + "".join(f". Not counted: {t}" for t in row.get("not_counted", [])))


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    rows, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), netlist(next((ROOT / "hardware").glob("tau-zero*.kicad_sch"))), curves())
    for row in rows:
        if (text := line(row)) not in bad:
            print(text)
    for text in bad:
        print("ERROR", text)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
