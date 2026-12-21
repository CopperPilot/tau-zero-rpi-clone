from rea_hardware import routing as r
from rea_hardware.gates.dc_drop import extract
import json
b=r.load('final.pcb')
d={}
for pitch in [.09,.045]:
 m=extract(b,'+3V3',pitch)
 out=d[str(pitch)]={}
 for load in [0,.00033]:
  currents={'L2.2':-.5-3*load,'U7.12':.1,'UW1.9':.2,'UW1.22':.2}
  if load:currents.update({f'RW{i}.1':load for i in [1,2,3]})
  v=m.solve(currents,'L2.2',85,20,diagnose_island=True)
  print(pitch,load,v['worst_active_path'])
  out[str(load)]=v
json.dump(d,open('loads.json','w'),indent=2)
