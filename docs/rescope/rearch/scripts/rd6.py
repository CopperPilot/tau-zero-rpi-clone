import pcbnew,sys,math
src,dst=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src); mm=pcbnew.FromMM; um=lambda v:v/1e6
net=b.FindNet('DDR_RST_N'); gnd=b.FindNet('GND')
# drop F.Cu RST_N copper except the U21 ball stub
rm=[t for t in b.GetTracks() if t.GetNetname()=='DDR_RST_N' and t.GetClass()=='PCB_TRACK' and t.GetLayerName()=='F.Cu'
    and not (abs(um(t.GetStart().x)-154.8)<0.01 and abs(um(t.GetStart().y)-107.72)<0.01)]
for t in rm: b.Remove(t)
print('removed',len(rm))
f=b.FindFootprintByReference('RD6')
if not f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
f.SetPosition(pcbnew.VECTOR2I(mm(156.95),mm(100.2)))
for o in (0,90,180,270):
    f.SetOrientationDegrees(o)
    p1=[p for p in f.Pads() if p.GetNumber()=='1'][0].GetPosition()
    if um(p1.x)>157.0 and abs(um(p1.y)-100.2)<0.05: break
pads={p.GetNumber():p.GetPosition() for p in f.Pads()}
print('rot',o,{k:(round(um(v.x),2),round(um(v.y),2)) for k,v in pads.items()})
def seg(a,c,n):
    t=pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(mm(0.15)); t.SetLayer(pcbnew.B_Cu); t.SetNet(n); b.Add(t)
p1,p2=pads['1'],pads['2']
seg(p1,pcbnew.VECTOR2I(p1.x,mm(100.75)),net); seg(pcbnew.VECTOR2I(p1.x,mm(100.75)),pcbnew.VECTOR2I(mm(157.25),mm(101.3)),net)
seg(p2,pcbnew.VECTOR2I(mm(156.45),mm(101.3)),gnd)
b.Save(dst)
