"""DC resistance on +5V between its parts, 85 C. Output: a table in mOhm. usage: start_pairs.py BOARD TOOLS"""
import sys; sys.path.insert(0,sys.argv[2])
import numpy as np, pdn; from pathlib import Path; from rea_hardware import routing, sexpr as sx
f=Path(sys.argv[1]); b,r=routing.load(f,f.with_suffix('.kicad_pro')),sx.load(f); g=pdn.planes(r); m=pdn.values(r); F=pdn.Rail(b,'+5V',r,g)
pins={p.ref+'.'+p.num:(p.x,p.y) for p in b.pads if p.net=='+5V'}; print({k:tuple(round(x,1) for x in v) for k,v in pins.items()}); print({k.split('.')[0]:m.get(k.split('.')[0]) for k in pins if k[0]=='C'})
src='U6.6'; names=[k for k in pins if k in F.ports]; L=[{F.node(k):1,F.node(src):-1} if F.node(k)!=F.node(src) else {} for k in names]
V=F.solve(1e-3,[],L,F.node(src),copper_C=85.)[0].real; i=[F.node(k) for k in names]; s=F.node(src); Z=(V[i]-V[s]); R=np.diag(Z)
D=1e3*(R[:,None]+R[None,:]-Z-Z.T); print('mOhm from',*names)
for k,row in zip(names,D): print(k,*(f'{x:.1f}' for x in row))
