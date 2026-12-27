import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); um=lambda v:v/1e6
o={'vias':[],'tracks':[],'pads':[]}
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': o['vias'].append([um(t.GetPosition().x),um(t.GetPosition().y),um(t.GetWidth(pcbnew.F_Cu)),t.GetNetname()])
    else: o['tracks'].append([um(t.GetStart().x),um(t.GetStart().y),um(t.GetEnd().x),um(t.GetEnd().y),um(t.GetWidth()),t.GetLayerName(),t.GetNetname()])
for f in b.GetFootprints():
    for pd in f.Pads():
        p=pd.GetPosition(); s=pd.GetSize()
        o['pads'].append([f.GetReference(),pd.GetNumber(),um(p.x),um(p.y),um(s.x),um(s.y),pd.GetNetname(),'B' if f.IsFlipped() else 'F'])
json.dump(o,open(sys.argv[2],'w'))
