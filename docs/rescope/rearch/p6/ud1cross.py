import pcbnew,sys,itertools,math
b=pcbnew.LoadBoard(sys.argv[1]); um=lambda v:v/1e6
u1={p.GetNetname():(um(p.GetPosition().x),um(p.GetPosition().y)) for p in b.FindFootprintByReference('U1').Pads() if p.GetNetname().startswith('DDR_')}
ud=b.FindFootprintByReference('UD1'); c=ud.GetPosition()
def X(a,b2,c2,d):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b2,c2)*o(a,b2,d)<0 and o(c2,d,a)*o(c2,d,b2)<0
for rot in (0,90,180,270):
    ud.SetOrientationDegrees(rot)
    d={p.GetNetname():(um(p.GetPosition().x),um(p.GetPosition().y)) for p in ud.Pads() if p.GetNetname() in u1}
    segs=[(n,u1[n],d[n]) for n in d]
    grp=lambda n:'BYTE' if any(k in n for k in ('DQ','DM')) else 'CA'
    tot=0;same=0;L=0
    for (n1,a,b1),(n2,c1,d1) in itertools.combinations(segs,2):
        if X(a,b1,c1,d1):
            tot+=1; same+= grp(n1)==grp(n2)
    L=sum(math.dist(a,b1) for _,a,b1 in segs)
    bb=ud.GetBoundingBox(False)
    print(f'rot {rot}: nets {len(segs)} crossings {tot} (same group {same}) total len {L:.0f} mm  bbox x {um(bb.GetLeft()):.1f}-{um(bb.GetRight()):.1f} y {um(bb.GetTop()):.1f}-{um(bb.GetBottom()):.1f}')
