"""nudge.py PCB NET LAYER X0 X1 : move segment endpoints with x == X0 to X1, for one net on one layer only."""
import sys,re
p,net,ly,x0,x1=sys.argv[1:];t=open(p).read();n=0
def f(m):
    global n;s=m[0]
    if re.search(r'\(net (?:\d+ )?"([^"]*)"\)',s)[1].split('/')[-1]!=net or f'(layer "{ly}")' not in s: return s
    s,k=re.subn(r'\((start|end) '+re.escape(x0)+' ',lambda q:f'({q[1]} {x1} ',s);n+=k;return s
t=re.sub(r'\n\t\(segment\n.*?\n\t\)',f,t,flags=re.S);open(p,'w').write(t);print('endpoints moved',n)
