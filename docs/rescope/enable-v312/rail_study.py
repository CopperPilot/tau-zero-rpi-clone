"""Paired copper-only DC screen on the six-layer board. No return path or regulator model."""
from pathlib import Path
import json,sys
from rea_hardware import routing
from rea_hardware.gates.dc_drop import extract
def run(path):
 b=routing.load(path)
 result={}
 for n,source in (('+3V3','L2.2'),('+0V9_VDD_SYS','LP1.2'),('+0V9_VDD_CPU','LP2.2'),('+1V8','U2.15')):
  if n=='+3V3':
   l={'U7.12':.100,'UW1.9':.200,'UW1.22':.200}
   cases={'module':l,**{f'VCC_PG_{m}mA':{**l,'U1.D7':m/1000}for m in (10,50,100)}}
  else:
   pp=sorted({f'{p.ref}.{p.num}' for p in b.pads if p.ref=='U1' and p.net==n})
   cases={'20mA_each':{p:.02 for p in pp}} if n=='+1V8' else {'1A':{p:1/len(pp)for p in pp}}
  for pitch in [.09,.045]:
   m=extract(b,n,pitch)
   for tag,load in cases.items():
    inputs={source:-sum(load.values()),**load}
    try:s=m.solve(inputs,source,85,20,diagnose_island=n=='+3V3')
    except ValueError as err:
     print(path,n,tag,err,flush=True);continue
    key=f'{n}/{tag}/{pitch}'
    result[key]={'A':inputs,'peak_path':s['worst_active_path'],'millivolts':{q:s['drop_mV'][q]for q in load},'loss_mW':s['loss_mW'],'other_islands':s.get('disconnected_pins',[])}
    print(path,key,round(s['worst_active_path']['drop_mV'],3),round(s['drop_mV'].get('U1.D7',-1),3),flush=True)
 return result
for path in sys.argv[1:]:
 Path(path+'/rails.json').write_text(json.dumps(run(Path(path)/'final.pcb'),indent=2)+'\n')
