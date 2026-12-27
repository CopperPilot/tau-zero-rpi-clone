"""escape_flow.py BOARD.json A|M [plane] : joint escape of every open SoC signal ball (DDR excluded) as a max-flow on a 0.2 mm grid.
Unit cell = one 0.10/0.10 track, unit via site per 0.4 mm. Sinks = the side each net must leave by, capacity = its demand.
Upper bound (nets are interchangeable), so a shortfall is a proof of no fit; run on board A it is the calibration."""
import sys,json,math,collections
from shapely.geometry import Point,LineString,Polygon
from shapely.strtree import STRtree
o=json.load(open(sys.argv[1]));who=sys.argv[2];plane='plane' in sys.argv;G=float(sys.argv[3])
SKIP=set(sys.argv[5].split(",")) if len(sys.argv)>5 else set()
short=lambda n:n.split('/')[-1];DROP=('EPHY_','LINEOUT','TV_OUT','unconn','Net-(U1C-','Net-(U1A')
L={'A':['F.Cu','In2.Cu','B.Cu'],'M':['B.Cu','In3.Cu','F.Cu']}[who]
if plane: L.append({'A':'In3.Cu','M':'In2.Cu'}[who])
XW,XE,YN,YS={'A':(136.0,159.8,95.6,114.2),'M':(141.0,166.4,95.0,114.2)}[who]
B0=[p for p in o['pads'] if p['ref']=='U1' and p['num']=='N5'][0]
al=lambda v,b:b-math.floor((b-v)/.65)*.65
X0,X1,Y0,Y1=XW,XE,90.6,119.6;YR=round((YS-Y0)/G)
X0=al(X0,B0['x']);Y0=al(Y0,B0['y']);NX=int((X1-X0)/G)+1;NY=int((Y1-Y0)/G)+1;nl=len(L);N=NX*NY
ob={l:[] for l in L};hol=[]
for p in o['pads']:
  for l in L:
    if l in p['poly']: ob[l].append((short(p['net']),Polygon(p['poly'][l])))
    elif p['hole']:
      h=p['hole'];ob[l].append(('!',(LineString([h[:2],h[2:4]]) if h[:2]!=h[2:4] else Point(h[:2])).buffer(h[4]/2+.1)))
for n,x,y,w,d in o['vias']:
  if short(n).startswith(('EPHY_','LINEOUT','TV_OUT')): continue
  for l in L: ob[l].append((short(n),Point(x,y).buffer(w/2)))
for n,l,x0,y0,x1,y1,w in o['tracks']:
  s=short(n)
  if who=='A' and not('DDR_' in n or s=='GND' or s.startswith('+') or s=='RF_LINE'): continue
  if l in ob and (x0,y0)!=(x1,y1): ob[l].append((s,LineString([(x0,y0),(x1,y1)]).buffer(w/2)))
for a in o['areas']:
  if a['no'][0]:
    for l in a['layers']:
      if l in ob: ob[l].append(('!',Polygon(a['poly'])))
U=[p for p in o['pads'] if p['ref']=='U1']; dest=collections.defaultdict(list)
for p in o['pads']:
  if p['ref']!='U1': dest[short(p['net'])].append((p['x'],p['y'],p['ref']))
src=[]
for p in U:
  n=short(p['net'])
  if n=='' or n=='GND' or n[0]=='+' or 'DDR_' in n or n.startswith(DROP) or not dest[n] or n in SKIP: continue
  q=min(dest[n],key=lambda q:math.dist(q[:2],(p['x'],p['y'])))
  if n.startswith('HTX'): q=[d for d in dest[n] if d[2]=='HDMI1'][0]
  side='N' if n.startswith('HTX') and who=='M' else 'S' if q[2]=='DP40' and XW<q[0]<XE else 'W' if q[0]<XW+.5 else 'E' if q[0]>(163.5 if who=='M' else XE-.5) else ('G' if who=='M' else 'N') if q[1]<YN+2.6 else 'S' if q[1]>111.5 else 'I'
  src.append((n,p['x'],p['y'],side))
mynets={s[0] for s in src}
blocked=[bytearray(N) for _ in L]; vianot=bytearray(N)   # 1 = blocked for everyone
own=[{} for _ in L]
tree={l:STRtree([g for _,g in ob[l]]) for l in L}
for k,l in enumerate(L):
  for iy in range(NY):
    for ix in range(NX):
      pt=Point(X0+ix*G,Y0+iy*G);c=iy*NX+ix
      hs=[(ob[l][i][0],ob[l][i][1].distance(pt)) for i in tree[l].query(pt.buffer(.27))]
      near={n for n,d in hs if d<.1499}
      if near:
        if len(near)==1 and next(iter(near)) in mynets: own[k][c]=next(iter(near))
        blocked[k][c]=1
      if any(d<.2499 for n,d in hs): vianot[c]=1
# nodes: (k,c) split in/out ; via node V+c (split) ; adjacency on the fly, flow stored in dict
used={} # out-edge flow: node->next , node->prev
S='S';T='T'
cap=collections.Counter(s[3] for s in src);sinkuse=collections.Counter()
st=[]
for n,x,y,side in src:
  cells=set()
  spots=[(x,y,[L[0] if who=='M' else 'F.Cu'])]+[(vx,vy,L) for m,vx,vy,w,d in o['vias'] if short(m)==n and math.dist((vx,vy),(x,y))<1.0]
  for sx,sy,ls in spots:
    for l in ls:
      k=L.index(l)
      for iy in range(max(0,int((sy-.5-Y0)/G)),min(NY,int((sy+.5-Y0)/G)+2)):
        for ix in range(max(0,int((sx-.5-X0)/G)),min(NX,int((sx+.5-X0)/G)+2)):
          c=iy*NX+ix
          if math.dist((X0+ix*G,Y0+iy*G),(sx,sy))<.48 and (not blocked[k][c] or own[k].get(c)==n): cells.add((k,c))
  st.append(cells)
def sides(k,c):
  ix,iy=c%NX,c//NX;x=X0+ix*G;y=Y0+iy*G;r=[]
  if ix==0:r.append('W')
  if ix==NX-1:r.append('E')
  if iy==YR:r.append('S')
  if who=='M' and 158.9<x<165.2 and y<YN+.1 : r.append('N')
  if who=='M' and 144.6<x<157.4 and y<YN+.1: r.append('G')
  if who=='A' and y<YN+.1: r.append('N')
  return r
def nb(v):   # v=(k,c) or ('v',c)
  k,c=v
  if k=='v':
    return [(j,c) for j in range(nl) if not blocked[j][c]]
  ix,iy=c%NX,c//NX;r=[]
  if ix: r.append((k,c-1))
  if ix<NX-1:r.append((k,c+1))
  if iy:r.append((k,c-NX))
  if iy<NY-1:r.append((k,c+NX))
  r=[q for q in r if not blocked[k][q[1]]]
  if (G>.3 or (ix+iy)%2==0 and ix%2==0) and not vianot[c]: r.append(('v',c))
  return r
nxt={};prv={}   # flow successor/predecessor per node (node capacity 1)
def augment(i):
  # states: (node,'i') entered from outside; if node carries flow must go back along prv, or leave if arrived by residual at 'o'
  Q=collections.deque();par={}
  for v in st[i]:
    if v not in par: s0=(v,'i');par[s0]=None;Q.append(s0)
  while Q:
    s=Q.popleft();v,m=s
    on=v in nxt
    if m=='i' and on:
      p=prv[v]
      if p is not None:
        t=(p,'o')
        if t not in par: par[t]=s;Q.append(t)
      continue
    if v[0]=='src':
      for w in st[v[1]]:
        if w!=nxt[v] and (w,'i') not in par: par[(w,'i')]=s;Q.append((w,'i'))
      continue
    # free node, or at the out side of a node whose old outflow is cancelled
    if v[0]!='v':
      for sd in sides(*v):
        if sinkuse[sd]<cap[sd]:
          # apply
          path=[s]
          while par[path[-1]] is not None: path.append(par[path[-1]])
          path.reverse();return path,sd
    cand=[w for w in nb(v) if not(on and nxt[v]==w)]
    for w in cand:
      t=(w,'i')
      if t not in par: par[t]=s;Q.append(t)
    if on and m=='o':
      t=(v,'i')   # continue cancelling through the node
      if t not in par: par[t]=s;Q.append(t)
  return None
def apply(path,sd,i):
  edges=[]  # (a,b) add; cancels remove
  prev=('src',i)
  add=[];rem=[]
  for a,b in zip(path,path[1:]):
    (v,m),(w,q)=a,b
    if q=='o': rem.append((w,v))
    elif v==w: pass
    else: add.append((v,w))
  add.insert(0,(('src',i),path[0][0]));add.append((path[-1][0],('snk',sd)))
  for a,b in rem:
    if nxt.get(a)==b: del nxt[a]
    if prv.get(b)==a: del prv[b]
  for a,b in add:
    nxt[a]=b
    if b[0]!='snk': prv[b]=a
ok=[];bad=[]
order=sorted(range(len(src)),key=lambda i:len(st[i]))
for i in order:
  r=augment(i)
  if r: apply(r[0],r[1],i);sinkuse[r[1]]+=1;ok.append(src[i][0])
  else: bad.append((src[i][0],src[i][3],len(st[i])))
print(who,'layers',L,'demand',dict(cap),'routed',len(ok),'/',len(src),'by sink',dict(sinkuse));print('  short:',bad)
# min cut: nodes reachable from the unserved sources
if bad:
  R=set();Q=collections.deque()
  for i in range(len(src)):
    if (src[i][0],src[i][3],len(st[i])) in bad:
      for v in st[i]: R.add((v,'i'));Q.append((v,'i'))
  while Q:
    v,m=Q.popleft();on=v in nxt;T=[]
    if m=='i' and on:
      p=prv[v]
      if p is not None: T=[(p,'o')]
    elif v[0]=='src': T=[(w,'i') for w in st[v[1]] if w!=nxt[v]]
    else: T=[(w,'i') for w in nb(v) if not(on and nxt[v]==w)]+([(v,'i')] if on else [])
    for t in T:
      if t not in R: R.add(t);Q.append(t)
  cutn=[v for v,m in R if v[0]!='src' and m=='i' and (v,'o') not in R and v in nxt]
  c=collections.Counter()
  for k,q in cutn: c[('via' if k=='v' else L[k][:-3],round(X0+(q%NX)*G),round(Y0+(q//NX)*G))]+=1
  print('  min-cut nodes',len(cutn),'(layer,x,y):n',dict(sorted(c.items(),key=lambda t:-t[1])[:30]))
