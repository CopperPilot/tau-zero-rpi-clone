import pcbnew,sys,collections
mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1])
R=collections.defaultdict(list)
for f in b.GetFootprints():
  for p in f.Pads():
    if p.GetNetname(): R[p.GetNetname()].append((f.GetReference()+('b' if f.IsFlipped() else ''),p.GetNumber()))
for n,v in sorted(R.items()):
  if n=='GND' or n.startswith('+') or n.startswith('unconn'): continue
  print(n.split('/')[-1],' '.join(sorted({a+'.'+c for a,c in v})))
print('PARTS')
for f in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
  c=f.GetCourtyard(f.GetLayer()).BBox();p=f.GetPosition()
  print(f.GetReference(),f.GetValue()[:14],'B' if f.IsFlipped() else 'F',round(mm(p.x),2),round(mm(p.y),2),round(mm(c.GetWidth()),2),round(mm(c.GetHeight()),2),','.join(sorted({q.GetNetname().split('/')[-1] for q in f.Pads() if q.GetNetname()}))[:70])
