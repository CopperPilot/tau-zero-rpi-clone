import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.FromMM
def setpoly(z,pts):
    o=z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x,y in pts: o.Append(mm(x),mm(y))
for z in b.Zones():
    n=z.GetZoneName()
    if n=='neck_U1': setpoly(z,[(144.3,95.8),(158.3,95.8),(158.3,109.9),(144.3,109.9)])
    if n=='neck_UD1': setpoly(z,[(166.7,99.0),(174.1,99.0),(174.1,112.0),(166.7,112.0)])
    if n=='DDR3L distribution': setpoly(z,[(151.6,98.9),(176.3,98.9),(176.3,113.9),(151.6,113.9)])
b.Save(sys.argv[2])
