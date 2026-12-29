"""Where the feedback inputs of the PMIC take their voltage.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/sense.py [board.kicad_pcb]

Pins 1, 16 and 4 of the AXP313A are the feedback inputs of DCDC2, DCDC1 and DCDC3 (X-Powers AXP313A v1.0, pin table). They carry no load current.
Allwinner H616 Hardware Design Guide V1.0, section 2.11, PDF p19: tap behind the output capacitor, right beside a capacitor and better not under the
inductor, and remote feedback is recommended for CPU, SYS and DRAM. Until 29 Dec rea/local-routes-6l.json asked for a short track from these pins to
the inductors instead, the one place the guide warns of.

The way is followed from the pin over tracks, vias and test pads. It ends where it meets the rail: a pour, or a land of a chip, capacitor or inductor.
ERROR:
  - a pin or inductor on another net, or no copper that leads from the pin to the rail;
  - a joint nearer to the inductor's land than to any capacitor of the rail: it sees the rail before the output capacitor;
  - two joints: more than SAME_MM apart and not in one pour. The rail current then has a way through the sense track;
  - no voltage budget in rea/critical.json that starts at the pin. The drop from there to the balls would be judged by nobody.
NOTE, no error: a joint that is not at the load. The drop in the copper behind it is then not corrected, and the named budgets have to hold it.
"""
import argparse
import json
import math
from pathlib import Path
import re

from shapely import LineString, Point

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
CPU, SYS, DRAM = "+0V9_VDD_CPU", "+0V9_VDD_SYS", "+1V35_VCC_DRAM"
SENSE = {"U2.1": (CPU, "LP2.2", "U1"), "U2.16": (SYS, "LP1.2", "U1"), "U2.4": (DRAM, "LP3.2", "UD1")}   # pin: net, inductor, load
REMOTE_MM = 3.  # ours: a joint this near to a ball of the load, or to a capacitor this near to one, counts as remote. The guide has no number
SAME_MM = 1.    # ours: a via and the track end beside it are one joint


def way(board, fills, pin, net):
    """[(x, y, pour or None)] of all places where the copper that starts at the pin meets the rail."""
    pads = {f"{p.ref}.{p.num}": p for p in board.pads if p.net == net}
    parts = [("track", {t.layer}, LineString((t.a, t.b)).buffer(t.w / 2), None) for t in board.tracks if t.net == net]
    parts += [("via", set(board.span(v)), Point(v.x, v.y).buffer(v.size / 2), (v.x, v.y)) for v in board.vias if v.net == net]
    parts += [("pad", {n for n in board.copper if p.on(n)}, p.geom(), name) for name, p in pads.items() if name != pin]
    pours = [(layer, g) for layer, n, g, *_ in fills if n == net]
    first = ("pin", {n for n in board.copper if pads[pin].on(n)}, pads[pin].geom(), None)
    queue, left, taps = [first], list(range(len(parts))), []
    while queue:
        kind, layers, shape, name = queue.pop()
        met = [(shape.intersection(g), i) for i, (layer, g) in enumerate(pours) if layer in layers and shape.intersects(g)]
        if kind == "pad" and not name.startswith(("TP", "R")):
            met.append((shape, None))
        if met:
            taps += [(*(name if kind == "via" else (m.centroid.x, m.centroid.y)), i) for m, i in met]
            continue
        for i in [i for i in left if parts[i][1] & layers and parts[i][2].intersects(shape)]:
            left.remove(i)
            queue.append(parts[i])
    return taps


def joints(taps):
    """Taps that belong together: near each other or in one pour."""
    groups = []
    for tap in taps:
        near = [g for g in groups if any(math.dist(tap[:2], t[:2]) <= SAME_MM or tap[2] is not None and tap[2] == t[2] for t in g)]
        groups = [g for g in groups if g not in near] + [[tap, *(t for g in near for t in g)]]
    return groups


def budgets(profile, pin, net):
    """{name: mV} of the voltage budgets that start at this sense pin."""
    return {b["name"]: b["available_mV"] for case in profile["dc_drop"]["cases"] for b in case["budgets"] if b["path"].get(net, [None])[0] == pin}


def check(board, fills, profile, sense=SENSE):
    """(measured rows, errors, notes)."""
    pads, rows, bad, notes = {f"{p.ref}.{p.num}": p for p in board.pads}, {}, [], []
    for pin, (net, inductor, load) in sense.items():
        if wrong := [p for p in (pin, inductor) if p not in pads or pads[p].net != net]:
            bad.append(f"{pin}: {', '.join(wrong)} not on {net}")
            continue
        lands = {name: p.geom() for name, p in pads.items() if p.net == net}
        balls = {n: g for n, g in lands.items() if n.startswith(f"{load}.")}
        caps = {n: g for n, g in lands.items() if re.match(r"C[A-Z]?\d", n)}
        if not balls or not caps:
            bad.append(f"{pin}: no ball of {load} or no capacitor on {net}")
            continue
        taps = way(board, fills, pin, net)
        if not taps:
            bad.append(f"{pin}: open, no copper leads from the pin to {net}")
            continue
        if not (held := budgets(profile, pin, net)):
            bad.append(f"{pin}: no voltage budget of rea/critical.json starts here")
        if len(groups := joints(taps)) > 1:
            bad.append(f"{pin}: meets {net} at {len(groups)} places, {', '.join(f'({g[0][0]:.3f}, {g[0][1]:.3f})' for g in groups)}. It may be joined only once")
        near = lambda at, some: min((g.distance(at), n) for n, g in some.items())  # noqa: E731
        at_load = balls | {n: g for n, g in caps.items() if min(g.distance(b) for b in balls.values()) <= REMOTE_MM}
        # every tap is judged, the worst one is shown
        worst = min(taps, key=lambda t: lands[inductor].distance(Point(t[:2])) - near(Point(t[:2]), caps)[0])
        at = Point(worst[:2])
        coil, (cap_mm, cap), (load_mm, end) = lands[inductor].distance(at), near(at, caps), near(at, at_load)
        rows[pin] = dict(net=net, tap=(round(at.x, 3), round(at.y, 3)), inductor_mm=coil, capacitor=cap, capacitor_mm=cap_mm, load=end, load_mm=load_mm)
        if coil < cap_mm:
            bad.append(f"{pin}: taps {net} at {rows[pin]['tap']}, {coil:.2f} mm from {inductor} and {cap_mm:.2f} mm from {cap}, the nearest capacitor. "
                       "It sees the rail before the output capacitor")
        if load_mm > REMOTE_MM and held:
            notes.append(f"{pin}: not remote, joins {net} {load_mm:.2f} mm from {end}. The way to the load is held by {len(held)} budgets of rea/critical.json, "
                         f"{next(iter(held))} to {list(held)[-1]}, {min(held.values()):g} mV each at least")
    return rows, bad, notes


def main():
    from rea_hardware import routing
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    rows, bad, notes = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), json.loads((ROOT / "rea/critical.json").read_text()))
    for ref, row in rows.items():
        print(ref, ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()))
    for line in notes:
        print("NOTE", line)
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
