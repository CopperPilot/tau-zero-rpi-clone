import sys, math, pcbnew
pcb = sys.argv[1]; b = pcbnew.LoadBoard(pcb)
mm = lambda v: int(round(v * 1e6)); P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, I2 = b.GetLayerID('F.Cu'), b.GetLayerID('In2.Cu')
net = lambda n: b.FindNet(n)
def seg(a, c, layer, n, w=0.1):
    s = pcbnew.PCB_TRACK(b); s.SetStart(P(*a)); s.SetEnd(P(*c)); s.SetLayer(layer); s.SetWidth(mm(w)); s.SetNet(net(n)); b.Add(s)
def path(pts, layer, n):
    for a, c in zip(pts, pts[1:]): seg(a, c, layer, n)
def via(x, y, n, d=0.3, h=0.15):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNet(net(n)); b.Add(v)
def near(q, x, y, tol=0.02): return abs(q.x / 1e6 - x) < tol and abs(q.y / 1e6 - y) < tol
def kill(pred):
    for t in list(b.GetTracks()):
        if pred(t): b.Remove(t)
# 1. GND dog-bones north of row 21
gv = {(143.59, 97.621), (146.479, 97.271), (148.645, 97.5), (148.58, 97.57)}
kill(lambda t: t.GetNetname() == 'GND' and ((t.Type() == pcbnew.PCB_VIA_T and any(near(t.GetPosition(), *g) for g in gv)) or
     (t.Type() != pcbnew.PCB_VIA_T and any(near(q, *g) for g in gv for q in (t.GetStart(), t.GetEnd())))))
kill(lambda t: t.GetNetname() == 'GND' and t.Type() != pcbnew.PCB_VIA_T and near(t.GetStart(), 144.029, 97.821) and near(t.GetEnd(), 143.79, 97.821))
via(144.029, 97.821, 'GND'); seg((143.379, 97.821), (144.029, 97.821), F, 'GND')      # L21 -> empty M21 site
via(149.229, 97.821, 'GND'); seg((148.579, 97.821), (149.229, 97.821), F, 'GND')      # V21 -> outside the field
vias = [(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
for cx, cy in ((146.954, 98.146), (146.304, 98.146)):                                  # R21 -> a free south diagonal
    if all(math.dist((cx, cy), v) > 0.5 for v in vias):
        via(cx, cy, 'GND'); seg((146.629, 97.821), (cx, cy), F, 'GND'); print('R21 via', cx, cy); break
else: print('R21: no free diagonal')
# 2. HTX1_N leaves D21 straight north; drop the C21 via
kill(lambda t: t.GetNetname() == 'HTX1_N' and (t.GetPosition().x if t.Type() == pcbnew.PCB_VIA_T else t.GetStart().x) < mm(142))
# 3. F.Cu lanes HTX2_P, HTX2_N, HTX1_P, HTX1_N
Y = [96.71, 96.96, 97.21, 97.46]; YB = [98.70, 98.95, 99.20, 99.45]
X1 = 151.5; DX = YB[0] - Y[0]
pins = {'HTX2_P': (160.3, 98.35), 'HTX2_N': (160.7, 97.85), 'HTX1_P': (161.5, 97.85), 'HTX1_N': (161.9, 98.35)}
start = {'HTX2_P': [(138.504, 99.446), (137.854, 99.446)], 'HTX2_N': [(138.504, 98.146), (138.829, 97.821)], 'HTX1_P': [(139.154, 98.146)], 'HTX1_N': [(139.479, 97.821)]}
t225 = math.tan(math.radians(22.5)) * 0.25
for k, n in enumerate(['HTX2_P', 'HTX2_N', 'HTX1_P', 'HTX1_N']):
    sx = start[n][-1][0]
    bx = X1 + (3 - k) * t225          # outer (north) lane bends later on the right turn
    ex = bx + DX + 2 * k * t225 - (3 - k) * 0 # south lane is outer on the left turn back east
    ex = X1 + (3 - k) * t225 + (YB[k] - Y[k]) - 0 + 0
    pts = start[n] + [(sx, Y[k]), (bx, Y[k]), (bx + (YB[k] - Y[k]), YB[k]), (pins[n][0], YB[k]), pins[n]]
    if n == 'HTX2_P':   # inner ball: via to In2, west, north, via back up below TYPEC2
        path([(138.504, 99.446), (137.854, 99.446), (137.854, 97.596), (138.3, 97.15)], I2, n); via(138.3, 97.15, n)
        pts = [(138.3, 97.15), (138.3, Y[0])] + pts[3:]
    path(pts, F, n)
seg((139.479, 97.821), (139.479, Y[3]), F, 'HTX1_N') if False else None
# 4. HTX0 on In2: P north lane, N south lane, under the corridor, up into its vias from the south
path([(140.454, 98.796), (139.804, 98.796), (139.804, 96.95), (151.0, 96.95), (152.75, 98.70), (162.7, 98.70), (162.7, 98.35)], I2, 'HTX0_P')
path([(140.454, 98.146), (140.454, 97.20), (150.896, 97.20), (152.646, 98.95), (163.1, 98.95), (163.1, 97.85)], I2, 'HTX0_N')
b.Save(pcb); print('saved')
