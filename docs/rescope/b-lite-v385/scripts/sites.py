import pcbnew,sys,math
P=sys.argv[1]; b=pcbnew.LoadBoard(P); tm=pcbnew.ToMM; mm=pcbnew.FromMM
V=lambda x,y: pcbnew.VECTOR2I(mm(x),mm(y))
u=b.FindFootprintByReference('U1'); ball={p.GetNumber():p for p in u.Pads()}
def near(p,x,y,t=0.02): return math.hypot(tm(p.x)-x,tm(p.y)-y)<t
def move(net,old,new,ballname):
    v=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()==net and near(t.GetPosition(),*old)]
    assert len(v)==1,(net,old,len(v)); v[0].SetPosition(V(*new))
    bc=ball[ballname].GetPosition(); n=0
    for t in list(b.GetTracks()):
        if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()==net:
            for g,s in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                if near(g(),*old): s(V(*new)); n+=1
    print('moved',net,old,'->',new,'stub ends',n)
def add(net,at,ballname):
    bc=ball[ballname].GetPosition(); ni=b.FindNet(net)
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(*at)); v.SetWidth(mm(0.3)); v.SetDrill(mm(0.15)); v.SetNet(ni); b.Add(v)
    t=pcbnew.PCB_TRACK(b); t.SetStart(bc); t.SetEnd(V(*at)); t.SetWidth(mm(0.1)); t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); b.Add(t)
    print('added',net,at)
move('DDR_ODT',(145.654,98.146),(145.004,98.796),'N20')
move('DDR_BA0',(146.304,98.146),(145.654,98.796),'P20')
move('GND',(146.954,98.146),(146.304,98.146),'R21')
move('GND',(148.357,98.899),(148.904,99.446),'V19')
move('DDR_BA2',(148.254,98.146),(148.254,98.796),'U20')
add('DDR_CS_N',(145.654,98.146),'P21'); add('DDR_A7',(146.954,98.146),'T21'); add('DDR_RST_N',(148.254,98.146),'U21')
b.Save(P)
