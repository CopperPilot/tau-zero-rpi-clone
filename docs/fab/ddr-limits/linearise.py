"""linearise.py BOARD: replace track arcs by chords (<=0.02 mm sagitta 1e-4) so the DDR path tool can read them. In place."""
import sys,re,math,uuid
from pathlib import Path
p=Path(sys.argv[1]);t=p.read_text();out=[];i=0;n=0;tot=[0,0]
num=r'(-?[\d.]+)'
for m in re.finditer(r'\n\t\(arc\n(.*?)\n\t\)',t,re.S):
    b=m.group(1);g=lambda k:tuple(map(float,re.search(rf'\({k} {num} {num}\)',b).groups()))
    a,c,e=g('start'),g('mid'),g('end');w=re.search(r'\(width [\d.]+\)',b)[0];l=re.search(r'\(layer "[^"]+"\)',b)[0];nt=re.search(r'\(net [^)]*\)',b)[0]
    (ax,ay),(bx,by),(cx,cy)=a,c,e;d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<1e-9: pts=[a,e]
    else:
        ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d;uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
        r=math.dist((ux,uy),a);t1,t2,t3=(math.atan2(q[1]-uy,q[0]-ux) for q in(a,c,e))
        sw=(t3-t1)%(2*math.pi)
        if (t2-t1)%(2*math.pi)>sw: sw-=2*math.pi
        k=max(1,math.ceil(abs(sw)/(2*math.sqrt(2*1e-4/max(r,1e-3)))))
        pts=[a]+[(ux+r*math.cos(t1+sw*j/k),uy+r*math.sin(t1+sw*j/k)) for j in range(1,k)]+[e]
        tot[0]+=abs(sw)*r;tot[1]+=sum(math.dist(x,y) for x,y in zip(pts,pts[1:]))
    out.append(t[i:m.start()])
    for x,y in zip(pts,pts[1:]):
        out.append(f'\n\t(segment\n\t\t(start {x[0]:.6f} {x[1]:.6f})\n\t\t(end {y[0]:.6f} {y[1]:.6f})\n\t\t{w}\n\t\t{l}\n\t\t{nt}\n\t\t(uuid "{uuid.uuid5(uuid.NAMESPACE_OID,str((x,y,l,nt)))}")\n\t)')
    i=m.end();n+=1
p.write_text(''.join(out)+t[i:]);print('arcs',n,'arc length',round(tot[0],3),'as chords',round(tot[1],3))
