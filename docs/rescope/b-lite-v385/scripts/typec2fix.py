import pcbnew,sys,math
P=sys.argv[1]; b=pcbnew.LoadBoard(P); tm=pcbnew.ToMM; mm=pcbnew.FromMM
V=lambda x,y: pcbnew.VECTOR2I(mm(x),mm(y))
def on(t,x,y,tol=.03):
    ps=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
    return any(math.hypot(tm(p.x)-x,tm(p.y)-y)<tol for p in ps)
for t in list(b.GetTracks()):
    n=t.GetNetname()
    if n=='+1V8' and (on(t,145.04,96.04) or (t.GetLayerName()=='In2.Cu' and on(t,145.12,96.52,0.6))): b.Remove(t); print('rm +1V8',t.GetLayerName())
    elif n=='GND' and on(t,144.19,97.87): b.Remove(t); print('rm GND tap')
    elif n=='USB1_DM' and on(t,144.75,96.40):
        if t.Type()==pcbnew.PCB_VIA_T: t.SetPosition(V(144.75,96.35))
        else:
            for g,s in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                if math.hypot(tm(g().x)-144.75,tm(g().y)-96.40)<.03: s(V(144.75,96.35))
                if math.hypot(tm(g().x)-144.65,tm(g().y)-96.40)<.03: s(V(144.70,96.35))
        print('moved V3 part')
    elif n=='USB1_DM' and t.Type()==pcbnew.PCB_TRACE_T and on(t,144.40,96.65):
        for g,s in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
            if math.hypot(tm(g().x)-144.40,tm(g().y)-96.65)<.03: s(V(144.40,96.65))
b.Save(P)
