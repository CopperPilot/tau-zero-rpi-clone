"""legalize.py BOARD REF[@x,y] ... [--radius R] -- move parts off copper they collide with, to the nearest legal spot.

For each part: its old copper goes first (signal nets other than DDR_/HS are unrouted whole, ground/power stubs that
touch its pads are removed with their end via), then a spiral search around the start point (or @x,y) over the four
turns finds the closest spot where every pad clears other-net copper (tracks, vias, pads) on its layer by CLR, stays
EDGE inside the outline, and the courtyard does not overlap another courtyard on the same side. Parts are placed in
the order given, so each sees the ones before it."""
import math
import sys
import pcbnew

MM = pcbnew.ToMM
FM = lambda v: pcbnew.FromMM(float(v))
CLR = 0.12   # mm pad to other-net copper (0.09 rule + mask web margin)
EDGE = 0.4
PLANE = lambda n: n == "GND" or n.startswith("+")
KEEP = lambda n: n.startswith("DDR_") or n.startswith("HTX") or n.startswith("USB")


def strip(b, f):
    """Remove the part's own copper: stubs on ground/power pads, whole routes of other signal nets."""
    nets = {p.GetNetname() for p in f.Pads() if p.GetNetname()}
    gone = 0
    for n in nets:
        if PLANE(n):
            continue
        if KEEP(n):
            continue
        for t in list(b.GetTracks()):
            if t.GetNetname() == n:
                b.Remove(t); gone += 1
    pads = [p for p in f.Pads() if PLANE(p.GetNetname())]
    tracks = list(b.GetTracks())
    kill = {}
    for p in pads:
        for t in tracks:
            if t.GetClass() != "PCB_TRACK" or t.GetNetCode() != p.GetNetCode() or not t.IsOnLayer(p.GetLayer()):
                continue
            for a, z in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
                if p.HitTest(a):
                    kill[t.m_Uuid.AsString()] = t
                    for v in tracks:
                        if v.GetClass() == "PCB_VIA" and v.GetNetCode() == t.GetNetCode() and (v.GetPosition() - z).EuclideanNorm() < FM(0.05):
                            kill[v.m_Uuid.AsString()] = v
                    break
    for t in kill.values():
        b.Remove(t); gone += 1
    return gone


def court(f):
    bb = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = f.GetBoundingBox(False)
    return bb


def legal(b, f, items, others, edge, outline):
    for p in f.Pads():
        for lay in p.GetLayerSet().CuStack():
            sh = p.GetEffectiveShape(lay)
            for it in items.get(lay, []):
                if it[0] != p.GetNetCode() or it[0] == 0:
                    if sh.Collide(it[1], FM(CLR)):
                        return False
        # An entirely off-board pad never intersects the edge strokes.
        if not outline.Contains(p.GetPosition()):
            return False
        if not p.GetLayerSet().CuStack():
            continue
        for e in edge:
            if e.Collide(p.GetEffectiveShape(p.GetLayerSet().CuStack()[0]), FM(EDGE)):
                return False
    bb = court(f)
    for o in others:
        if bb.Intersects(o):
            return False
    return True


def main(argv):
    path = argv[0]
    radius = 5.0
    specs = []
    i = 1
    while i < len(argv):
        if argv[i] == "--radius":
            radius = float(argv[i + 1]); i += 2; continue
        specs.append(argv[i]); i += 1
    b = pcbnew.LoadBoard(path)
    outline = pcbnew.SHAPE_POLY_SET()
    if not b.GetBoardPolygonOutlines(outline, True):
        raise ValueError("Cannot place against an invalid outline")
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    edge = [d.GetEffectiveShape() for d in b.GetDrawings() if d.GetLayerName() == "Edge.Cuts"]
    for s in specs:
        ref, _, at = s.partition("@")
        flip = ref.endswith("!")
        ref = ref.rstrip("!")
        f = fps[ref]
        gone = strip(b, f)
        p0 = f.GetPosition()
        sx, sy = (map(float, at.split(",")) if at else (MM(p0.x), MM(p0.y)))
        side = f.IsFlipped()
        # obstacles near the search area
        box = pcbnew.BOX2I(pcbnew.VECTOR2I(FM(sx - radius - 3), FM(sy - radius - 3)), pcbnew.VECTOR2L(FM(2 * radius + 6), FM(2 * radius + 6)))
        items = {}
        for t in b.GetTracks():
            if t.GetBoundingBox().Intersects(box):
                for lay in t.GetLayerSet().CuStack():
                    items.setdefault(lay, []).append((t.GetNetCode(), t.GetEffectiveShape(lay)))
        others = []
        for g in b.GetFootprints():
            if g.GetReference() == ref or not g.GetBoundingBox().Intersects(box):
                continue
            for p in g.Pads():
                for lay in p.GetLayerSet().CuStack():
                    items.setdefault(lay, []).append((p.GetNetCode(), p.GetEffectiveShape(lay)))
            if g.IsFlipped() == side:
                others.append(court(g))
        rot0 = f.GetOrientationDegrees()
        best = None
        step = 0.1
        n = int(radius / step)
        cand = sorted(((dx * step, dy * step) for dx in range(-n, n + 1) for dy in range(-n, n + 1)), key=lambda d: d[0] ** 2 + d[1] ** 2)
        for dx, dy in cand:
            if dx * dx + dy * dy > radius * radius:
                break
            for rot in (rot0, rot0 + 90, rot0 + 180, rot0 + 270):
                f.SetOrientationDegrees(rot)
                f.SetPosition(pcbnew.VECTOR2I(FM(sx + dx), FM(sy + dy)))
                if legal(b, f, items, others, edge, outline):
                    best = (sx + dx, sy + dy, rot)
                    break
            if best:
                break
        if not best and flip:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            side = f.IsFlipped()
            others = [court(g) for g in b.GetFootprints() if g.GetReference() != ref and g.IsFlipped() == side and g.GetBoundingBox().Intersects(box)]
            rot0 = f.GetOrientationDegrees()
            for dx, dy in cand:
                if dx * dx + dy * dy > radius * radius:
                    break
                for rot in (rot0, rot0 + 90, rot0 + 180, rot0 + 270):
                    f.SetOrientationDegrees(rot)
                    f.SetPosition(pcbnew.VECTOR2I(FM(sx + dx), FM(sy + dy)))
                    if legal(b, f, items, others, edge, outline):
                        best = (sx + dx, sy + dy, rot)
                        break
                if best:
                    print(f"{ref}: flipped to {'bottom' if side else 'top'}")
                    break
            if not best:
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if best:
            f.SetOrientationDegrees(best[2]); f.SetPosition(pcbnew.VECTOR2I(FM(best[0]), FM(best[1])))
            print(f"{ref}: moved {math.hypot(best[0] - MM(p0.x), best[1] - MM(p0.y)):.2f} mm to ({best[0]:.2f},{best[1]:.2f}) rot {best[2] % 360:.0f}; removed {gone} copper items")
        else:
            f.SetOrientationDegrees(rot0); f.SetPosition(p0)
            print(f"{ref}: NO legal spot within {radius} mm (removed {gone} copper items)")
    b.Save(path)


if __name__ == "__main__":
    main(sys.argv[1:])
