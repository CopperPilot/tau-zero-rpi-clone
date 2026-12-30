"""Parts on the back near the 16 x 6 mm spacer under the middle of the header (README, checklist R6.16, owner condition of 30 Dec).

    python tools/rescope/spacer.py BOARD.kicad_pcb

Needs a Python with pcbnew. Distances to the lands on B.Cu and to the body drawn on B.Fab. Exit 1 when a part is nearer than MARGIN."""
import math
import sys

LONG, DEEP = 16., 6.      # mm: along the header row, and from the board edge inwards (README)
MARGIN = .2               # mm, our own choice: a spacer is put in place by hand along the edge


def distance(box, area):
    """Between two rectangles (left, top, right, bottom), 0 when they touch."""
    return math.hypot(max(area[0] - box[2], box[0] - area[2], 0), max(area[1] - box[3], box[1] - area[3], 0))


def place(xs, ys, top, bottom):
    """The rectangle of the spacer from the pins of the header and the two long edges of the board."""
    x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    low, high = (top, top + DEEP) if y - top < bottom - y else (bottom - DEEP, bottom)
    return x - LONG / 2, low, x + LONG / 2, high


def main(path):
    import pcbnew
    board, mm = pcbnew.LoadBoard(path), pcbnew.ToMM
    # Middle of the outline, not the outer side of its line
    edges = [g.GetBoundingBox() for g in board.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts]
    half = max(mm(g.GetWidth()) for g in board.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts) / 2
    top, bottom = min(mm(e.GetTop()) for e in edges) + half, max(mm(e.GetBottom()) for e in edges) - half
    pins = [p.GetPosition() for p in board.FindFootprintByReference("DP40").Pads()]
    area = place([mm(p.x) for p in pins], [mm(p.y) for p in pins], top, bottom)
    near = []
    for part in board.GetFootprints():
        items = [p for p in part.Pads() if p.IsOnLayer(pcbnew.B_Cu)] + [g for g in part.GraphicalItems() if g.GetLayer() == pcbnew.B_Fab and g.GetClass() == "PCB_SHAPE"]
        if items and part.GetReference() != "DP40":
            boxes = [i.GetBoundingBox() for i in items]
            near.append((min(distance([mm(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())], area) for b in boxes), part.GetReference()))
    near.sort()
    print(f"Spacer x {area[0]:.2f} to {area[2]:.2f}, y {area[1]:.2f} to {area[3]:.2f}. Nearest on the back: " + ", ".join(f"{r} {d:.2f}" for d, r in near[:6]) + " mm")
    bad = [r for d, r in near if d < MARGIN]
    print(f"FAIL, under {MARGIN} mm: {', '.join(bad)}" if bad or not near else "PASS")
    return bool(bad or not near)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
