"""DDR timing per bit and corner at 480 MHz like ddrset.py, which is frozen, with more drive strengths and, if asked, a GND via beside every signal via.

    PYTHONPATH=<rea-hardware>/src [GNDVIA=0.635] python3 tools/rescope/ddr_near.py BOARD.kicad_pcb RETURN SET OUT.json

Input: the board with its .kicad_pro, RETURN capacitors or planes, SET chosen, odt08, ca (as in ddrset.py), w60 or high (drive 45 to 60 ohm).
GNDVIA: distance in mm at which the model, not the board, gets a GND via for every signal via that has none so near.
Output: OUT.json, a new file, in the form of ddrset.py. sum_ddr.py prints the least margins. About a minute."""
import json, math, os, sys, time
from dataclasses import replace
import ddr_eye as d; from pathlib import Path; from itertools import product; from rea_hardware import routing, sexpr
if len(sys.argv)!=5 or sys.argv[2] not in('capacitors','planes') or sys.argv[3] not in('chosen','near','odt08','w60','high','ca'): sys.exit(__doc__)
board,ret,which,out=Path(sys.argv[1]),*sys.argv[2:4],Path(sys.argv[4])
if out.exists(): sys.exit(f'{out} exists')
CL=((1.,1.4),(3.,2.3)); CC=((1.,.75),(3.,1.3))
w=lambda pairs:[dict(zs=r,rise=p,cs=c,rtt=t,cl=q) for (r,p),(c,q),t in product(pairs,CL,(54.,99.))]
if which=='chosen':
    write=w([(29.,114.),(29.,400.),(40.,114.),(40.,400.)])
    read=[dict(zs=r,rise=p,cs=c,rtt=t,cl=q) for r,p,(c,q),t in product((30.9,46.),(114.,327.),((1.4,1.),(2.3,3.)),(128.,200.))]
    comm=[dict(zs=r,rise=p,cs=c,rtt=None,cl=q) for r,p,(c,q) in product((15.,31.),(114.,400.),CC)]
elif which=='near':
    read=[]; comm=[]; write=w([(r,114.) for r in (32.,34.,36.,38.,42.,45.)])
elif which=='odt08':
    write=[]; read=[dict(zs=r,rise=p,cs=c,rtt=t,cl=q) for r,p,(c,q),t in product((30.9,46.),(114.,327.),((1.4,1.),(2.3,3.)),(36.,48.,60.,75.))]
    comm=[dict(zs=r,rise=p,cs=c,rtt=None,cl=q) for r,p,(c,q) in product((29.,34.,40.),(114.,400.),CC)]
elif which=='w60':
    read=[]; comm=[]; write=w([(60.,114.),(60.,400.)])
elif which=='high':      # weaker drive than assumed, for information: data and commands
    read=[]; P=[(r,p) for r in (45.,50.,55.,60.) for p in (114.,400.)]; write=w(P)
    comm=[dict(zs=r,rise=p,cs=c,rtt=None,cl=q) for (r,p),(c,q) in product(P,CC)]
elif which=='ca':
    write=[]; read=[]; comm=[dict(zs=r,rise=p,cs=c,rtt=None,cl=q) for (r,p),(c,q) in product([(17.,114.),(17.,150.),(17.,200.),(17.,250.),(17.,300.),(15.,200.),(15.,250.),(15.,300.),(27.,114.),(27.,150.),(27.,200.),(20.,114.),(23.,114.)],CC)]
d.set_clock(480e6); t=time.time()
b=routing.load(board,board.with_suffix('.kicad_pro'))
if os.environ.get('GNDVIA'):
    R=float(os.environ['GNDVIA']); rod=[v for v in b.vias if v.net=='GND' and b.stack.copper[0] in b.span(v) and b.stack.copper[-1] in b.span(v)]
    sig=[v for v in b.vias if v.net.startswith('DDR_') and 'VREF' not in v.net and 'ZQ' not in v.net]; like=rod[0]; new=[]; low=9; D=lambda v,x,y:math.hypot(v.x-x,v.y-y)
    far=sorted((-min(D(g,v.x,v.y) for g in rod),i) for i,v in enumerate(sig)); print(which,'signal vias',len(sig),'farther than',R,sum(-dd>R for dd,_ in far),'farthest',-far[0][0])
    for dd,i in far:
        v=sig[i]
        if min(D(g,v.x,v.y) for g in rod+new)<=R+1e-6: continue
        q=max(((v.x+R*math.cos(a/36*math.pi),v.y+R*math.sin(a/36*math.pi)) for a in range(72)),key=lambda p:min(D(o,*p) for o in b.vias+new if o is not v))
        low=min(low,min(D(o,*q) for o in b.vias+new)); new.append(replace(like,x=q[0],y=q[1]))
    print('GND vias added in the model',len(new),'nearest other via',round(low,3)); b.vias.extend(new)
bus=d.Bus(b,root=sexpr.load(board),joined=ret=='planes'); res=[]
G={}
for n in bus.write:
    k,y=d.role(n)
    if k in('DQ','CA'): G.setdefault('commands' if k=='CA' else f'byte {y}',[]).append(n)
for g,nets in sorted(G.items()):
    clock=('DDR_CK_P','DDR_CK_N') if g=='commands' else tuple(f'DDR_DQS{g[-1]}_{s}' for s in 'PN')
    for kind,cs in ((('command',comm),) if g=='commands' else (('write',write),('read',read))):
        nn=[n for n in nets if not(kind=='read' and '_DM' in n)]
        for c in cs:
            f=None
            for lv in d.SOC_LEVEL if kind=='read' else (d.LEVEL['CA' if kind=='command' else 'DQ'],):
                rows,f=d.judge(bus,kind,c,nn,clock,lv,f)
                res.append(dict(group=g,kind=kind,c=c,level=lv,rows={n:{k:(float(v) if not isinstance(v,str) and v is not None else v) for k,v in r.items()} for n,r in rows.items()}))
out.write_text(json.dumps(res)); print(out.name,round(time.time()-t),'s',flush=True)
