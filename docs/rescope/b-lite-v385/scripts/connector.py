"""HDMI connector end: clamps to B.Cu under a via row; F.Cu below the pins left free for the pairs."""
import sys, pcbnew
pcb = sys.argv[1]; b = pcbnew.LoadBoard(pcb)
mm = lambda v: int(round(v * 1e6)); P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, B = b.GetLayerID('F.Cu'), b.GetLayerID('B.Cu')
RA, RB, C1, C2, STRIP = 97.85, 98.35, 98.85, 99.25, 99.55
row = lambda x: RA if round((x - 159.9) / 0.4) % 2 == 0 else RB
sig = {'ED23': 160.3, 'ED22': 160.7, 'ED21': 161.5, 'ED20': 161.9, 'ED27': 162.7, 'ED26': 163.1, 'ED25': 163.9, 'ED24': 164.3}
gnd_x = [159.9, 161.1, 162.3, 163.5, 164.7]
net = lambda n: b.FindNet(n)
removed = 0
for t in list(b.GetTracks()):
    x0, y0 = t.GetStart().x / 1e6, t.GetStart().y / 1e6
    x1, y1 = t.GetEnd().x / 1e6, t.GetEnd().y / 1e6
    inbox = lambda X0, Y0, X1, Y1: any(X0 <= x <= X1 and Y0 <= y <= Y1 for x, y in ((x0, y0), (x1, y1)))
    n = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        if n == 'GND' and inbox(158.8, 98.2, 166, 99.2): b.Remove(t); removed += 1
        continue
    L = t.GetLayer()
    if L == F and (n.startswith('HTX') or n == 'GND') and inbox(159.3, 97.53, 166, 99.4): b.Remove(t); removed += 1
    elif L == B and n == '+3V3_VCC_IO' and inbox(159.5, 95.8, 166, 99.5): b.Remove(t); removed += 1
print('removed', removed)

def seg(a, c, layer, netname, w=0.1):
    s = pcbnew.PCB_TRACK(b); s.SetStart(P(*a)); s.SetEnd(P(*c)); s.SetLayer(layer); s.SetWidth(mm(w)); s.SetNet(net(netname)); b.Add(s)
def via(x, y, netname, d=0.3, h=0.15):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNet(net(netname)); b.Add(v)

for ref, x in sig.items():
    fp = b.FindFootprintByReference(ref)
    n1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0].GetNetname()
    if not fp.IsFlipped(): fp.Flip(fp.GetPosition(), False)
    p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0]; p2 = [p for p in fp.Pads() if p.GetNumber() == '2'][0]
    if p1.GetPosition().y > p2.GetPosition().y: fp.SetOrientationDegrees(fp.GetOrientationDegrees() + 180)
    p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0]
    d = P(x, C1) - p1.GetPosition(); fp.Move(d)
    vy = row(x); via(x, vy, n1); seg((x, 97.30), (x, vy), F, n1); seg((x, vy), (x, C1), B, n1)
    seg((x, C2), (x, STRIP), B, 'GND')
for g in gnd_x:
    vy = row(g); via(g, vy, 'GND'); seg((g, 97.30), (g, vy), F, 'GND'); seg((g, vy), (g, STRIP), B, 'GND')
seg((gnd_x[0], STRIP), (gnd_x[-1], STRIP), B, 'GND', 0.2)
b.Save(pcb)
for ref in sig:
    fp = b.FindFootprintByReference(ref)
    print(ref, 'B' if fp.IsFlipped() else 'F', [(p.GetNumber(), round(p.GetPosition().x / 1e6, 3), round(p.GetPosition().y / 1e6, 3)) for p in fp.Pads()])
