"""place_ref.py BOARD -- put the DRAM passives where the Kononenko-K H616_DDR3 board (CERN-OHL-P) has them.

The DDR copper under UD1 was transplanted from that board (transplant.py); its tracks end on that board's passive
pads. This puts each of our parts on the matching reference part (same 180 deg transform as the copper, UD1 centre to
U2 centre), turned so each pad sits on the reference pad of the same net, then joins our (0201) pad to the transplanted
track ends that stop on the larger 0402 pad with a short stub. Parts without a slot are left for legalize.py."""
import sys
import pcbnew

REF = "/media/NG/hs-routing-2026-12-04/r11/ref/Hardware/H616_DDR3/H616_devboard.kicad_pcb"
# ours -> theirs (role): CK termination, ZQ, VREF divider + caps, decoupling
SLOTS = {"RD4": "R4", "CD16": "C7", "RD1": "R6", "RD2": "R1", "RD3": "R2", "CD14": "C2", "CD15": "C3",
         "CD2": "C4", "CD3": "C6", "CD4": "C9", "CD5": "C12",
         "CD6": "C5", "CD7": "C8", "CD8": "C10", "CD9": "C11", "CD10": "C13"}
# their net -> our net
NETMAP = {"VCC_DRAM": "+1V35_VCC_DRAM", "GND": "GND", "/DRAM/SVREF": "DDR_VREF", "/DRAM/SCKP": "DDR_CK_P",
          "/DRAM/SCKN": "DDR_CK_N", "Net-(U2-ZQ)": "DDR_ZQ"}
MM = pcbnew.ToMM
FM = lambda v: pcbnew.FromMM(float(v))


def centre(fp):
    ps = [p.GetPosition() for p in fp.Pads()]
    return sum(MM(p.x) for p in ps) / len(ps), sum(MM(p.y) for p in ps) / len(ps)


def main(path):
    b = pcbnew.LoadBoard(path)
    r = pcbnew.LoadBoard(REF)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    rfp = {f.GetReference(): f for f in r.GetFootprints()}
    ux, uy = centre(fps["UD1"])
    kx, ky = centre(rfp["U2"])
    X = lambda x, y: (ux - (x - kx), uy - (y - ky))
    ends = {}  # our net -> list of (x, y) track ends on B.Cu
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetLayerName() == "B.Cu":
            for p in (t.GetStart(), t.GetEnd()):
                ends.setdefault(t.GetNetname(), []).append((MM(p.x), MM(p.y)))
    added = 0
    for ours, theirs in SLOTS.items():
        f, g = fps[ours], rfp[theirs]
        target = {}  # our net -> mapped reference pad position
        for p in g.Pads():
            q = p.GetPosition()
            target[NETMAP.get(p.GetNetname(), "?")] = X(MM(q.x), MM(q.y))
        tx, ty = X(*[MM(v) for v in (g.GetPosition().x, g.GetPosition().y)])
        best = None
        for rot in (0, 90, 180, 270):
            f.SetOrientationDegrees(rot)
            f.SetPosition(pcbnew.VECTOR2I(FM(tx), FM(ty)))
            cx, cy = centre(f)
            f.SetPosition(pcbnew.VECTOR2I(FM(2 * tx - cx), FM(2 * ty - cy)))
            err = 0
            for p in f.Pads():
                q = p.GetPosition()
                t = target.get(p.GetNetname())
                err += 99 if t is None else (MM(q.x) - t[0]) ** 2 + (MM(q.y) - t[1]) ** 2
            if best is None or err < best[0]:
                best = (err, rot, f.GetPosition())
        f.SetOrientationDegrees(best[1])
        f.SetPosition(best[2])
        for p in f.Pads():
            q = p.GetPosition(); px, py = MM(q.x), MM(q.y)
            for ex, ey in ends.get(p.GetNetname(), []):
                d = ((ex - px) ** 2 + (ey - py) ** 2) ** 0.5
                if 0.05 < d < 0.45 and not p.HitTest(pcbnew.VECTOR2I(FM(ex), FM(ey))):
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(q); t.SetEnd(pcbnew.VECTOR2I(FM(ex), FM(ey)))
                    t.SetWidth(FM(0.15 if p.GetNetname() in ("GND", "+1V35_VCC_DRAM") else 0.1))
                    t.SetLayer(b.GetLayerID("B.Cu")); t.SetNet(p.GetNet()); b.Add(t); added += 1
        print(ours, "<-", theirs, "rot", best[1], "pad error mm2 %.3f" % best[0])
    print("stubs added", added)
    b.Save(path)


if __name__ == "__main__":
    main(sys.argv[1])
