"""Peaks, set-up and hold with the resistors where they are, and the clock. usage: timing.py BOARD SD|WL LINE_CROSSTALK.json CLOCK_CROSSTALK.json
set-up = T/2 - 0.625 + clock first - data late. hold = T/4 - 0.625 + data first - clock last. Ends with an error if a signal in any case does not cross its level."""
from pathlib import Path; HERE=Path(__file__).resolve().parent; exec((HERE/'resistors.py').read_text())
XT,XC=json.load(open(sys.argv[3])),json.load(open(sys.argv[4])); from rules import worst,figure,least
def noise(n,way,r): k=(32,50,130,234) if way=='H' else (15,35,50); return XT[f'{n}|{way}|{min(k,key=lambda q:abs(q-r))}']/V
HI,LO=(.625,.25) if SD else (.7,.2); CF=(2.,5.,10.) if SD else (2.,5.); TR=(.3,1.,2.); lim=.3 if SD else .5
SHEET,PEAK=('ATP SLC microSD specification 2.1 p11, Transcend microSDHC10 1.2 p7','ATP SLC microSD specification 2.1 p9, Transcend microSDHC10 1.2 p3') if SD else ('CYW43438 p82','CYW43438 p60')
print(f"""Calculated, not measured. Assumed:
  drivers of U1: clock 31.5 to 65 ohm (level 3), CMD and data 35 to 234 ohm (level 0), carried over from PF2; peaks also at 25 ohm. Far side when it drives: 15 to 50 ohm
  edges 0.3, 1 and 2 ns; load {', '.join(f'{c:.0f}' for c in CF)} pF at the {'card and 0.8 pF for each ESD part' if SD else 'radio'}; levels read at {HI:g} and {LO:g} of {V} V; return impedance of the supply planes once and twice
  U1 sends data half a period after the clock at most, 0.625 ns skew on top; for hold a quarter period, the TYPICAL delay, since H616 p42 names no least one: hold is not provable
  crosstalk: all neighbours at once in their worst phase, added in set-up, hold, read and clock times. Peaks are printed without it and, as an upper value, with the plain sum of both
  where a line on an inner layer has a supply plane and no GND beside it, the return is calculated twice: A all of it in the supply plane with its capacitors ({rules.OHM_ALONE:.0f} ohm), too bad; B shared with the GND plane behind the empty layer ({rules.OHM_SHARED:.0f} ohm). WORST takes the worse one
Limits: set-up at least 6 ns, hold at least 2 ns, clock high and low at least 7 ns, clock edges at most 3 ns ({SHEET}). Peak at the far end at most {lim} V outside the supply ({PEAK}), at U1 0.3 V (H616)
Read by U1: no limit published for its set-up and hold, the figures stand without one. They take 14 ns at most and 2.5 ns at least from clock to data ({SHEET})""")
o=[]
def times(x,v,hi,lo):
    try: return judge(x,v,hi,lo)
    except StopIteration: return None
if SD: h=walk('Net-(U1B-PF2)','U1.K1','RS4.2'); c=walk('SDC0_CLK','RS4.1','TF1.5')
else: h=(); c=walk('WL_SDIO_CLK','R33.1','UW1.17')
RAIL.clear(); rails([x for x in(h,c) if x]); pk=0
for CASE[0],r,t,ci,sc in itertools.product('AB' if any(map(INNER,[*h,*c])) else 'A',(31.5,50.,65.),TR,CF,(1.,2.)):
    x,v=run(c,r,t*1e-9,ci*1e-12,33.,head=h,Cesd=.8e-12 if SD else 0.,scale=sc); pk=max(pk,v.max()-V,-v.min()); a=XC[f"{IN}CLK|{min((32.,50.,130.,234.),key=lambda q:abs(q-r))}|0.3"]/V
    for b in(0.,a,-a): o.append(times(x,v,HI+b,LO-b))
if any(j is None for j in o): raise rules.Stop(f'clock UNREADABLE in {sum(j is None for j in o)} of {len(o)} cases')
cf,cl=min(j['first'] for j in o),max(j['late'] for j in o); RES_={}
# judge() reads a clock of 20 ns with 10 ns each way: at 40 MHz and 45 % duty the shorter part lasts 11.25 ns at the driver
print(f"clock first {cf:.2f}, last {cl:.2f} ns, peak {pk:.2f} V (at most {lim})\nclock at 40 MHz, 45 % duty, with crosstalk: high {min(j['high'] for j in o)+1.25:.2f}, low {min(j['low'] for j in o)+1.25:.2f} ns (at least 7), edge {max(max(j['rise'],j['fall']) for j in o):.2f} ns (at most 3)\nclock, {alone([*h,*c])}",flush=True)
for n in LINES:
    A,B=chains(n); print(f"   {n}, {alone(A+B)}"); two_=any(map(INNER,A+B))
    for CASE[0],(tag,tol) in itertools.product('AB' if two_ else 'A',(('1 %',.01),('3 %',.03))):
        over=lambda way,r:max(max(v.max()-V,-v.min()) for ci in(CF if way=='H' else(2.,5.)) for sc in(1.,2.) for R in(RNOM*(1-tol),RNOM*(1+tol)) for v in [run(B if way=='H' else rev(A),r,.3e-9,ci*1e-12,R,head=A if way=='H' else rev(B),scale=sc)[1]])
        oh={r:over('H',r) for r in(25.,35.,42.,50.)}; of={r:over('F',r) for r in(15.,25.,35.)}
        w,w0,z=[],[],[]
        for R,r,ci,sc,t in itertools.product((RNOM*(1-tol),RNOM*(1+tol)),(35.,50.,65.,100.,130.,180.,234.),CF,(1.,2.),TR):
            x,v=run(B,r,t*1e-9,ci*1e-12,R,head=A,scale=sc); a=noise(n,'H',r)
            for b in(a,-a,0.): j=times(x,v,HI+b,LO-b); w.append(j and (j['late'],j['first'],r)); w0+=w[-1:]*(b==0)
        for R,r,ci,sc,t in itertools.product((RNOM*(1-tol),RNOM*(1+tol)),(15.,35.,50.),(2.,5.),(1.,2.),TR):
            x,v=run(rev(A),r,t*1e-9,ci*1e-12,R,head=rev(B),scale=sc); a=noise(n,'F',r)
            for b in(a,-a,0.): j=times(x,v,.7+b,.3-b); z.append(j and (j['late'],j['first']))
        l,f1=worst(w,max),worst(w,lambda q:min(k[1] for k in q)); l0=worst(w0,max); zl,zf=worst(z,max),worst(z,lambda q:min(k[1] for k in q))
        su=lambda T,l:None if l is None else T/2-.625+cf-l[0]; q=RES_[n+(f' ({CASE[0]})' if two_ else ''),tag]=dict(oh=oh,of=of,ox={r:oh[r]+noise(n,'H',r)*V for r in oh},fx={r:of[r]+noise(n,'F',r)*V for r in of},su=su(25,l),ho=None if f1 is None else 6.25-.625+f1-cl,rs=None if zl is None else cl+14+zl[0],rh=None if zf is None else cf+2.5+zf)
        bad=sum(k is None for k in w+z)
        print(f"{n:4}{CASE[0]+' ' if two_ else ''}{tag}: at the far end, U1 25/35/42/50 ohm "+' '.join(f'{v:.2f}' for v in oh.values())+f" V, with crosstalk "+' '.join(f'{v:.2f}' for v in q['ox'].values())+f" (at most {lim}) | at U1, far 15/25/35 ohm "+' '.join(f'{v:.2f}' for v in of.values())+" V, with crosstalk "+' '.join(f'{v:.2f}' for v in q['fx'].values())+f" (at most 0.3) | set-up 40 MHz {figure(q['su'],6)}, 37.5 MHz {figure(su(1e3/37.5,l),6)} ("+(f'driver {l[2]:.0f}; ' if l else '')+f"without crosstalk {figure(su(25,l0))}) | hold {figure(q['ho'],2)} | read, no limit published: clock + 14 + data {figure(q['rs'])}, hold {figure(q['rh'])} ns"+(f' | UNREADABLE cases {bad} of {len(w+z)}' if bad else ''),flush=True)
good=True
for tag in('1 %','3 %'):
    q={n:v for (n,g),v in RES_.items() if g==tag}; x=lambda k,r:max((v[k][r],n) for n,v in q.items()); pair=lambda a,b,r:' / '.join(f'{k[0]:.2f} {k[1]}' for k in(x(a,r),x(b,r))); s,h_,rs,rh=(least(q,k) for k in('su','ho','rs','rh')); good&=all(k[1] for k in(s,h_,rs,rh))
    print(f"WORST {tag}: set-up {s[0]} (at least 6 ns) | hold {h_[0]} (at least 2 ns, not provable) | peak without / with crosstalk: far end 35 ohm {pair('oh','ox',35.)}, 25 ohm {pair('oh','ox',25.)} (at most {lim} V) | U1, far side 15 ohm {pair('of','fx',15.)} (at most 0.3 V)")
if not good: raise rules.Stop('a signal does not cross its level in every case, see UNREADABLE')
