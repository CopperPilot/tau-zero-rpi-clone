"""untap.py PRE_BOARD x0 y0 x1 y1 [--dry] -- remove plane-tap vias+stubs (items absent from PRE_BOARD) inside a window."""
import sys, re
import pcbnew
pre, x0, y0, x1, y1 = sys.argv[1], *map(float, sys.argv[2:6]); dry = "--dry" in sys.argv
old = set(re.findall(r'\(uuid "([^"]+)"\)', open(pre).read()))
B = "hardware/tau-zero-rpi-clone.kicad_pcb"; b = pcbnew.LoadBoard(B)
inside = lambda p: x0 <= pcbnew.ToMM(p.x) <= x1 and y0 <= pcbnew.ToMM(p.y) <= y1
new = [t for t in b.GetTracks() if t.m_Uuid.AsString() not in old]
vias = [t for t in new if isinstance(t, pcbnew.PCB_VIA) and inside(t.GetPosition())]
vp = {(t.GetPosition().x, t.GetPosition().y) for t in vias}
stubs = [t for t in new if not isinstance(t, pcbnew.PCB_VIA) and ((t.GetStart().x, t.GetStart().y) in vp or (t.GetEnd().x, t.GetEnd().y) in vp)]
print("new items", len(new), "vias in window", len(vias), "stubs", len(stubs))
if not dry:
    for t in vias + stubs: b.Remove(t)
    b.Save(B)
