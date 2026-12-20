# Bluetooth audio input and redundant copper

Fabrication hold. [Measurements and baseline factory detail](record.json).
Board 47db2c13 → 5a45cfa0. Only BT_PCM_DIN changed unique segment or via
geometry, comparing straight segments without direction. REA v275 found
21 repeated straight segments. Their removal alone preserved all 484 pad
groups, both saved and refilled. Replot changes were confined to the two
outer copper files in that trial.

![Selected copper before and after](route.svg)

The 35 s completion search with an 80 s wall limit connected BT_WAKE_AP
and BT_PCM_DIN. The two-net trial reached 177 opens but increased modeled
DRAM drop from 24.027 to 26.341 mV. Wake alone reproduced 26.341 mV, so
we removed it. On DIN we removed the unused C10 escape. The first direct
diagonal left 0.064 mm to DXOUT against a 0.090 mm minimum. A 0.16 mm
straight exit before the diagonal cleared DRC. The final route uses four
vias and 17.486 mm. Check PCM timing with the remaining bus.

Independent 1 A supply mesh screens, equal U1/UD1 load shares, 85 °C
copper, 20 µm plating and 0.09 mm mesh, show CPU 27.245 → 27.768 mV,
SYS 10.474 → 10.231 mV and DRAM 24.027 → 24.027 mV. Retain the small CPU
regression for the draft and revisit the via corridor during PDN work.
These screens exclude ground return and transients.

KiCad verified U1.C10 to UW1.27 saved and refilled. 1,062 pads, 484 → 483
groups, zero splits. Opens 179 → 178, warnings 547 → 545, ERC, parity and
DRC errors zero. All 79 DDR messages unchanged. Scratch assembly export
and 13 Gerber plus two drill comparisons passed. Published fab/ unchanged.

## Outstanding work

CopperPilot MCP retrieved baseline JLCDFM details from the matching
47db2c13 viewer. Three bottom mask danger readings were 0.02, 0.03 and
0.06 mm against a displayed 0.08 mm threshold. Pad spacing includes
zero readings. These capped samples lack coordinates, so identify objects
in the viewer before changing masks. Repeat factory analysis on new copper.

Rotating U2 clockwise 90°, LP1/LP2 counterclockwise 90° and CP1/6/9
with U2 while retaining existing tracks yielded 188 opens and 98 errors
including six courtyard overlaps. Rejected. Next explore translated
inductor locations with a courtyard filter before ripping up local copper.
LX1 and LX2 remain open. Keep UW1 and the GPIO header fixed.
