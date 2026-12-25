import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);mm=1e6
def setpoly(z,pts):
  o=z.Outline();o.RemoveAllContours();o.NewOutline()
  for x,y in pts: o.Append(int(x*mm),int(y*mm))
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
In4=b.GetLayerID('In4.Cu');n=0
for z in list(b.Zones()):
  nm=z.GetZoneName()
  if nm=='neck_U1': setpoly(z,rect(141.3,96.9,155.3,108.8))
  elif nm=='neck_UD1': setpoly(z,rect(156.0,100.9,163.3,113.7))
  elif (not z.GetIsRuleArea()) and list(z.GetLayerSet().Seq())==[In4]:
    if nm=='DDR3L distribution': setpoly(z,[(141.0,105.0),(155.4,105.0),(155.4,100.4),(164.2,100.4),(164.2,114.0),(141.0,114.0)])
    elif z.GetNetname()=='+3V3' and z.GetBoundingBox().GetWidth()>60*mm: pass
    else: b.Remove(z); n+=1
b.Save(sys.argv[1]);print('removed',n)
