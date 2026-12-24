import pcbnew,sys,math
P=sys.argv[1]; b=pcbnew.LoadBoard(P); tm=pcbnew.ToMM; mm=pcbnew.FromMM
V=lambda x,y: pcbnew.VECTOR2I(mm(x),mm(y))
near=lambda p,x,y,t=0.04: math.hypot(tm(p.x)-x,tm(p.y)-y)<t
u=b.FindFootprintByReference('U1'); ball={p.GetNumber():p for p in u.Pads()}
def kill(net,x,y):
    n=0
    for t in list(b.GetTracks()):
        if t.GetNetname()!=net: continue
        ps=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
        if any(near(p,x,y) for p in ps): b.Remove(t); n+=1
    print('killed',net,x,y,n)
def add(net,at,bn):
    ni=b.FindNet(net); v=pcbnew.PCB_VIA(b); v.SetPosition(V(*at)); v.SetWidth(mm(.3)); v.SetDrill(mm(.15)); v.SetNet(ni); b.Add(v)
    t=pcbnew.PCB_TRACK(b); t.SetStart(ball[bn].GetPosition()); t.SetEnd(V(*at)); t.SetWidth(mm(.1)); t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); b.Add(t); print('added',net,at)
kill('USB2_DM',143.054,98.796)
kill('GND',144.33,99.418)
for net,at,bn in (('USB1_DM',(144.354,99.446),'M19'),('USB1_DP',(145.004,98.146),'M20'),('USB3_DP',(144.354,98.146),'L20')):
    if not any(t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()==net and near(t.GetPosition(),*at) for t in b.GetTracks()): add(net,at,bn)
b.Save(P)
