"""set_widths.py IN OUT 'netregex:layer:WIDTH[:max|all]' ... : max = only narrow wider tracks (default all)."""
import sys,re
t=open(sys.argv[1]).read();rules=[r.split(':') for r in sys.argv[3:]];n={}
def f(m):
    s=m[0];net=re.search(r'\(net (?:\d+ )?"([^"]*)"\)',s)[1].split('/')[-1];ly=re.search(r'\(layer "([^"]+)"\)',s)[1];w=float(re.search(r'\(width ([\d.]+)\)',s)[1])
    for r in rules:
        if re.fullmatch(r[0],net) and (r[1]=='*' or ly in r[1].split(',')):
            new=float(r[2])
            if len(r)>3 and r[3]=='max' and w<=new: return s
            n[r[0]+r[1]]=n.get(r[0]+r[1],0)+(w!=new); return re.sub(r'\(width [\d.]+\)',f'(width {new:g})',s)
    return s
t=re.sub(r'\n\t\(segment\n.*?\n\t\)',f,t,flags=re.S);open(sys.argv[2],'w').write(t);print(n)
