import pcbnew,sys,math
P=sys.argv[1]; b=pcbnew.LoadBoard(P); tm=pcbnew.ToMM; mm=pcbnew.FromMM
V=lambda x,y: pcbnew.VECTOR2I(mm(x),mm(y))
def on(t,x,y,tol=.03):
    ps=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
    return any(math.hypot(tm(p.x)-x,tm(p.y)-y)<tol for p in ps)
rm=0
for t in list(b.GetTracks()):
    n=t.GetNetname()
    if n=='+3V3_VCC_IO' and t.GetLayerName()=='In2.Cu' and any(on(t,*p) for p in ((140.042,94.567),(138.089,96.521),(141.792,94.567))): b.Remove(t); rm+=1
    elif n=='GND' and (on(t,140.15,95.135) or on(t,140.44,94.845)) and (t.Type()==pcbnew.PCB_VIA_T or t.GetLayerName()=='B.Cu'): b.Remove(t); rm+=1
    elif n=='+1V8' and t.GetLayerName()=='In2.Cu' and on(t,145.028,96.615): b.Remove(t); rm+=1
print('removed',rm)
L={'F':pcbnew.F_Cu,'B':pcbnew.B_Cu,'I4':b.GetLayerID('In4.Cu')}
def trk(net,pts,lay,w=.1):
    ni=b.FindNet(net)
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(mm(w)); t.SetLayer(L[lay]); t.SetNet(ni); b.Add(t)
def via(net,x,y):
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(mm(.3)); v.SetDrill(mm(.15)); v.SetNet(b.FindNet(net)); b.Add(v)
DM,DP='USB1_DM','USB1_DP'
# DM north escapes
trk(DM,[(139.34,95.5),(139.34,95.10)],'F'); via(DM,139.34,95.10)
trk(DM,[(140.34,95.5),(140.74,95.10)],'F'); via(DM,140.74,95.10)
trk(DM,[(139.34,95.10),(139.34,94.75),(140.74,94.75),(140.74,95.10)],'I4')
# ED12 DM row and east exit on B.Cu
trk(DM,[(138.785,96.65),(140.395,96.65),(144.40,96.65),(144.65,96.40),(144.75,96.40)],'B'); via(DM,144.75,96.40)
# DP north escapes
trk(DP,[(138.84,95.5),(138.84,95.25)],'F'); via(DP,138.84,95.25); trk(DP,[(138.84,95.25),(138.84,95.65)],'B')
trk(DP,[(139.84,95.5),(139.84,95.20)],'F'); via(DP,139.84,95.20); trk(DP,[(139.84,95.20),(140.14,95.50),(140.14,95.65)],'B')
b.Save(P); print('placed')
