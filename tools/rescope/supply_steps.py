"""Largest load step that the capacitors hold, every capacitor at its worst, by loop frequency of the regulator and rise of the step.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/supply_steps.py BOARD.kicad_pcb [RAIL...]

Input: the board with its .kicad_pro; rails by their names in pdn.RAILS, else the six of TABLES.md section 9. Output: amperes for 10, 100 and 1000 ns. The loop frequencies are assumed."""
import sys; import pdn; from pathlib import Path; from rea_hardware import routing, sexpr as sx
f=Path(sys.argv[1]); b,r=routing.load(f,f.with_suffix('.kicad_pro')),sx.load(f); g,m=pdn.planes(r),pdn.values(r)
for n in sys.argv[2:] or('CPU','SYS','DRAM','VCC_IO','+1V8','AVCC'):
    c=pdn.RAILS[n]; q=pdn.analyse(b,r,g,m,c['net'],{n:c})[n]; A=pdn.verdict(c,q)['allowed_mV']
    for (w,k),d in sorted(q['droop'].items()):
        if w and k>=5e4: print(n,'worst capacitors, loop %g kHz:'%(k/1e3),', '.join('%g ns %.2f A'%(ns,A/1e3/v) for ns,v in d.items()),flush=True)
