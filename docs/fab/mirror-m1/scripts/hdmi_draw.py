"""hdmi_draw.py IN OUT : four TMDS pairs, B.Cu verticals from the SoC under HDMI1, one via pair each, F.Cu horizontals back down into the pads."""
import pcbnew,sys,math
mm=pcbnew.ToMM;V=lambda x,y:pcbnew.VECTOR2I(pcbnew.FromMM(float(x)),pcbnew.FromMM(float(y)))
b=pcbnew.LoadBoard(sys.argv[1]);U=b.FindFootprintByReference('U1');H=b.FindFootprintByReference('HDMI1')
def pad(f,n): return [(mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()) for p in f.Pads() if p.GetNetname().split('/')[-1]==n][0]
W=.12;PB=.34;PF=.27;VO=.36
L={}
def trk(net,pts,lay,w=W):
  n=0
  for a,c in zip(pts,pts[1:]):
    if math.dist(a,c)<.002: continue
    t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(pcbnew.FromMM(w));t.SetLayer(lay);t.SetNet(net);b.Add(t);n+=math.dist(a,c)
  return n
def via(net,x,y,d=.3,h=.15):
  v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetWidth(pcbnew.FromMM(d));v.SetDrill(pcbnew.FromMM(h));v.SetViaType(pcbnew.VIATYPE_THROUGH);v.SetNet(net);b.Add(v)
YS=98.27
#        xN on B, level, side (+1 = turns east), centre of F vertical, extra length dN,dP
P={'HTXC':(160.52,92.20,+1,164.10),'HTX2':(163.08,93.10,-1,160.665),'HTX0':(161.20,93.95,+1,162.90),'HTX1':(162.05,95.05,-1,161.70)}
def cham(pts,c=.07):   # 45 degree corners on the loops
  o=[pts[0]]
  for a,p,q in zip(pts,pts[1:],pts[2:]):
    u=(a[0]-p[0],a[1]-p[1]);v=(q[0]-p[0],q[1]-p[1]);lu,lv=math.hypot(*u),math.hypot(*v)
    if lu<.01 or lv<.01: continue
    if abs(u[0]*v[0]+u[1]*v[1])<1e-6: 
      k=min(c,lu/2,lv/2);o+=[(p[0]+u[0]/lu*k,p[1]+u[1]/lu*k),(p[0]+v[0]/lv*k,p[1]+v[1]/lv*k)]
    else: o.append(p)
  return o+[pts[-1]]
FB={'HTX0_P':[(161.75,94.22),(162.02,94.49),(162.10,94.49),(162.37,94.22)]}   # F.Cu bump
M=eval(sys.argv[3]) if len(sys.argv)>3 else {'HTX1_N':[(97.40,-.285,4,.24)],'HTX2_N':[(94.60,-1.05,1,.30)],'HTXC_P':[(93.25,.22,1,.3)]}
for k,(xn,yl,sd,xc) in P.items():
  for pol in 'NP':
    n=k+'_'+pol;bx,by,net=pad(U,n);cx,cy,_=pad(H,n);xb=xn+(PB if pol=='P' else 0)
    ch=bx if pol=='N' else bx+.325
    pts=[(bx,by)]
    if pol=='P': pts+=[(ch,by-.325)]
    d=xb-ch;ys=YS
    pts+=[(ch,ys),(xb,ys-abs(d))]
    outer=(pol=='N')==(sd>0); yv=yl if outer else yl+VO; yh=yl if outer else yl+PF
    for y0,amp,n0,gap in M.get(n,[]):   # n0 square loops of signed amplitude amp starting at y0, going north
      y=y0
      for _ in range(n0):
        pts+=[(xb,y),(xb+amp,y-.0),(xb+amp,y-gap),(xb,y-gap)];y-=2*gap
    pts+=[(xb,yv)]
    l=trk(net,cham(pts,.04 if k=='HTX1' else .07),pcbnew.B_Cu);via(net,xb,yv)
    xv=xc+(PF/2 if pol=='N' else -PF/2); c=.30 if outer else .30-PF*(2-math.sqrt(2))/1.0*0+0
    c0=.21 if k=='HTX1' else .45;c=c0 if outer else c0-PF*.586
    f=[(xb,yv)]
    if not outer: f+=[(xb,yv-.02),(xb+sd*(VO-PF-.02),yh)]
    f+=[*FB.get(n,[]),(xv-sd*c,yh),(xv,yh+c)]
    yj={'HTX2_P':95.70,'HTX2_N':95.88}.get(n,95.85)
    f+=[(xv,yj),(cx,yj+abs(cx-xv)),(cx,96.35)]
    l+=trk(net,f,pcbnew.F_Cu);L[n]=l
for k in P: print(k,'N %.3f P %.3f skew N-P %.3f'%(L[k+'_N'],L[k+'_P'],L[k+'_N']-L[k+'_P']))
g=b.FindNet('GND')
for x,y in [(160.2,92.6),(161.35,92.95),(163.55,93.45),(160.95,94.5),(163.4,94.4),(162.8,95.35),(161.7,94.75)][:0]: via(g,x,y)
b.Save(sys.argv[2])
