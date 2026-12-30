"""Common part of the calculation with real resistors: each data line is two nets with a series resistor between them. exec() this with sys.argv = [_, BOARD, SD|WL]"""
import sys,json,hashlib,re
exec((HERE/'clocklink.py').read_text()); import copy
SD=sys.argv[2]=='SD'; IN,OUT,FAR=('SDC0_','TF_','TF1') if SD else ('WL_SDIO_','UW1_','UW1'); LINES=('CMD','D0','D1','D2','D3'); RNOM=120. if SD else 100.
pad_=lambda ref,net:next(f'{p.ref}.{p.num}' for p in board.pads if p.ref==ref and p.net==net)
RES={n:next(p.ref for p in board.pads if p.net==OUT+n and re.match('R[SW]1',p.ref) and any(q.ref==p.ref and q.net==IN+n for q in board.pads)) for n in LINES}
print(P,hashlib.md5(P.read_bytes()).hexdigest(),sys.argv[2],flush=True)
mm=lambda c:sum(o[4] for o in c if o[0]=='run')
def cut(c,d):
    a=[];s=0
    for i,o in enumerate(c):
        if o[0]=='run' and s+o[4]>d and d-s<.02: return a,c[i:]
        if o[0]=='run' and s+o[4]>d and s+o[4]-d<.02: return a+[o],c[i+1:]        # no sliver of length 0 behind the cut
        if o[0]=='run' and s+o[4]>d:
            if o[2] in POWER: return (a,c[i:]) if d-s<s+o[4]-d else (a+[o],c[i+1:])
            x,y=copy.copy(o),copy.copy(o); x[4]=d-s; y[4]=o[4]-x[4]; return a+[x],[y]+c[i+1:]
        a.append(o); s+=o[4] if o[0]=='run' else 0
    return a,[]
def stub(net,a,b,c,ref,C):
    """the chain c from a to b with the part ref (C farad) and its branch copper (0.13 pF per mm) as one capacitor where the branch leaves"""
    if not any(p.ref==ref and p.net==net for p in board.pads): return c
    q=pad_(ref,net); la,lb,lc=mm(walk(net,a,q)),mm(walk(net,q,b)),mm(c); d=(la+lc-lb)/2; s=max((la+lb-lc)/2,0); print(f'   {ref} on {net}: branches off {d:.1f} mm from {a}, {s:.1f} mm long')
    if d>=lc-.02: return c+[('cap',C+s*.13e-12)]
    if d<.02: return [('cap',C+s*.13e-12)]+c
    x,y=cut(c,d); return x+[('cap',C+s*.13e-12)]+y
def chains(n):
    r=RES[n]; a,b,p,q=pad_('U1',IN+n),pad_(r,IN+n),pad_(r,OUT+n),pad_(FAR,OUT+n); A,B=walk(IN+n,a,b),walk(OUT+n,p,q); RAIL.clear(); rails([A,B]); MEMO.clear()
    print(f"{n}: {r}; U1 side {mm(A):.1f} mm, {sum(o[0]=='via' for o in A)} vias; far side {mm(B):.1f} mm, {sum(o[0]=='via' for o in B)} vias",flush=True)
    for e in ('ED9','ED10'): B=stub(OUT+n,p,q,B,e,.8e-12)
    return stub(IN+n,a,b,A,'RC1',.1e-12),B
rev=lambda c:[(o[0],o[1],o[3],o[2]) if o[0]=='via' else o if o[0]=='cap' else [*o[:5],o[6],o[5],*o[7:]] for o in reversed(c)]
