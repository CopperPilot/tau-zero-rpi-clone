"""USB pairs: copper on all layers, vias, and copper without GND on a neighbour layer.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/usb_geo.py BOARD.kicad_pcb

Input: the board with its .kicad_pro. Output: one line per wire, lengths in mm. usb.py gives the length of the way for both plug directions."""
import sys,math
from pathlib import Path; import shapely as sh, numpy as np; from rea_hardware import routing, sexpr as sx; import pdn
f=Path(sys.argv[1]); b,r=routing.load(f,f.with_suffix('.kicad_pro')),sx.load(f); g=pdn.planes(r); c=b.stack.copper
for n in range(4):
    for s in 'PM':
        N=f'USB{n}_D{s}'; T=[t for t in b.tracks if t.net==N]; L=sum(math.dist(t.a,t.b) for t in T); miss=0
        for t in T:
            d=math.dist(t.a,t.b); k=c.index(t.layer); m=max(2,int(d/.02)); near=[c[i] for i in(k-1,k+1) if 0<=i<len(c)]
            p=sh.points([[t.a[0]+(t.b[0]-t.a[0])*(i+.5)/m,t.a[1]+(t.b[1]-t.a[1])*(i+.5)/m] for i in range(m)]); ok=np.zeros(m,bool)
            for q in near:
                if g.get(q) is not None: ok|=sh.contains(g[q],p)
            miss+=d*(~ok).mean()
        print(N,'copper on all layers %.2f mm'%L,'vias',sum(v.net==N for v in b.vias),'without GND on a neighbour layer %.2f mm'%miss,'layers',sorted({t.layer for t in T}))
