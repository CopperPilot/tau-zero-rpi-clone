"""DDR signal vias and their nearest GND via, over 0.635 mm or not: all nets, and those that the timing model has.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/ddr_gnd_vias.py BOARD.kicad_pcb

Input: the board with its .kicad_pro. Output: the counts, the vias outside the model with their distance in mm, and the nets with more than one via."""
import sys,math; from pathlib import Path; from collections import Counter; from rea_hardware import routing
f=Path(sys.argv[1]); b=routing.load(f,f.with_suffix('.kicad_pro')); g=[v for v in b.vias if v.net=='GND']; c=b.stack.copper
D=lambda v:min(math.hypot(v.x-q.x,v.y-q.y) for q in g)
a=[v for v in b.vias if 'DDR' in v.net or 'SZQ' in v.net or 'VREF' in v.net]; m=[v for v in a if v.net.startswith('DDR_') and 'VREF' not in v.net and 'ZQ' not in v.net]
print('all',len(a),'over',sum(D(v)>.635 for v in a),'| model',len(m),'over',sum(D(v)>.635 for v in m))
for v in a:
    if v not in m: print('not in the model:',v.net,v.x,v.y,round(D(v),3))
print('nets with more than one via',{n:k for n,k in Counter(v.net for v in m).items() if k>1})
