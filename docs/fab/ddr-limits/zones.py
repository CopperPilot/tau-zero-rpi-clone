"""zones.py BOARD LAYER x0 y0 x1 y1: zones on a layer that touch the DDR window."""
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]);L=b.GetLayerID(sys.argv[2]);x0,y0,x1,y1=map(float,sys.argv[3:7])
for z in b.Zones():
    if not z.IsOnLayer(L): continue
    bb=z.GetBoundingBox();q=[v/1e6 for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]
    if q[0]>x1 or q[2]<x0 or q[1]>y1 or q[3]<y0: continue
    a=0
    if not z.GetIsRuleArea(): a=z.GetFilledPolysList(L).Area()/1e12
    print(z.GetNetname() or '-',z.GetZoneName(),'rule' if z.GetIsRuleArea() else '', 'prio',z.GetAssignedPriority(),[round(v,2) for v in q],'filled',round(a,1),'islands',0 if z.GetIsRuleArea() else z.GetFilledPolysList(L).OutlineCount(),'pts',z.Outline().TotalVertices())
