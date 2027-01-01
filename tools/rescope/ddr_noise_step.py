"""Noise that the DDR commands take before their margin falls by a step: added to both levels of the receiver until a line has under 500 ps.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/ddr_noise_step.py BOARD.kicad_pcb

Input: the board with its .kicad_pro. Return through the capacitors only, edge 114 ps, 3 pF at the SoC, 1.3 pF at the memory.
Output: per drive strength the margin now, the last noise before the step in mV, and the margin and net just after it. Under a minute."""
import sys; import ddr_eye as d; from pathlib import Path; from rea_hardware import routing, sexpr
d.set_clock(480e6); f=Path(sys.argv[1]); bus=d.Bus(routing.load(f,f.with_suffix('.kicad_pro')),root=sexpr.load(f),joined=False)
nets=[n for n in bus.write if d.role(n)[0]=='CA']; L=d.LEVEL['CA']
for zs in(29.,34.,40.):
    found=None
    def worst(mv):
        global found
        rows,found=d.judge(bus,'command',dict(zs=zs,rise=114.,cs=3.,rtt=None,cl=1.3),nets,('DDR_CK_P','DDR_CK_N'),(L[0]+mv/1e3,L[1]+mv/1e3),found)
        return min((min(v['setup'],v['hold']),n) for n,v in rows.items())
    now,low,high=worst(0.),0.,60.
    if now[0]<500 or worst(high)[0]>=500: print(f'{zs:g} ohm: {now[0]:.0f} ps {now[1]}, no step between 0 and {high:g} mV'); continue
    for _ in range(12):
        mid=(low+high)/2; low,high=(mid,high) if worst(mid)[0]>=500 else (low,mid)
    after=worst(high); print(f'{zs:g} ohm: {now[0]:.0f} ps {now[1]}; step after {low:.1f} mV, then {after[0]:.0f} ps {after[1]}',flush=True)
