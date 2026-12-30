"""Peaks, set-up and hold with the resistors where they are. usage: timing.py BOARD SD|WL LINE_CROSSTALK.json CLOCK_CROSSTALK.json
set-up = T/2 - 0.625 + clock first - data late. hold = T/4 - 0.625 + data first - clock last. Assumed: driver of U1 35 to 234 ohm at level 0 (data), 31.5 to 65 at level 3 (clocks), and edges of 0.3, 1 and 2 ns"""
from pathlib import Path; HERE=Path(__file__).resolve().parent; exec((HERE/'resistors.py').read_text())
XT,XC=json.load(open(sys.argv[3])),json.load(open(sys.argv[4]))
def noise(n,way,r): k=(32,50,130,234) if way=='H' else (15,35,50); return XT[f'{n}|{way}|{min(k,key=lambda q:abs(q-r))}']/V
HI,LO=(.625,.25) if SD else (.7,.2); CF=(2.,5.,10.) if SD else (2.,5.); TR=(.3,1.,2.); o=[]
if SD: h=walk('Net-(U1B-PF2)','U1.K1','RS4.2'); c=walk('SDC0_CLK','RS4.1','TF1.5')
else: h=(); c=walk('WL_SDIO_CLK','R33.1','UW1.17')
RAIL.clear(); rails([x for x in(h,c) if x]); pk=0
for r,t,ci,sc in itertools.product((31.5,50.,65.),TR,CF,(1.,2.)):
    x,v=run(c,r,t*1e-9,ci*1e-12,33.,head=h,Cesd=.8e-12 if SD else 0.,scale=sc); pk=max(pk,v.max()-V,-v.min()); a=XC[f"{IN}CLK|{min((32.,50.,130.,234.),key=lambda q:abs(q-r))}|0.3"]/V
    for b in(0.,a,-a): j=judge(x,v,HI+b,LO-b); o.append((j['first'],j['late']))
cf,cl=min(a for a,_ in o),max(b for _,b in o); print(f'clock first {cf:.2f}, last {cl:.2f} ns, peak {pk:.2f} V',flush=True); RES_={}
for n in LINES:
    A,B=chains(n); lim=.3 if SD else .5
    for tag,tol in (('1 %',.01),('3 %',.03)):
        over=lambda way,r:max(max(v.max()-V,-v.min()) for ci in(CF if way=='H' else(2.,5.)) for sc in(1.,2.) for R in(RNOM*(1-tol),RNOM*(1+tol)) for v in [run(B if way=='H' else rev(A),r,.3e-9,ci*1e-12,R,head=A if way=='H' else rev(B),scale=sc)[1]])
        oh={r:over('H',r) for r in(25.,35.,42.,50.)}; of={r:over('F',r) for r in(15.,25.,35.)}
        w=[];bad=0
        for R,r,ci,sc,t in itertools.product((RNOM*(1-tol),RNOM*(1+tol)),(35.,50.,65.,100.,130.,180.,234.),CF,(1.,2.),TR):
            x,v=run(B,r,t*1e-9,ci*1e-12,R,head=A,scale=sc); a=noise(n,'H',r)
            for b in(a,-a,0.):
                try: j=judge(x,v,HI+b,LO-b); w.append((j['late'],j['first'],r,b))
                except StopIteration: bad+=1
        l=max(w); f1=min(w,key=lambda q:q[1]); l0=max(q for q in w if q[3]==0); z=[]
        for R,r,ci,sc,t in itertools.product((RNOM*(1-tol),RNOM*(1+tol)),(15.,35.,50.),(2.,5.),(1.,2.),TR):
            x,v=run(rev(A),r,t*1e-9,ci*1e-12,R,head=rev(B),scale=sc); a=noise(n,'F',r)
            for b in(a,-a,0.):
                try: j=judge(x,v,.7+b,.3-b); z.append((j['late'],j['first']))
                except StopIteration: bad+=1
        su=lambda T:T/2-.625+cf-l[0]; RES_[n,tag]=dict(oh=oh,of=of,su=su(25),ho=6.25-.625+f1[1]-cl)
        print(f"{n:4}{tag}: at the far end, U1 25/35/42/50 ohm "+' '.join(f'{v:.2f}' for v in oh.values())+f" V (limit {lim}) | at U1, far 15/25/35 ohm "+' '.join(f'{v:.2f}' for v in of.values())+f" (limit 0.3) | set-up 40 MHz {su(25):.2f}, 37.5 {su(1e3/37.5):.2f} (driver {l[2]:.0f}; without crosstalk {su(25)+l[0]-l0[0]:.2f}) | hold {RES_[n,tag]['ho']:.2f} | read: clock + 14 + data {cl+14+max(z)[0]:.2f}, hold {cf+2.5+min(q[1] for q in z):.2f}"+(f' UNREADABLE {bad}' if bad else ''),flush=True)
for tag in('1 %','3 %'):
    q={n:RES_[n,tag] for n in LINES}; m=lambda k:min((v[k],n) for n,v in q.items()); x=lambda k,r:max((v[k][r],n) for n,v in q.items())
    print(f"WORST {tag}: set-up {m('su')[0]:.2f} {m('su')[1]} | hold {m('ho')[0]:.2f} {m('ho')[1]} | far end 35 ohm {x('oh',35.)[0]:.2f} {x('oh',35.)[1]}, 25 ohm {x('oh',25.)[0]:.2f} {x('oh',25.)[1]} | U1 15 ohm {x('of',15.)[0]:.2f} {x('of',15.)[1]}")
