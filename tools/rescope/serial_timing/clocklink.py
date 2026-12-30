"""A clock or data line of a card or radio port with its real return path. Calculation only.
Common part: exec() by the scripts beside it, with BOARD.kicad_pcb as the first argument. Makes no file."""
import sys; from pathlib import Path; sys.path[:0]=[str(Path(__file__).resolve().parents[k]) for k in(0,1)]; import rules
import numpy as np, pdn, networkx as nx, shapely as sh, itertools
from math import pi,log,sqrt,hypot
from pathlib import Path
from scipy.spatial import cKDTree
from rea_hardware import routing, sexpr as sx
from rea_hardware.gates.reference import filled_planes
P=Path(sys.argv[1]); board=routing.load(P,P.with_suffix('.kicad_pro')); root=sx.load(P); st=board.stack; order=list(st.copper)
G,M=pdn.planes(root),pdn.values(root); POWER=('+0V9_VDD_CPU','+0V9_VDD_SYS','+3V3','+1V35_VCC_DRAM','+3V3_VCC_IO','+5V')
FILL={n:filled_planes(root,n) for n in ('GND',)+POWER}
def bare():     # GND and supply zones without a fill
    for z in root:
        if isinstance(z,list) and z[0]=='zone' and not any(isinstance(q,list) and q[0] in('keepout','filled_polygon') for q in z):
            n=next((str(q[-1]) for k in('net_name','net') for q in z if isinstance(q,list) and q[0]==k),'')
            if n in FILL: yield n
rules.fills({l:g.area for l,g in FILL['GND'].items() if g is not None},board.outline.area,list(bare()))
F=np.arange(1,121)*50e6; V=3.4; GV=np.array([(v.x,v.y) for v in board.vias if v.net=='GND'])
Y0={}; y=0.
for i,n in enumerate(order): Y0[n]=(y,y+st.cu_t[n]); y+=st.cu_t[n]+(st.gaps[i][0] if i<len(st.gaps) else 0)
THICK=y
def micro(w):
    h,er=st.gaps[0]; t=st.cu_t['F.Cu']; u=(w+t/pi*(1+log(2*h/t)))/h; ee=(er+1)/2+(er-1)/2/sqrt(1+12/u); return 120*pi/sqrt(ee)/(u+1.393+.667*log(u+1.444))*.97,sqrt(ee*1.06)/.299792458
def strip(layer,w):          # between two planes, unequal gaps (parallel of two symmetric lines, Cohn / IPC form)
    i=order.index(layer); t=st.cu_t[layer]; z=[60/sqrt(e)*log(1.9*(2*h+t)/(.8*w+t)) for h,e in (st.gaps[i-1],st.gaps[i])]
    e=sum(e/h for h,e in (st.gaps[i-1],st.gaps[i]))/sum(1/h for h,e in (st.gaps[i-1],st.gaps[i])); return 2*z[0]*z[1]/(z[0]+z[1]),sqrt(e)/.299792458
filled=lambda n,layer,p:FILL[n].get(layer) is not None and FILL[n][layer].contains(p)
INNER=lambda o:o[0]=='run' and o[2] in POWER and o[1] not in ('F.Cu','B.Cu')
def ref(layer,p):
    i=order.index(layer)
    if layer in ('F.Cu','B.Cu'):
        L=order[1] if i==0 else order[-2]
        for n,f in FILL.items():
            if f.get(L) is not None and f[L].contains(p): return n,L
        return None,None
    for k in (i-1,i+1):
        if FILL['GND'].get(order[k]) is not None and FILL['GND'][order[k]].contains(p): return 'GND',order[k]
    for k in (i-1,i+1):          # no GND on either side: a supply plane
        for n in POWER:
            if filled(n,order[k],p): return n,order[k]
    return None,None
def behind(o):
    """(mm to the supply plane, mm to the GND plane behind the empty layer on the other side, how much of the piece has it) of a piece on an inner layer"""
    k0,k1=order.index(o[1]),order.index(o[3]); k2=2*k0-k1; k3=3*k0-2*k1; gap=lambda k:max(Y0[order[k0]][0]-Y0[order[k]][1],Y0[order[k]][0]-Y0[order[k0]][1])
    if not 0<=k3<len(order): return gap(k1),1.,0.
    pts=[sh.Point(o[5][0]+(o[6][0]-o[5][0])*u,o[5][1]+(o[6][1]-o[5][1])*u) for u in (.1,.3,.5,.7,.9)]
    return gap(k1),gap(k3),sum(filled('GND',order[k3],p) and not any(filled(n,order[k2],p) for n in FILL) for p in pts)/5
for n in FILL.values():
    for g in n.values():
        if g is not None: sh.prepare(g)
def walk(net,a,b):
    """[(kind, ...)] along the copper from pad a to pad b."""
    g=nx.Graph(); T=[t for t in board.tracks if t.net==net and t.length>0]
    ends={}
    pad={q:next(p for p in board.pads if f'{p.ref}.{p.num}'==q and p.net==net) for q in (a,b)}
    lines=[(t.layer,sh.LineString([t.a,t.b]),t.w) for t in T]; key=lambda l,p:(l,round(p[0],4),round(p[1],4))
    spots=[(l,c) for l,s,_ in lines for c in s.coords]+[(l,(v.x,v.y)) for v in board.vias if v.net==net for l in order]
    for l,s,w in lines:         # split at every end that touches it
        on=sorted({round(s.project(sh.Point(c)),5) for m,c in spots if m==l and s.distance(sh.Point(c))<w/2+.02}|{0.,s.length})
        for u,v in zip(on,on[1:]):
            if v-u>1e-6: p,q=s.interpolate(u).coords[0],s.interpolate(v).coords[0]; g.add_edge(key(l,p),key(l,q),weight=v-u,w=w)
    nodes=list(g)
    for i,m in enumerate(nodes):   # ends that touch but do not meet
        for n in nodes[i+1:]:
            if m[0]==n[0] and 0<hypot(m[1]-n[1],m[2]-n[2])<.06 and not g.has_edge(m,n): g.add_edge(m,n,weight=hypot(m[1]-n[1],m[2]-n[2]),w=.1)
    for v in board.vias:
        if v.net!=net: continue
        near=[n for n in nodes if hypot(n[1]-v.x,n[2]-v.y)<v.size/2]
        for m,n in itertools.combinations(near,2):
            if m[0]!=n[0]: g.add_edge(m,n,weight=.5,via=v)
        for q in (a,b):
            if pad[q].geom().distance(sh.Point(v.x,v.y))<v.size/2:
                for l in ('F.Cu','B.Cu'):
                    if pad[q].on(l):
                        for m in near:
                            if m[0]!=l: g.add_edge(('pad',q),m,weight=.5,via=v)
    for q in (a,b):
        for n in nodes:
            if pad[q].on(n[0]) and pad[q].geom().distance(sh.Point(n[1],n[2]))<.02: g.add_edge(('pad',q),n,weight=.01,w=0)
    way=nx.shortest_path(g,('pad',a),('pad',b),weight='weight'); out=[]
    for m,n in zip(way,way[1:]):
        e=g[m][n]
        if e.get('via'): out.append(('via',e['via'],m[0],n[0])); continue
        if m[0]=='pad' or n[0]=='pad': continue
        s=sh.LineString([m[1:],n[1:]]); k=max(1,round(s.length/.05))
        for i in range(k):
            p=s.interpolate((i+.5)/k,normalized=True); r,L=ref(m[0],p); d=s.length/k
            if out and out[-1][0]=='run' and out[-1][1]==m[0] and out[-1][2]==r and (r not in POWER or out[-1][3]==L): out[-1][4]+=d; out[-1][6]=(p.x,p.y)
            else: out.append(['run',m[0],r,L,d,(p.x,p.y),(p.x,p.y),e['w'] or .1])
    # slivers under 0.1 mm belong to the run before them
    clean=[]
    for o in out:
        if o[0]=='run' and o[4]<.1 and clean and clean[-1][0]=='run' and clean[-1][1]==o[1]: clean[-1][4]+=o[4]
        elif o[0]=='run' and clean and clean[-1][0]=='run' and clean[-1][1:3]==o[1:3] and (o[2] not in POWER or clean[-1][3]==o[3]): clean[-1][4]+=o[4]; clean[-1][6]=o[6]
        else: clean.append(o)
    return clean
def alone(c):
    a=[(o[4],o[1]) for o in c if o[0]=='run' and o[2] is None]; inner=any(l not in ('F.Cu','B.Cu') for _,l in a); k=[o[4] for o in c if INNER(o)]
    return f"no GND beside it: {sum(q for q,_ in a if q>1):.1f} mm in pieces over 1 mm, taken as 105 ohm, and {sum(q for q,_ in a if q<=1):.1f} mm in shorter pieces, taken as inductance"+("; on inner layers a return through other copper is not calculated" if inner else "")+(f"; {sum(k):.1f} mm on inner layers beside a supply plane ("+", ".join(f"{sum(o[4] for o in c if INNER(o) and tuple(o[2:4])==n):.1f} mm {n[0]} on {n[1]}" for n in sorted({tuple(o[2:4]) for o in c if INNER(o)}))+"), return calculated in cases A and B" if k else "")
RAIL={}; BEHIND={}
def rails(chains):
    """Impedance matrix of each power plane seen at the places where a line enters and leaves it, and to the SoC balls."""
    for net in {o[2] for c in chains for o in c if o[0]=='run' and o[2] in POWER}:
        at=[(q,o[3]) for c in chains for o in c if o[0]=='run' and o[2]==net for q in (o[5],o[6])]; spots=[q for q,_ in at]; n=[None]*len(at)
        rail=pdn.Rail(board,net,root,G); m=pdn.dc_drop.extract(board,net,.3,root=root)
        for layer in sorted({l for _,l in at}):
          got=[(t.reshape(-1,2),np.asarray(i).reshape(-1)) for (l,t,i),_ in zip(m.elements,m.edges) if l==layer]
          kd=cKDTree(np.concatenate([g[0] for g in got])); nod=np.concatenate([g[1] for g in got])
          for j,(q,l) in enumerate(at):
            if l==layer: n[j]=int(rail.group[nod[kd.query(q)[1]]])
        volt=next((r['volt'] for r in pdn.RAILS.values() if r['net']==net),3.3); caps=[p for p in board.pads if p.net==net and p.ref[0]=='C' and M.get(p.ref) in pdn.PARTS]
        area=min(150.,max(FILL[net][l].area for _,l in at))
        for worst in (False,True):
            parts={p.ref:pdn.Part(M[p.ref],volt,worst) for p in caps}; mount={c:pdn.mounting(board,rail,c,parts[c],G)[:2] for c in parts}
            Z=np.array([rail.solve(f,[(rail.node(f'{p.ref}.{p.num}'),parts[p.ref].z(f,*mount[p.ref])) for p in caps],[{k:1.} for k in n],n[0])[0][n] for f in F])
            RAIL[net,worst]=(spots,Z,area)
def two(Y,a,b,y):
    for i,j,s in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
        if i>=0 and j>=0: Y[i,j]+=s*y
MEMO={}; CASE=['A']      # how the return of a piece beside a supply plane on an inner layer flows, rules.carried
def run(chain,Rd,rise,Cin,Rs,worst=True,scale=1.,vias='all',Cesd=0.,solid=False,head=(),V=V,Lp=1.5e-9,Cp=3e-12,viaC=.4e-12):
    H=[]; t=np.arange(4000)*20e-9/4000; tr=rise/.8; full=list(head)+['R']+list(chain); nv=sum(o[0]=='via' for o in full if o!='R'); 
    key=(CASE[0],repr([(o[:1],o[2:]) if o!='R' and o[0]=='via' else o for o in full]),Rd,Cin,Rs,worst,scale,vias,Cesd,solid,Lp,Cp,viaC); H=MEMO.get(key,[])
    for k,f in enumerate(F) if not H else ():
        w=2*pi*f; N=2+3*len(full)+4; planes={}
        for net in {o[2] for o in full if o!='R' and o[0]=='run' and o[2] in POWER}:
            planes[net]=N; N+=len(RAIL[net,worst][0])
        Y=np.zeros((N,N),complex); two(Y,0,-1,1/Rd+1j*w*Cp/2); two(Y,0,1,1/(1j*w*Lp)); two(Y,1,-1,1j*w*Cp/2); s=1; nxt=2; seen=0
        for net,base in planes.items():
            z,area=RAIL[net,worst][1][k]*scale,RAIL[net,worst][2]; n=len(z); u=np.linalg.pinv(z+np.eye(n)*1e-4)+np.eye(n)*1j*w*.136e-12*area/n
            if not solid: Y[base:base+n,base:base+n]+=u
            else: Y[base:base+n,base:base+n]+=np.eye(n)*1e6
        for o in full:
            if o!='R' and o[0]=='cap': two(Y,s,-1,1j*w*o[1]); continue      # capacitor to GND on the way: ESD part or stub
            if o=='R': two(Y,s,nxt,1/(Rs+1j*w*.5e-9)); s=nxt; nxt+=1; continue
            if o[0]=='via':
                seen+=1
                if vias=='none' or (vias=='two' and seen==2): continue
                v=o[1]; far=max(float(np.hypot(*(GV-(v.x,v.y)).T).min()),.4) if not solid else .8
                a,b=(Y0[q][0] if q in Y0 else (0. if 'F.Cu' in (o[2],o[3]) else THICK) for q in (o[2],o[3])); h=abs(a-b) or THICK
                l=4e-10*h*log(far/sqrt(v.drill/2*.1)); two(Y,s,-1,1j*w*viaC/2); two(Y,s,nxt,1/(1j*w*l)); s=nxt; nxt+=1; two(Y,s,-1,1j*w*viaC/2); continue
            _,layer,r,L,mm,p,q,width=o; z0,td=micro(width) if layer in('F.Cu','B.Cu') else strip(layer,width); part=1.
            if INNER(o):
                if repr(o) not in BEHIND: BEHIND[repr(o)]=behind(o)
                part,z0=rules.carried(CASE[0],*BEHIND[repr(o)])
            if r is None and mm>1: z0,td,r=105.,5.7,'GND'   # long way beside every plane fill: line over the next plane but one, assumed
            if r is None: two(Y,s,nxt,1/(1j*w*mm*(.33 if solid else .7)*1e-9)); s=nxt; nxt+=1; continue
            g=(((.005+.012*sqrt(w/2/pi/1e9))/(2*z0)*5)+1j*w*td*1e-12)*mm; c,x=1/np.tanh(g)/z0,1/np.sinh(g)/z0; y=np.array([[c,-x],[-x,c]]); T=np.array([[1,0,-part,0],[0,1,0,-part]]); y=T.T@y@T
            if r=='GND': n=(s,nxt,-1,-1)
            else: sp=RAIL[r,worst][0]; n=(s,nxt,planes[r]+sp.index(p),planes[r]+sp.index(q))
            for i,a in enumerate(n):
                for j,b in enumerate(n):
                    if a>=0 and b>=0: Y[a,b]+=y[i,j]
            s=nxt; nxt+=1
        two(Y,s,-1,1j*w*(Cin+Cesd)); I=np.zeros(N,complex); I[0]=1/Rd; H.append(np.linalg.solve(Y+np.eye(N)*1e-9,I)[s])
    MEMO[key]=H
    W=np.array([np.sinc(f*tr)*(np.sin(pi*f*10e-9)/(pi*f*20e-9))*2*V for f in F]); return t*1e9,((np.array(H)*W)@np.exp(2j*pi*np.outer(F,t))).real+V/2
def judge(t,v,hi=.625,lo=.25,V=V):
    dt=t[1]; x=np.concatenate([np.roll(v,len(t)//4+len(t)//10)]*2); n=len(t); o=int(np.argmin(x[:n//2]))
    up=lambda l,i:next(j for j in range(i,2*n-1) if x[j]<l*V<=x[j+1]); dn=lambda l,i:next(j for j in range(i,2*n-1) if x[j]>=l*V>x[j+1])
    a,b=up(lo,o),up(hi,o); c=dn(hi,b+int(4/dt)); d=dn(lo,b+int(4/dt)); pk=next((j for j in range(b,b+int(4/dt)) if x[j+1]<x[j]),b+int(4/dt)); back=x[pk:b+int(6/dt)].min()/V
    pl=next((j for j in range(d,d+int(4/dt)) if x[j+1]>x[j]),d+int(4/dt)); low=x[pl:d+int(6/dt)].max()/V; last=max(j for j in range(o,b+int(4/dt)) if x[j]<hi*V)
    # driver's rise is at 15 ns of the period; x is rolled by 7 ns, so it is at 2 ns there
    return dict(over=float(v.max()-V),under=float(v.min()),rise=(last-a)*dt,fall=(d-c)*dt,high=(c-last)*dt,low=20-(d-a)*dt,back_hi=float(back),back_lo=float(low),mono=bool((np.diff(x[a:last])>=-1e-4).all()),first=(a*dt)%20-2,late=(last*dt)%20-2)
