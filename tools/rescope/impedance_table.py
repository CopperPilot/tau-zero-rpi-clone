"""Write the impedance table that JLCPCB asks for inside the Gerber zip.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/impedance_table.py board.kicad_pcb out.txt [--zip gerbers.zip] [--draft]

Read from the board: layers, stack, track widths, spacing of the pairs, lengths and positions. Read from rea/spec.yaml: nets, type and target
of every group with an impedance, and the name of the stackup. The RF feed has no group there: its target, and the assumptions of our own
impedance figure, come from section line_sections of rea/critical.json. No width or spacing is typed in here.

A row needs at least one net with report_length_mm (rea/critical.json) in that geometry. Shorter sections are named below the table, not
dropped. A controlled net without tracks, or with any land that KiCad's connectivity does not reach, stops the tool. Other nets are not looked at,
so DRC still has to report no open connection before an order. --draft writes the table anyway, marked as a draft, and never into a zip.
Our calculated impedance goes to the terminal only, so that JLCPCB adjusts to the target and not to our estimate.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import zipfile

import yaml

from rea_hardware import hispeed, rail_islands, routing, sexpr
from rea_hardware.gates import line_sections as ls
from rea_hardware.gates.reference import filled_planes
from shapely import LineString

ROOT = Path(__file__).resolve().parents[2]
NAME = "impedance-table.txt"


def targets(spec, profile):
    """[(nets, target ohm)] for every net or pair with a target."""
    groups = [SimpleNamespace(**{"impedance_ohm": None, "diff_impedance_ohm": None, **g}) for g in spec["electrical"]["high_speed"]]
    named = [g.name for g in groups if g.impedance_ohm or g.diff_impedance_ohm]
    if lost := set(profile["groups"]) - set(named):
        raise ValueError(f"Groups without an impedance in the spec: {sorted(lost)}")
    cfg = ls.Profile.model_validate({**profile, "groups": named})
    return list(ls._nets(groups, cfg)), cfg


def longest(board, cfg, nets):
    """{(layer, width, gap): (length, centre)} of the longest single run of each geometry."""
    legs = [[t for t in board.tracks if t.net == n and t.length > 0] for n in nets]
    out = {}
    for t in legs[0]:
        runs = [(0., t.length, None)] if len(legs) == 1 else [(a, b, gap) for a, b, _, gap in ls._parallel(t, legs[1], cfg.parallel_widths)]
        for a, b, gap in runs:
            at = (a + b) / 2 / t.length
            spot = tuple(p + at * (q - p) for p, q in zip(t.a, t.b))
            out[t.layer, t.w, gap] = max(out.get((t.layer, t.w, gap), (0., None)), (b - a, spot))
    return out


def ground_gap(board, fills, nets, layer, width):
    """Smallest distance from a run of this width to a ground pour on its own layer."""
    pour = fills.get(layer)
    gaps = [LineString([t.a, t.b]).distance(pour) - width / 2 for t in board.tracks
            if pour is not None and t.net in nets and t.layer == layer and t.w == width and t.length > 0]
    return min(gaps, default=None)


def open_nets(board, nets):
    """["net: lands"] of every net whose lands are not all joined by copper, by KiCad's own connectivity."""
    lands = {n: sorted({f"{p.ref}.{p.num}" for p in board.pads if p.net == n and p.num}) for n in nets}
    out = [f"{n}: fewer than two lands on this net" for n, pins in lands.items() if len(pins) < 2]
    pairs = {(pins[0], pin): n for n, pins in lands.items() for pin in pins[1:]}
    if pairs:
        rows = rail_islands.check_refill(Path(board.path), required=list(pairs))["connections"]
        if {tuple(row["pads"]) for row in rows} != pairs.keys():
            raise ValueError("Connectivity is not known for every controlled net")
        lost = defaultdict(list)
        for row in rows:
            if not row["connected"]:
                lost[pairs[tuple(row["pads"])]].append(row["pads"])
        out += [f"{n}: {bad[0][0]} does not reach {', '.join(b for _, b in bad)}" for n, bad in lost.items()]
    return sorted(out)


def measure(pcb, spec, profile):
    board = routing.load(pcb)
    want = [float(v) for v in re.findall(r"(?:1080|3313|core) ([\d.]+)", spec["fab"]["stackup"])]
    if want != [h for h, _ in board.stack.gaps]:
        raise ValueError(f"Dielectric of the board {[h for h, _ in board.stack.gaps]} differs from rea/spec.yaml {want}")
    fills = filled_planes(sexpr.parse(Path(pcb).read_text()), "GND")
    lines, cfg = targets(spec, profile)
    rows, short, missing, apart, cache = {}, defaultdict(float), [], 0., {}
    for nets, ohm in lines:
        try:
            path = ls._paths(board, cfg, nets, ohm, cache)
        except ValueError as exc:
            missing.append(f"{' / '.join(nets)}: {exc}")
            continue
        if not path["sections"]:
            missing.append(f"{' / '.join(nets)}: no parallel section")
            continue
        apart += sum(path["unmodeled_mm"])
        runs = longest(board, cfg, nets)
        for s in path["sections"]:
            g = s["geometry"]
            key = ("differential" if len(nets) == 2 else "single-ended", ohm, board.copper.index(s["layer"]), g["width"], g["pair_gap"])
            if s["length_mm"] < cfg.report_length_mm:
                short[key] += s["length_mm"]
                continue
            row = rows.setdefault(key, dict(layer=s["layer"], reference=s["reference"], nets=[], mm=0., ohm=s["ohm"], run=(0., None), ground=None))
            row["nets"] += nets
            row["mm"] += s["length_mm"]
            row["run"] = max(row["run"], runs[s["layer"], g["width"], g["pair_gap"]])
            near = ground_gap(board, fills, nets, s["layer"], g["width"])
            if near is not None and near <= cfg.parallel_widths * g["width"]:
                row["ground"] = min(near, row["ground"] or near)
    return SimpleNamespace(board=board, rows=dict(sorted(rows.items())), short=dict(sorted(short.items())), missing=missing, apart=apart, cfg=cfg,
                           open=open_nets(board, sorted({n for nets, _ in lines for n in nets})))


def text(m, spec, draft):
    names, st = m.board.copper, m.board.stack
    say = lambda name: f"L{names.index(name) + 1} ({name})"  # noqa: E731
    out = ["IMPEDANCE CONTROL TABLE" + ("   *** DRAFT, BOARD NOT FINISHED, DO NOT USE FOR AN ORDER ***" if draft else ""),
           "Stackup: " + spec["fab"]["stackup"].split(",")[0] + f", {len(names)} layers. Tolerance +/-10 % (+/-5 ohm up to 50 ohm). All sizes in mm.",
           "Position: middle of the longest straight run, in the X/Y coordinates of the Gerber files.", ""]
    head = ("No", "Signal layer", "Reference layer", "Type", "Width", "Spacing", "GND gap", "Target", "Position X, Y", "Length")
    table = [head]
    for i, ((kind, ohm, _, w, gap), r) in enumerate(m.rows.items(), 1):
        x, y = r["run"][1]
        table.append((str(i), say(r["layer"]), " + ".join(map(say, r["reference"])), kind + (" coplanar" if r["ground"] is not None else ""), f"{w:.4f}",
                      "-" if gap is None else f"{gap:.3f}", "-" if r["ground"] is None else f"{r['ground']:.3f}", f"{ohm:g} ohm", f"{x:.3f}, {-y:.3f}", f"{r['mm']:.1f}"))
    wide = [max(map(len, col)) for col in zip(*table)]
    out += ["  ".join(c.ljust(n) for c, n in zip(row, wide)).rstrip() for row in table]
    out += ["", "Width: one track. Spacing: edge to edge inside the pair. GND gap: to ground copper on the same layer, where it is near enough to count.", "", "Nets"]
    out += [f"{i:>3}  {', '.join(n.rsplit('/', 1)[-1] for n in dict.fromkeys(r['nets']))}" for i, r in enumerate(m.rows.values(), 1)]
    if m.short:
        out += ["", f"Not controlled, keep as drawn: sections under {m.cfg.report_length_mm:g} mm per net, at the lands of the chips and connectors."]
        byline = defaultdict(list)
        for (kind, ohm, c, w, _), mm in m.short.items():
            byline[c, kind, ohm].append((w, mm))
        for (c, kind, ohm), parts in sorted(byline.items()):
            widths = sorted({w for w, _ in parts})
            out.append(f"  {say(names[c])}, {kind} {ohm:g} ohm nets, width {' / '.join(f'{w:.4f}' for w in widths)}: {sum(mm for _, mm in parts):.1f} mm in total")
    if m.apart:
        out += ["", f"Pair tracks that do not run side by side (escapes, length tuning): {m.apart:.1f} mm over both tracks. Keep as drawn."]
    out += ["", "Stack in the board file, top to bottom (copper / dielectric thickness, Dk):"]
    for i, name in enumerate(names):
        out.append(f"  {say(name)} {st.cu_t[name]:g}" + (f" / {st.gaps[i][0]:g}, {st.gaps[i][1]:g}" if i < len(st.gaps) else ""))
    if m.open:
        out += ["", "OPEN connections on controlled nets:"] + [f"  {row}" for row in m.open]
    if m.missing:
        out += ["", "MISSING, not routed yet:"] + [f"  {row}" for row in m.missing]
    return "\n".join(out) + "\n"


def write(pcb, out, spec, profile, archive=None, draft=False):
    m = measure(pcb, spec, profile)
    if m.missing and not draft:
        raise ValueError(f"{len(m.missing)} nets have no measured section, first: {m.missing[0]}")
    if m.open and not draft:
        raise ValueError(f"{len(m.open)} controlled nets with an open connection: {'; '.join(m.open)}")
    if archive and draft:
        raise ValueError("A draft does not go into a Gerber zip")
    body = text(m, spec, draft)
    if not body.isascii():
        raise ValueError("Table is not plain ASCII")
    if archive:
        with zipfile.ZipFile(archive, "a", zipfile.ZIP_DEFLATED) as z:
            if NAME in z.namelist():
                raise ValueError(f"{NAME} is already in {archive}. Export the Gerbers again")
            z.writestr(NAME, body)
    Path(out).write_text(body)
    return m


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--zip", type=Path, help="existing Gerber zip that gets the table")
    cli.add_argument("--draft", action="store_true", help="write the table of an unfinished board")
    args = cli.parse_args()
    try:
        found = write(args.pcb, args.out, yaml.safe_load((ROOT / "rea/spec.yaml").read_text()),
                      json.loads((ROOT / "rea/critical.json").read_text())["line_sections"], args.zip, args.draft)
    except ValueError as exc:
        sys.exit(f"No table: {exc}")
    for i, ((kind, ohm, _, w, gap), r) in enumerate(found.rows.items(), 1):
        far = abs(r["ohm"] / ohm - 1) > found.cfg.tolerance
        print(f"{i:>3} {r['layer']:7} {kind} {w:.4f} / {gap or '-'}: about {r['ohm']:.1f} ohm calculated, target {ohm:g}" + (", OUTSIDE the tolerance" if far else ""))
    print(f"{args.out}: {len(found.rows)} rows, {len(found.missing)} nets missing, {len(found.open)} with an open connection")
