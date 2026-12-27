#!/bin/bash
# build_3313.sh NAME : board A, stackup unchanged: supply-plane outline and DQS0 In2 width only
cd /media/NG/tau-fab/s2; . fixes/mk.sh; mk $1
python3 fixes/edit_board.py a/hardware/tau-zero-rpi-clone.kicad_pcb w/$1/hardware/tau-zero-rpi-clone.kicad_pcb --planes --dqs0 0.105
fixes/run.sh $1
