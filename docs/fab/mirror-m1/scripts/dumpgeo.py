"""dumpgeo.py BOARD OUT.json (system python): pads/tracks/vias/rule areas as plain geometry for the shapely scripts."""
import pcbnew,sys,json
mm=lambda v:round(pcbnew.ToMM(v),4); b=pcbnew.LoadBoard(sys.argv[1])
L=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']; o=dict(pads=[],tracks=[],vias=[],areas=[],parts=[])
def pts(ps): return [[mm(ps.CPoint(i).x),mm(ps.CPoint(i).y)] for i in range(ps.PointCount())]
for f in b.GetFootprints():
  c=f.GetCourtyard(f.GetLayer()); cb=c.BBox()
  o['parts'].append(dict(ref=f.GetReference(),b=f.IsFlipped(),x=mm(f.GetPosition().x),y=mm(f.GetPosition().y),r=f.GetOrientationDegrees(),cy=[mm(v) for v in(cb.GetLeft(),cb.GetTop(),cb.GetRight(),cb.GetBottom())],n=f.GetPadCount(),val=f.GetValue()))
  for p in f.Pads():
    d=dict(ref=f.GetReference(),num=p.GetNumber(),net=p.GetNetname(),x=mm(p.GetPosition().x),y=mm(p.GetPosition().y),poly={},hole=None)
    if p.HasHole():
      s=p.GetEffectiveHoleShape();g=s.GetSeg();d['hole']=[mm(g.A.x),mm(g.A.y),mm(g.B.x),mm(g.B.y),mm(s.GetWidth())]
    for l in L:
      i=b.GetLayerID(l)
      if p.IsOnLayer(i) and p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH and p.FlashLayer(i): d['poly'][l]=pts(p.GetEffectivePolygon(i).Outline(0))
    o['pads'].append(d)
for t in b.GetTracks():
  s,e=t.GetStart(),t.GetEnd()
  if t.GetClass()=='PCB_VIA': o['vias'].append([t.GetNetname(),mm(s.x),mm(s.y),mm(t.GetWidth(pcbnew.F_Cu)),mm(t.GetDrill())])
  else: o['tracks'].append([t.GetNetname(),b.GetLayerName(t.GetLayer()),mm(s.x),mm(s.y),mm(e.x),mm(e.y),mm(t.GetWidth())])
for z in b.Zones():
  if z.GetIsRuleArea(): o['areas'].append(dict(name=z.GetZoneName(),layers=[l for l in L if z.IsOnLayer(b.GetLayerID(l))],poly=pts(z.Outline().Outline(0)),no=[z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills()]))
json.dump(o,open(sys.argv[2],'w'))
