"""Copper of two supplies that must stay wide: +3V3 from the output of U3 to both ends of the 40-pin header field, and +1V8 from CS12 to CS13.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/supply_crossing.py [board.kicad_pcb]

The need: commit 4a69e83 and docs/rescope/plane-v324. A via between the header pins cut the +3V3 fill there, and the board still counted as
connected by a long narrow way. rea/supply-paths-6l.json holds the ends, the widths and the largest resistances. Judged on the saved board and
on a freshly filled copy.

Width: a disc of the width must be able to go from end to end inside the copper of the net. Lands, tracks, vias and filled pours of one layer
count together, on every layer. Plated holes are taken out of the copper. So a way along or between layers goes through a hole only as a barrel:
  - the disc has to touch the hole on each layer it uses
  - the barrel's own copper, wall length around the hole x plating, must be at least the section of a track of that width in outer copper
Two thin barrels are not added up. That is strict, never generous. A 0.2 mm hole with 20 um of plating has 0.0126 mm2, a 0.30 mm track of
35 um copper 0.0105 mm2, so one such via is enough. A 0.15 mm hole has 0.0094 mm2 and is not, for 0.30 mm.
Lands: an SMD land is reached when the disc's centre gets onto it, a header pin when the disc touches its hole.

Resistance: width alone would let a detour of any length pass, and the DC budgets of board.critical have no load and no limit at these pins. So
1 A from end to end is solved over all copper of the net with the pipeline's dc_drop, and held to the way this rule came from.
"""
import argparse
from itertools import product
import json
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from shapely import LineString, Point, get_parts, unary_union
from shapely.ops import nearest_points

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import dc_drop
from rea_hardware.gates.reference import filled_planes

if __package__:
    from . import bulk_place
else:
    import bulk_place

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
PROFILE = ROOT / "rea/supply-paths-6l.json"
EPS = 1e-3      # mm, so that a track of exactly the width passes
MOST_MM = 2.    # a width above this is not measured any further
PITCH_MM = .15  # the mesh of these rails in rea/critical.json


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

        for hole, layers, pin, wide in self.holes:
            if wide < width - EPS:
                continue
            for i, (layer, core) in enumerate(cores):
                if layer in layers and core.distance(hole) <= half + EPS:
                    join(i, ("hole", id(hole)))
                    if pin:
                        join(("hole", id(hole)), pin)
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


def check(board, root, cfg=None):
    """({name: {end: row}}, problems). root: the parsed board file, for the fills as they are saved."""
    cfg = cfg or profile()
    rows, bad = {}, []
    for name, path in cfg["paths"].items():
        net, start, need = path["net"], path["start"], path["min_width_mm"]
        out = rows[name] = {}
        fills = [(layer, net, fill, "") for layer, fill in filled_planes(root, net).items()]
        here = Net(board, fills, net, cfg["wall_um"])
        if lost := [pin for pin in (start, *path["max_mohm"]) if pin not in here.pads]:
            bad.append(f"{name}: {', '.join(lost)} not on {net}")
            continue
        mesh = None
        reached = here.joined(start, path["max_mohm"], need)
        for end, most in path["max_mohm"].items():
            row = out[end] = dict(width_mm=here.width(start, end), mohm=None)
            if end not in reached:
                bad.append(f"{name}: {net} from {start} to {end} " + (f"is only {row['width_mm']:.3f} mm wide, at {here.joined(start, [end], row['width_mm'] + .01, narrow=True)}" if row["width_mm"] else "is not joined") + f", require {need:.2f} mm")
            try:
                mesh = mesh or dc_drop.extract(board, net, PITCH_MM, root=root)
                solved = mesh.solve({start: -1., end: 1.}, start, cfg["copper_C"], cfg["wall_um"], diagnose_island=True)
                row["mohm"] = round(solved["drop_mV"][end], 2)
            except ValueError as exc:
                bad.append(f"{name}: no resistance from {start} to {end}: {exc}")
                continue
            if row["mohm"] > most:
                bad.append(f"{name}: {net} from {start} to {end} has {row['mohm']:.2f} mOhm, limit {most:g} mOhm")
    return rows, bad


def screen(pcb):
    rows, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), sexpr.load(pcb))
    return dict(rows=rows, problems=bad)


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
        for name, ends in result[state]["rows"].items():
            for end, row in ends.items():
                print(f"{state} {name} {end}: width {row['width_mm']:.3f} mm, " + (f"{row['mohm']:.2f} mOhm" if row["mohm"] is not None else "no resistance"))
        for line in result[state]["problems"]:
            print("ERROR", f"{state}:", line)
    raise SystemExit(not result["passes"])


if __name__ == "__main__":
    main()
