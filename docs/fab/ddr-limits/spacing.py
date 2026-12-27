"""spacing.py BOARD NET..: where a DDR net runs closer than 3w, against whom (gate board.ddr _spacing logic)."""
import sys,collections
from rea_hardware.gates import ddr
from shapely.geometry import LineString,Point
b=ddr.load(sys.argv[1]);R=ddr.NAMED_RULES["micron-tn4113-ddr3"]
for net in sys.argv[2:]:
    n=[x for x in b.nets if x.endswith('/'+net) or x==net][0]; c=collections.Counter(); hist=collections.Counter(); tot=0
    for s in b.segs:
        if s.net!=n: continue
        k=max(2,int(s.length/.05)+1)
        for j in range(k):
            t=(j+.5)/k;p=Point(s.a[0]+t*(s.b[0]-s.a[0]),s.a[1]+t*(s.b[1]-s.a[1]));tot+=s.length/k
            q=min(((LineString([o.a,o.b]).distance(p),o.net) for o in b.segs if o.layer==s.layer and o.net!=n),default=(9,''))
            if q[0]<3*s.width-1e-6: c[(q[1].split('/')[-1],s.layer)]+=s.length/k; hist[round(q[0]-.0005,2)]+=s.length/k
    print(net,'len %.1f'%tot,{k:round(v,1) for k,v in c.most_common(5)},'cc:',{k:round(v,1) for k,v in sorted(hist.items())})
