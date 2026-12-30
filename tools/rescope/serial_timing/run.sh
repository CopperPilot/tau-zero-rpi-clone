#!/bin/bash
# Timing, overshoot and crosstalk of the SD card and the radio bus of one board, with the series resistors as routed. Calculated, not measured.
#   PYTHONPATH=<rea-hardware>/src tools/rescope/serial_timing/run.sh BOARD.kicad_pcb NEW_DIR        about 2 minutes. PYTHON names another python3
# SD.txt and WL.txt hold the result, with the board's md5 on the first line. No verdict: the limits stand beside the figures.
# It stops if a zone has no fill, a neighbour cannot be calculated (but for two direct voltages, rules.py) or a signal does not cross its level.
set -u
here=$(cd "$(dirname "$0")" && pwd); py=${PYTHON:-python3}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-1}
fail() { echo "SERIAL TIMING FAIL: $*"; exit 1; }
[ $# = 2 ] || fail "usage: run.sh BOARD.kicad_pcb NEW_DIR"
board=$1; out=$2
[ -f "$board" ] || fail "no board $board"
[ -f "${board%.kicad_pcb}.kicad_pro" ] || fail "no .kicad_pro beside $board"
mkdir "$out" 2>/dev/null || fail "$out exists or cannot be made. It must be new"
sum() { md5sum < "$board" | cut -d' ' -f1; }
md5=$(sum); echo "Board $board, md5 $md5"
port() {        # name, clock net
  "$py" "$here/clock_crosstalk.py" "$board" 33 "$out/$1_clock.json" "$2" > "$out/$1_clock.txt" 2>&1 &&
  "$py" "$here/line_crosstalk.py" "$board" "$1" "$out/$1_lines.json" > "$out/$1_lines.txt" 2>&1 &&
  "$py" "$here/timing.py" "$board" "$1" "$out/$1_lines.json" "$out/$1_clock.json" > "$out/$1.txt" 2>&1
}
port SD SDC0_CLK & sd=$!; port WL WL_SDIO_CLK & wl=$!
wait $sd || { tail -qn 1 "$out"/SD*.txt; fail "SD card: a script ended with an error, see $out/SD*.txt"; }
wait $wl || { tail -qn 1 "$out"/WL*.txt; fail "radio: a script ended with an error, see $out/WL*.txt"; }
[ "$(sum)" = "$md5" ] || fail "the board changed during the calculation"
for p in SD WL; do grep -h "left out" "$out/$p"_*.txt | sort -u | sed "s/^ */$p: /"; grep "^clock \|^WORST" "$out/$p.txt" | sed "s/^/$p: /"; done
echo "SERIAL TIMING DONE, board md5 $md5"
