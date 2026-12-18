"""Inspect changes to top-side drill containment in a trial hardware directory."""
from pathlib import Path
import csv
import sys
from shapely import Point
from rea_hardware import routing as rt


def distances(folder):
    board = rt.load(next(Path(folder).glob("*.kicad_pcb")))
    for p in board.pads:
        if not p.num or not p.on('F.Cu') or p.kind != 'smd':
            continue
        land = p.geom()
        left, low, right, high = land.bounds
        for v in board.vias:
            if not (left <= v.x <= right and low <= v.y <= high):
                continue
            if 'F.Cu' not in v.layers or not land.covers(Point(v.x, v.y)):
                continue
            margin = land.boundary.distance(Point(v.x, v.y)) - v.drill/2
            yield (p.ref, p.num, v.uuid), (v.x, v.y, round(margin, 6))


base = dict(distances("hardware"))
trial = dict(distances(sys.argv[1]))
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["ref", "pad", "via", "x", "y", "before_mm", "after_mm"])
for key in sorted(base.keys() | trial.keys()):
    if base.get(key) != trial.get(key):
        x,y,_ = trial.get(key) or base[key]
        writer.writerow([*key, x, y, base.get(key, ("",))[-1], trial.get(key, ("",))[-1]])
