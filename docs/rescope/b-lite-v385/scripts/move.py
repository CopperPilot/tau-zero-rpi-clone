import pcbnew,sys
DY=float(sys.argv[1]) if len(sys.argv)>1 else 2.4
f='hardware/tau-zero-rpi-clone.kicad_pcb'
b=pcbnew.LoadBoard(f)
X0,Y0,X1,Y1=150.55,97.95,159.55,113.0   # UD1 region (mm)
mm=pcbnew.FromMM
def inside(x,y): return X0<=x/1e6<=X1 and Y0<=y/1e6<=Y1
d=pcbnew.VECTOR2I(0,mm(DY))
moved=[]
for fp in b.GetFootprints():
  r=fp.GetReference(); p=fp.GetPosition()
  if r=='UD1' or (fp.IsFlipped() and inside(p.x,p.y)):
    fp.Move(d); moved.append(r)
nt=nv=dl=0
for t in list(b.GetTracks()):
  if t.GetClass()=='PCB_VIA':
    if inside(t.GetPosition().x,t.GetPosition().y): t.Move(d); nv+=1
  else:
    a,e=t.GetStart(),t.GetEnd(); ia,ie=inside(a.x,a.y),inside(e.x,e.y)
    if ia and ie: t.Move(d); nt+=1
    elif ia or ie: b.Remove(t); dl+=1
print('moved fps',len(moved),sorted(moved)); print('tracks moved',nt,'vias',nv,'cut',dl)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(f)
