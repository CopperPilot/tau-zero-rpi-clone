"""Crosstalk on a clock (or an unbroken line) of the SD card or the radio at the far end, all neighbours switching at once in the worst phase, added to the ringing. usage: clock_crosstalk.py BOARD OHM OUT.json NET...
A neighbour is its copper between its two farthest pads; branches to other pads are not in it.
Noise: channel.py of the project (coupled lines, weak coupling, reference planes taken as whole). Aggressors: 3.4 V step; driver at either end, the worse one."""
import sys,itertools; RS=float(sys.argv[2]); NETS=sys.argv[4:]; from pathlib import Path; HERE=Path(__file__).resolve().parent;
exec((HERE/'clocklink.py').read_text())
import importlib.util as iu
sp=iu.spec_from_file_location('chx',HERE.parent/'channel.py'); ch=iu.module_from_spec(sp); sp.loader.exec_module(ch)
fld=ch.Fields(st); f=np.arange(1,241)*25e6; w=2j*pi*f; tt=np.arange(1600)*40e-9/1600
def ends(net,first,last): 
    P_=[p for p in board.pads if p.net==net]; pick=lambda r:next((f'{p.ref}.{p.num}' for p in P_ if p.ref==r),None); return pick(first),pick(last)
def line(net,a,b): return ch.Chain(ch.Line(board,net,a,b),fld,f,.4)
def victims(n):
    a,b=ends(n,('RS4' if n[0]=='S' else 'R33') if n.endswith('_CLK') else 'U1','TF1' if n[0]=='S' else 'UW1'); return line(n,a,b)
def aggr(net):
    """both directions between the two farthest pads of the line"""
    ps=sorted({f'{p.ref}.{p.num}':p for p in board.pads if p.net==net}.items()); 
    if len(ps)<2: return []
    q=max(itertools.combinations(ps,2),key=lambda k:hypot(k[0][1].x-k[1][1].x,k[0][1].y-k[1][1].y)); r=[]
    for a,b in ((q[0][0],q[1][0]),(q[1][0],q[0][0])):
        r.append(rules.way(net,lambda:line(net,a,b)))
    return [q for q in r if q is not None]
def step(H,tr):       # largest swing of the answer to a 3.4 V trapezoid of 25 MHz
    W=np.array([np.sinc(q*tr/.8)*np.sin(pi*q*20e-9)/(pi*q*40e-9)*2*3.4 for q in f]); return abs(((H*W)@np.exp(2j*pi*np.outer(f,tt))).real).max()
SUP=tuple(k for k in board.nets() if k and (k=='GND' or k.startswith('+') or k in POWER))
NOISE={}; CI=(2.,10.) if NETS[0][0]=='S' else (2.,5.)
for n in NETS:
    v=victims(n); own={'SDC0_CLK':next(p.net for p in board.pads if p.ref=='RS4' and p.net!='SDC0_CLK'),'WL_SDIO_CLK':next(p.net for p in board.pads if p.ref=='R33' and p.net!='WL_SDIO_CLK')}.get(n,n); tab={}
    for net in board.nets():
        if not net or net in SUP or net in(n,own) or 'unconnected' in net: continue
        if not any(t.net==net for t in board.tracks): continue
        L=[a for a in aggr(net) if ch.beside(v.line,a.line)]
        if not L: continue
        for rv,tr,ci in itertools.product((32.,50.,130.,234.),(.3,1.,2.),CI):
            y=w*(ci+(.8 if n[0]=='S' else 0.))*1e-12; heard=v.listen(rv+(RS if n.endswith('_CLK') else 0.),0*w,y); m=0
            for a in L:
                for ra in (25.,50.,100.):
                    H=ch.crosstalk(v,a,fld,heard,a.drive(ra,w*2e-12,w*5e-12),barrels_too=False); m=max(m,step(H,tr*1e-9))
            tab[net,rv,tr,ci]=m
    nets={k[0] for k in tab}
    print(f'\n{n}: neighbours, mV at the card by victim driver 32/50/130/234 ohm, edge of the neighbour 0.3 / 1 / 2 ns (worst receiver, worst end, worst aggressor 25-100 ohm)')
    big=sorted(nets,key=lambda q:-max(x for k,x in tab.items() if k[0]==q))
    for q in big[:9]: print(f'   {q[:22]:22}',' | '.join('/'.join(f"{1e3*max(tab[q,rv,tr,c] for c in CI):.0f}" for tr in(.3,1.,2.)) for rv in(32.,50.,130.,234.)))
    for rv in(32.,50.,130.,234.):
        for tr in(.3,1.,2.): NOISE[n,rv,tr]=max(sum(tab[q,rv,tr,c] for q in nets) for c in CI)
    print('   SUM of all',len(nets),' '*8,' | '.join('/'.join(f'{1e3*NOISE[n,rv,tr]:.0f}' for tr in(.3,1.,2.)) for rv in(32.,50.,130.,234.)),flush=True)
import json; json.dump({f'{a}|{b}|{c}':d for (a,b,c),d in NOISE.items()},open(sys.argv[3],'w'))
