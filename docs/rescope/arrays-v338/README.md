# Shared protection lands · 8ebfa538

**Engineering hold.** The [previous layout](../vias-v337/README.md)
and this one have [64 open connections](checks.json). KiCad 10.0.4
found no other DRC errors, no warnings, no schematic discrepancies and
no ERC violations on the saved and independently refilled design.
All 1,064 assigned pads remain in 369 connected groups. A clean
rebuild of the selected hardware matched 13 Gerbers and two drill
files after normalizing creation dates, plus a byte match on BOM
and CPL. All 38 six-layer regression tests passed.

![Front copper and mask near ED7](clamp.svg)

## Why change the six arrays

[TECH PUBLIC RCLAMP0524P p1 and p5](https://datasheet.lcsc.com/datasheet/pdf/255871e3104154bf4ada2e8976236f76.pdf?productCode=C907837)
show I/O on 1, 2, 4, 5 and ground on 3 and 8. The opposite terminals
6, 7, 9, 10 are NC. They cannot be treated as feed-through connections.
The manufacturer recommends one 0.40 × 1.55 mm ground rectangle.
The imported artwork left a 0.195 mm slot between two 0.40 × 0.665 mm
pads. The new project footprint leaves the imported original intact.
Both ground numbers share copper. Pin 3 owns the only mask and paste
opening. Each ground area increases from 0.532 to 0.620 mm². The other
lands change from 0.20 × 0.665 at ±0.430 to 0.20 × 0.675 mm at ±0.4375.
The courtyard covers the 2.60 × 1.10 mm maximum body and toe envelope
with at least 0.10 mm margin. Its final size is 2.80 × 1.76 mm.

[ED7, ED9, ED10, ED15, ED16 and ED17](parts.json) add 60 matched pins
and six land audits. The six-layer table covers 316 pins on 30 devices.
The [shared pin audit](shared.csv) has 427 rows. Keep these counts
separate. Registered footprint coverage reaches 151 of 199 placements.
[REA v338](https://github.com/CopperPilot/rea-hardware/pull/203) checks
the exact coincident rectangles, net and one aperture owner. It also
requires independent anchors in the supplier data. The 64 supplier
angles remain unchanged, including 42 reverse-side placements.
Ground supplier centers at ±0.43 mm fall inside the shared rectangle.
All six array rotations remain 90°, 180°, 270°, 0°, 0°, 90° in the
order above. Verify feeder orientation in assembly review.

## Measured iterations

[Ten trials and a baseline](trials.json) retain the same placement.
With only the pad change ED7.1 has 0.079201 mm to SDA against a
0.090 mm minimum. The selected two diagonal turns give 0.123454 mm
and add 0.047 mm on F.Cu with no new via. The 0.1298 mm trial moves
the adjacent section farther out for little more minimum clearance.
[Only SDA copper changed](copper.json) outside the land geometry.
The pin-one records follow the 0.0075 mm pad-center shift. All six dots
retain their positions.

The conservative spacing screen now lists **27 pairs** across 182 SMD
placements. CW20–ED16 enters at 0.990 mm vs a 1 mm recommendation.
ED15–ED17 tightens from 0.2605 to 0.198 mm in this maximum-envelope
screen. These are open reviews. No components moved. The [via report](bore335_after.json)
records 139 contained pin contacts, including three duplicate ground
labels. Grouping by hole and board face gives the same 136 physical
contacts at 129 distinct holes. No bores cross land edges.

| JLCDFM variant | Dangers | Warnings | Pad spacing dangers | Mask bridge dangers | Multiple segment warnings |
|---|---:|---:|---:|---:|---:|
| Imported 39b877fd | 651 | 778 | 7 | 2 | 0 |
| Abutting ground halves dd191df5 | 659 | 776 | 11 | 6 | 2 |
| Two full aperture definitions 4b0eda04 | 647 | 788 | 7 | 2 | 6 |
| One aperture per land 8ebfa538 | 647 | 782 | 7 | 2 | 0 |

CopperPilot captured [all 33 rows for each exact file set](factory.json).
The half-land run showed zero-gap rectangles in the pad and mask details.
The double definition produced one multiple-segment warning on the front
and five on the back. Plotting the opening once resolved those six.
Four through-hole proximity dangers now appear at warning level.
The physical spacing remains unresolved. The local [mask and stencil
test](mask_web_after.json) confirms all six central openings within
1,131 assigned mask apertures. The two remaining mask bridge dangers
require independent review.

## Remaining work

The DDR copper is unchanged. [Reference projection and delay](ddr_after.json),
[USB2 and USB3](compare_after.json), the [32 decoupling findings](fixdec.json),
[power delivery under load](rails_after.json) and [assembly spacing](parts.json)
remain open. The control checks and [local power topology](local_screen.json)
still pass. Use the exact viewer locations to close pad and drill margins,
then reroute the incomplete peripheral connections.

The [BOM change](bom_changes.json) is one footprint label only. The
[package](package.json) contains 69 lines and 199 placements, 52 front
and 147 back. The [23 Dec stock replay](availability.csv) has nominal
JLC quantities for all lines. Retail LCSC remains short on C59461 and
C17531353. The five-board fitted-parts estimate is $216.84 before
attrition, PCB, assembly, tax and freight. No supplier quote or release.
