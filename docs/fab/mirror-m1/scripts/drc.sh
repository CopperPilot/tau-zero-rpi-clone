#!/bin/bash
# drc.sh BOARD : restore rules, refill + DRC, summary by type; report beside the board
b=$1; d=${b%.kicad_pcb}; H=/media/NG/tau-fab/m1/hardware/tau-zero-rpi-clone
cp $H.kicad_pro $d.kicad_pro; cp $H.kicad_dru $d.kicad_dru
kicad-cli pcb drc --severity-all --format json --refill-zones --save-board -o $d.drc.json $b >/dev/null 2>&1
cp $H.kicad_pro $d.kicad_pro
python3 - $d.drc.json <<'P'
import json,sys,collections
j=json.load(open(sys.argv[1]))
print('errors',collections.Counter(v['type'] for v in j['violations'] if v['severity']=='error'));print('warn',collections.Counter(v['type'] for v in j['violations'] if v['severity']!='error'))
import re
c=collections.Counter()
for u in j['unconnected_items']:
  m=re.search(r'\[([^\]]*)\]',u['items'][0]['description']);n=(m.group(1) if m else '?').split('/')[-1]
  c['DDR' if 'DDR_' in n else 'HDMI' if n.startswith('HTX') else 'USB' if n.startswith('USB') and '_D' in n else 'SD' if 'SDC0' in n else 'GND' if n=='GND' else 'power' if n[0]=='+' else 'other']+=1
print('unconnected',len(j['unconnected_items']),dict(c))
P
