import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]);mm=1e6
d=b.FindFootprintByReference('UD1')
balls={p.GetNumber():p for p in d.Pads()}
vias=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
trk=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK']
def P(v):return (v.x/mm,v.y/mm)
for v in list(vias):
  x,y=P(v.GetPosition())
  if not(155.5<x<164 and 100.5<y<101.2): continue
  net=v.GetNetCode()
  stubs=[t for t in trk if t.GetNetCode()==net and (math.dist(P(t.GetStart()),(x,y))<0.01 or math.dist(P(t.GetEnd()),(x,y))<0.01)]
  ends=[]
  for s in stubs:
    o=P(s.GetEnd()) if math.dist(P(s.GetStart()),(x,y))<0.01 else P(s.GetStart())
    ends.append((o,s.GetLayer(),s.GetWidth()));b.Remove(s)
  b.Remove(v);vias.remove(v)
  for (bx,by),layer,w in ends:
    # same-net via south of the ball within 1.2 mm
    cand=[u for u in vias if u.GetNetCode()==net and P(u.GetPosition())[1]>by and math.dist(P(u.GetPosition()),(bx,by))<1.2]
    if cand:
      u=min(cand,key=lambda u:math.dist(P(u.GetPosition()),(bx,by)));tgt=u.GetPosition()
    else:
      tx,ty=bx+(0.4 if x>bx else -0.4),by+0.4
      nv=pcbnew.PCB_VIA(b);nv.SetPosition(pcbnew.VECTOR2I(int(tx*mm),int(ty*mm)));nv.SetWidth(int(0.3*mm));nv.SetDrill(int(0.15*mm));nv.SetNetCode(net);b.Add(nv);vias.append(nv);tgt=nv.GetPosition()
    t=pcbnew.PCB_TRACK(b);t.SetStart(pcbnew.VECTOR2I(int(bx*mm),int(by*mm)));t.SetEnd(tgt);t.SetLayer(layer);t.SetWidth(w);t.SetNetCode(net);b.Add(t)
    print('moved',v.GetNetname(),(x,y),'ball',(bx,by),'->',P(tgt))
b.Save(sys.argv[1])
