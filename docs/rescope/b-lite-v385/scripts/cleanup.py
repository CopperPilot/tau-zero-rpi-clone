import pcbnew,sys,math
pcb=sys.argv[1]; b=pcbnew.LoadBoard(pcb)
mm=pcbnew.FromMM; tm=pcbnew.ToMM
tracks=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
vias=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
def d(p,x,y): return math.hypot(tm(p.x)-x,tm(p.y)-y)
# 1) snap HTX track ends to their via centre
n=0
for v in vias:
    if not v.GetNetname().startswith('HTX'): continue
    c=v.GetPosition()
    for t in tracks:
        if t.GetNetname()!=v.GetNetname(): continue
        for get,setf in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
            p=get()
            if 0<math.hypot(p.x-c.x,p.y-c.y)<=mm(0.01): setf(c); n+=1
print('snapped',n)
# 2) remove HTX vias touched only by F.Cu copper
for v in list(vias):
    if not v.GetNetname().startswith('HTX'): continue
    c=v.GetPosition()
    lays={t.GetLayerName() for t in tracks if t.GetNetname()==v.GetNetname() and any(math.hypot(p.x-c.x,p.y-c.y)<mm(0.01) for p in (t.GetStart(),t.GetEnd()))}
    if lays<= {'F.Cu'}: print('drop via',v.GetNetname(),tm(c.x),tm(c.y),lays); b.Remove(v)
# 3) +1V35 via: recentre at 158.731,101.343 and snap the four tracks
for v in vias:
    if v.GetNetname()=='+1V35_VCC_DRAM' and d(v.GetPosition(),158.75,101.45)<0.01:
        newc=pcbnew.VECTOR2I(mm(158.889),mm(101.501))
        for t in tracks:
            if t.GetNetname()!='+1V35_VCC_DRAM' or t.GetLayerName()!='B.Cu': continue
            for get,setf in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                if d(get(),158.75,101.45)<0.2: setf(newc)
        v.SetPosition(newc); print('recentred +1V35 via')
b.Save(pcb)
# 4) L21 GND dog-bone: via at the empty M21 site, stub east
b=pcbnew.LoadBoard(pcb)
for t in list(b.GetTracks()):
    if t.GetNetname()!='GND': continue
    if t.Type()==pcbnew.PCB_VIA_T and d(t.GetPosition(),144.029,97.821)<0.01:
        t.SetPosition(pcbnew.VECTOR2I(mm(144.679),mm(97.821))); print('L21 via -> M21')
    if t.Type()==pcbnew.PCB_TRACE_T and t.GetLayerName()=='F.Cu' and {(round(tm(p.x),3),round(tm(p.y),3)) for p in (t.GetStart(),t.GetEnd())}=={(143.379,97.821),(144.029,97.821)}:
        t.SetStart(pcbnew.VECTOR2I(mm(144.029),mm(97.821))); t.SetEnd(pcbnew.VECTOR2I(mm(144.679),mm(97.821))); print('L21 stub east')
    if t.Type()==pcbnew.PCB_TRACE_T and t.GetLayerName()=='B.Cu' and d(t.GetStart(),148.645,98.005)<0.01: b.Remove(t); print('rm stub')
b.Save(pcb)
