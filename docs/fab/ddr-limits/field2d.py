"""field2d.py: 2-D quasi-static finite-volume solver for one or two microstrips / offset striplines.
Returns Z0, Zdiff, eps_eff and saturated backward crosstalk Kb. Numbers are nominal copper, rectangular section."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
C0=299792458.; E0=8.8541878e-12
def axis(marks,fine,far,growth=1.15):
    m=sorted(set(marks)); out=[m[0]]
    for a,b in zip(m,m[1:]):
        n=max(2,int(round((b-a)/fine))); n=min(n,400); out+=list(np.linspace(a,b,n+1)[1:])
    return np.array(out)
def grow(lo,hi,fine,g=1.12):
    x=[lo]; s=fine
    while x[-1]<hi: x.append(x[-1]+s); s*=g
    x[-1]=hi; return x
def solve(w,h,t,er,s=None,mask=(0.012,3.8),h2=None,er2=None,f=0.004):
    """w width, h dielectric to lower plane, t copper, s edge gap of a pair (None = single). h2 -> plane above (stripline)."""
    lines=[(0,w)] if s is None else [(-s/2-w,-s/2),(s/2,s/2+w)]
    xs=[v for l in lines for v in l]; far=12*max(h,0.1)
    core=axis([min(xs)-3*f]+xs+[max(xs)+3*f],f,far)
    X=np.array([-v for v in grow(-core[0],-core[0]+far,f)][::-1][:-1]+list(core)+grow(core[-1],core[-1]+far,f)[1:])
    if h2 is None:
        m=mask[0]; Y=list(axis([0,h,h+t,h+t+m] if m else [0,h,h+t],f,0)); Y=np.array(Y+grow(Y[-1],Y[-1]+far,f)[1:])
    else: Y=axis([0,h,h+t,h+t+h2],f,0)
    xc,yc=(X[1:]+X[:-1])/2,(Y[1:]+Y[:-1])/2; XX,YY=np.meshgrid(xc,yc)
    eps=np.ones_like(XX)
    if h2 is None:
        eps[YY<h]=er
        if mask[0]:
            eps[(YY>h)&(YY<h+mask[0])]=mask[1]
            for a,b in lines: eps[(YY>h)&(YY<h+t+mask[0])&(XX>a-mask[0])&(XX<b+mask[0])]=mask[1]
    else: eps[:]=er; eps[YY>h+t]=er2 or er
    nx,ny=len(X),len(Y); idx=lambda j,i:j*nx+i
    V=-np.ones((ny,nx)); V[0,:]=0
    if h2 is not None: V[-1,:]=0
    cond=np.full((ny,nx),-1)
    for k,(a,b) in enumerate(lines): cond[np.ix_((Y>=h-1e-9)&(Y<=h+t+1e-9),(X>=a-1e-9)&(X<=b+1e-9))]=k
    dx,dy=np.diff(X),np.diff(Y)
    def caps(e):
        r,c,d=[],[],[]
        # horizontal links
        g=np.zeros((ny,nx-1)); g[:-1]+=e*dy[:,None]/2; g[1:]+=e*dy[:,None]/2; g/=dx
        a=np.arange(ny)[:,None]*nx+np.arange(nx-1); r+=[a.ravel()];c+=[(a+1).ravel()];d+=[g.ravel()]
        g=np.zeros((ny-1,nx)); g[:,:-1]+=e*dx/2; g[:,1:]+=e*dx/2; g/=dy[:,None]
        a=np.arange(ny-1)[:,None]*nx+np.arange(nx); r+=[a.ravel()];c+=[(a+nx).ravel()];d+=[g.ravel()]
        r,c,d=map(np.concatenate,(r,c,d)); n=nx*ny
        W=sp.coo_matrix((d,(r,c)),(n,n)); W=(W+W.T).tocsr(); L=sp.diags(np.asarray(W.sum(1)).ravel())-W
        fixed=((V.ravel()==0)|(cond.ravel()>=0)); free=~fixed; lu=sl.splu(L[free][:,free].tocsc()); K=len(lines); C=np.zeros((K,K))
        for k in range(K):
            v=np.where(cond.ravel()==k,1.,0.); v[free]=lu.solve(-(L[free][:,fixed]@v[fixed])); q=L@v
            for m in range(K): C[m,k]=q[cond.ravel()==m].sum()
        return C*E0
    C,Ca=caps(eps),caps(np.ones_like(eps)); Lm=np.linalg.inv(Ca)/C0**2
    if len(lines)==1:
        return dict(z0=float(np.sqrt(Lm[0,0]/C[0,0])),eeff=float(C[0,0]/Ca[0,0]))
    zo=np.sqrt((Lm[0,0]-Lm[0,1])/(C[0,0]-C[0,1])); ze=np.sqrt((Lm[0,0]+Lm[0,1])/(C[0,0]+C[0,1]))
    # saturated near-end coefficient and forward coefficient (s/m)
    Kb=.25*(-C[0,1]/C[0,0]+Lm[0,1]/Lm[0,0]); eo=(C[0,0]-C[0,1])/(Ca[0,0]-Ca[0,1]); ee=(C[0,0]+C[0,1])/(Ca[0,0]+Ca[0,1])
    return dict(zdiff=float(2*zo),z0=float(np.sqrt(zo*ze)),kb=float(Kb),dtd_ps_mm=float((np.sqrt(ee)-np.sqrt(eo))/C0*1e9))
if __name__=="__main__":
    ipc=lambda w,h,t,er:87/np.sqrt(er+1.41)*np.log(5.98*h/(.8*w+t))
    print('check: w/h=1,t~0,no mask,er 4.2 (Hammerstad 72.7):',solve(.1,.1,.002,4.2,mask=(0,1),f=.002))
    print('A microstrip JLC 3313 h.0994 t.035 er4.1')
    for w in(.0975,.1,.105,.11,.12,.125,.13,.14,.15,.155): print(w,'IPC %.1f'%ipc(w,.0994,.035,4.1),'FV bare %.1f'%solve(w,.0994,.035,4.1,mask=(0,1))['z0'],'FV masked %.1f'%solve(w,.0994,.035,4.1)['z0'])
    print('REF as built h.077 t.035')
    for er in(3.9,4.2,4.5): print(er,'IPC %.1f'%ipc(.0975,.077,.035,er),'FV masked %.1f'%solve(.0975,.077,.035,er)['z0'])
    print('REF KiCad file h.08 t.018 er4.5: IPC %.1f'%ipc(.0975,.08,.018,4.5),'FV %.1f'%solve(.0975,.08,.018,4.5)['z0'])
    print('coupling, equal pitch'); 
    for p in(.1975,.21,.25,.2925,.3,.35): print(p,'A',{k:round(v,3) for k,v in solve(.0975,.0994,.035,4.1,s=p-.0975).items()},'REF',{k:round(v,3) for k,v in solve(.0975,.077,.035,4.2,s=p-.0975).items()})
    print('In2 stripline (1.088 to In3, .55 to In1)')
    for w,s in((.09,.192),(.1,.192),(.11,.182),(.1,.2),(.12,.15),(.11,.15)): print(w,s,solve(w,.1088,.0152,4.16,s=s,h2=.55,er2=4.6))
    for w in(.09,.1,.11,.12,.13): print('In2 SE',w,solve(w,.1088,.0152,4.16,h2=.55,er2=4.6))
    print('mesh check (0.0975 masked) f=4um/2um:',solve(.0975,.0994,.035,4.1,f=.004)['z0'],solve(.0975,.0994,.035,4.1,f=.002)['z0'])
    print('In2 pair mesh 4/2um',solve(.09,.1088,.0152,4.16,s=.192,h2=.55,er2=4.6,f=.004)['zdiff'],solve(.09,.1088,.0152,4.16,s=.192,h2=.55,er2=4.6,f=.002)['zdiff'])
    b,wc=.4,.2; k=1/np.cosh(np.pi*wc/2/b); from scipy.special import ellipk
    print('stripline check b.4 w.2 t~0 er1: exact (Cohn) %.2f'%(30*np.pi*ellipk(k*k)/ellipk(1-k*k)),'FV',solve(wc,.199,.002,1.0,h2=.199,f=.002)['z0'])
    print('USB In2 pairs',[(w,s,round(solve(w,.1088,.0152,4.16,s=s,h2=.55,er2=4.6)['zdiff'],1)) for w,s in((.1,.118),(.115,.145),(.1,.249))])
