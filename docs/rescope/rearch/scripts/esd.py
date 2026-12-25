import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);mm=1e6
PROW,NROW,VIAY=float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
lines={'HTX2_P':(160.3,-1),'HTX2_N':(160.7,1),'HTX1_P':(161.5,-1),'HTX1_N':(161.9,1),'HTX0_P':(162.7,-1),'HTX0_N':(163.1,1),'HTXC_P':(163.9,-1),'HTXC_N':(164.3,1)}
gnd=b.GetNetInfo().GetNetItem('GND').GetNetCode()
for f in b.GetFootprints():
  if not f.GetReference().startswith('ED') or f.GetValue()!='TPESD0P2RF-02LS': continue
  p1=f.FindPadByNumber('1');net=p1.GetNetname()
  if net not in lines: continue
  x,side=lines[net];y=PROW if side<0 else NROW
  for rot in (90,270):
    f.SetOrientationDegrees(rot);f.SetPosition(pcbnew.VECTOR2I(int(x*mm),int(y*mm)))
    d=f.FindPadByNumber('1').GetPosition();f.Move(pcbnew.VECTOR2I(int(x*mm)-d.x,int(y*mm)-d.y))
    q=f.FindPadByNumber('2').GetPosition()
    if (q.x/mm-x)*side>0: break
  print(f.GetReference(),net,'rot',rot,'pad2 at',round(q.x/mm,3),round(q.y/mm,3))
for gx in (159.9,161.1,162.3,163.5,164.7):
  v=pcbnew.PCB_VIA(b);v.SetPosition(pcbnew.VECTOR2I(int(gx*mm),int(VIAY*mm)));v.SetWidth(int(0.3*mm));v.SetDrill(int(0.15*mm));v.SetNetCode(gnd);b.Add(v)
  t=pcbnew.PCB_TRACK(b);t.SetStart(pcbnew.VECTOR2I(int(gx*mm),int(97.3*mm)));t.SetEnd(pcbnew.VECTOR2I(int(gx*mm),int(VIAY*mm)));t.SetLayer(pcbnew.F_Cu);t.SetWidth(int(0.15*mm));t.SetNetCode(gnd);b.Add(t)
b.Save(sys.argv[1])
