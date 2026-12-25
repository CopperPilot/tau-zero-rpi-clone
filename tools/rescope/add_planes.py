"""GND reference planes on In1, In3 (and In4 until it is split into power islands); refill."""
import pcbnew

PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"
b = pcbnew.LoadBoard(PCB)
gnd = b.FindNet("GND")
for z in list(b.Zones()):
    if z.GetZoneName().startswith("plane_"):
        b.Remove(z)
edges = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(edges, True)
for name in ("In1.Cu", "In3.Cu", "In4.Cu"):
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(name))
    z.SetNet(gnd)
    z.SetZoneName("plane_" + name)
    z.Outline().AddOutline(edges.Outline(0))
    z.SetLocalClearance(pcbnew.FromMM(0.2))
    z.SetMinThickness(pcbnew.FromMM(0.1))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetAssignedPriority(0)
    b.Add(z)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print("planes added")
