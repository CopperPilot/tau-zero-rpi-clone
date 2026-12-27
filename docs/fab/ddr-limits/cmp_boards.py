"""cmp_boards.py A B : what differs in tracks, vias and footprints (by uuid)."""
import re,sys,collections
def load(p):
    t=open(p).read();r={}
    for m in re.finditer(r'\n\t\((segment|via|arc)\n.*?\n\t\)',t,re.S):
        s=m[0];g=lambda k:(re.search(r'\(%s ([^)]*)\)'%k,s) or [0,''])[1]
        r[re.search(r'uuid "([^"]+)"',s)[1]]=(re.search(r'\(net (?:\d+ )?"([^"]*)"',s)[1],g('start')+g('at'),g('end'),g('layer'),g('width')+g('size'))
    return r,sorted(re.sub(r'\s+','',f) for f in re.findall(r'\n\t\(footprint .*?\n\t\)',t,re.S))
(a,fa),(b,fb)=load(sys.argv[1]),load(sys.argv[2]);c=[u for u in a if u in b]
print('items',len(a),len(b),'same uuids',a.keys()==b.keys(),'footprints identical',fa==fb,'net/layer changed',sum((a[u][0],a[u][3])!=(b[u][0],b[u][3]) for u in c))
print('moved',collections.Counter(a[u][0] for u in c if a[u][1:3]!=b[u][1:3]));w=collections.Counter(a[u][0] for u in c if a[u][4]!=b[u][4])
print('width changed',sum(w.values()),'on',len(w),'nets; non-DDR:',{k:v for k,v in w.items() if 'DDR' not in k})
