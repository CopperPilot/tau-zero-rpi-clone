import json,itertools,random,math,sys
d=json.load(open('/tmp/rs/p6w2.json'))
u={};v={}
for r,num,x,y,sx,sy,n,side in d['pads']:
    if n.startswith('DDR'):
        if r=='U1': u.setdefault(n,(num,x,y))
        if r=='UD1': v.setdefault(n,(x,y))
MOV=['DDR_A%d'%i for i in range(16)]+['DDR_BA1','DDR_BA2','DDR_RAS_N','DDR_CAS_N','DDR_WE_N']
FIX=['DDR_BA0','DDR_CS_N','DDR_ODT','DDR_CKE','DDR_CK_P','DDR_CK_N','DDR_RST_N']
balls={n:u[n] for n in MOV}             # current ball of each movable signal
B=list(balls.values())                 # 21 balls (num,x,y)
def cross(a,b,c,dd):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b,c)*o(a,b,dd)<0 and o(c,dd,a)*o(c,dd,b)<0
fixed=[((u[n][1],u[n][2]),v[n]) for n in FIX]
def cost(asg):  # asg: signal -> ball tuple
    segs=[((asg[n][1],asg[n][2]),v[n]) for n in MOV]
    c=0
    for i in range(len(segs)):
        for j in range(i+1,len(segs)):
            c+=cross(*segs[i],*segs[j])
        for f in fixed: c+=cross(*segs[i],*f)
    L=sum(math.dist(s[0],s[1]) for s in segs)
    return c+0.02*L, c, L
cur0=cost(balls); print('current crossings',cur0[1],'len',round(cur0[2],1))
best=None
for seed in range(12):
    random.seed(seed); sig=MOV[:]; bl=B[:]; random.shuffle(bl); asg=dict(zip(sig,bl)); cc=cost(asg)[0]; T=2
    for it in range(30000):
        a,b=random.sample(MOV,2); asg[a],asg[b]=asg[b],asg[a]; nc=cost(asg)[0]
        if nc<=cc or random.random()<math.exp((cc-nc)/T): cc=nc
        else: asg[a],asg[b]=asg[b],asg[a]
        T=max(0.02,T*0.9997)
    r=cost(asg)
    if best is None or r[0]<best[0][0]: best=(r,dict(asg))
r,asg=best; print('best crossings',r[1],'len',round(r[2],1))
json.dump({n:asg[n][0] for n in MOV},open('/tmp/rs/remap6/assign.json','w'),indent=1)
for n in MOV: print(f'{n:10s} {balls[n][0]:4s} -> {asg[n][0]}')
