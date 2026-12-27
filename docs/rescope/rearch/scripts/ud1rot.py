import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]);mm=1e6
d=b.FindFootprintByReference('UD1')
pads=[(p.GetPosition().x,p.GetPosition().y,p.GetNetCode()) for p in d.Pads()]
bb=d.GetBoundingBox(False)
x0,x1,y0,y1=bb.GetX()-0.3*mm,bb.GetRight()+0.3*mm,bb.GetY()-0.3*mm,bb.GetBottom()+0.3*mm
n=0
for t in list(b.GetTracks()):
  if t.GetNetname().startswith('HTX'): continue
  pts=[t.GetPosition()] if t.GetClass()=='PCB_VIA' else [t.GetStart(),t.GetEnd()]
  inside=all(x0<=p.x<=x1 and y0<=p.y<=y1 for p in pts)
  if inside and (t.GetClass()=='PCB_VIA' or t.GetLayer()==pcbnew.B_Cu):
    b.Remove(t);n+=1
d.SetOrientationDegrees(float(sys.argv[2]))
b.Save(sys.argv[1]);print('removed',n)
