import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);mm=pcbnew.ToMM;F=pcbnew.FromMM;P=lambda x,y:pcbnew.VECTOR2I(F(x),F(y))
gnd=b.FindNet('GND')
rm=[]
for t in b.GetTracks():
  if t.GetNetname()!='GND': continue
  if t.Type()==pcbnew.PCB_VIA_T:
    q=t.GetPosition()
    if 159.6<mm(q.x)<164.9 and 98.5<mm(q.y)<99.6: rm.append(t)
  elif t.GetLayerName()=='F.Cu':
    s,e=t.GetStart(),t.GetEnd()
    if all(159.6<mm(v.x)<164.9 and 98.2<mm(v.y)<99.6 for v in (s,e)): rm.append(t)
for t in rm: b.Remove(t)
print('removed',len(rm))
pads=sorted([(mm(p.GetPosition().x),mm(p.GetPosition().y)) for f in b.GetFootprints() if f.GetReference().startswith('ED') for p in f.Pads() if p.GetNetname()=='GND' and 159.5<mm(p.GetPosition().x)<165])
print(pads)
def trk(a,c,w=0.2):
  t=pcbnew.PCB_TRACK(b);t.SetStart(P(*a));t.SetEnd(P(*c));t.SetWidth(F(w));t.SetLayer(pcbnew.F_Cu);t.SetNet(gnd);b.Add(t)
def via(x,y):
  v=pcbnew.PCB_VIA(b);v.SetPosition(P(x,y));v.SetWidth(F(0.3));v.SetDrill(F(0.15));v.SetNet(gnd);v.SetViaType(pcbnew.VIATYPE_THROUGH);b.Add(v)
for a,c in zip(pads,pads[1:]): trk(a,c)
x0,y0=pads[0];x1,y1=pads[-1]
trk((x0,y0),(x0-0.5,y0)); via(x0-0.5,y0+0.15) if False else via(x0-0.55,y0)
trk((x1,y1),(x1+0.55,y1)); via(x1+0.55,y1)
b.Save(sys.argv[1])
