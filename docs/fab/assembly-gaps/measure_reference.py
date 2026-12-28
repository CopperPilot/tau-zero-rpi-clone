import sys, collections
sys.path.insert(0,'/media/NG/tau-fab/rea/src')
from rea_hardware import smd_spacing as s, kicad, routing
for n,x in (('DDR3',{'U2':('BGA',9.1,13.1)[1:],'U3':(7.,7.),'U4':(5.,5.)}),('LPDDR4',{'U2':(10.,14.5),'U4':(5.,5.),'U5':(7.,7.),'U3':(3.,3.),'U6':(6.,8.)})):
    p=f'/media/NG/hs-routing-2026-12-04/r11/ref/Hardware/H616_{n}/H616_devboard.kicad_pcb'
    f=[f for f in kicad.load_board(p).footprints if f.ref=='U1'][0]
    P=[q for q in routing.load(p).pads if q.ref=='U1']; xs=[q.x for q in P]; ys=[q.y for q in P]
    ex,ey=max(xs)-min(xs),max(ys)-min(ys)
    # board frame extents; footprint is at -90 so swap to its own frame
    w,h=(14.,12.) if ex>ey else (12.,14.)
    if f.rot%180: w,h=h,w
    print(n,'U1 rot',f.rot,'ball extents',round(ex,2),round(ey,2),'own-frame body',w,h)
    sz=dict(x,U1=(w,h)); 
    if n=='DDR3': cl={'U1':'BGA','U2':'BGA','U3':'QFN','U4':'QFN'}
    else: cl={'U1':'BGA','U2':'BGA','U3':'QFN','U4':'QFN','U5':'QFN'}; sz.pop('U6')
    pr=[]
    r=s.screen(p,sizes=sz,classes=cl,problems=pr)
    print(' problems',pr,'checked',r['checked'],'under table',len(r['pairs']))
    for q in r['pairs'][:40]: print('  ',q['refs'],q['side'],q['gap_mm'],'<',q['recommended_mm'])
