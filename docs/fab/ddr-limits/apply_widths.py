"""apply_widths.py IN.kicad_pcb PLAN.json OUT.kicad_pcb : text edit of segment widths only (no pcbnew rewrite)."""
import sys,json,re
t=open(sys.argv[1]).read();w=json.load(open(sys.argv[2]));n=0;skip=[]
def f(m):
    global n
    u=re.search(r'\(uuid "([^"]+)"\)',m[0])[1]
    if u not in w: return m[0]
    if not re.search(r'\(net (?:\d+ )?"(?:[^"]*/)?DDR_',m[0]): skip.append(u); return m[0]
    n+=1; return re.sub(r'\(width [\d.]+\)',f'(width {w[u]:g})',m[0],count=1)
t=re.sub(r'\n\t\(segment\n.*?\n\t\)',f,t,flags=re.S); open(sys.argv[3],'w').write(t); print('widths set',n,'of',len(w),'skipped non-DDR',len(skip)); assert n+len(skip)==len(w)
