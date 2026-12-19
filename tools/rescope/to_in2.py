"""to_in2.py BOARD OUT NET[,NET] -- rip a net's B.Cu run between its vias, keeping B.Cu stubs to bottom-side pads.

Each B.Cu segment reachable from a bottom pad without passing a via is a stub (kept); the rest of the net's B.Cu
copper goes, so `rea-hw join --layers In2.Cu` can lay the run between the same vias on In2 (via count unchanged)."""
import sys
import pcbnew

FM = lambda v: pcbnew.FromMM(float(v))
b = pcbnew.LoadBoard(sys.argv[1])
nets = sys.argv[3].split(",")
for n in nets:
    segs = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == n and t.GetLayerName() == "B.Cu"]
    vias = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == n]
    near = lambda a, c, r=0.02: (a - c).EuclideanNorm() <= FM(r)
    isvia = lambda p: any(near(p, v) for v in vias)
    front = [p.GetPosition() for f in b.GetFootprints() if f.IsFlipped() for p in f.Pads() if p.GetNetname() == n]
    keep, seen = set(), set(map(lambda p: (p.x, p.y), front))
    while front:
        p = front.pop()
        for s in segs:
            k = s.m_Uuid.AsString()
            if k in keep:
                continue
            for a, z in ((s.GetStart(), s.GetEnd()), (s.GetEnd(), s.GetStart())):
                if near(a, p, 0.05):
                    keep.add(k)
                    if not isvia(z) and (z.x, z.y) not in seen:
                        seen.add((z.x, z.y)); front.append(z)
    gone = [s for s in segs if s.m_Uuid.AsString() not in keep]
    for s in gone:
        b.Remove(s)
    print(n, "kept", len(keep), "stub segments, ripped", len(gone))
b.Save(sys.argv[2])
