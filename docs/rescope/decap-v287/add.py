"""Apply only in a disposable copy of the 89f11f15 checkpoint."""
from pathlib import Path
import hashlib
from rea_hardware import routing as r

board = Path('scratch/hardware/tau-zero-rpi-clone.kicad_pcb')
if not hashlib.sha256(board.read_bytes()).hexdigest().startswith("89f11f15"):
    raise ValueError("Expected the CD1 clearance trial")
items = [r.via_sexpr('+3V3', 170.75, 114.1, .4, .2)]
for net, layer, width, points in [
    ('+5V', 'In4.Cu', .5, [(174.001,97.254),(174.001,111.589),(171.39,114.2),(171.39,116.46),(170.09,117.76)]),
    ('+3V3', 'B.Cu', .3, [(172.63,115.22),(171.51,114.1),(170.75,114.1)]),
]:
    items.extend(r.segment_sexpr(net, a, b, width, layer) for a,b in zip(points,points[1:]))
r.insert_items(board, items)
