"""corridor.py : continuous channel capacity between two parallel lines (max-flow, 0.325 mm grid = conservative, 0.2 mm = 0.1/0.1),
unlike the straight cut this only counts gaps that connect right through the corridor, layer changes included."""
import sys,json,math,collections,subprocess
src=open('/media/NG/tau-fab/m1/scripts/escape_flow.py').read()
def run(board,who,axis,a,b,lo,hi,layers,G):
  """flow from line a to line b (axis x or y), other coordinate in [lo,hi]"""
  from shapely.geometry import Point,LineString,Polygon
  from shapely.strtree import STRtree
  o=json.load(open(board));short=lambda n:n.split('/')[-1]
  x0,x1,y0,y1=(min(a,b),max(a,b),lo,hi) if axis=='x' else (lo,hi,min(a,b),max(a,b))
  NX=int((x1-x0)/G+1e-6)+1;NY=int((y1-y0)/G+1e-6)+1;ob={l:[] for l in layers}
  for p in o['pads']:
    for l in layers:
      if l in p['poly']: ob[l].append(Polygon(p['poly'][l]))
      elif p['hole']: h=p['hole'];ob[l].append((LineString([h[:2],h[2:4]]) if h[:2]!=h[2:4] else Point(h[:2])).buffer(h[4]/2+.1))
  for n,x,y,w,d in o['vias']:
    if not short(n).startswith(('EPHY','LINEOUT','TV_')):
      for l in layers: ob[l].append(Point(x,y).buffer(w/2))
  for n,l,p0,q0,p1,q1,w in o['tracks']:
    s=short(n)
    if who=='A' and not('DDR_' in n or s=='GND' or s[0]=='+' or s=='RF_LINE'): continue
    if l in ob and (p0,q0)!=(p1,q1): ob[l].append(LineString([(p0,q0),(p1,q1)]).buffer(w/2))
  for r in o['areas']:
    if r['no'][0]:
      for l in r['layers']:
        if l in ob: ob[l].append(Polygon(r['poly']))
  N=NX*NY;bl=[bytearray(N) for _ in layers];vn=bytearray(N)
  for k,l in enumerate(layers):
    t=STRtree(ob[l])
    for c in range(N):
      pt=Point(x0+c%NX*G,y0+c//NX*G);d=min([ob[l][i].distance(pt) for i in t.query(pt.buffer(.26))],default=9)
      if d<.1499: bl[k][c]=1
      if d<.2499: vn[c]=1
  step=1 if G>.3 else 2
  def nb(v):
    k,c=v
    if k=='v': return [(j,c) for j in range(len(layers)) if not bl[j][c]]
    i,j=c%NX,c//NX;r=[]
    if i:r.append((k,c-1))
    if i<NX-1:r.append((k,c+1))
    if j:r.append((k,c-NX))
    if j<NY-1:r.append((k,c+NX))
    r=[q for q in r if not bl[k][q[1]]]
    if i%step==0 and j%step==0 and not vn[c]: r.append(('v',c))
    return r
  def at(c,v): return abs((x0+c%NX*G if axis=='x' else y0+c//NX*G)-v)<G*.6
  S=[(k,c) for k in range(len(layers)) for c in range(N) if at(c,a) and not bl[k][c]];snk=lambda v:v[0]!='v' and at(v[1],b)
  nx={};pv={};f=0
  while True:
    Q=collections.deque();par={}
    for v in S:
      if v not in nx: par[(v,0)]=None;Q.append((v,0))
    end=None
    while Q:
      s=Q.popleft();v,m=s;on=v in nx
      if m==0 and on:
        p=pv[v]
        if p is not None and (p,1) not in par: par[(p,1)]=s;Q.append((p,1))
        continue
      if snk(v) and not on: end=s;break
      for w in nb(v):
        if on and nx[v]==w: continue
        if (w,0) not in par: par[(w,0)]=s;Q.append((w,0))
      if on and (v,0) not in par: par[(v,0)]=s;Q.append((v,0))
    if end is None: return f
    path=[end]
    while par[path[-1]] is not None: path.append(par[path[-1]])
    path.reverse();add=[];rem=[]
    for (v,m),(w,q) in zip(path,path[1:]):
      if q==1: rem.append((w,v))
      elif v!=w: add.append((v,w))
    for p,q in rem:
      if nx.get(p)==q: del nx[p]
      if pv.get(q)==p: del pv[q]
    pv[path[0][0]]=None
    for p,q in add: nx[p]=q;pv[q]=p
    nx[end[0]]='T';f+=1
if __name__=='__main__':
  F,I2,I3,B='F.Cu','In2.Cu','In3.Cu','B.Cu';J=json.loads(sys.argv[2]) if len(sys.argv)>2 else None
  M=sys.argv[1]
  T=[('M west, SoC->FPC/USB-C/DP40 W (x151->141)',M,'M','x',150.9,141.0,90.6,119.6,38.3-4),
     ('M  - of which north of y 95 (USB pairs)',M,'M','x',150.9,141.0,90.6,95.0,12.3),
     ('M  - of which through/below DRAM y>95',M,'M','x',150.9,141.0,95.0,113.9,22),
     ('M east, SoC->radio+SD+DP40 E (x163.9->167)',M,'M','x',163.9,167.2,97.0,113.9,33),
     ('M HDMI strip (y99.6->95, x158.9-165.2)',M,'M','y',99.6,95.0,158.9,165.2,12.8),
     ('M south, SoC->DP40 (y112.4->114.3, x141-167)',M,'M','y',112.4,114.4,141.0,167.0,29),
     ('A east, SoC->HDMI+SD+DP40 E (x149.4->159.8)','work/A.json','A','x',149.4,159.8,90.6,113.9,34+4.8),
     ('A north HDMI way out (x145->157 y90.6-98)','work/A.json','A','x',145,157,90.6,98.0,12.8),
     ('A west, SoC->radio/FPC (x136.6->134)','work/A.json','A','x',136.8,134,90.6,113.9,56)]
  for n,bd,w,ax,a,b,lo,hi,dem in T:
    ly=[F,I3,B] if w=='M' else [F,I2,B];pl=I2 if w=='M' else I3
    r=[run(bd,w,ax,a,b,lo,hi,l,g) for g in(.325,.2) for l in(ly,ly+[pl])]
    print(f'{n:48s} demand {dem:5.1f} | 3 signal layers: cap {r[0]:3d}..{r[2]:3d} fill {100*dem/max(r[0],1):4.0f}..{100*dem/max(r[2],1):4.0f} % | + GND-plane channels: {r[1]}..{r[3]}',flush=True)
