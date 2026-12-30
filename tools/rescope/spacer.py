"""Parts on the back near the 16 x 6 mm spacer under the middle of the header.  python tools/rescope/spacer.py [BOARD]

Owner condition of 30 Dec, README "The board is thin", checklist R6.16. Distances in plan to the lands on B.Cu and to the 3D bodies of the parts
on the back. Coordinates from the board's upper left corner. Exit 1 when a part is nearer than MARGIN or has no model."""
import math
from pathlib import Path
import sys

import hard_constraints as hc
import mechanical_check as mc

LONG, DEEP = 16., 6.      # mm: along the header row, and from the board edge inwards (README)
MARGIN = .2               # mm, our own choice: the spacer is put in place by hand along the edge


def distance(box, area):
    """Between two rectangles (left, top, right, bottom), 0 when they meet."""
    return math.hypot(max(area[0] - box[2], box[0] - area[2], 0), max(area[1] - box[3], box[1] - area[3], 0))


def place(xs, ys, high):
    """The rectangle of the spacer from the pins of the header on a board that reaches from y = 0 to ``high``."""
    x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    low = 0. if y < high - y else high - DEEP
    return x - LONG / 2, low, x + LONG / 2, low + DEEP


def near(pcb):
    """(area, {ref: mm}, [refs without a model])"""
    seen = hc.Seen(pcb)
    pins = [p for p in seen.board.pads if p.ref == "DP40"]
    area = place([p.x - seen.x0 for p in pins], [p.y - seen.y0 for p in pins], seen.y1 - seen.y0)
    parts, lost = mc.parts_of(seen, hc.ROOT / "hardware")
    boxes = [(p.ref, p.box) for p in parts if not p.top]
    for p in seen.board.pads:
        if p.on("B.Cu"):
            x0, y0, x1, y1 = p.geom().bounds
            boxes.append((p.ref, (x0 - seen.x0, y0 - seen.y0, x1 - seen.x0, y1 - seen.y0)))
    found = {}
    for ref, box in boxes:
        if ref != "DP40":
            found[ref] = min(found.get(ref, math.inf), distance(box, area))
    return area, found, lost


def main(pcb=hc.ROOT / mc.PCB):
    area, found, lost = near(Path(pcb))
    order = sorted(found, key=found.get)
    print(f"Spacer x {area[0]:.2f} to {area[2]:.2f}, y {area[1]:.2f} to {area[3]:.2f}. Nearest on the back: " + ", ".join(f"{r} {found[r]:.2f}" for r in order[:6]) + " mm")
    bad = [f"{r} {found[r]:.2f} mm" for r in order if found[r] < MARGIN] + lost
    print(f"FAIL, under {MARGIN} mm or without a model: {', '.join(bad)}" if bad or not found else "PASS")
    return bool(bad or not found)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
