"""capacity.py m|d [--w 0.1] [--in4] [--in1] [--drop REGEX] [--sol FILE] [--cell 1.0]
Routing capacity of a base board, from the router's own input file (cap/<m|d>.in): the fixed copper with its clearances.
1. straight and ring cuts: tracks that fit against nets that must cross and tracks of a solution;  2. global bound (see bound())."""
import re,sys,math,argparse,collections,json
import numpy as np
D='/media/NG/tau-fab/release-work/cap/';LN=['F','In2','In3','In4','B'];CL,RV,RH,HC=.09,.15,.075,.2
class In:
    def __init__(s,f,w=.1,extra=()):
        L=open(f).read().split('\n');s.box=list(map(float,L[0].split()))[:4];s.lc=list(map(float,L[1].split()));no=int(L[3]);s.w=w;s.R=w/2;s.p=w+CL
        s.name=dict((int(l.split(' ',1)[0]),l.split(' ',1)[1].strip()) for l in open(f.replace('.in','.names')) if l.strip())
        O=[];
        for l in L[4:4+no]:
            q=l.split();O.append([float(v) for v in q])
        s.O=np.array(O+[list(e) for e in extra]);p=4+no;s.nets=[]
        for _ in range(int(L[p])):
            p+=1;h=L[p].split();C=[]
            for _ in range(int(h[4])):
                p+=1;q=L[p].split();C.append([(float(q[i]),float(q[i+1]),int(q[i+2])) for i in range(1,len(q),3)])
            s.nets.append((int(h[0]),int(h[2]),C,int(h[5])))
        o=s.O;k=o[:,8];s.T=o[(k<=2)];s.V=o[(k<=1)|(k==6)]
    def blocked(s,P,l,via=False,own=0):
        """P: n x 2 points; True where a track centre on layer l (or a via centre) breaks a clearance"""
        o=s.V if via else s.T[(s.T[:,4].astype(int)>>l&1)==1]
        x0,y0=P.min(0)-1.2;x1,y1=P.max(0)+1.2
        m=(np.maximum(o[:,0],o[:,2])+o[:,5]>x0)&(np.minimum(o[:,0],o[:,2])-o[:,5]<x1)&(np.maximum(o[:,1],o[:,3])+o[:,5]>y0)&(np.minimum(o[:,1],o[:,3])-o[:,5]<y1);o=o[m]
        if own:o=o[o[:,7]!=own]
        B=np.zeros(len(P),bool)
        for a,b,c,d,lb,r,cl,n,k in o:
            R=r+cl+s.R if not via else (r if k==6 else r+max(cl+RV,0 if k==1 else HC+RH))
            dx,dy=c-a,d-b;L=dx*dx+dy*dy;X=P[:,0]-a;Y=P[:,1]-b
            t=np.clip((X*dx+Y*dy)/L,0,1) if L>0 else 0
            B|=(X-t*dx)**2+(Y-t*dy)**2<(R-1e-6)**2
        return B
    def line(s,a,b,l,st=.01):
        """free intervals of the centre line of a track across a-b on layer l: list of lengths"""
        n=max(2,int(math.dist(a,b)/st)+1);t=np.linspace(0,1,n)[:,None];P=np.array(a)*(1-t)+np.array(b)*t;f=~s.blocked(P,l);r=[];c=0
        for i,v in enumerate(f):
            if v:c+=1
            elif c:r.append((i-c,i-1));c=0
        if c:r.append((n-c,n-1))
        return r,P
    def fit(s,a,b,l):
        r,_=s.line(a,b,l);return sum(int((j-i)*.01/s.p+1e-6)+1 for i,j in r),sum((j-i)*.01 for i,j in r)
def sides(P):  # rectangle -> four sides
    x0,y0,x1,y1=P;return dict(N=((x0,y0),(x1,y0)),E=((x1,y0),(x1,y1)),S=((x1,y1),(x0,y1)),W=((x0,y1),(x0,y0)))
def inside(p,r):return r[0]<p[0]<r[2] and r[1]<p[1]<r[3]
def clip(a,b,box):
    f=lambda p:(min(max(p[0],box[0]+.35),box[2]-.35),min(max(p[1],box[1]+.35),box[3]-.35));return f(a),f(b)
def sol(f):
    P=collections.defaultdict(list);ok={};n=0
    for l in open(f):
        q=l.split()
        if l.startswith('NET'):n=int(q[1])//1000;ok[n]=ok.get(n,1) and int(q[2])
        elif l.startswith('P'):P[n].append(np.array(list(map(float,q[2:]))).reshape(-1,3))
    return P,ok
def cross(P,r,open_=None):
    """crossings of the ring r per side and layer in a solution"""
    c=collections.Counter()
    for n,ps in P.items():
        for p in ps:
            I=(p[:,0]>r[0])&(p[:,0]<r[2])&(p[:,1]>r[1])&(p[:,1]<r[3])
            for i in np.nonzero(I[1:]!=I[:-1])[0]:
                o=p[i] if not I[i] else p[i+1];s='W' if o[0]<=r[0] else 'E' if o[0]>=r[2] else 'N' if o[1]<=r[1] else 'S';c[s,int(p[i][2])]+=1
    return c
def demand(B,r):
    """nets with separate pieces inside and outside r; side = where the shortest straight join crosses"""
    c=collections.defaultdict(list)
    for n,m,C,pl in B.nets:
        i=[k for k in C if all(inside(p,r) for p in k)];o=[k for k in C if not any(inside(p,r) for p in k)];t=len(C)-len(i)-len(o)
        if not i or not o or t and False:continue
        a,b=min(((p,q) for k in i for p in k[::max(1,len(k)//25)] for z in o for q in z[::max(1,len(z)//25)]),key=lambda v:math.dist(v[0][:2],v[1][:2]))
        best=None
        for s,(u,v) in sides(r).items():
            d=(b[0]-a[0],b[1]-a[1]);e=(v[0]-u[0],v[1]-u[1]);q=d[0]*e[1]-d[1]*e[0]
            if abs(q)<1e-9:continue
            w=(u[0]-a[0],u[1]-a[1]);t_=(w[0]*e[1]-w[1]*e[0])/q;z=(w[0]*d[1]-w[1]*d[0])/q
            if 0<=t_<=1 and -1e-6<=z<=1+1e-6:best=s
        c[best].append(B.name[n])
    return c
def ring(B,r,tag,S,ls):
    r=(max(r[0],B.box[0]+.35),max(r[1],B.box[1]+.35),min(r[2],B.box[2]-.35),min(r[3],B.box[3]-.35))
    d=demand(B,r);u=cross(S[0],r) if S else {};tot=[0]*6;out=[]
    for s,(a,b) in sides(r).items():
        edge=(s in'NS' and (a[1]<B.box[1]+.5 or a[1]>B.box[3]-.5)) or (s in'EW' and (a[0]<B.box[0]+.5 or a[0]>B.box[2]-.5))
        f=[0 if edge or l not in ls else B.fit(a,b,l)[0] for l in range(5)];us=[u.get((s,l),0) for l in range(5)]
        out.append((tag,s,round(math.dist(a,b),1),f,len(d.get(s,[])),us));tot=[x+y for x,y in zip(tot,f+[len(d.get(s,[]))])]
    F=[sum(o[3][l] for o in out) for l in range(5)];U=[sum(o[5][l] for o in out) for l in range(5)];out.append((tag,'all',0,F,sum(len(v) for v in d.values()),U));return out
def show(rows):
    for t,s,L,f,d,u in rows:
        c=sum(f);print('| %s | %s | %s | %s | %d | %d | %s | %s | %s |'%(t,s,L or '',' '.join('%s %d'%(LN[l],f[l]) for l in range(5) if f[l] or l in(0,4)),c,d,'%d %%'%(100*d/c) if c else '-',sum(u),'%d %%'%(100*sum(u)/c) if c else '-'))
def bound(B,ls,cell=1.0,rounds=250,quiet=False,wts=None):
    """Lower bound of the utilisation that no routing can avoid (fractional global routing on square cells, dual of the congestion problem).
    Resources: tracks across each cell border per layer, copper area per cell and layer (a via takes its share on every layer). Both are upper estimates of what fits."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    x0,y0,x1,y1=B.box;nx,ny=round((x1-x0)/cell),round((y1-y0)/cell);cx,cy=(x1-x0)/nx,(y1-y0)/ny;NL=len(ls);node=lambda l,j,i:(l*ny+j)*nx+i
    E=[];cap=[]
    for li,l in enumerate(ls):
        for d in(0,1):
            for k in range(1,nx if d==0 else ny):
                a,b=((x0+k*cx,y0),(x0+k*cx,y1)) if d==0 else ((x0,y0+k*cy),(x1,y0+k*cy));r,P=B.line(a,b,l,.02);m=ny if d==0 else nx;c=np.zeros(m);st=math.dist(a,b)/(len(P)-1)
                for i,j in r:
                    q=((j-i)*st/B.p+1)/(j-i+1)
                    for z in range(i,j+1):c[min(m-1,int(z*m/len(P)))]+=q
                for z in range(m):
                    if c[z]>.01:E.append((node(li,z,k-1),node(li,z,k)) if d==0 else (node(li,k-1,z),node(li,k,z)));cap.append(c[z])
    ne=len(E);g=.05;X=np.arange(x0+g/2,x1,g);Y=np.arange(y0+g/2,y1,g);XX,YY=np.meshgrid(X,Y);P=np.stack([XX.ravel(),YY.ravel()],1);ci=np.minimum(nx-1,((XX-x0)/cx).astype(int));cj=np.minimum(ny-1,((YY-y0)/cy).astype(int))
    from scipy.ndimage import distance_transform_edt as edt
    def grid(l,via=False):
        # tiles keep the object filter useful
        F=np.zeros(XX.shape,bool)
        for a in range(0,XX.shape[0],40):
            for b in range(0,XX.shape[1],40):
                s=np.s_[a:a+40,b:b+40];q=np.stack([XX[s].ravel(),YY[s].ravel()],1);F[s]=~B.blocked(q,l,via).reshape(XX[s].shape)
        return F
    A=np.zeros((NL,ny,nx))
    for li,l in enumerate(ls):
        F=grid(l);G=edt(~F)*g<=B.p/2+g/2;np.add.at(A[li],(cj[G],ci[G]),g*g)
    F=grid(0,True);VS=np.zeros((ny,nx));np.add.at(VS,(cj[F],ci[F]),g*g)
    # vias: nothing legal in the cell -> no via
    VE=[(node(a,j,i),node(b,j,i),j,i) for j in range(ny) for i in range(nx) if VS[j,i]>0 for a in range(NL) for b in range(a+1,NL)]
    # a pad blocks its own surroundings only for other nets: room for one track of its own at every terminal
    eix={e:i for i,e in enumerate(E)}
    for n,m,C,pl in B.nets:
        for e in {(ls.index(l),min(ny-1,max(0,int((py-y0)/cy))),min(nx-1,max(0,int((px-x0)/cx)))) for k in C for px,py,l in k if l in ls}:
            A[e]+=.3;a=node(*e)
            for b_ in(a-1,a+1,a-nx,a+nx):
                q=(min(a,b_),max(a,b_))
                if q in eix:cap[eix[q]]+=1
    nN=NL*ny*nx;ac=A.ravel();res=np.concatenate([np.array(cap),np.maximum(ac,1e-3)]);y=1/res
    eu=np.array([e[0] for e in E]);ev=np.array([e[1] for e in E]);ln=np.where(ev-eu==1,cx,cy)*B.p/2;vu=np.array([v[0] for v in VE]);vv=np.array([v[1] for v in VE]);vc=np.array([v[2]*nx+v[3] for v in VE]);VA=.156
    T=[]
    for n,m,C,pl in B.nets:
        K=[]
        for k in C:
            s=set()
            for px,py,l in k:
                if l in ls:s.add(node(ls.index(l),min(ny-1,max(0,int((py-y0)/cy))),min(nx-1,max(0,int((px-x0)/cx)))))
            K.append(sorted(s))
        T.append((n,K))
    use=np.zeros(len(res));best=0;bestw=None;eps=.12
    for it in range(rounds):
        w1=y[:ne]+(y[ne+eu]+y[ne+ev])*ln;va=y[ne:].reshape(NL,-1).sum(0)*VA;w2=va[vc]
        G=csr_matrix((np.concatenate([w1,w2,w1,w2]),(np.concatenate([eu,vu,ev,vv]),np.concatenate([ev,vv,eu,vu]))),shape=(nN,nN));tot=0;u=np.zeros(len(res));per={}
        ek={};
        if it==0:EI={(a,b):i for i,(a,b) in enumerate(E)};EI.update({(b,a):i for i,(a,b) in enumerate(E)})
        for n,K in T:
            if len(K)<2:continue
            tree=list(K[0]);left=list(range(1,len(K)));far=0
            while left:
                d,pr,_=dijkstra(G,indices=tree,min_only=True,return_predecessors=True)
                q=[min((d[s],s) for s in K[k]) if K[k] else (math.inf,-1) for k in left]
                if len(tree)==len(K[0]) or far==0:far=max([v[0] for v in q if v[0]<math.inf] or [0])
                b=min(range(len(left)),key=lambda i:q[i][0])
                if q[b][0]==math.inf:left.pop(b);continue
                s=q[b][1]
                while pr[s]>=0 and d[s]>0:
                    a=pr[s];tree.append(s);e=EI.get((a,s))
                    if e is not None:u[e]+=1;u[ne+a]+=ln[e];u[ne+s]+=ln[e]
                    else:
                        c=s%(nx*ny)
                        for l in range(NL):u[ne+l*nx*ny+c]+=VA
                    s=a
                tree+=K[left[b]];left.pop(b)
            tot+=far;per[n]=far
        lam=tot/float((y*res).sum())
        if lam>best:best=lam;bestw=(y.copy(),per)
        use=use*(1-2/(it+2))+u*2/(it+2);rel=use/res;y=np.exp(min(25,8+it/8)*(rel/rel.max()-1))/res
    lamU=(use/res).max()
    y,per=bestw;s=y*res;o=np.argsort(-s)[:12];hot=[]
    for z in o:
        if z<ne:
            a=E[z][0];l,j,i=a//(nx*ny),a%(nx*ny)//nx,a%nx;hot.append(('%s border'%LN[ls[l]],round(x0+(i+.5)*cx,1),round(y0+(j+.5)*cy,1),round(float(res[z]),1),round(float(s[z]/s.sum()),3)))
        else:
            z-=ne;hot.append(('%s cell'%LN[ls[z//(nx*ny)]],round(x0+(z%nx+.5)*cx,1),round(y0+(z%(nx*ny)//nx+.5)*cy,1),round(float(res[ne+z]),2),round(float(s[ne+z]/s.sum()),3)))
    return best,lamU,hot,use,dict(area=A,res=res,ne=ne,ny=ny,nx=nx)
