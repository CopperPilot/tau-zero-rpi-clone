import pcbnew,sys,math
src,dst=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src); mm=pcbnew.FromMM; um=lambda v:v/1e6
eb=b.GetBoardEdgesBoundingBox(); EX0,EY0,EX1,EY1=um(eb.GetX()),um(eb.GetY()),um(eb.GetRight()),um(eb.GetBottom())
def cy(f):
    c=f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    if c.OutlineCount()==0: g=f.GetBoundingBox(False,False)
    else: g=c.BBox()
    x0,y0,x1,y1=um(g.GetX()),um(g.GetY()),um(g.GetRight()),um(g.GetBottom())
    for p in f.Pads():
        q=p.GetBoundingBox(); x0=min(x0,um(q.GetX())-0.05); y0=min(y0,um(q.GetY())-0.05); x1=max(x1,um(q.GetRight())+0.05); y1=max(y1,um(q.GetBottom())+0.05)
    return (x0,y0,x1,y1)
def th(f): return [ (um(p.GetPosition().x),um(p.GetPosition().y),max(um(p.GetSize().x),um(p.GetSize().y))/2) for p in f.Pads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH)]
RES_B=[(158.6,100.0,163.9,109.3),(141.0,109.3,176.2,113.75)]
PLAN=[
 ('CD1 CD7 CD10 CD11 CD12 CD2 CD8 CD4 CD5 CD6 CD3 CD9 CD13 RD1 CD14 CD15 RD2 RD3 RD4 CD16',(174.9,99.0,180.7,113.0),(175.5,105.5)),
 ('ED9 ED10 RC1 RC3 CC2',(163.95,99.0,166.25,113.6),(165.1,105.5)),
 ('D17 RH7 RH15 CH1 RC5 CC4 C3 CC6 R7',(158.0,96.0,181.0,98.95),(168.0,97.8)),
]
todo=[r for refs,_,_ in PLAN for r in refs.split()]
fixed=[f for f in b.GetFootprints() if f.GetReference() not in todo]
def ok(f,box,region):
    x0,y0,x1,y1=box; m=0.1
    if x0<region[0] or y0<region[1] or x1>region[2] or y1>region[3]: return False
    if x0<EX0+0.3 or y0<EY0+0.3 or x1>EX1-0.3 or y1>EY1-0.3: return False
    for r in RES_B:
        if not (x1<r[0] or x0>r[2] or y1<r[1] or y0>r[3]): return False
    for g in fixed:
        if g.IsFlipped()!=f.IsFlipped() and not th(g): continue
        a=cy(g)
        if g.IsFlipped()==f.IsFlipped() and not (x1+m<a[0] or x0-m>a[2] or y1+m<a[1] or y0-m>a[3]): return False
        for px,py,pr in th(g):
            if x0-0.25<px+pr and px-pr<x1+0.25 and y0-0.25<py+pr and py-pr<y1+0.25: return False
    return True
fails=[]
for refs,region,pref in PLAN:
    for r in refs.split():
        f=b.FindFootprintByReference(r)
        if not f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        p0=f.GetPosition(); px,py=(pref if pref else (um(p0.x),um(p0.y)))
        best=None
        xs=[region[0]+0.1*i for i in range(int((region[2]-region[0])/0.1)+1)]
        ys=[region[1]+0.1*i for i in range(int((region[3]-region[1])/0.1)+1)]
        cand=sorted(((x,y) for x in xs for y in ys),key=lambda c:(c[0]-px)**2+(c[1]-py)**2)
        for x,y in cand:
            done=False
            for rot in (0,90,180,270):
                f.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y))); f.SetOrientationDegrees(rot)
                if ok(f,cy(f),region): best=(x,y,rot); done=True; break
            if done: break
        if best: fixed.append(f); print(f'{r:5s} -> B {best[0]:.1f},{best[1]:.1f} rot {best[2]}')
        else: fails.append(r); f.SetPosition(pcbnew.VECTOR2I(mm(200),mm(130)))
print('FAILED',fails)
b.Save(dst)
