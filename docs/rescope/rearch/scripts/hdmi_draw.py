import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]);mm=1e6
NECK_X=155.3
def V(x,y):return pcbnew.VECTOR2I(int(round(x*mm)),int(round(y*mm)))
def P(v):return (v.x/mm,v.y/mm)
net=lambda n:b.GetNetInfo().GetNetItem(n).GetNetCode()
# remove fanout vias+stubs of HDMI nets and any existing HDMI copper
hd=['HTX2_P','HTX2_N','HTX1_P','HTX1_N','HTX0_P','HTX0_N','HTXC_P','HTXC_N']
codes={net(n) for n in hd}
for t in list(b.GetTracks()):
  if t.GetNetCode() in codes: b.Remove(t)
# move the 159.9 GND line via north-west
for t in list(b.GetTracks()):
  if t.GetNetname()=='GND':
    if t.GetClass()=='PCB_VIA' and math.dist(P(t.GetPosition()),(159.9,98.85))<0.01: b.Remove(t)
    elif t.GetClass()=='PCB_TRACK' and abs(t.GetStart().x/mm-159.9)<0.01 and abs(t.GetEnd().x/mm-159.9)<0.01 and t.GetEnd().y/mm>98.8: b.Remove(t)
g=net('GND')
def trk(pts,n,w=None):
  for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
    t=pcbnew.PCB_TRACK(b);t.SetStart(V(x0,y0));t.SetEnd(V(x1,y1));t.SetLayer(pcbnew.F_Cu)
    ww=w if w else (0.09 if max(x0,x1)<=NECK_X+1e-6 else 0.12)
    t.SetWidth(int(ww*mm));t.SetNetCode(n);b.Add(t)
def via(x,y,n):
  v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetWidth(int(0.3*mm));v.SetDrill(int(0.15*mm));v.SetNetCode(n);b.Add(v)
trk([(159.9,97.3),(159.9,97.6),(159.9,97.9)],g,0.15);trk([(159.9,97.6),(159.45,97.75)],g,0.15);via(159.45,97.75,g)
# pairs: name, ball P, ball N, exit y P, exit y N, connector x P, x N, horizontal y P, y N
pairs=[('HTX2',(153.5,98.62),(154.15,98.62),98.295,98.62,160.3,160.7,98.55,98.82),
       ('HTX1',(154.15,99.28),(154.8,99.28),98.95,99.28,161.5,161.9,99.25,99.52),
       ('HTX0',(153.5,99.92),(154.15,99.92),99.6,99.92,162.7,163.1,99.88,100.15),
       ('HTXC',(154.15,100.58),(154.8,100.58),100.25,100.58,163.9,164.3,100.51,100.78)]
X_J=155.35  # start of the jog from exit rows to pair rows
for nm,bp,bn,ep,en,cp,cn,hp,hn in pairs:
  for s,ball,ey,cx,hy in (('P',bp,ep,cp,hp),('N',bn,en,cn,hn)):
    pts=[ball]
    if abs(ball[1]-ey)>1e-6: pts.append((ball[0]+abs(ball[1]-ey),ey))
    dy=hy-ey
    pts+= [(X_J,ey),(X_J+abs(dy),hy)]
    # corner into the connector line with a 45 deg chamfer
    c=0.25 if s=='P' else 0.25+0.27*math.tan(math.pi/8)*0  # same chamfer start offset
    ch=0.2 if s=="P" else 0.02
    pts+= [(cx-ch,hy),(cx,hy-ch),(cx,97.3)]
    trk(pts,net(nm+'_'+s))
b.Save(sys.argv[1])
