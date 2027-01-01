#!/bin/bash
# Memory timing of one board at the shipped settings: the runs behind the DRAM table of docs/fab/electrical/TABLES.md section 9, then the verdict.
#   PYTHONPATH=<rea-hardware>/src tools/rescope/ddr_gate.sh BOARD.kicad_pcb NEW_DIR        about 7 minutes. PYTHON names another python3
# Exit 0 only if all four runs ended well and every judged margin is above 0. The last line says "DDR GATE PASS, board md5 ..." (release.py reads it) or "DDR GATE FAIL: why".
set -u
here=$(cd "$(dirname "$0")" && pwd); py=${PYTHON:-python3}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-1}
fail() { echo "DDR GATE FAIL: $*"; exit 1; }
[ $# = 2 ] || fail "usage: ddr_gate.sh BOARD.kicad_pcb NEW_DIR"
board=$1; out=$2
[ -f "$board" ] || fail "no board $board"
[ -f "${board%.kicad_pcb}.kicad_pro" ] || fail "no .kicad_pro beside $board"
mkdir "$out" 2>/dev/null || fail "$out exists or cannot be made. It must be new: ddrset.py keeps an old result as it is"
md5=$(md5sum < "$board" | cut -d' ' -f1)
echo "Board $board, md5 $md5"; echo "$md5" > "$out/board.md5"
for ret in capacitors planes; do
  for set in chosen odt08; do
    file=$out/ddr-$ret-$set.json
    "$py" "$here/ddrset.py" "$board" "$here" $ret $set "$file" || fail "run $ret $set ended with exit code $?"
    "$py" -c 'import json, sys; sys.exit(not json.load(open(sys.argv[1])))' "$file" 2>/dev/null || fail "run $ret $set left no readable result"
  done
done
[ "$(md5sum < "$board" | cut -d' ' -f1)" = "$md5" ] || fail "the board changed during the calculation"
"$py" "$here/ddr_margins.py" "$out" || fail "a margin is not positive or a case is missing, see the lines above. Board md5 $md5"
echo "Calculated margins only: the memory timing is accepted by the owner, not proven."
echo "DDR GATE PASS, board md5 $md5"
