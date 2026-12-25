"""Greedy bottom-side placement.

python3 tools/rescope/pack_bottom.py tools/rescope/bottom.json

bottom.json: {"parts": [[REF, x, y] | [REF, "PADREF.PIN"], ...], "reserve": [[x0, y0, x1, y1], ...]}
Each part is flipped to the bottom and put at the free spot nearest its target (0.05 mm grid rings, 0/90 deg),
clear of other bottom courtyards (+0.1 mm), plated/non-plated holes (+0.3 mm), the board edge (0.3 mm) and the
reserved rectangles. Parts are placed in list order.
"""
import json
import math
import sys

import pcbnew

PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"
MM = pcbnew.FromMM


def rect_of(f, layer):
    """courtyard united with the pads (+0.1 mm): some library courtyards are smaller than their pads."""
    c = f.GetCourtyard(layer)
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    x0, y0, x1, y1 = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()),
                      pcbnew.ToMM(bb.GetBottom()))
    for p in f.Pads():
        pb = p.GetBoundingBox()
        x0, y0 = min(x0, pcbnew.ToMM(pb.GetLeft()) - 0.1), min(y0, pcbnew.ToMM(pb.GetTop()) - 0.1)
        x1, y1 = max(x1, pcbnew.ToMM(pb.GetRight()) + 0.1), max(y1, pcbnew.ToMM(pb.GetBottom()) + 0.1)
    return (x0, y0, x1, y1)


def overlap(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def main(spec_path):
    spec = json.load(open(spec_path))
    b = pcbnew.LoadBoard(PCB)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    edge = b.GetBoardEdgesBoundingBox()
    ex0, ey0, ex1, ey1 = (pcbnew.ToMM(edge.GetLeft()) + 0.3, pcbnew.ToMM(edge.GetTop()) + 0.3,
                          pcbnew.ToMM(edge.GetRight()) - 0.3, pcbnew.ToMM(edge.GetBottom()) - 0.3)
    movers = [p[0] for p in spec["parts"]]
    holes = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetDrillSize().x > 0:
                q, r = p.GetPosition(), pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) / 2 + 0.3
                holes.append((pcbnew.ToMM(q.x) - r, pcbnew.ToMM(q.y) - r, pcbnew.ToMM(q.x) + r, pcbnew.ToMM(q.y) + r))
    taken = [rect_of(f, pcbnew.B_CrtYd) for f in b.GetFootprints()
             if f.IsFlipped() and f.GetReference() not in movers]
    reserve = [tuple(r) for r in spec.get("reserve", [])]
    # vias and bottom copper are obstacles too
    for t in b.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            q, r = t.GetPosition(), pcbnew.ToMM(t.GetWidth(pcbnew.B_Cu)) / 2 + 0.1
            taken.append((pcbnew.ToMM(q.x) - r, pcbnew.ToMM(q.y) - r, pcbnew.ToMM(q.x) + r, pcbnew.ToMM(q.y) + r))
        elif t.GetLayer() == pcbnew.B_Cu:
            bb = t.GetBoundingBox()
            taken.append((pcbnew.ToMM(bb.GetLeft()) - 0.1, pcbnew.ToMM(bb.GetTop()) - 0.1,
                          pcbnew.ToMM(bb.GetRight()) + 0.1, pcbnew.ToMM(bb.GetBottom()) + 0.1))
    report = []
    for item in spec["parts"]:
        ref = item[0]
        f = fps[ref]
        if isinstance(item[1], str):
            r2, pin = item[1].split(".")
            pad = next(p for p in fps[r2].Pads() if p.GetNumber() == pin)
            tx, ty = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
        else:
            tx, ty = item[1], item[2]
        if not f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        best = None
        for ring in range(0, 400):
            rad = ring * 0.05
            n = max(1, int(2 * math.pi * rad / 0.05)) if rad else 1
            for k in range(n):
                a = 2 * math.pi * k / n
                x, y = round(tx + rad * math.cos(a), 3), round(ty + rad * math.sin(a), 3)
                for rot in (0, 90):
                    f.SetOrientationDegrees(rot)
                    f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                    r = rect_of(f, pcbnew.B_CrtYd)
                    if r[0] < ex0 or r[1] < ey0 or r[2] > ex1 or r[3] > ey1:
                        continue
                    if any(overlap(r, t, 0.1) for t in taken) or any(overlap(r, h) for h in holes) \
                            or any(overlap(r, z) for z in reserve):
                        continue
                    best = (x, y, rot, r)
                    break
                if best:
                    break
            if best:
                break
        if not best:
            report.append((ref, "NO SPOT"))
            continue
        x, y, rot, r = best
        f.SetOrientationDegrees(rot)
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        taken.append(r)
        report.append((ref, round(math.hypot(x - tx, y - ty), 2)))
    pcbnew.SaveBoard(PCB, b)
    far = [r for r in report if r[1] == "NO SPOT" or r[1] > 2.0]
    print("placed", len(report), "far or failed:", far)


if __name__ == "__main__":
    main(sys.argv[1])
