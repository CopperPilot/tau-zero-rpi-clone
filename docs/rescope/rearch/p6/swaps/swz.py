import json,itertools,bisect
d=json.load(open('/tmp/rs/ddrballs.json'))
U={n:(v['U1'][1],v['U1'][2]) for n,v in d.items() if 'U1' in v and 'UD1' in v}
D={n:(v['UD1'][1],v['UD1'][2]) for n,v in d.items() if 'U1' in v and 'UD1' in v}
def X(a,b,c,e):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b,c)*o(a,b,e)<0 and o(c,e,a)*o(c,e,b)<0
def lds(seq):
    t=[]
    for v in seq:
        i=bisect.bisect_left(t,-v)
        if i==len(t): t.append(-v)
        else: t[i]=-v
    return len(t)
def metrics(Dm,nets):
    segs=[(n,U[n],Dm[n]) for n in nets]
    cr=sum(1 for (n1,a,b),(n2,c,e) in itertools.combinations(segs,2) if X(a,b,c,e))
    ou=sorted(nets,key=lambda n:(U[n][1],U[n][0])); rk={n:i for i,n in enumerate(sorted(nets,key=lambda n:(Dm[n][1],Dm[n][0])))}
    return cr,lds([rk[n] for n in ou])
CA=[n for n in U if U[n][1]<104]
best={}
for byte,free in (('0',[f'DDR_DQ{i}' for i in range(1,8)]),('1',[f'DDR_DQ{i}' for i in range(9,16)])):
    fixed=[n for n in U if n.startswith(('DDR_DQS'+byte,'DDR_DM'+byte))]+([f'DDR_DQ0'] if byte=='0' else ['DDR_DQ8'])
    nets=free+fixed
    spots=[D[n] for n in free]
    base=metrics(D,nets+CA)
    res=[]
    for perm in itertools.permutations(range(7)):
        Dm=dict(D)
        for i,n in enumerate(free): Dm[n]=spots[perm[i]]
        cr,_=metrics(Dm,nets)  # within-byte crossings
        res.append((cr,perm))
    res.sort()
    top=[]
    for cr,perm in res[:60]:
        Dm=dict(D)
        for i,n in enumerate(free): Dm[n]=spots[perm[i]]
        tot,l=metrics(Dm,nets+CA)
        top.append((tot,l,cr,perm))
    top.sort()
    b=top[0]; Dm=dict(D)
    for i,n in enumerate(free): Dm[n]=spots[b[3][i]]
    best[byte]={free[i]:free[b[3][i]] for i in range(7)}  # SoC net -> DRAM DQ position name
    print('byte',byte,'baseline (with CA): crossings',base[0],'LDS',base[1],'| within-byte crossings baseline',metrics(D,nets)[0])
    print('   best: crossings with CA',b[0],'LDS',b[1],'within-byte',b[2])
json.dump(best,open('/tmp/rs/swz.json','w'),indent=1)
# whole-board numbers
Dm=dict(D)
for byte,m in best.items():
    for soc,dram in m.items(): Dm[soc]=D[dram]
allnets=list(U)
print('ALL baseline',metrics(D,allnets),'-> swizzled',metrics(Dm,allnets))
bytes_=[n for n in U if U[n][1]>=104]
print('BYTES baseline',metrics(D,bytes_),'-> swizzled',metrics(Dm,bytes_))
print(json.dumps(best))
# alternative: minimise byte-block LDS (gap order), tie-break crossings
best2={}
for byte,free in (('0',[f'DDR_DQ{i}' for i in range(1,8)]),('1',[f'DDR_DQ{i}' for i in range(9,16)])):
    fixed=[n for n in U if n.startswith(('DDR_DQS'+byte,'DDR_DM'+byte))]+([f'DDR_DQ0'] if byte=='0' else ['DDR_DQ8'])
    nets=free+fixed; spots=[D[n] for n in free]; res=[]
    for perm in itertools.permutations(range(7)):
        Dm=dict(D)
        for i,n in enumerate(free): Dm[n]=spots[perm[i]]
        cr,l=metrics(Dm,nets); res.append((l,cr,perm))
    res.sort(); l,cr,perm=res[0]
    best2[byte]={free[i]:free[perm[i]] for i in range(7)}
    print('LDS-opt byte',byte,'LDS',l,'within crossings',cr)
Dm=dict(D)
for byte,m in best2.items():
    for soc,dram in m.items(): Dm[soc]=D[dram]
print('LDS-opt BYTES',metrics(Dm,bytes_),'ALL',metrics(Dm,allnets))
json.dump(best2,open('/tmp/rs/swz2.json','w'),indent=1)
