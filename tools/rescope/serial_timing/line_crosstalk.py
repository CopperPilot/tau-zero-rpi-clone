"""Crosstalk at both ends of a data line with its series resistor: all neighbours at once in their worst phase, 3.4 V steps. usage: line_crosstalk.py BOARD SD|WL OUT.json"""
from pathlib import Path; HERE=Path(__file__).resolve().parent; exec((HERE/'resistors.py').read_text())
import importlib.util as iu
sp=iu.spec_from_file_location('chx',HERE.parent/'channel.py'); ch=iu.module_from_spec(sp); sp.loader.exec_module(ch)
fld=ch.Fields(st); f=np.arange(1,241)*25e6; w=2j*pi*f; tt=np.arange(1600)*40e-9/1600; EX=np.exp(2j*pi*np.outer(f,tt))
line=lambda net,a,b:ch.Chain(ch.Line(board,net,a,b),fld,f,.4)
def aggr(net):
    ps=sorted({f'{p.ref}.{p.num}':p for p in board.pads if p.net==net}.items()); r=[]
    if len(ps)<2: return r
    q=max(itertools.combinations(ps,2),key=lambda k:hypot(k[0][1].x-k[1][1].x,k[0][1].y-k[1][1].y))
    for a,b in ((q[0][0],q[1][0]),(q[1][0],q[0][0])):
        try: r.append(line(net,a,b))
        except Exception as e: print('   no way for',net,a,b,repr(e)[:80])
    return r
SUP=tuple(k for k in board.nets() if k and (k=='GND' or k.startswith('+') or k in POWER)); AG={}
def agg(net):
    if net not in AG: AG[net]=[(a,[a.drive(ra,w*2e-12,w*5e-12) for ra in(25.,50.,100.)]) for a in aggr(net)]
    return AG[net]
WV=np.array([np.sinc(q*.3e-9/.8)*np.sin(pi*q*20e-9)/(pi*q*40e-9)*2*3.4 for q in f]); step=lambda H:abs(((H*WV)@EX).real).max()
OUT_={}
for n in LINES:
    r=RES[n]; a,b,p,q=pad_('U1',IN+n),pad_(r,IN+n),pad_(r,OUT+n),pad_(FAR,OUT+n)
    for way,(L1,L2),CI,ex in (('H',(line(IN+n,a,b),line(OUT+n,p,q)),(2.,10.) if SD else (2.,5.),.8 if SD else 0.),('F',(line(OUT+n,q,p),line(IN+n,b,a)),(2.,5.),0.)):
        near={}
        for net in board.nets():
            if not net or net in SUP or net in(IN+n,OUT+n) or 'unconnected' in net or not any(t.net==net for t in board.tracks): continue
            g=[(x,d,ch.beside(L1.line,x.line),ch.beside(L2.line,x.line)) for x,d in agg(net)]; g=[k for k in g if k[2] or k[3]]
            if g: near[net]=g
        for rv in ((32.,50.,130.,234.) if way=='H' else (15.,35.,50.)):
            tot=[]
            for ci in CI:
                yl=w*(ci+ex)*1e-12; A,B,C,D=L2.abcd(); zin=(A+B*yl)/(C+D*yl); T=zin/(RNOM+zin)/(A+B*yl); v1,i1=L1.listen(rv,0*w,1/(RNOM+zin)); h1=(v1*T,i1*T)
                v,i=L1._walk(np.ones(len(f),complex),-np.ones(len(f),complex)/rv,True); h2=L2.listen(RNOM-v[-1]/i[-1],0*w,yl); tab={}
                for net,g in near.items():
                    tab[net]=max(step((ch.crosstalk(L1,x,fld,h1,y,b1,False) if b1 else 0)+(ch.crosstalk(L2,x,fld,h2,y,b2,False) if b2 else 0)) for x,d,b1,b2 in g for y in d)
                tot.append((sum(tab.values()),tab))
            s,tab=max(tot,key=lambda k:k[0]); OUT_[f'{n}|{way}|{rv:.0f}']=s
            print(f"{n:4}{'to the far end' if way=='H' else 'to U1':15} driver {rv:4.0f} ohm: {1e3*s:4.0f} mV of {len(tab)} nets:",', '.join(f'{k} {1e3*v:.0f}' for k,v in sorted(tab.items(),key=lambda k:-k[1])[:5]),flush=True)
json.dump(OUT_,open(sys.argv[3],'w'))
