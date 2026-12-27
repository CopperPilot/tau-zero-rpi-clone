import pcbnew,sys,json
src,dst,asgf=sys.argv[1:4]
asg=json.load(open(asgf))            # signal -> U1 ball
b=pcbnew.LoadBoard(src); um=lambda v:v/1e6
u=b.FindFootprintByReference('U1'); pads={p.GetNumber():p for p in u.Pads()}
newnet={ball:sig for sig,ball in asg.items()}
moved=0
for ball,sig in newnet.items():
    pd=pads[ball]; old=pd.GetNetname(); net=b.FindNet(sig)
    pp=pd.GetPosition()
    # escape copper: tracks touching the ball and vias at their far ends (same old net)
    tr=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK' and t.GetNetname()==old and (t.GetStart()==pp or t.GetEnd()==pp)]
    ends=set()
    for t in tr:
        for p in (t.GetStart(),t.GetEnd()):
            if p!=pp: ends.add((p.x,p.y))
    vs=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()==old and ((t.GetPosition().x,t.GetPosition().y) in ends or t.GetPosition()==pp)]
    others=[t for t in b.GetTracks() if t.GetNetname()==old and t not in tr and t not in vs]
    if others: print('WARN',ball,old,'has more copper',len(others))
    pd.SetNet(net)
    for t in tr+vs: t.SetNet(net)
    moved+=1
b.Save(dst); print('reassigned',moved)
