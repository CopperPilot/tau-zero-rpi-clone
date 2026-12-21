from rea_hardware import routing as r
from rea_hardware.gates.dc_drop import extract
import json
out={}
for f in ['orig.pcb','final.pcb']:
 b=r.load(f);net='+0V9_VDD_SYS'
 loads=[p.ref+'.'+p.num for p in b.pads if p.net==net and p.ref=='U1']
 out[f]={}
 for pitch in [.09,.045]:
  m=extract(b,net,pitch)
  out[f][pitch]=m.solve({'LP1.2':-1,**{p:1/len(loads) for p in loads}},'LP1.2',85,20)['worst_active_path']
  print(f,pitch,out[f][pitch],flush=True)
json.dump(out,open('sys.json','w'),indent=2)
