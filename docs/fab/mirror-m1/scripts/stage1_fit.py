"""stage1_fit.py A.json (venv python): mirror the H616+DDR3L cluster (x->c-x, y->y+dy, layers swapped) and list, per cluster
position, nets whose copper would violate 0.10 mm copper / 0.20 mm hole clearance to everything that stays put."""
import sys,json,collections
from shapely.geometry import Point,LineString,Polygon,box
from shapely.strtree import STRtree
from shapely.affinity import affine_transform
o=json.load(open(sys.argv[1]))
L=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']; FL=dict(zip(L,L[::-1])); U=143.05
FIX={'H1','H2','H3','H4','DP40','TYPEC1','TYPEC2','HDMI1','J1','TF1'}
fixed=collections.defaultdict(list)
for p in o['pads']:
  if p['ref'] in FIX:
    nm=p['ref']+'.'+p['num']
    for l,g in p['poly'].items(): fixed[l].append((nm,p['net'],Polygon(g),.10))
    if p['hole']:
      h=p['hole'];g=(LineString([h[:2],h[2:4]]) if h[:2]!=h[2:4] else Point(h[:2])).buffer(h[4]/2)
      for l in L: fixed[l].append((nm+'h',p['net'],g,.20))
for a in o['areas']:
  if 'Hirose' in a['name']: fixed['F.Cu'].append(('TF1strip','!',Polygon(a['poly']),0.0))
B=[box(137,97.3,149.1,111.4),box(151,98.1,158.6,111.3)]; inb=lambda g:any(x.contains(g) for x in B)
items=[]
for p in o['pads']:
  if p['ref'] in('U1','UD1'): items.append((p['ref']+'.'+p['num'],p['net'],'F.Cu',Polygon(p['poly']['F.Cu']),'ball'))
for n,x,y,w,d in o['vias']:
  k='DDR' if 'DDR_' in n else 'fan' if inb(Point(x,y)) else None
  if k:
    for l in L: items.append((f'via{x},{y}',n,l,Point(x,y).buffer(w/2),k))
for n,l,x0,y0,x1,y1,w in o['tracks']:
  g=LineString([(x0,y0),(x1,y1)]).buffer(w/2) if (x0,y0)!=(x1,y1) else Point(x0,y0).buffer(w/2)
  k='DDR' if 'DDR_' in n else 'fan' if inb(g) else None
  if k: items.append((f'trk{x0},{y0}',n,l,g,k))
tree={l:STRtree([x[2] for x in v]) for l,v in fixed.items()}
def run(ux,dy):
  hit=collections.defaultdict(set);c=ux+U
  for nm,n,l,g,k in items:
    g2=affine_transform(g,[-1,0,0,1,c,dy]);fl=FL[l]
    if fl not in tree: continue
    for i in tree[fl].query(g2.buffer(.21)):
      fn,fnet,fg,cl=fixed[fl][i]
      if n==fnet and n: continue
      if g2.distance(fg)<cl-1e-3: hit[fn.split('.')[0]].add((k,n.split('/')[-1],fn,fl))
  return hit
if __name__=='__main__':
  best=[]
  dys=(0,.2,.4,.6,.8,1.0);print('ux',dys)
  for i in range(0,41):
    ux=152+i*.25;row=[]
    for dy in dys:
      h=run(ux,dy);d={(x[0],x[1]) for v in h.values() for x in v};row.append(len(d));best.append((len(d),ux,dy,{k:sorted({x[1] for x in v}) for k,v in h.items()}))
    print(ux,row)
  best.sort(key=lambda t:t[:3])
  for x in best[:10]: print(x)
