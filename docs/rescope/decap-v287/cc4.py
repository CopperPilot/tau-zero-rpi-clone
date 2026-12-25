from rea_hardware import routing as r
from pathlib import Path
# Apply after add.py and a refill in the disposable workspace.
q=Path("scratch/hardware/tau-zero-rpi-clone.kicad_pcb")
a=(166.575,116.79);b=(161.525,116.79)
items=[r.via_sexpr('+5V',*p,.3,.15) for p in [a,b]]
for l,pts in [('In2.Cu',[(170.09,117.76),(168.82,116.49),(166.875,116.49),a]),('F.Cu',[a,(166.075,116.79),(165.835,116.55),(163.98,116.55),(163.68,116.85),(163.27,116.85),(162.97,116.55),(161.765,116.55),b]),('In4.Cu',[b,(161.14,117.175),(161.14,119.412)])]:
 items.extend(r.segment_sexpr('+5V',p,z,.18,l) for p,z in zip(pts,pts[1:]))
r.insert_items(q,items)
