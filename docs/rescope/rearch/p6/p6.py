import pcbnew,sys
src,dst=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src); mm=pcbnew.FromMM; um=lambda v:v/1e6
for t in list(b.GetTracks()): b.Remove(t)
u=b.FindFootprintByReference('U1'); c=u.GetPosition(); cx,cy=um(c.x),um(c.y)
print('U1',cx,cy,u.GetOrientationDegrees())
moved=[]
for f in b.GetFootprints():
    p=f.GetPosition(); x,y=um(p.x),um(p.y)
    if f.GetReference()=='U1' or (f.IsFlipped() and cx-7.6<x<cx+7.6 and cy-6.6<y<cy+6.4):
        f.Rotate(c,pcbnew.EDA_ANGLE(90,pcbnew.DEGREES_T)); moved.append(f.GetReference())
print('rotated',len(moved),moved)
b.Save(dst)
