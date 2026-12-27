"""place_m.py A.kicad_pcb OUT.kicad_pcb : build placement M (mirror cluster on B.Cu, transplanted copper, legalised rest)."""
import pcbnew,sys,math,collections,json
mm=pcbnew.ToMM; FM=lambda v:pcbnew.FromMM(float(v)); V=lambda x,y:pcbnew.VECTOR2I(FM(x),FM(y))
b=pcbnew.LoadBoard(sys.argv[1]); C=300.80; DY=0.80
F={f.GetReference():f for f in b.GetFootprints()}
short=lambda n:n.split('/')[-1]
FIXED={'H1','H2','H3','H4','DP40','TYPEC1','TYPEC2','HDMI1','J1','TF1'}
def mir(x,y): return C-x,y+DY
# ---- cluster parts: everything on A's bottom side under the SoC/DRAM + the two BGAs
R=(136.9,96.9,160.7,112.9)
CL={'U1','UD1'}|{r for r,f in F.items() if f.IsFlipped() and r not in FIXED and r[:2] in('RD','CD','CS') and R[0]<mm(f.GetPosition().x)<R[2] and R[1]<mm(f.GetPosition().y)<R[3]}|{'C12','CS4','RS8','RS9','R42','R19','R6'}
print('cluster',sorted(CL))
# ---- copper to carry over
keep=[]; DROP=('EPHY_','Net-(U1C-EPHY','LINEOUT','TV_OUT','HTX','SDC0','USB','SPI','Net-(U1C-FEL)','Net-(U1B-PG0')
balls=[(mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNetname()) for r in('U1','UD1') for p in F[r].Pads()]
near=lambda x,y,n,t=0.35:any(n==m and abs(x-a)<t and abs(y-c)<t for a,c,m in balls)
inR=lambda x,y:R[0]<x<R[2] and R[1]<y<R[3]
stubvia=set()
trk=list(b.GetTracks())
for t in trk:
  if t.GetClass()=='PCB_VIA': continue
  n=t.GetNetname();s,e=t.GetStart(),t.GetEnd();a=(mm(s.x),mm(s.y));c=(mm(e.x),mm(e.y))
  sn=short(n); power=sn=='GND' or sn.startswith('+'); local=sn.startswith('Net-(U1')and 'FEL' not in sn and 'PG0' not in sn and 'PF2' not in sn and 'PC' not in sn
  if 'DDR_' in n: keep.append(t);continue
  if not(inR(*a) and inR(*c)): continue
  ln=math.dist(a,c)
  if power and (ln<1.7 or 'DRAM' in sn) and t.GetLayer() in(pcbnew.F_Cu,pcbnew.B_Cu): keep.append(t)
  elif local and 'EPHY' not in sn: keep.append(t)
  elif not power and not sn.startswith(DROP) and ln<0.75 and t.GetLayer()==pcbnew.F_Cu and (near(*a,n) or near(*c,n)):
    keep.append(t); stubvia|={(n,round(a[0],3),round(a[1],3)),(n,round(c[0],3),round(c[1],3))}
ends=collections.defaultdict(list)
for t in keep:
  for p in(t.GetStart(),t.GetEnd()): ends[t.GetNetname()].append((p.x,p.y))
for t in trk:
  if t.GetClass()!='PCB_VIA': continue
  n=t.GetNetname();p=t.GetPosition()
  if 'DDR_' in n or any(abs(p.x-x)<60000 and abs(p.y-y)<60000 for x,y in ends[n]): keep.append(t)
stay=[t for t in trk if short(t.GetNetname()).startswith('HTX')]
kid={t.m_Uuid.AsString() for t in keep+stay}
for t in trk:
  if t.m_Uuid.AsString() not in kid: b.Remove(t)
o=V(C/2,0)
for t in keep:
  t.Flip(o,pcbnew.FLIP_DIRECTION_LEFT_RIGHT); t.Move(V(0,DY))
for r in CL:
  F[r].Flip(o,pcbnew.FLIP_DIRECTION_LEFT_RIGHT); F[r].Move(V(0,DY))
print('kept copper',len(keep))
# corner past TYPEC2's rear slot: clip each lane to the half plane x+y>=S
import itertools
for net,Smin in(('DDR_A3',240.81),('DDR_A5',241.094),('DDR_A7',241.378),('DDR_A9',241.662),('DDR_A13',241.946),('DDR_A10',242.23)):
  tr0=[t for t in b.GetTracks() if t.GetClass()!='PCB_VIA' and t.GetLayer()==pcbnew.B_Cu and 'DDR_' in t.GetNetname() and mm(t.GetStart().x)<148 and mm(t.GetStart().y)<101.6]
  if net=='N4':
    c=collections.Counter()
    for t in tr0:
      if short(t.GetNetname()) in('DDR_A3','DDR_A5','DDR_A7'): continue
      q=min(mm(t.GetStart().x+t.GetStart().y),mm(t.GetEnd().x+t.GetEnd().y))
      if q<Smin: c[short(t.GetNetname())]+=1
    print('4th lane',c); nets=list(c)
  else: nets=[net]
  for nn in nets:
    X=[];lay=None;proto=None
    for t in tr0:
      if short(t.GetNetname())!=nn: continue
      a,c=t.GetStart(),t.GetEnd();fa,fc=mm(a.x+a.y)-Smin,mm(c.x+c.y)-Smin
      if fa>=0 and fc>=0: continue
      proto=t
      if fa<0 and fc<0: b.Remove(t);continue
      r=fa/(fa-fc);p=V(mm(a.x)+r*mm(c.x-a.x),mm(a.y)+r*mm(c.y-a.y));X.append(p)
      (t.SetStart if fa<0 else t.SetEnd)(p)
    X.sort(key=lambda p:p.x);print(nn,'clip points',[(round(mm(p.x),2),round(mm(p.y),2)) for p in X])
    for p,q in zip(X[::2],X[1::2]):
      n=pcbnew.PCB_TRACK(b);n.SetStart(p);n.SetEnd(q);n.SetWidth(FM(.0975));n.SetLayer(pcbnew.B_Cu);n.SetNet(proto.GetNet());b.Add(n)
for t in b.GetTracks():
  if t.GetClass()!='PCB_VIA' and short(t.GetNetname())=='DDR_A13' and t.GetLayer()==pcbnew.B_Cu and 143.4<mm(t.GetStart().x)<144.7 and 97.4<mm(t.GetStart().y)<98.6 and mm(t.GetWidth())>.0975: t.SetWidth(FM(.0975))
YA3=95.27      # outermost lane moves away from DDR_A5 (3w) now that they share the corner
for t in b.GetTracks():
  if t.GetClass()!='PCB_VIA' and short(t.GetNetname())=='DDR_A3' and t.GetLayer()==pcbnew.B_Cu:
    for g,sv in((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
      p=g();y=mm(p.y)
      if abs(y-95.4884)<.004: d=y-YA3;x=mm(p.x);sv(V(x+(d if x<148 else -d),YA3))
for t in list(b.GetTracks()):
  if t.GetClass()=='PCB_VIA': continue
  s0,e0=t.GetStart(),t.GetEnd();q=(mm(s0.x),mm(s0.y),mm(e0.x),mm(e0.y))
  if short(t.GetNetname())=='DDR_A7' and max(q[0],q[2])<143.2 and max(q[1],q[3])<99.1 and t.GetLayer()==pcbnew.B_Cu: t.SetWidth(FM(.0975))
  if t.GetNetname().endswith('VCC_IO') and t.GetLayer()==pcbnew.F_Cu and min(q[1],q[3])<98.95 and max(q[0],q[2])>158.8: b.Remove(t)
for z in list(b.Zones()):
  if not z.GetIsRuleArea():
    q=z.GetBoundingBox();n=short(z.GetNetname());x0=mm(q.GetLeft());big=mm(q.GetWidth())>60
    if big: z.Flip(o,pcbnew.FLIP_DIRECTION_LEFT_RIGHT); z.Move(V(-3.8,0))
    elif x0>136.3 and mm(q.GetRight())<163 and mm(q.GetTop())>95.8 and n in('+1V35_VCC_DRAM','+0V9_VDD_CPU','+0V9_VDD_SYS','+1V8','+3V3_VCC_IO') or 'distribution' in z.GetZoneName() and 'DDR3L' in z.GetZoneName(): z.Flip(o,pcbnew.FLIP_DIRECTION_LEFT_RIGHT); z.Move(V(0,DY))
    else: b.Remove(z)
  elif z.GetZoneName() in('ANT1_launch','ANT1_clear','neck_UW1'): b.Remove(z)
  elif z.GetZoneName() in('neck_U1','neck_UD1'):
    z.Flip(o,pcbnew.FLIP_DIRECTION_LEFT_RIGHT); z.Move(V(0,DY))
# ---- explicit seeds: ref -> (x,y,side,rot or None)
S={}
def put(r,x,y,side,rot=None): S[r]=(x,y,side,rot)
def pos(r): p=F[r].GetPosition();return mm(p.x),mm(p.y)
put('UW1',173.4,104.6,'B','mirror')
# PMIC block turned 180 deg into the TYPEC2/HDMI1 gap
for r in 'U2 LP1 LP2 LP3 CP1 CP2 CP3 CP4 CP6 CP9 CP10 CP11 CP12 CP15 C16 RP6 CS14'.split():
  x,y=pos(r); S[r]=(150.05-(x-132.5),93.0-(y-98.95),'B' if F[r].IsFlipped() else 'F','+180')
for r in 'RP5 RP7 CS3 RS1 RS7'.split(): put(r,146+len(S)%5*2,95.5,'B')
for r in 'CS6 CP5 CP8 CP7 CS7'.split(): put(r,159,112.7,'B')
put('C43',151,113.0,'B')
# HDMI side
put('U5',171.0,95.0,'F');put('CC8',172.0,96,'F');put('RH12',172.5,95,'F');put('CH2',178.47,97.84,'F');put('ED8',170.5,97,'F')
put('ED7',166.6,99.0,'F',90);put('Q4',171.8,97.9,'F');put('Q5',176.4,97.8,'F')
for r in 'RH13 RH6 D17'.split(): put(r,167,93.5,'B')
for r in 'RH2 RH4 RH14 RH7'.split(): put(r,174.6,97.8,'F')
for r in 'RH3 RH15 CH1'.split(): put(r,167,95.5,'B')
# antenna on the rear edge
put('ANT1',172.1,90.85,'B');put('R10',170.75,91.6,'B')
# SD + 24 MHz crystal strip between SoC and radio (rear)
put('ED9',165.9,110.0,'B');put('ED10',165.9,106.9,'B');put('XS1',165.8,103.6,'B')
for r,y in dict(CS1=101.8,CS2=101.8,RS3=101.0,RS4=108,R33=100).items(): put(r,165.8,y,'B')
for r in 'RC1 RC3 CC2 CC5'.split(): put(r,163,113.2,'B')
put('TP1',165.8,98.5,'B');put('CC6',172.62,110.81,'B');put('CC1',168,113.0,'B')
# radio passives
put('YW1',172.8,96.3,'B')
for r in 'CW20 CW21 RW20'.split(): put(r,175.8,97.6,'B')
put('LW1',174.3,112.6,'B') ; put('CW22',177,112.0,'B');put('CW25',170,112.8,'B');put('CW26',174,113,'B');put('CW23',166.5,96.5,'B');put('CW24',178.5,97.5,'B')
put('Y3',138.6,107.2,'F')
for r in 'CW27 RW9 RW10'.split(): put(r,138.6,109.6,'F')
put('RW21',165.8,111.5,'B')
for r in 'RW1 RW2 RW3 RW4 RW5 R5 R15 R32'.split(): put(r,167,99,'B')
# west block
put('U61',131.5,109.5,'B');put('U3',127.5,101.5,'F',0);put('L2',131.0,101.5,'F',0);put('C40',127.5,98.6,'F');put('C41',131.0,104.3,'F');put('CC7',130,98.6,'F')
for r in 'R39 R40 R41 R46'.split(): put(r,127.5,104.3,'F')
put('CP26',126.5,108.5,'F');put('U7',137.0,99.6,'F');put('Q2',138.5,103,'F')
for r in 'RP3 RP4 R49 CU7'.split(): put(r,136,102.2,'F')
put('R20',134,106,'F');put('D1',136.0,111,'F');put('R4',137,110,'F');put('R7',170,101,'B')
put('RC5',169.5,113.3,'B');put('RC4',167.5,113.3,'B');put('C3',165,113,'B');put('CC4',163,113,'B')
for r in 'R23 R38 C11 C42 CS15'.split(): 
  x,y=pos(r);put(r,x,y,'B')
put('CD11',140.0,103.7,'F')
MOV=set(S)
for r,f in F.items():
  if r not in FIXED and r not in CL and r not in MOV: x,y=pos(r);S[r]=(x,y,'B' if f.IsFlipped() else 'F',None)
CLR=S  # try CL extras too (cluster parts that fall on something fixed)
# ---- legaliser
def side(f): return 'B' if f.IsFlipped() else 'F'
def cy(f):
  f.BuildCourtyardCaches();c=f.GetCourtyard(f.GetLayer()).BBox();r=[mm(c.GetLeft()),mm(c.GetTop()),mm(c.GetRight()),mm(c.GetBottom())]
  if f.GetReference() in('DP40','J1'): return r
  for p in f.Pads():          # some imported courtyards are smaller than the lands
    q=p.GetBoundingBox();r=[min(r[0],mm(q.GetLeft())-.06),min(r[1],mm(q.GetTop())-.06),max(r[2],mm(q.GetRight())+.06),max(r[3],mm(q.GetBottom())+.06)]
  return r
occ={'F':[],'B':[]}
TH=[]
for f in F.values():
  for p in f.Pads():
    if p.HasHole(): q=p.GetBoundingBox();TH.append((mm(q.GetLeft()),mm(q.GetTop()),mm(q.GetRight()),mm(q.GetBottom())))
HOL=[(119.5,93.5),(177.5,93.5),(119.5,116.5),(177.5,116.5)]
for r in FIXED:
  if r[0]!='H' or r=='HDMI1': occ['F'].append((r,cy(F[r])))
occ['B'].append(('DP40',[123.0,113.94,174,119.1]))
occ['F'].append(('mateJ1',[112,96.7,118,113.3]))
# reserved: antenna window; HDMI interchange on both faces under HDMI1
occ['B'].append(('TMDS',[159.0,90.0,165.2,98.6]))
for i in range(20,28): occ['F'].append((f'ED{i}',cy(F[f'ED{i}'])));S.pop(f'ED{i}')
occ['F'].append(('TMDS',[158.7,90.0,165.3,98.7]))
occ['F'].append(('ANT',[169.6,90,174.6,93.0])); 
vias=[];tr={'F':[],'B':[]}
for t in b.GetTracks():
  if t.GetClass()=='PCB_VIA': vias.append((mm(t.GetPosition().x),mm(t.GetPosition().y),mm(t.GetWidth(pcbnew.F_Cu))/2,t.GetNetname()))
  else:
    k={pcbnew.F_Cu:'F',pcbnew.B_Cu:'B'}.get(t.GetLayer())
    if k: s,e=t.GetStart(),t.GetEnd();tr[k].append((mm(s.x),mm(s.y),mm(e.x),mm(e.y),mm(t.GetWidth())/2,t.GetNetname()))
def segrect(s,r,d):   # segment closer than d to rect?
  x0,y0,x1,y1=s[:4]; n=max(1,int(math.dist((x0,y0),(x1,y1))/0.05))
  for i in range(n+1):
    x=x0+(x1-x0)*i/n;y=y0+(y1-y0)*i/n
    if math.hypot(max(r[0]-x,0,x-r[2]),max(r[1]-y,0,y-r[3]))<d: return True
  return False
KEEP=[z for z in b.Zones() if 'Hirose' in z.GetZoneName()]
KB=[[mm(v) for v in(lambda q:(q.GetLeft(),q.GetTop(),q.GetRight(),q.GetBottom()))(z.GetBoundingBox())] for z in KEEP]
def setp(f,x,y,s,rot):
  if side(f)!=s: f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
  if rot is not None: f.SetOrientationDegrees(rot)
  f.SetPosition(V(x,y))
def ok(f,s,g=.105):
  c=cy(f); 
  if c[0]<116.9 or c[2]>180.1 or c[1]<90.85 or c[3]>119.2: 
    if f.GetReference() not in('ANT1','R10'): return False
  for r,o in occ[s]:
    if r!=f.GetReference() and c[0]<o[2]-.002 and c[2]>o[0]+.002 and c[1]<o[3]-.002 and c[3]>o[1]+.002: return False
  for hx,hy in HOL:
    if math.hypot(max(c[0]-hx,0,hx-c[2]),max(c[1]-hy,0,hy-c[3]))<3.3: return False
  for p in f.Pads():
    q=p.GetBoundingBox();r=[mm(q.GetLeft()),mm(q.GetTop()),mm(q.GetRight()),mm(q.GetBottom())];n=p.GetNetname()
    for t in TH:
      if math.hypot(max(t[0]-r[2],0,r[0]-t[2]),max(t[1]-r[3],0,r[1]-t[3]))<.25: return False
    if s=='F' and any(r[0]<k[2] and r[2]>k[0] and r[1]<k[3] and r[3]>k[1] for k in KB): return False
    for vx,vy,vr,vn in vias:
      if vn!=n and math.hypot(max(r[0]-vx,0,vx-r[2]),max(r[1]-vy,0,vy-r[3]))<max(vr+g,.31 if g>0 else -9): return False
    for sg in tr[s]:
      if sg[5]!=n and segrect(sg,r,sg[4]+g): return False
  return True
PR='UW1 U2 LP3 LP1 LP2 ANT1 R10 XS1 ED9 ED10 U61 U3 L2 CP26 U5 ED7 Q4 Q5 YW1 LW1 Y3 U7 Q2'.split()
occ0={k:list(v) for k,v in occ.items()};hold=occ;add={'F':[],'B':[]}
occ=occ0
for r in sorted(CL): 
  if r in('U1','UD1') or ok(F[r],side(F[r]),-9): add[side(F[r])].append((r,cy(F[r])))
  else: S[r]=(*pos(r),side(F[r]),None);print('cluster part must move',r,pos(r),cy(F[r]),[o for o in occ[side(F[r])] if not(cy(F[r])[0]>=o[1][2] or cy(F[r])[2]<=o[1][0] or cy(F[r])[1]>=o[1][3] or cy(F[r])[3]<=o[1][1])])
occ={k:occ0[k]+add[k] for k in occ0}
fixedlocal=[r for r in S if r not in MOV and r not in CL]
order=PR+fixedlocal+sorted([r for r in S if r not in PR and r not in fixedlocal],key=lambda r:-(cy(F[r])[2]-cy(F[r])[0])*(cy(F[r])[3]-cy(F[r])[1]))
# never park rear parts in the USB lane strip without need: handled by capacity script
fail=[];moved={}
for r in order:
  f=F[r];x,y,s,rot=S[r];base=f.GetOrientationDegrees()
  if side(f)!=s or rot=='mirror': f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT) if side(f)!=s else None;base=f.GetOrientationDegrees()
  rots=[base] if rot=='mirror' else [base+180] if rot=='+180' else [rot,rot+90] if isinstance(rot,(int,float)) else ([base] if r in fixedlocal else [base,base+90])
  if f.GetPadCount()<=2 and r not in fixedlocal: rots=[rots[0],rots[0]+90]
  best=None
  for rad in [i*.1 for i in range(0,130)]:
    if best and rad>best[0]+.3: break
    k=max(1,int(2*math.pi*rad/.15))
    for i in range(k):
      a=2*math.pi*i/k;px=round(x+rad*math.cos(a),2);py=round(y+rad*math.sin(a),2)
      for j,ro in enumerate(rots):
        if best and rad+.1*j>=best[0]: continue
        setp(f,px,py,s,ro)
        if ok(f,s): best=(rad+.1*j,px,py,ro)
  if not best: fail.append(r);print('NO SPOT',r);setp(f,x,y,s,rots[0]);continue
  setp(f,best[1],best[2],s,best[3]);occ[s].append((r,cy(f)))
  if best[0]>2.5: moved[r]=round(best[0],1)
g=pcbnew.ZONE(b);g.SetLayer(pcbnew.In1_Cu);g.SetNet(b.FindNet('GND'));g.SetZoneName('TMDS reference');g.SetAssignedPriority(120)
ol=g.Outline();ol.NewOutline()
for x,y in((157.0,90.5),(180.5,90.5),(180.5,99.0),(163.2,99.0),(163.2,99.6),(158.6,99.6),(158.6,98.0),(157.0,98.0)): ol.Append(FM(x),FM(y))
g.SetLocalClearance(FM(.15));g.SetMinThickness(FM(.15));b.Add(g)
for nm,ls,rc,fl in(('ANT1_launch',[pcbnew.B_Cu],(169.6,90,174.6,93),(False,True,True)),('ANT1_clear',[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.In4_Cu],(169.6,90,174.6,93),(True,True,True)),('neck_UW1',[pcbnew.F_Cu,pcbnew.B_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.In4_Cu],(166.4,98.4,180.4,112.4),(False,False,False))):
  r=pcbnew.ZONE(b);r.SetIsRuleArea(True);st0=pcbnew.LSET()
  for l in ls: st0.addLayer(l)
  r.SetLayerSet(st0);r.SetZoneName(nm);r.SetDoNotAllowTracks(fl[0]);r.SetDoNotAllowVias(fl[1]);r.SetDoNotAllowZoneFills(fl[2]);r.SetDoNotAllowPads(False);r.SetDoNotAllowFootprints(False)
  q=r.Outline();q.NewOutline()
  for x,y in((rc[0],rc[1]),(rc[2],rc[1]),(rc[2],rc[3]),(rc[0],rc[3])): q.Append(FM(x),FM(y))
  b.Add(r)
print('failed',fail);print('moved > 2.5 mm from seed',moved)
b.SetLayerType(pcbnew.In2_Cu,pcbnew.LT_POWER);b.SetLayerType(pcbnew.In3_Cu,pcbnew.LT_SIGNAL)
b.Save(sys.argv[2])
