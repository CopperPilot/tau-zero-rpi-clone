"""Margin of every direct voltage in rea/critical.json, section dc_drop, on a board: what the copper leaves, and where it is lost.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/dc_margins.py BOARD.kicad_pcb [TEXT...]

Input: the board with its .kicad_pro, rea/critical.json. Output: margin in mV, load, drop by net in mV; the three least of each rail and all under 0, or every row with one of the texts in its name."""
import json, sys
from pathlib import Path
from rea_hardware import routing
from rea_hardware.gates import GateResult, dc_drop
import rea_hardware.gates.critical      # noqa: F401, before the use of dc_drop
pcb=Path(sys.argv[1]); cfg=dc_drop.Profile(**json.loads((Path(__file__).resolve().parents[2]/'rea/critical.json').read_text())['dc_drop']); r=GateResult('dc','x','y')
dc_drop.check(routing.load(pcb,pcb.with_suffix('.kicad_pro')),cfg,r); seen={}
for m,p,row in sorted(((row['margin_mV'],p,row) for x in r.metrics['dc_drop'].values() for p,row in x['budgets'].items()),key=lambda t:t[0]):
    g=p.split()[0]; seen[g]=seen.get(g,0)+1
    if any(k in p for k in sys.argv[2:]) if sys.argv[2:] else seen[g]<=3 or m<0: print('%8.2f %-18s'%(m,p),{k.split('/')[-1]:round(v,2) for k,v in row['path_mV'].items()})
