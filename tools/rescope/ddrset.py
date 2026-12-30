# ddrset.py BOARD TOOLS RETURN SET OUT, 480 MHz : ddr_eye per bit and corner. SET chosen = committed codes read as 480 ohm / code, edge = where a write breaks
import sys,json,time; sys.path.insert(0,sys.argv[2])
import ddr_eye as d; from pathlib import Path; from itertools import product; from rea_hardware import routing, sexpr
W=Path('/media/NG/tau-fab/analysis-work'); B={'h12':W/'final/h12/h12.kicad_pcb','ref':W/'ref/ref_built.kicad_pcb'}
name,_,ret,which,out=sys.argv[1:]; clk=480; B={name:Path(name)}; out=Path(out)
if out.exists(): sys.exit()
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
elif which=='ca':
    write=[]; read=[]; comm=[dict(zs=r,rise=p,cs=c,rtt=None,cl=q) for (r,p),(c,q) in product([(17.,114.),(17.,150.),(17.,200.),(17.,250.),(17.,300.),(15.,200.),(15.,250.),(15.,300.),(27.,114.),(27.,150.),(27.,200.),(20.,114.),(23.,114.)],CC)]
else:
    write=w([(45.,114.),(50.,114.),(55.,114.),(60.,114.),(60.,130.),(60.,150.),(60.,200.),(60.,250.)]); read=[]; comm=[]
d.set_clock(float(clk)*1e6); t=time.time()
b=routing.load(B[name],B[name].with_suffix('.kicad_pro')); bus=d.Bus(b,root=sexpr.load(B[name]),joined=ret=='planes'); res=[]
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
