import pcbnew,sys,collections
mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1])
print('== rule areas / zones')
for z in b.Zones():
  bb=z.GetBoundingBox(); print(z.GetZoneName(),z.GetNetname(),'RA' if z.GetIsRuleArea() else '', [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], [round(mm(v),2) for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())], 'pr',z.GetAssignedPriority(), (z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),z.GetDoNotAllowFootprints()) if z.GetIsRuleArea() else '')
for f in b.GetFootprints():
  for z in f.Zones():
    bb=z.GetBoundingBox(); print('FP',f.GetReference(),z.GetZoneName(),[b.GetLayerName(l) for l in z.GetLayerSet().Seq()],[round(mm(v),2) for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())],(z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),z.GetDoNotAllowFootprints()))
print('== TH/NPTH pads')
for f in b.GetFootprints():
  for p in f.Pads():
    if p.HasHole():
      bb=p.GetBoundingBox();print(f.GetReference(),p.GetNumber(),p.GetNetname(),p.GetAttribute(),[round(mm(v),2) for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())])
print('== DDR copper bbox per layer')
d=collections.defaultdict(list)
for t in b.GetTracks():
  if 'DDR' in t.GetNetname():
    k='via' if t.GetClass()=='PCB_VIA' else t.GetLayerName(); bb=t.GetBoundingBox(); d[k].append((mm(bb.GetLeft()),mm(bb.GetTop()),mm(bb.GetRight()),mm(bb.GetBottom())))
for k,v in d.items(): print(k,len(v),[round(f(x[i] for x in v),2) for i,f in enumerate((min,min,max,max))])
