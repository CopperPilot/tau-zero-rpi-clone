# JLCDFM review and AP6212 branches

**Fabrication hold.** Starting with 9cc2732, CopperPilot MCP and its
JLCPCB skill submitted engineering Gerber and drill archives only. The
[verification record](verification.json) contains board and archive hashes,
all returned problem rows and independent replot comparisons. No cart,
order, quote confirmation, BOM or placement submission.

| Revision | Vias | Opens | JLCDFM danger | JLCDFM warning |
|---|---:|---:|---:|---:|
| 9fbb0a50 | 644 | 193 | 906 | 781 |
| 21c78625 | 639 | 193 | 888 | 780 |
| f61c9d19 | 642 | 190 | 888 | 779 |

All three runs analysed 34 checks. Counts are the viewer's displayed
totals. Rows can be capped by layer and some labels are missing or repeated.
They do not count independent electrical defects. The older review on
405f3f26 had 814 danger and 722 warning flags. The current board still
exceeds those totals. Recheck trace spacing and solder mask exposure on the
new routes before release.

## Close drill pairs

![Five via pairs before and after](vias.svg)

Five newly reported plated-hole spacing warnings displayed 0.2 mm. The
local scan found five same-net pairs of 0.25 mm drills about 0.45 mm apart
at U61, R39, RH14, RC3 and CS12. Each extra via joined the existing via
or its pad by a short track. Removing those five vias and their five tracks
preserved all 498 physical pad groups. The spacing warning row disappeared.
Via-to-pad danger flags fell from ten to five and pad-spacing danger flags
from 68 to 55. Pad-spacing warnings grew from 146 to 150. These changes
need review against actual process limits. Current sharing through the
remaining power vias is still to be qualified.

## Radio branches

![AP6212 branches before and after](radio.svg)

Seven simultaneous through-via candidates closed seven gaps but caused
clearance errors and shorts including LINEOUTR and SPI1_CS0_N. Rejected
CP12, CP1, R5 and R6. Kept three 0.45/0.25 mm filled and capped via sites.
Saved and refilled KiCad connectivity confirmed UW1.12 to R15.1,
UW1.34 to RW21.1 and UW1.14 to RW4.2. All three nets are partial.
WL_REG_ON still needs U1.A2, BT_REG_ON needs U1.B2, and WL_SDIO_D2
needs the existing signal trace. Power-up sequencing is unverified.
The via-in-pad warning count changed from 53 to 52. This does not verify
solderability. Review the actual module and resistor lands with assembly.

KiCad 10.0.4 reported zero ERC violations, DRC errors and schematic parity
issues, 547 warnings and 190 opens saved and refilled. 1,062 pads,
498 → 495 groups, zero splits. Replot matched 13 Gerber and two drill files.
The REA DDR report remained identical with 79 messages. No DDR signal
geometry changed. The normalized supply-only solve at 85 °C, 20 µm
barrels and 0.09 mm mesh, 1 A split evenly among connected processor and
RAM loads per rail, showed CPU 26.90 → 27.08 mV, SYS 10.43 → 10.43 mV,
DRAM 24.03 → 24.03 mV. At 0.15 mm pitch the CPU change was also +0.18 mV.
These are comparisons only. The +3V3, I/O and +1V8 rails remain incomplete.

Next address PMIC switching and bypass loops, radio paths to U1, remaining
power islands, USB and HDMI. Keep the older fab package separate.

## Shared pin audit

Run `python tools/check_pinmaps.py --shared-six-layer` with REA installed.
[427 symbol pin functions](shared-pins.csv) across 18 components matched
the existing pin tables. H616 (284 balls) and the U4/U5 grids matched
within 0.001 mm. For the six-layer assembly the two switches are on B.Cu,
so mirror local Y before the 0° and 90° board rotations respectively.
Connector pitch checks and DP40 power assignments passed. This does not
verify CPL rotation or the suitability of every land. The AP6212 and
Samsung DDR3L are excluded from the shared-part check and require
independent manufacturer maps. No old radio table was applied to UW1.

The earlier whole-board second pass had no saved result. A separate
three-pass retry on 9fbb0a50 reached the 600 s budget (exit 124) without
changing the scratch PCB. No router copper was accepted from that run.
Use targeted rail and signal trials from f61c9d19 next.
