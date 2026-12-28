"""Copper of two supplies that must stay wide: +3V3 from the output of U3 to both ends of the 40-pin header field, and +1V8 from CS12 to CS13.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/supply_crossing.py [board.kicad_pcb]

The need: commit 4a69e83 and docs/rescope/plane-v324. A via between the header pins cut the +3V3 fill there, and the board still counted as
connected by a long narrow way. rea/supply-paths-6l.json holds the ends, the widths, the header's current and its lowest voltage. Judged on the saved board and
on a freshly filled copy.

Width: a disc of the width must be able to go from end to end inside the copper of the net. Lands, tracks, vias and filled pours of one layer
count together, on every layer. Plated holes are taken out of the copper. So a way along or between layers goes through a hole only as a barrel:
  - the disc has to touch the hole on each layer it uses
  - the barrel's own copper, wall length around the hole x plating, must be at least the section of a track of that width in outer copper
Barrels beside each other add up only when the disc touches each of them on both sides, in the same two pieces of copper. A 0.2 mm hole with 20 um of plating has 0.0126 mm2, a 0.30 mm track of
35 um copper 0.0105 mm2, so one such via is enough. A 0.15 mm hole has 0.0094 mm2 and is not, for 0.30 mm.
Lands: an SMD land is reached when the disc's centre gets onto it, a header pin when the disc touches its hole.

Length: a path with max_length_mm needs a way for the same disc that is no longer than that, seen from above and from the middle of one land to the
middle of the other. At the current of CS13 a detour of 200 mm would still pass the voltage below.

Voltage: width alone would let a detour of any length pass, and board.critical has no load and no limit at these pins. So the DC solver of that gate
(dc_drop) runs here on three more cases, made from the one in rea/critical.json:
  - the header's whole 3.3 V budget at DP40.17, and at DP40.1, on top of every other load of +3V3 at its budget current. The pin has to keep the
    lowest voltage we state for it. The rest of the board, with TYPEC2 at full load, stays on the ground copper: more than the 2.9 W budget allows
  - the current of all four 1.8 V balls of the SoC at CS13.1, whichever of them it serves on this layout, against the smallest budget of those balls
U3 counts with its lowest output: 2 % reference, resistors with tolerance and temperature, FB current. Its data sheet gives no load or line
regulation. The 30 mV reserve that the feedback section keeps for every load of U3 stands for them, as it does for the radio.
"""
import argparse
from collections import defaultdict
from heapq import heappop, heappush
from itertools import combinations, product
import json
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import shapely
from shapely import LineString, Point, get_parts, unary_union
from shapely.ops import nearest_points

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, dc_drop, feedback as divider
from rea_hardware.gates.reference import filled_planes

if __package__:
    from . import bulk_place, five_volt, make_critical
else:
    import bulk_place
    import five_volt
    import make_critical

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
PROFILE = ROOT / "rea/supply-paths-6l.json"
EPS = 1e-3      # mm, so that a track of exactly the width passes
MOST_MM = 2.    # a width above this is not measured any further
PLAY = 2e-3     # mm, room of the disc's centre in a track of exactly the width, to measure a length in it
CRITICAL = ROOT / "rea/critical.json"


def profile():
    return json.loads(PROFILE.read_text())


def _hole(p):
    axis = LineString(p.slot_centerline()) if getattr(p, "slot_length", 0) else Point(p.x, p.y)
    return axis.buffer(p.drill / 2, quad_segs=32)


class Net:
    """The copper of one net, and which of its pins a disc can join."""

    def __init__(self, board, fills, net, wall_um):
        self.pads = {f"{p.ref}.{p.num}": p for p in board.pads if p.net == net}
        outer = min(board.stack.cu_t[board.copper[0]], board.stack.cu_t[board.copper[-1]])
        self.holes = []  # (outline, layers, pin or None, width of an outer track with the section of the barrel)
        for v in list(board.vias) + [p for p in board.pads if p.kind == "thru_hole"]:
            if v.net == net:
                pin = f"{v.ref}.{v.num}" if hasattr(v, "ref") else None
                layers = [n for n in board.copper if v.on(n)] if pin else board.span(v)
                around = math.pi * v.drill + 2 * max(getattr(v, "slot_length", 0) - v.drill, 0)
                self.holes.append((_hole(v), layers, pin, around * wall_um / 1000 / outer))
        # Every hole is cut, plated or not, of this net or another
        cut = unary_union([_hole(v) for v in [*board.vias, *board.pads] if v.drill])
        self.copper = {layer: shape.difference(cut) for layer, shape in bulk_place.copper(board, fills, net).items()}

    def joined(self, start, ends, width, narrow=False):
        """The pins of ENDS that a disc of WIDTH reaches from START. narrow: instead, where it does not get from START to ENDS[0]."""
        half = width / 2 - EPS / 2
        cores = [(layer, core) for layer, shape in self.copper.items() for core in get_parts(shape.buffer(-half, quad_segs=32)) if not core.is_empty]
        top = {}

        def find(k):
            while k in top:
                k = top[k]
            return k

        def join(a, b):
            a, b = find(a), find(b)
            if a != b:
                top[a] = b

        beside = defaultdict(float)
        for hole, layers, pin, wide in self.holes:
            touched = [i for i, (layer, core) in enumerate(cores) if layer in layers and core.distance(hole) <= half + EPS]
            for pair in combinations(touched, 2):
                beside[pair] += wide
            if pin and wide >= width - EPS:
                for i in touched:
                    join(i, pin)
        for (a, b), wide in beside.items():
            if wide >= width - EPS:
                join(a, b)
        for pin in {start, *ends}:
            p = self.pads[pin]
            if p.kind != "thru_hole":
                for i, (layer, core) in enumerate(cores):
                    if p.on(layer) and core.intersects(p.geom()):
                        join(i, pin)
        if narrow:
            sides = [[i for i in range(len(cores)) if find(i) == find(pin)] for pin in (start, ends[0])]
            thin = [hole for hole, layers, _, wide in self.holes if wide < width and all(any(cores[i][0] in layers and cores[i][1].distance(hole) <= half + EPS for i in side) for side in sides)]
            if thin:
                return f"the barrel at ({thin[0].centroid.x:.2f}, {thin[0].centroid.y:.2f})"
            # Nothing of the end on a layer of the start: the next copper that the start does not reach
            for far in (sides[1], [i for i in range(len(cores)) if i not in sides[0]]):
                near = [(cores[i][1].distance(cores[k][1]), i, k) for i, k in product(sides[0], far) if cores[i][0] == cores[k][0]]
                if near:
                    break
            else:
                return f"the land of {start}"
            _, i, k = min(near)
            (layer, core), (_, other) = cores[i], cores[k]
            a, b = nearest_points(core, other)
            return f"{layer} near ({(a.x + b.x) / 2:.2f}, {(a.y + b.y) / 2:.2f})"
        return {pin for pin in ends if find(pin) == find(start)}

    def width(self, start, end):
        """The widest disc that gets there, in steps of 1 um. 0: no copper joins them."""
        low, high = 0, round(MOST_MM * 1000)
        if self.joined(start, [end], MOST_MM):
            return MOST_MM
        while high - low > 1:
            mid = (low + high) // 2
            low, high = (mid, high) if self.joined(start, [end], mid / 1000) else (low, mid)
        return low / 1000


    def length(self, start, end, width, most):
        """The shortest way of the disc's centre from the middle of START to the middle of END, seen from above. None: longer than MOST, or no way.

        Within one piece of copper the shortest way goes straight from one inner corner to the next.
        """
        half = width / 2 - PLAY
        a, b = (Point(self.pads[pin].x, self.pads[pin].y) for pin in (start, end))
        around = Point((a.x + b.x) / 2, (a.y + b.y) / 2).buffer(most / 2 + .1)  # no way of that length gets out of this
        rooms = [(layer, room) for layer, shape in self.copper.items()
                 for room in get_parts(shape.buffer(-half, quad_segs=32).intersection(around).simplify(PLAY / 4)) if room.geom_type == "Polygon" and not room.is_empty]
        links, beside, touched = defaultdict(dict), defaultdict(float), []

        def link(p, q, mm):
            links[p][q] = links[q][p] = min(mm, links[p].get(q, math.inf))

        for hole, layers, pin, wide in self.holes:
            near = [i for i, (layer, room) in enumerate(rooms) if layer in layers and room.distance(hole) <= half + 2 * PLAY]
            touched.append(near)
            for pair in combinations(near, 2):
                beside[pair] += wide
        points = [set() for _ in rooms]
        for (hole, layers, pin, wide), near in zip(self.holes, touched, strict=True):
            middle = hole.centroid
            rim = {i: {(p.x, p.y) for p in [nearest_points(rooms[i][1], middle)[0], *shapely.points(shapely.get_coordinates(rooms[i][1]))]
                       if p.distance(hole) <= half + 2 * PLAY} for i in near}
            groups = [near] if wide >= width - EPS else [pair for pair in combinations(near, 2) if beside[pair] >= width - EPS]
            for group in groups:
                node = pin if pin and group is near else (middle.x, middle.y, *group)
                for i in group:
                    points[i] |= rim[i]
                    for xy in rim[i]:
                        link(node, (i, xy), middle.distance(Point(xy)))
        for pin, middle in ((start, a), (end, b)):
            p = self.pads[pin]
            for i, (layer, room) in enumerate(rooms):
                if p.kind != "thru_hole" and p.on(layer) and room.intersects(p.geom()):
                    on = nearest_points(room.intersection(p.geom()), middle)[0]
                    points[i].add((on.x, on.y))
                    link(pin, (i, (on.x, on.y)), on.distance(middle))
        for i, (_, room) in enumerate(rooms):
            for n, ring in enumerate((room.exterior, *room.interiors)):
                xy = np.array(ring.coords)[:-1]
                into, out = xy - np.roll(xy, 1, 0), np.roll(xy, -1, 0) - xy
                turn = (into[:, 0] * out[:, 1] - into[:, 1] * out[:, 0]) * (1 if ring.is_ccw else -1) * (-1 if n else 1)
                points[i] |= {tuple(p) for p in xy[turn < 0].tolist()}
            here = [xy for xy in points[i] if a.distance(Point(xy)) + b.distance(Point(xy)) <= most + PLAY]
            pairs = list(combinations(here, 2))
            if pairs:
                free = room.buffer(PLAY / 2)
                shapely.prepare(free)
                lines = shapely.linestrings(pairs)
                for (p, q), mm, ok in zip(pairs, shapely.length(lines).tolist(), shapely.covers(free, lines), strict=True):
                    if ok:
                        link((i, p), (i, q), mm)
        best, heap = {start: 0.}, [(0., 0, start)]
        while heap:
            mm, _, at = heappop(heap)
            if at == end:
                return mm if mm <= most + EPS else None
            if mm > best[at]:
                continue
            for to, more in links[at].items():
                if mm + more < best.get(to, math.inf):
                    best[to] = mm + more
                    heappush(heap, (mm + more, len(best) + len(heap), to))
        return None


def dc_profile(cfg, critical):
    """dc_drop.Profile of the cases above, and nothing that critical.json already says."""
    main, *_ = critical["dc_drop"]["cases"]
    u3 = divider.Divider.model_validate(critical["feedback"]["U3"])
    flat = defaultdict(float)
    ends = [(divider.interval(u3, load, flat, flat)["min_V"], load.reserve_mV) for load in u3.loads.values()]
    out = []

    def case(name, net, pin, back, available, currents, ground=None):
        out.append({**main, "name": name, "currents_A": {net: currents, "GND": ground or main["currents_A"]["GND"]},
                    "budgets": [dict(name=pin, available_mV=round(available, 6), fixed_mV=0., path={net: [back[0], pin], "GND": back[1:]})]})

    head = cfg["header"]
    low = min(1000 * (volts - head["min_V"]) - reserve for volts, reserve in ends)
    if low <= 0:
        raise ValueError(f"U3 cannot hold {head['min_V']} V at its own output")
    amps = head["load_A"]
    path = cfg["paths"]["DP40_15_16"]
    buck = amps * five_volt.BUCK_V / (make_critical.PATH_V * five_volt.BUCK_ETA)  # what U3 takes more from +5V, returned at the plug
    for pin, cold in path["ends"].items():
        rail, ground = dict(main["currents_A"][path["net"]]), dict(main["currents_A"]["GND"])
        for table, key, more in ((rail, pin, amps), (rail, path["start"], -amps), (ground, cold, -amps), (ground, "U3.2", amps - buck), (ground, "TYPEC1.A1B12", buck)):
            table[key] = table.get(key, 0.) + more
        case(f"3.3 V at {pin}", path["net"], pin, (u3.upper.outside, cold, u3.lower.outside), low, rail, ground)
    path = cfg["paths"]["CS13_1V8"]
    rail = main["currents_A"][path["net"]]
    (source, total), = ((p, -a) for p, a in rail.items() if a < 0)
    rows = [b for b in main["budgets"] if path["net"] in b["path"]]
    if {b["path"][path["net"]][1] for b in rows} != rail.keys() - {source}:
        raise ValueError(f"Not every load of {path['net']} has a budget")
    for pin, cold in path["ends"].items():
        case(f"1.8 V at {pin}", path["net"], pin, (source, cold, rows[0]["path"]["GND"][1]), min(b["available_mV"] - b["fixed_mV"] for b in rows), {source: -total, pin: total})
    return dc_drop.Profile(rails={n: critical["dc_drop"]["rails"][n] for n in ("+3V3", "+1V8", "GND")}, cases=out)


def widths(board, root, cfg, wall_um):
    """({name: {end: mm}}, {end: length in mm}, problems). root: the parsed board file, for the fills as they are saved."""
    rows, long, bad = {}, {}, []
    for name, path in cfg["paths"].items():
        net, start, need = path["net"], path["start"], path["min_width_mm"]
        out = rows[name] = {}
        here = Net(board, [(layer, net, fill, "") for layer, fill in filled_planes(root, net).items()], net, wall_um)
        if lost := [pin for pin in (start, *path["ends"]) if pin not in here.pads]:
            bad.append(f"{name}: {', '.join(lost)} not on {net}")
            continue
        reached = here.joined(start, path["ends"], need)
        for end in path["ends"]:
            out[end] = here.width(start, end)
            if end not in reached:
                bad.append(f"{name}: {net} from {start} to {end} " + (f"is only {out[end]:.3f} mm wide, at {here.joined(start, [end], out[end] + .01, narrow=True)}" if out[end] else "is not joined")
                           + f", require {need:.2f} mm")
            elif most := path.get("max_length_mm"):
                long[end] = here.length(start, end, need, most)
                if long[end] is None:
                    bad.append(f"{name}: {net} from {start} to {end} is over {most:.2f} mm long, at a width of {need:.2f} mm")
    return rows, long, bad


def voltages(board, dc):
    """({pin: row}, problems) of the DC cases. A row that was not solved is a problem."""
    result = GateResult("supply", "electrical", "Voltage at the header and at CS13")
    dc_drop.check(board, dc, result)
    rows = {name: row for report in result.metrics["dc_drop"].values() for name, row in report["budgets"].items()}
    bad = [f"{f.where}: {f.message}" for f in result.findings if f.severity == "error"]
    return rows, bad + [f"{b.name}: no voltage was calculated" for c in dc.cases for b in c.budgets if b.name not in rows]


def screen(pcb):
    cfg, critical = profile(), json.loads(CRITICAL.read_text())
    board, dc = routing.load(pcb, pcb.with_suffix(".kicad_pro")), dc_profile(cfg, critical)
    wide, long, bad = widths(board, sexpr.load(pcb), cfg, dc.cases[0].wall_um)
    volts, more = voltages(board, dc)
    return dict(width_mm=wide, length_mm=long, dc=volts, problems=bad + more)


def measure(pcb=None):
    pcb = pcb or BOARD
    saved = screen(pcb)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / pcb.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            shutil.copyfile(pcb.with_suffix(ext), copy.with_suffix(ext))
        kicad.refill_zones(kicad.Project(copy.parent, copy.with_suffix(".kicad_pro"), copy.with_suffix(".kicad_sch"), copy))
        fresh = screen(copy)
    return dict(passes=not saved["problems"] and not fresh["problems"], saved=saved, refill=fresh)


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = measure(cli.parse_args().pcb)
    for state in ("saved", "refill"):
        for name, ends in result[state]["width_mm"].items():
            for end, mm in ends.items():
                row = result[state]["dc"].get(end)
                print(f"{state} {name} {end}: width {mm:.3f} mm, " + (f"length {long:.2f} mm, " if (long := result[state]["length_mm"].get(end)) else "") + (f"drop {sum(row['path_mV'].values()):.1f} of {row['available_mV']:.1f} mV" if row else "no voltage"))
        for line in result[state]["problems"]:
            print("ERROR", f"{state}:", line)
    raise SystemExit(not result["passes"])


if __name__ == "__main__":
    main()
