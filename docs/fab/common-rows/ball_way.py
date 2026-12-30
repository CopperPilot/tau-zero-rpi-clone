"""Drafts B28 to B31 on any board: from each supply ball of a BGA to its two nearest capacitors up to 5 uF, straight and through the copper.

    PYTHONPATH=<rea-hardware>/src python docs/fab/common-rows/ball_way.py board.kicad_pcb NET...

The way goes over tracks, vias, lands and filled pours on a grid of 0.05 mm, within 6 mm of the capacitor. None means no way there. Zones must be filled.
"""
import sys, math, heapq
from pathlib import Path
from rea_hardware import routing as rt, decap
from rea_hardware.gates.dc_drop import land_polygon
from shapely import LineString, Point, unary_union, prepare, contains_xy
import numpy as np
p=Path(sys.argv[1]); nets=set(sys.argv[2:]); b=rt.load(p,p.with_suffix('.kicad_pro')); vals=decap.values(p); F=rt.filled_zones(p)
bga={a.ref for a in rt.arrays(b)}; H=.05
def way(net,start,goal,R=6):
    # Dijkstra on a grid: copper of the net on every layer within R of the start, layers joined at vias and plated pads
    lay=b.copper; x0,y0=start.x-R,start.y-R; n=int(2*R/H)+1
    gx,gy=np.meshgrid(x0+H*np.arange(n),y0+H*np.arange(n)); ok={}
    for l in lay:
        g=[LineString([t.a,t.b]).buffer(t.w/2+.02) for t in b.tracks if t.net==net and t.layer==l]
        g+=[land_polygon(q).buffer(.02) for q in b.pads if q.net==net and q.on(l)]+[Point(v.x,v.y).buffer(v.size/2+.02) for v in b.vias if v.net==net and l in b.span(v)]
        g+=[f[2] for f in F if f[1]==net and f[0]==l]
        u=unary_union(g); prepare(u); ok[l]=contains_xy(u,gx,gy)
    idx=lambda x,y:(round((y-y0)/H),round((x-x0)/H))
    hop={}
    for v in b.vias:
        if v.net==net and abs(v.x-start.x)<R and abs(v.y-start.y)<R: hop.setdefault(idx(v.x,v.y),set()).update(b.span(v))
    for q in b.pads:
        if q.net==net and q.drill and abs(q.x-start.x)<R and abs(q.y-start.y)<R: hop.setdefault(idx(q.x,q.y),set()).update(lay)
    s=(next(l for l in lay if start.on(l)),*idx(start.x,start.y)); gl=next(l for l in lay if goal.on(l)); e=(gl,*idx(goal.x,goal.y))
    D={s:(0,0)}; Q=[(0,0,s)]
    while Q:
        d,h,c=heapq.heappop(Q)
        if c==e: return round(d,2),h
        if (d,h)>D[c]: continue
        l,i,j=c
        for di in(-1,0,1):
            for dj in(-1,0,1):
                a,z=i+di,j+dj
                if (di or dj) and 0<=a<n and 0<=z<n and ok[l][a,z]:
                    m=(l,a,z); w=(d+H*math.hypot(di,dj),h)
                    if w<D.get(m,(1e9,9)): D[m]=w; heapq.heappush(Q,(*w,m))
        for l2 in hop.get((i,j),()):
            m=(l2,i,j); w=(d,h+(l2!=l))
            if l2!=l and w<D.get(m,(1e9,9)): D[m]=w; heapq.heappush(Q,(*w,m))
    return None
for net in nets:
    caps=[q for q in b.pads if q.ref[0]=='C' and q.net==net and (decap.microfarads(vals.get(q.ref,'')) or 99)<=5]
    for a in sorted([q for q in b.pads if q.ref in bga and q.net==net],key=lambda q:(q.ref,q.num)):
        for c in sorted(caps,key=lambda c:math.dist((c.x,c.y),(a.x,a.y)))[:2]:
            print(net,f"{a.ref}.{a.num}",c.ref,vals.get(c.ref),c.layers[0],'straight',round(math.dist((c.x,c.y),(a.x,a.y)),2),'through copper mm, layer changes',way(net,c,a),flush=True)
