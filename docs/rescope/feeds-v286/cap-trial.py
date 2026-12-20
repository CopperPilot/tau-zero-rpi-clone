from rea_hardware import routing as r
from pathlib import Path
import shutil,ast
q=next(Path('cap/hardware').glob('*.kicad_pcb'));shutil.copy('trunk.pcb',q);b=r.load(q);items=[]
for line in open("caps"):
 ref,num,count,xyz=line.split(' ',3)
 if ref+num not in ('CD21','CD31','CD32','CD131','CD11','CD61') or ref=='CD3' and num=='1':continue
 p=next(p for p in b.pads if p.ref==ref and p.num==num)
 _,x,y=ast.literal_eval(xyz)
 items.extend([r.via_sexpr(p.net,x,y,.3,.15),r.segment_sexpr(p.net,(p.x,p.y),(x,y),.14,'B.Cu')])
r.insert_items(q,items)
