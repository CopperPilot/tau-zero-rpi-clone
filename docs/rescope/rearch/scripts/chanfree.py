import pcbnew, sys
src,dst=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src)
mm=pcbnew.FromMM; um=lambda v:v/1e6
NETS=('GND','+1V35_VCC_DRAM')
# 1. remove channel vias + taps
rm=[]
for t in b.GetTracks():
    if t.GetNetname() not in NETS: continue
    if t.GetClass()=='PCB_VIA':
        p=t.GetPosition()
        if 159.1<um(p.x)<160.1 and 101.5<um(p.y)<113: rm.append(t)
    else:
        for p in (t.GetStart(),t.GetEnd()):
            if 159.1<um(p.x)<160.1 and 101.5<um(p.y)<113: rm.append(t);break
seen=set();n=0
for t in rm:
    k=t.m_Uuid.AsString()
    if k in seen: continue
    seen.add(k); b.Remove(t); n+=1
print('removed',n)
# 2. seat caps: (ref, pad1 V xy, pad2 G xy)
plan=[('CD10',(163.25,101.7),(163.25,102.5)),('CD11',(163.25,103.3),(163.25,104.1)),
      ('CD7',(162.45,105.7),(162.45,106.5)),('CD2',(163.25,108.1),(163.25,108.9)),
      ('CD8',(163.25,110.5),(163.25,109.7)),('CD4',(163.25,111.3),(162.45,111.3)),
      ('CD5',(163.25,112.1),(163.25,112.9)),('CD6',(162.45,113.7),(163.25,113.7)),
      ('CD12',(156.85,105.7),(156.85,106.5))]
import math
for ref,v,g in plan:
    f=b.FindFootprintByReference(ref)
    cx,cy=(v[0]+g[0])/2,(v[1]+g[1])/2
    ang=math.degrees(math.atan2(-(v[1]-g[1]),(v[0]-g[0])))  # direction G->V in screen
    f.SetPosition(pcbnew.VECTOR2I(mm(cx),mm(cy)))
    best=None
    for o in (0,90,180,270):
        f.SetOrientationDegrees(o)
        p1=[p for p in f.Pads() if p.GetNumber()=='1'][0].GetPosition()
        d=math.hypot(um(p1.x)-v[0],um(p1.y)-v[1])
        if best is None or d<best[0]: best=(d,o)
    f.SetOrientationDegrees(best[1])
    print(ref,round(cx,2),round(cy,2),best[1],'pad1 off',round(best[0],3))
b.Save(dst)
