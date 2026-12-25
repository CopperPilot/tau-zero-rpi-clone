import pcbnew,json,sys
f='hardware/tau-zero-rpi-clone.kicad_pcb'; b=pcbnew.LoadBoard(f)
d=json.load(open(sys.argv[1]))
ids=set()
for v in d['violations']:
  if v['severity']!='error': continue
  for it in v['items']:
    if it['description'].startswith(('Via','Track')): ids.add(it['uuid'])
n=0
for t in list(b.GetTracks()):
  if t.m_Uuid.AsString() in ids: b.Remove(t); n+=1
print('removed',n)
if len(sys.argv)>2:
  for spec in sys.argv[2:]:
    r,dx,dy=spec.split(':'); fp=b.FindFootprintByReference(r); fp.Move(pcbnew.VECTOR2I(pcbnew.FromMM(float(dx)),pcbnew.FromMM(float(dy)))); print('moved',r)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(f)
