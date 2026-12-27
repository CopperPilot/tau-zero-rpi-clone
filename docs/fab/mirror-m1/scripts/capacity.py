"""capacity.py BOARD.json [A|M] : nets crossing each cut against free lanes per signal layer.
A cut is a full-height/width line split into bands; demand is exact for the whole line (nets with pads on both sides, MST edge count),
supply = free gaps between obstacles (pads, holes, vias, kept tracks +0.10) filled with 0.10/0.10 singles; pairs charged at real width."""
import sys,json,math,collections
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
o=json.load(open(sys.argv[1])); who=sys.argv[2]
short=lambda n:n.split('/')[-1]
DROP=('EPHY_','LINEOUT','TV_OUT','unconn','Net-(U1C-EPHY'); L=['F.Cu','In2.Cu','In3.Cu','B.Cu']; ALL=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
PLANE={'A':'In3.Cu','M':'In2.Cu'}[who]     # GND plane that may carry a few low-speed channels
SIG=[l for l in L if l!=PLANE]
# ---- demand
P=collections.defaultdict(list)
for p in o['pads']:
  n=short(p['net'])
  if n and n!='GND' and not n.startswith(DROP): P[n].append((p['x'],p['y'],p['ref']))
def mst(v):
  v=list(dict.fromkeys(v)); T=[v[0]];R=v[1:];E=[]
  while R:
    d,a,c=min((math.dist(a[:2],c[:2]),a,c) for a in T for c in R);E.append((a,c));T.append(c);R.remove(c)
  return E
sigE={n:mst(v) for n,v in P.items() if len(v)>1 and not n.startswith('+') and 'VBUS' not in n}
pw={n:v for n,v in P.items() if n.startswith('+') or 'VBUS' in n}
PAIR=lambda n:n.startswith(('USB0_D','USB1_D','USB2_D','USB3_D','HTX'))
W=dict(USB=.13+.075+.10,HTX=.12+.075+.125) # half pair: trace + half gap + half pair-to-pair room
unit=lambda n:(W['HTX'] if n.startswith('HTX') else W['USB'])/0.20 if PAIR(n) else 1.0   # in 0.20 mm lanes
# ---- obstacles
ob=collections.defaultdict(list)
for p in o['pads']:
  for l in ALL:
    if l in p['poly']: ob[l].append(Polygon(p['poly'][l]).buffer(.10))
    elif p['hole']:
      h=p['hole'];g=(LineString([h[:2],h[2:4]]) if h[:2]!=h[2:4] else Point(h[:2])).buffer(h[4]/2+.20);ob[l].append(g)
for n,x,y,w,d in o['vias']:
  if short(n).startswith(DROP): continue
  for l in ALL: ob[l].append(Point(x,y).buffer(w/2+.10))
for n,l,x0,y0,x1,y1,w in o['tracks']:
  if who=='A' and 'DDR_' not in n and not (short(n)=='GND' or short(n).startswith('+')): continue
  if (x0,y0)!=(x1,y1): ob[l].append(LineString([(x0,y0),(x1,y1)]).buffer(w/2+.10))
for a in o['areas']:
  if a['no'][0]:
    for l in a['layers']: ob[l].append(Polygon(a['poly']))
tree={l:STRtree(v) for l,v in ob.items()}
def lanes(l,seg):
  ln=LineString(seg); free=ln.difference(unary_union([ob[l][i] for i in tree[l].query(ln)]))
  gs=[g.length for g in (free.geoms if hasattr(free,'geoms') else [free]) if not g.is_empty]
  return sum(int((g-.10)/.20+1e-6)+1 for g in gs if g>=.10),sum(gs)
def cut(name,axis,pos,bands,rng=None):
  """axis 'x': vertical line x=pos; rng limits demand to edges crossing the line inside [a,b] (local cut)"""
  dem=[]
  for n,E in sigE.items():
    if 'DDR_' in n: continue
    for a,c in E:
      i,j=(0,1) if axis=='x' else (1,0)
      if (a[i]-pos)*(c[i]-pos)<0:
        t=(pos-a[i])/(c[i]-a[i]);q=a[j]+t*(c[j]-a[j])
        if rng is None or rng[0]<=q<=rng[1]: dem.append(n)
  u=sum(unit(n) for n in dem); print(f'\n## {name}: demand {len(dem)} nets = {u:.1f} lane units'); print('  ',' '.join(sorted(dem)))
  tot=collections.Counter()
  for bn,a,c in bands:
    r={}
    for l in ALL:
      r[l],w=lanes(l,[(pos,a),(pos,c)] if axis=='x' else [(a,pos),(c,pos)]);tot[l]+=r[l]
    print(f'   band {bn:26s} {a:6.1f}-{c:6.1f}  '+' '.join(f'{l[:-3]}:{r[l]:3d}' for l in ALL))
  s=sum(tot[l] for l in SIG); print(f'   supply {"+".join(l[:-3] for l in SIG)} = {s}, +{PLANE[:-3]} plane channels {tot[PLANE]};  fill {100*u/max(s,1):.0f} %  (one layer lost to parts/plane: {100*u/max(1,s-max(tot[l] for l in SIG)):.0f} %)')
  pn=[short(n) for n,v in pw.items() if min(q[0 if axis=='x' else 1] for q in v)<pos<max(q[0 if axis=='x' else 1] for q in v)]
  print('   rails crossing:',' '.join(sorted(pn)),'| free power-layer mm',{l[:-3]:round(sum(lanes(l,[(pos,a),(pos,c)] if axis=='x' else [(a,pos),(c,pos)])[1] for _,a,c in bands),1) for l in('In1.Cu','In4.Cu')})
  return u,s
top,bot=90.3,119.7
if who=='M':
  hb=[('north of cluster',top,95.0),('cluster',95.0,113.9),('header rows',113.9,119.0),('south edge',119.0,bot)]
  cut('W1 west of DRAM x=140.6','x',140.6,hb); cut('W2 through DRAM column gap x=146.0','x',146.0,hb); cut('W3 between DRAM and U1 x=150.6','x',150.6,hb); cut('W4 U1 west ball edge x=151.7','x',151.7,hb)
  cut('E1 east of U1 x=164.0','x',164.0,hb); cut('E2 strip to radio x=167.0','x',167.0,hb)
  cut('S1 above DP40 y=114.0','y',114.0,[('x<141',116.3,141),('under DRAM',141,150.6),('under U1',150.6,164),('east',164,180.7)])
  cut('S1b above DP40, SoC part only','y',114.0,[('150.6-164',150.6,164)],(150.6,164))
  cut('S2 between DP40 rows y=116.5','y',116.5,[('all',116.3,180.7)])
  cut('N1 HDMI/USB strip y=98.0, x 156-165','y',98.0,[('156-165',156,165)],(156,165))
  cut('N2 north of SoC y=95.0, x 141-157 (USB+PMIC)','y',95.0,[('144.6-157.4',144.6,157.4)],(141,157.4))
  cut('T under TYPEC2 body x=139.6','x',139.6,[('under TYPEC2 91-97.5',90.9,97.5),('97.5-113.9',97.5,113.9),('rest',113.9,bot)])
else:
  hb=[('north',top,96.0),('cluster',96.0,113.9),('header rows',113.9,119.0),('south edge',119.0,bot)]
  cut('A radio/U1 x=136.6','x',136.6,hb); cut('A U1/DRAM x=149.6','x',149.6,hb); cut('A east of DRAM x=160.2','x',160.2,hb); cut('A above DP40 y=114.0','y',114.0,[('all',116.3,180.7)])
# ---- ratsnest
def cross(p,q,r,s):
  f=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
  return f(p,q,r)*f(p,q,s)<0 and f(r,s,p)*f(r,s,q)<0
E=[(n,a,c) for n,v in sigE.items() if 'DDR_' not in n for a,c in v]
ln=sum(math.dist(a[:2],c[:2]) for n,a,c in E)
x=sum(1 for i in range(len(E)) for j in range(i) if E[i][0]!=E[j][0] and cross(E[i][1],E[i][2],E[j][1],E[j][2]))
g=collections.Counter();gl=collections.Counter()
for n,a,c in E:
  k='HDMI' if n.startswith('HTX') else 'USB' if n.startswith('USB') and '_D' in n else 'SD' if 'SDC0' in n or 'PF2' in n else 'radio' if n.startswith(('WL_','BT_','AP_WAKE','RF','ANT')) or 'PG0' in n else 'gpio/fpc' if any(q[2] in('DP40','J1') for q in(a,c)) else 'other'
  gl[k]+=math.dist(a[:2],c[:2]);g[k]+=1
pe=[math.dist(a[:2],c[:2]) for n,v in pw.items() if len(v)>1 for a,c in mst(v)]
print(f'\n## ratsnest {who}: {len(E)} edges, {ln:.0f} mm, {x} crossings; power MST {sum(pe):.0f} mm;',{k:(g[k],round(v)) for k,v in gl.items()})
