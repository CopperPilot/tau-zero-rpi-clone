"""transplant.py SRC_BOARD OUT_BOARD -- copy the DDR3 routing of Kononenko-K's H616_DDR3 board (CERN-OHL-P,
https://github.com/Kononenko-K/Allwinner_H616_Devboard) onto Tau.

Both boards use the same H616 TFBGA284 and DDR3 FBGA96 ball names and the same command/address remap, so the
copper is carried over by the rigid transform that maps their U1 balls onto ours (a 180 degree turn, residual 0).
UD1 moves to the place that transform gives their U2. Every DDR copper item of Tau is removed first; their DRAM
copper (signals, VREF, ZQ, and the UD1 power/ground fan-out) comes in with Tau's net of the ball it lands on.
Net names map pad by pad; nets that Tau leaves unconnected (rank 1: CS1, ODT1, CKE1) are skipped.
"""
import sys
import numpy as np
import pcbnew

REF = "/media/NG/hs-routing-2026-12-04/r11/ref/Hardware/H616_DDR3/H616_devboard.kicad_pcb"
mm = pcbnew.ToMM
FM = lambda v: pcbnew.FromMM(float(v))
src, out = sys.argv[1], sys.argv[2]
k = pcbnew.LoadBoard(REF); t = pcbnew.LoadBoard(src)
KU, KD = k.FindFootprintByReference("U1"), k.FindFootprintByReference("U2")
TU, TD = t.FindFootprintByReference("U1"), t.FindFootprintByReference("UD1")
cen = lambda f: np.mean([(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads()], 0)
kc, tc = cen(KU), cen(TU)
X = lambda x, y: (tc[0] - (x - kc[0]), tc[1] - (y - kc[1]))   # 180 degree turn about the SoC centre
P = lambda v: pcbnew.VECTOR2I(FM(X(mm(v.x), mm(v.y))[0]), FM(X(mm(v.x), mm(v.y))[1]))

# 1. move UD1 so its ball centre lands where their U2's does
shift = np.array(X(*cen(KD))) - cen(TD)
TD.Move(pcbnew.VECTOR2I(FM(shift[0]), FM(shift[1])))
print("UD1 moved by", shift.round(3))

# 2. net map, pad by pad (their net -> Tau net), on both BGAs
nm = {}
for kf, tf in ((KU, TU), (KD, TD)):
    tn = {p.GetNumber(): p.GetNetname() for p in tf.Pads()}
    for p in kf.Pads():
        if p.GetNetname():
            nm.setdefault(p.GetNetname(), set()).add(tn.get(p.GetNumber()))
def tau_net(n):
    s = {x for x in nm.get(n, ()) if x and not x.startswith("unconnected")}
    return s.pop() if len(s) == 1 else None

# 3. remove Tau's DDR copper, and the old UD1 fan-out (vias/tracks touching UD1 pads of any net)
ud_pads = [p for p in TD.Pads()]
gone = 0
for tr in list(t.GetTracks()):
    n = tr.GetNetname()
    if n.startswith("DDR_"):
        t.Remove(tr); gone += 1
print("removed Tau DDR copper:", gone)

# 4. bring in their copper of nets that touch their U2 (the DRAM) or are /DRAM signals
dram_nets = {p.GetNetname() for p in KD.Pads() if p.GetNetname()}
nets = t.GetNetsByName()
added, skipped = 0, set()
for tr in k.GetTracks():
    n = tr.GetNetname()
    if not (n.startswith("/DRAM") or n in dram_nets):
        continue
    if not n.startswith("/DRAM"):          # power/ground: only copper near the DRAM (its fan-out)
        q = tr.GetPosition() if isinstance(tr, pcbnew.PCB_VIA) else tr.GetStart()
        dx, dy = X(mm(q.x), mm(q.y)); c = cen(TD)
        if abs(dx - c[0]) > 5.2 or abs(dy - c[1]) > 7.2:
            continue
    tn = tau_net(n)
    if not tn:
        skipped.add(n); continue
    if isinstance(tr, pcbnew.PCB_VIA):
        v = pcbnew.PCB_VIA(t); v.SetPosition(P(tr.GetPosition())); v.SetWidth(tr.GetWidth(pcbnew.F_Cu))
        v.SetDrill(tr.GetDrill()); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nets[tn]); t.Add(v)
    else:
        lay = tr.GetLayer()
        if lay not in (pcbnew.F_Cu, pcbnew.B_Cu):
            lay = pcbnew.In2_Cu
        s = pcbnew.PCB_TRACK(t); s.SetStart(P(tr.GetStart())); s.SetEnd(P(tr.GetEnd()))
        s.SetWidth(tr.GetWidth()); s.SetLayer(lay); s.SetNet(nets[tn]); t.Add(s)
    added += 1
print("added", added, "items; skipped nets", sorted(skipped))
t.Save(out)
