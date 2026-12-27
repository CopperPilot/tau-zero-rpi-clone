import json,sys,collections
for f in sys.argv[1:]:
    d=json.load(open(f));c=collections.Counter((v['severity'],v['type']) for v in d['violations']);print(f,'errors',sum(n for (s,_),n in c.items() if s=='error'),dict(c),'unconnected',len(d['unconnected_items']))
