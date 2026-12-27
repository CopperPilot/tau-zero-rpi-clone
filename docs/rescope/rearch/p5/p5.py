import pcbnew,sys,math
src,dst=sys.argv[1],sys.argv[2]
DX=float(sys.argv[3]) if len(sys.argv)>3 else 3.0
b=pcbnew.LoadBoard(src); mm=pcbnew.FromMM; um=lambda v:v/1e6
# 1 strip copper
for t in list(b.GetTracks()): b.Remove(t)
F=lambda r:b.FindFootprintByReference(r)
def put(r,x,y,side=None,rot=None):
    f=F(r)
    if side=='B' and not f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if side=='F' and f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y)))
    if rot is not None: f.SetOrientationDegrees(rot)
# 2 shift U1 + its B satellites + DDR support near it
moved=[]
for f in b.GetFootprints():
    p=f.GetPosition(); x,y=um(p.x),um(p.y); r=f.GetReference()
    under=f.IsFlipped() and 140.4<x<155.7 and 96.3<y<109.2
    ddrsup=r in ('RD5','RS8','RS9','CS8','CS9','CS10')
    if r=='U1' or under or ddrsup:
        f.SetPosition(pcbnew.VECTOR2I(p.x+mm(DX),p.y)); moved.append(r)
print('shifted',len(moved))
# 3 HDMI1 to 12.4 mm from east edge
edge=um(b.GetBoardEdgesBoundingBox().GetRight())
h=F('HDMI1')
if len(sys.argv)>4 and sys.argv[4]=='hdmi': put('HDMI1',edge-12.4,um(h.GetPosition().y))
# 4 UD1
put('UD1',float(sys.argv[5]) if len(sys.argv)>5 else 172.0,float(sys.argv[6]) if len(sys.argv)>6 else 106.2,'B',0)
b.Save(dst)
