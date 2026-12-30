"""Drafts B28 to B31 on any board: from each supply ball of a BGA to its two nearest capacitors up to 5 uF, straight and through the copper.

    PYTHONPATH=<rea-hardware>/src:tools python docs/fab/common-rows/ball_way.py board.kicad_pcb NET...

The way is that of tools/rescope/cap_vias.py, the same measure as in the rows, within 6 mm of the capacitor. "none" means no way there. Zones must be filled.
"""
import math
from pathlib import Path
import sys

from rea_hardware import decap, routing
from rescope.cap_vias import way

pcb = Path(sys.argv[1])
board, values, fills = routing.load(pcb, pcb.with_suffix(".kicad_pro")), decap.values(pcb), routing.filled_zones(pcb)
arrays = {a.ref for a in routing.arrays(board)}
for net in sys.argv[2:]:
    caps = [p for p in board.pads if p.ref.startswith("C") and p.net == net and (decap.microfarads(values.get(p.ref, "")) or 99) <= 5]
    for ball in sorted((p for p in board.pads if p.ref in arrays and p.net == net), key=lambda p: (p.ref, p.num)):
        for cap in sorted(caps, key=lambda c: math.dist((c.x, c.y), (ball.x, ball.y)))[:2]:
            mm = way(board, fills, cap, ball, reach=6.)
            print(f"{net} {ball.ref}.{ball.num} {cap.ref} {values[cap.ref]}: straight {math.dist((cap.x, cap.y), (ball.x, ball.y)):.2f}, through the copper {'none' if mm == math.inf else format(mm, '.2f')}", flush=True)
