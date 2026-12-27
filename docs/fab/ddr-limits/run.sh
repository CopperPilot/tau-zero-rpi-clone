#!/bin/bash
# run.sh NAME : DRC (refilled) and both DDR gates on workspace s2/w/NAME
cd /media/NG/tau-fab/s2; export TMPDIR=$PWD/tmp; H=w/$1/hardware; B=$H/tau-zero-rpi-clone
cp a/hardware/tau-zero-rpi-clone.kicad_pro a/hardware/tau-zero-rpi-clone.kicad_dru $H/
kicad-cli pcb drc --severity-all --format json --refill-zones --save-board -o logs/$1_drc.json $B.kicad_pcb >/dev/null 2>&1
cp a/hardware/tau-zero-rpi-clone.kicad_pro $H/; python3 fixes/drc_sum.py logs/$1_drc.json
(cd w/$1; ../../tool.sh gates --only board.ddr,board.high_speed --offline --json . > ../../logs/$1.json 2>../../logs/$1.err; /media/NG/tau-fab/rea.sh gates --only board.ddr,board.high_speed --offline --json . > ../../logs/$1_stock.json 2>/dev/null)
echo "-- stock pipeline"; python3 -I fixes/classify.py logs/$1_stock.json|tail -2; echo "-- s2/tool"; python3 -I fixes/classify.py logs/$1.json|tail -2
