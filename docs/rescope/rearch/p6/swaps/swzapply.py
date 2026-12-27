import pcbnew,json,sys
src,dst,mp=sys.argv[1],sys.argv[2],json.load(open(sys.argv[3]))
b=pcbnew.LoadBoard(src); um=lambda v:v/1e6
m={}
for byte in mp.values():
    for soc,dram in byte.items(): m[dram]=soc   # pad currently on net 'dram' gets net 'soc'
nets={n:b.FindNet(n) for n in set(m)|set(m.values())}
ud=b.FindFootprintByReference('UD1'); bb=ud.GetBoundingBox(False); bb.Inflate(pcbnew.FromMM(1.0))
cnt=0
newnet=[]
for p in ud.Pads():
    n=p.GetNetname()
    if n in m: newnet.append((p,nets[m[n]]))
for p,nn in newnet: p.SetNet(nn); cnt+=1
# fan-out copper of those pads (inside the UD1 box) follows its pad
moved=0
for t in list(b.GetTracks()):
    n=t.GetNetname()
    if n in m:
        pts=[t.GetPosition()] if t.GetClass()=='PCB_VIA' else [t.GetStart(),t.GetEnd()]
        if all(bb.Contains(q) for q in pts): t.SetNet(nets[m[n]]); moved+=1
print('pads',cnt,'copper',moved)
b.Save(dst)
