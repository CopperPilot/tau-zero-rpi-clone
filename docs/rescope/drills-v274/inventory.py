"""Run with REA v274 and Shapely 2. Pass the board as the sole argument."""
import csv
import sys
from pathlib import Path
from shapely.geometry import Point
from shapely.strtree import STRtree
from rea_hardware import routing

board = routing.load(Path(sys.argv[1]))
lands = [p for p in board.pads if p.kind == "smd"]
shapes = [p.geom() for p in lands]
tree = STRtree(shapes)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["x_mm", "y_mm", "drill_mm", "net", "land", "side", "intersection"])
for via in sorted(board.vias, key=lambda v: (v.x, v.y)):
    point = Point(via.x, via.y)
    for i in sorted(tree.query(point, predicate="dwithin", distance=via.drill / 2)):
        pad = lands[i]
        for side in via.layers:
            if pad.on(side):
                writer.writerow([via.x, via.y, via.drill, via.net, f"{pad.ref}.{pad.num}", side,
                                 "center" if shapes[i].covers(point) else "edge"])
