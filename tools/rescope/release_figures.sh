#!/bin/bash
# The figures of TABLES.md 1d, 2c, 2f, 2g, 6b, 9, STARTUP.md, README and rea/evidence that are calculated from the board, again from a checkout.
#   PYTHONPATH=<rea-hardware>/src tools/rescope/release_figures.sh NEW_DIR [supply] [memory] [links] [start]      PYTHON names another python3, BOARD another board
# Input: hardware/tau-zero-rpi-clone.kicad_pcb. Output: one file per calculation with its command, tool commit and board md5; the last line of each is "exit N".
# It stops with exit 2 before the first calculation if rea-hardware is not at the pin of tools/release.py (PIN) or has local changes.
# Times: supply, memory and links some minutes each; start about 25. Ends with the number of calculations that failed.
set -u
cd "$(dirname "$0")/../.." || exit 1
[ $# -ge 1 ] || { sed -n 2,6p tools/rescope/release_figures.sh; exit 1; }
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-1}
py=${PYTHON:-python3}; T=tools/rescope; B=${BOARD:-hardware/tau-zero-rpi-clone.kicad_pcb}; O=$1; shift; parts=" ${*:-supply memory links start} "; bad=0
for p in $parts; do case $p in supply|memory|links|start) ;; *) echo "no part $p"; exit 1;; esac; done
# the rea-hardware that python really loads must be the clean checkout of the pin in tools/release.py, as in the release run
rea=$("$py" - <<'END'
import sys; sys.path.insert(0, "tools")
from pathlib import Path
import rea_hardware, release
at = Path(rea_hardware.__file__).resolve().parents[2]
bad = list(release.pipeline(at, *release.PIN))
if bad: sys.exit(f"rea-hardware is not the pin {release.PIN[0]} {release.PIN[1]}: " + "; ".join(bad))
print(*release.PIN)
END
) || { echo "STOP: no calculation started"; exit 2; }
echo "rea-hardware $rea"
mkdir -p "$O"; O=$(cd "$O" && pwd); md5=$(md5sum < "$B" | cut -d' ' -f1)
job() { # NAME COMMAND...
  local f=$O/$1.txt r; shift; [ -e "$f" ] && { echo "$f exists"; bad=$((bad+1)); return; }
  { echo "# tool commit $(git rev-parse HEAD)$([ -z "$(git status --porcelain -uno)" ] || echo ', CHANGED')"; echo "# rea-hardware $rea"; echo "# board md5 $md5"; echo "# command: $*" | sed "s#$O#OUT#g; s#$py#python3#"; } > "$f"
  "$@" >> "$f" 2>&1; r=$?; [ "$(md5sum < "$B" | cut -d' ' -f1)" = "$md5" ] || r=8; echo "exit $r" >> "$f"; echo "$(basename "$f") exit $r"; [ $r = 0 ] || bad=$((bad+1)); }
if [[ $parts == *" supply "* ]]; then
  job supply "$py" $T/pdn.py "$B" --json "$O/supply.json"; job supply_balls "$py" $T/pdn.py "$B" --balls; job supply_steps "$py" $T/supply_steps.py "$B"
  job dc_margins "$py" $T/dc_margins.py "$B"; job rail_case "$py" $T/rail_case.py "$B"
fi
if [[ $parts == *" memory "* ]]; then
  job ddr_gate $T/ddr_gate.sh "$B" "$O/ddr"; job ddr_gnd_vias "$py" $T/ddr_gnd_vias.py "$B"; job ddr_noise_step "$py" $T/ddr_noise_step.py "$B"
  for r in capacitors planes; do
    for s in chosen odt08; do job near_${r}_$s env GNDVIA=0.635 "$py" $T/ddr_near.py "$B" $r $s "$O/near_${r}_$s.json"; done
    job high_$r "$py" $T/ddr_near.py "$B" $r high "$O/high_$r.json"
  done
  job low_drive "$py" $T/ddr_near.py "$B" capacitors ca "$O/low_drive.json"
  job ddr_sums "$py" $T/sum_ddr.py "$O"/ddr/*.json "$O"/near_*.json "$O"/high_*.json "$O/low_drive.json"
fi
if [[ $parts == *" links "* ]]; then
  for p in usb hdmi; do job $p "$py" $T/pair_link.py $p "$B" --json "$O/$p.json"; done
  job usb_geo "$py" $T/usb_geo.py "$B"; job usb_length "$py" $T/usb.py "$B"; job switch_nodes "$py" $T/lx_coupling.py "$B"; job wifi_neighbours "$py" $T/rf_neighbours.py "$B"
  job antenna_copper "$py" $T/antenna.py "$B"; job antenna_match "$py" $T/antenna_match.py; job antenna_link "$py" $T/antenna_link.py "$B"
  job control_paths "$py" $T/control_paths.py "$B"; job serial $T/serial_timing/run.sh "$B" "$O/serial"
fi
if [[ $parts == *" start "* ]]; then
  job start_copper "$py" $T/start_copper.py "$B" $T "$O/start_copper.json"; job start_pairs "$py" $T/start_pairs.py "$B" $T
  job start_cases "$py" $T/start_cases.py $T; job start_limits "$py" $T/start_limits.py $T
  job start_path "$py" $T/start_path.py $T "$O/start_path.json" 36 45 60; job start_path_70 "$py" $T/start_path.py $T "$O/start_path_70.json" 36 45 60 eff=0.70
  job start_two "$py" $T/start_two.py $T "$O/start_two.json" 36 35.3 79; job start_two_1 "$py" $T/start_two.py $T "$O/start_two_1.json" 36 0.1 70
  job start_two_70 "$py" $T/start_two.py $T "$O/start_two_70.json" 36 35.3 79 eff=0.70
fi
echo "$bad failed"; [ $bad = 0 ]
