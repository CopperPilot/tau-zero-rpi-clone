from rea_hardware import routing as r
from rea_hardware.gates.dc_drop import extract
import json
d={}
from rea_hardware import sexpr as sx
root=sx.load('final.pcb')
for z in list(sx.children(root,'zone')):
 if sx.zone_net(z)=='+1V8' and sx.child(z,'keepout') is None and not list(sx.children(z,'filled_polygon')):
  print(sx.child(z,'uuid'),sx.child(z,'layer'));root.remove(z)
for pitch in [.09,.045]:
 m=extract(r.load('final.pcb'),'+1V8',pitch,root=root)
 d[pitch]=m.solve({'CS12.1':-.14,**{'U1.'+p:.02 for p in ('D11','D12','H17','H20','L14','D18','F18')}},'CS12.1',85,20,diagnose_island=True)
 print(d[pitch]['worst_active_path'])
json.dump(d,open('diagnostic.json','w'),indent=2)
