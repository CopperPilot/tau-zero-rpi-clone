#!/bin/bash
# build_1080A.sh NAME : board A -> JLC06161H-1080A candidate in w/NAME (all copper edits, in order)
cd /media/NG/tau-fab/s2; . fixes/mk.sh; mk $1; H=w/$1/hardware/tau-zero-rpi-clone.kicad_pcb
PY=/home/aditya/.t3/worktrees/copper-pilot-tech/t3-c97b630d/rea-hardware/.venv/bin/python
SE='DDR_(A\d+|BA\d|RAS_N|CAS_N|WE_N|CS_N|ODT|CKE|DQ\d+|DM\d)'
python3 fixes/edit_board.py a/hardware/tau-zero-rpi-clone.kicad_pcb $H --planes --dqs0 0.105 --stack 1080A
python3 fixes/set_widths.py $H $H 'DDR_A0:In2.Cu:0.11' "$SE:F.Cu,B.Cu:0.12:max" "$SE:In2.Cu:0.12:max" 'DDR_DQS1_[PN]:F.Cu,B.Cu:0.105:max' 'DDR_DQS0_[PN]:F.Cu,B.Cu:0.105:max' 'DDR_CK_[PN]:*:0.105:max' 'HTX\w+_[PN]:F.Cu,B.Cu:0.105:max' 'RF_LINE:F.Cu:0.125' 'ANT_FEED:F.Cu:0.125:max'
PYTHONPATH=tool/src $PY fixes/plan_widths.py $H w/$1/plan.json 0.10 3 0.12 0.12; python3 fixes/apply_widths.py $H w/$1/plan.json $H
# A0 In2: move the x=145.3294 leg 0.012 mm away from the ODT via hole (0.2 mm hole clearance)
python3 fixes/nudge.py $H DDR_A0 In2.Cu 145.3294 145.3174
fixes/run.sh $1
