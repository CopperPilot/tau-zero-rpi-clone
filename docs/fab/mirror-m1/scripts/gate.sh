#!/bin/bash
# gate.sh BOARD NAME : board.ddr + board.high_speed on a copy of the workspace, findings to work/NAME.gate.json
R=/media/NG/tau-fab/m1; W=$R/work/ws-$2; rm -rf $W; mkdir -p $W; cp -r $R/hardware $R/rea $W/; [ -d $R/fab ] && cp -r $R/fab $W/
cp $1 $W/hardware/tau-zero-rpi-clone.kicad_pcb
# placement M mirrors the stack roles: In1 power, In2 GND, In3 signal, In4 GND
case $2 in M*) sed -i '433,437{s/In1.Cu: GND/In4.Cu: GND/;s/In3.Cu: GND/In2.Cu: GND/;s/In4.Cu: +1V35_VCC_DRAM/In1.Cu: +1V35_VCC_DRAM/}' $W/rea/spec.yaml;; esac
cd $W && /media/NG/tau-fab/rea.sh gates --only board.ddr,board.high_speed --offline --json . > $R/work/$2.gate.json 2>$R/work/$2.gate.err
