"""plan_widths.py BOARD OUT.json GAP SPACE_K MAXW MAXW_IN2 : widest width per DDR segment that keeps
 - copper gap >= GAP mm to every other net's track/via/pad on the layer (or its present gap if smaller: then no change)
 - centre-to-centre >= SPACE_K x width (0 = off) to other nets' tracks, and always >= 2 x width
Run with PYTHONPATH=tool/src and the rea venv."""
import sys,json
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
from rea_hardware import routing as rt
from rea_hardware.gates import ddr as dg
pcb,out,gap,k,mx,mx2=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:7])
bd=rt.load(pcb); role=lambda n:dg.classify(n) if n else None
W={t.uuid:t.w for t in bd.tracks}; T=[t for t in bd.tracks if t.a!=t.b]
fixed={}
holes={}
for v in bd.vias:
    for L in bd.span(v): holes.setdefault(L,[]).append((Point(v.x,v.y).buffer(v.drill/2),v.net))
    for L in bd.span(v): fixed.setdefault(L,[]).append((Point(v.x,v.y).buffer(v.size/2),v.net))
for p in bd.pads:
    for L in (bd.copper if any(x=='*.Cu' for x in p.layers) else p.layers):
        if L in bd.copper: fixed.setdefault(L,[]).append((p.geom(),p.net))
ft={L:STRtree([g for g,_ in v]) for L,v in fixed.items()}
bl={}
for t in T: bl.setdefault(t.layer,[]).append(t)
geo={t.uuid:LineString([t.a,t.b]) for t in T}; tt={L:STRtree([geo[t.uuid] for t in v]) for L,v in bl.items()}
cand=[t for t in T if (d:=role(t.net)) and d.role in dg.DATA|dg.CMD|{'odt'} and t.net in {p.net for p in bd.pads}]
step=.005; near={}
for t in cand:
    g=geo[t.uuid]
    lim=mx2 if t.layer=='In2.Cu' else mx
    f=min((g.distance(fixed[t.layer][i][0]) for i in ft[t.layer].query(g.buffer(1)) if fixed[t.layer][i][1]!=t.net),default=9)
    nb=[(bl[t.layer][i],g.distance(geo[bl[t.layer][i].uuid])) for i in tt[t.layer].query(g.buffer(1)) if bl[t.layer][i].net!=t.net]
    h=min((g.distance(q) for q,n in holes.get(t.layer,[]) if n!=t.net and g.distance(q)<1),default=9)-.201+gap
    near[t.uuid]=(lim,min(f,h),nb)
def ok(t,w):
    lim,f,nb=near[t.uuid]
    if w>lim+1e-9 or f-w/2<gap-1e-9: return False
    d=role(t.net)
    for o,c in nb:
        if c-w/2-W[o.uuid]/2<gap-1e-9: return False
        od=role(o.net); mate=od and d.pol and od.pol and od.pol!=d.pol and dg._group_of(od)==dg._group_of(d)
        if mate: continue
        if c<max(2.,k)*w-1e-6: return False
        if od and od.role in dg.DATA|dg.CMD and c<max(2.,k if k else 2.)*W[o.uuid]-1e-6 and c>=2*W[o.uuid]: pass
    return True
orig=dict(W)
if len(sys.argv)>7: # narrow copper that the stackup makes too low
    for t in cand:
        if W[t.uuid]>near[t.uuid][0]: W[t.uuid]=near[t.uuid][0]
for target in [x/1000 for x in range(95,200,5)]:
    for t in cand:
        if W[t.uuid]<target-1e-9 and W[t.uuid]>=min(target-step-1e-9,orig[t.uuid],W[t.uuid]) and ok(t,target): W[t.uuid]=target
ch={u:round(w,4) for u,w in W.items() if w!=orig[u]}
json.dump(ch,open(out,'w')); print('segments',len(ch),'mm',round(sum(geo[u].length for u in ch),1),'of',round(sum(geo[t.uuid].length for t in cand),1))
