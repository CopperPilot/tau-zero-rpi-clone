import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.FromMM
def setpoly(z,pts):
    o=z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x,y in pts: o.Append(mm(x),mm(y))
for z in b.Zones():
    n=z.GetZoneName()
    if n=='neck_U1': setpoly(z,[(144.3,96.9),(158.3,96.9),(158.3,108.8),(144.3,108.8)])
    if n=='neck_UD1': setpoly(z,[(166.7,99.0),(174.1,99.0),(174.1,112.0),(166.7,112.0)])
    if n=='DDR3L distribution': setpoly(z,[(144.0,105.0),(158.4,105.0),(158.4,99.6),(176.3,99.6),(176.3,113.9),(144.0,113.9)])
b.Save(sys.argv[2])
