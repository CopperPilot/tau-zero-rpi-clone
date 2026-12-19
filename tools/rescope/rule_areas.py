"""Rule areas 'neck_<REF>' (courtyard + 1.0 mm) where 0.09 mm neck-down is allowed; unfill the planes for routing."""
import sys
import pcbnew

PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"
b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName().startswith("neck_"):
        b.Remove(z)
for ref in ("U1", "UD1", "UW1"):
    bb = fps[ref].GetCourtyard(pcbnew.F_CrtYd).BBox()
    m = pcbnew.FromMM(1.0)
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for name in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        ls.AddLayer(b.GetLayerID(name))
    z.SetLayerSet(ls)
    z.SetZoneName("neck_" + ref)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((bb.GetLeft() - m, bb.GetTop() - m), (bb.GetRight() + m, bb.GetTop() - m),
                 (bb.GetRight() + m, bb.GetBottom() + m), (bb.GetLeft() - m, bb.GetBottom() + m)):
        o.Append(int(x), int(y))
    b.Add(z)
if "--unfill" in sys.argv:
    for z in b.Zones():
        if not z.GetIsRuleArea():
            z.UnFill()
pcbnew.SaveBoard(PCB, b)
print("rule areas written")
