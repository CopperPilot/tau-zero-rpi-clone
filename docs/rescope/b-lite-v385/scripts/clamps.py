import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);mm=pcbnew.ToMM;F=pcbnew.FromMM
DY=F(0.6); refs=['ED20','ED21','ED26','ED27','ED24','ED25']
old=[]
for r in refs:
  fp=b.FindFootprintByReference(r)
  for p in fp.Pads(): old.append((p.GetPosition().x,p.GetPosition().y,p.GetNetname()))
  fp.Move(pcbnew.VECTOR2I(0,DY))
n=0
for t in b.GetTracks():
  if t.Type()==pcbnew.PCB_VIA_T: continue
  for get,set_ in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
    q=get()
    for x,y,net in old:
      if net==t.GetNetname() and abs(q.x-x)<F(0.02) and abs(q.y-y)<F(0.02):
        set_(pcbnew.VECTOR2I(q.x,q.y+DY)); n+=1
print('endpoints moved',n)
b.Save(sys.argv[1])
