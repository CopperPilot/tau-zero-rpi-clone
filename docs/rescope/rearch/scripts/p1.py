import pcbnew,sys,math
pcb=sys.argv[1];ucx,ucy,dcx,dcy,drot=map(float,sys.argv[2:7])
b=pcbnew.LoadBoard(pcb);mm=1e6;F={f.GetReference():f for f in b.GetFootprints()}
for t in list(b.GetTracks()): b.Remove(t)
def V(x,y): return pcbnew.VECTOR2I(int(round(x*mm)),int(round(y*mm)))
u=F['U1'];ox,oy=u.GetPosition().x/mm,u.GetPosition().y/mm
bb=u.GetBoundingBox(False);bb.Inflate(int(0.5*mm))
grp=[f for f in b.GetFootprints() if bb.Contains(f.GetPosition())]
for f in grp:
  x,y=f.GetPosition().x/mm-ox,f.GetPosition().y/mm-oy
  f.Rotate(u.GetPosition(),pcbnew.EDA_ANGLE(-90,pcbnew.DEGREES_T))   # CW on screen
for f in grp:
  p=f.GetPosition(); f.SetPosition(V(p.x/mm-ox+ucx,p.y/mm-oy+ucy))
d=F['UD1'];dbb=d.GetBoundingBox(False);dbb.Inflate(int(0.5*mm))
dg=[f for f in b.GetFootprints() if f is not d and f not in grp and dbb.Contains(f.GetPosition())]
d.Flip(d.GetPosition(),False); d.SetPosition(V(dcx,dcy)); d.SetOrientationDegrees(drot)
print('U1 group',len(grp),'UD1 parked decaps',[f.GetReference() for f in dg])
b.Save(pcb)
