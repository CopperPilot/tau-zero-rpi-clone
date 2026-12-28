"""Draft B1 on any board: smallest gap of the DDR single lines in their own widths, and mm of track under 2 widths.

    PYTHONPATH=<rea-hardware>/src:tools python docs/fab/common-rows/single_lines.py board.kicad_pcb [unused lines...]

For the reference board: DDR_ODT1 DDR_CS1 DDR_CKE1, which its one DRAM does not use. They are left out as lines and as neighbours.
"""
from pathlib import Path
import re
import sys

from rea_hardware import hispeed, routing
from rescope import command_space as cs

board, unused = routing.load(Path(sys.argv[1])), set(sys.argv[2:])
groups = {"commands": cs.command, "data lines, reset": lambda n: bool(re.fullmatch(r"DDR_(DQ\d+|DM\d|RST_N)", hispeed.bare(n or "")))}
for name, wanted in groups.items():
    rows = cs.flagged(board, wanted, unused)
    bad = {n: r for n, r in rows.items() if r["neighbours"]}
    print(f"{name}: {len(bad)} of {len(rows)} under 2 W, on {sum(r['mm'] for r in rows.values()):.1f} of {sum(r['length'] for r in rows.values()):.1f} mm")
    for n, r in sorted(bad.items(), key=lambda x: x[1]["widths"])[:6]:
        print(f"    {n} {r['widths']:.3f} ({r['gap_mm']:.3f} mm) to {r['nearest']} on {r['layer']} {r['at']}, {r['mm']:.1f} of {r['length']:.1f} mm")
    for limit in (1.0, 1.01, 1.02, 1.5):
        print(f"    under {limit}: {sum(r['widths'] < limit for r in bad.values())}")
    print("    beside DDR_VREF:", [n for n, r in bad.items() if "DDR_VREF" in r["neighbours"]])
