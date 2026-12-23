# Boot flash routed on the six-layer candidate

**Engineering checkpoint cbe24989. Fabrication remains on hold.**
The [saved and refilled checks](checks.json) identify the board by SHA-256.
The clock and data-out links between U1 and U61 cut 49 opens to 47.
Neither check has other errors, warnings or schematic mismatches. ERC
is clear. All 1,064 assigned pads are accounted for in 352 connected
groups, with no splits. No production outputs changed.

## Escape and supply tradeoff

The first complete escape diverted flash data-in onto the CPU power
layer for 2.807 mm. That raised the worst estimated CPU drop from
27.175 to 28.141 mV at 1 A. Reshaping the CPU zone recovered it to
[27.154 mV](inner-rails.json). That branch deliberately changed one
zone on In4. [REA v347](https://github.com/CopperPilot/rea-hardware/pull/212)
[rejected the unapproved zone change](zone-lock.json) and accepted
[explicit permission for this UUID, net and layer](zone-allow.json).

![Two measured processor escapes with the data-in detour marked](flash.svg)

The selected route passes between C1 and D1 on the front. It preserves
every zone outline and takes one via out of the data-in path compared
with the inner-layer experiment. The [scope audit](scope.json) checks
the rip-up list, locked copper and completed connections. R38 moved
along the back to U61. [Placement and copper deltas](copper.json)
show the one placement change and a net increase of two through vias
over the 49-open board. [The BOM](bom_changes.json) is unchanged.

| Link | Previous mm | Selected mm |
| --- | ---: | ---: |
| U1.B1 to U61.6 clock | open | 15.375 |
| U1.C1 to U61.5 data out | open | 8.938 |
| U1.D1 to U61.1 chip select | 34.204 | 15.138 |
| U61.1 to R38.2 pull-up | 15.874 | 1.474 |
| U1.D2 to U61.2 data in | 21.007 | 21.197 |
| U61.2 to R23.2 | — | 1.723 |
| R38.1 to U61.3 supply | — | 3.594 |

The [control tests](controls_after.json) now exercise 85 contacts and
52 bounded paths, up from [78 and 45](controls_before.json).
[REA v348](https://github.com/CopperPilot/rea-hardware/pull/213)
checks both chip-select legs via U61.1 and their combined 16.612 mm
against a 17 mm design regression budget. Pin-center walks include
travel on pads. [The track inventory](geometry_after.json) instead
sums drawn segments, with separate layer spans, nominal impedance
estimates and projected ground coverage. The clock uses three vias.
Its 2.596 mm rear section has no projected ground on adjacent In4.
That discontinuity and the device and package assumptions need
electrical review. The walk limits alone cannot establish signal integrity.

## Factory feedback and the second clock route

![Measured front and rear clock gaps on the two uploads](clockgap.svg)

JLCDFM returned [33 completed checks per upload](factory.json). The first
flash escape b5962601 added a danger in the unnamed row at zero-based
index 11. The [location comparison](row11.json) found tight clock copper
at U1.B2 and the rear PC15 via. The second escape widened those gaps by
45 and 47.5 µm. The [repeat location check](row11-final.json) matched
all 104 remaining dangers within 0.025 mm by layer, object pair, value
and position. The only two missing locations were those edited gaps. The clock walk grew by 0.0011 mm and the sum of drawn
segments by 0.0633 mm. The first widening attempt broke the Wi-Fi
enable clearance and drill separation. It was discarded.

| Engineering upload | Opens | Dangers | Warnings | Row 11 dangers |
| --- | ---: | ---: | ---: | ---: |
| d61d97ee | 49 | 662 | 789 | 105 |
| b5962601 | 47 | 663 | 787 | 106 |
| cbe24989 | 47 | 661 | 789 | 104 |

[Detail coverage](modal-after.json) is incomplete. A missing check
caption stays unnamed. [Sampled named findings](factory-details.json)
and [local geometry](gaps.json) cannot close a supplier row.
At a 0.10 mm engineering screen the board has 799 narrow segments,
26 segment-to-land, 70 segment-to-segment and 11 segment-to-via gaps.
There are no new or worse sub-threshold pairs against d61d97ee.
[667 through vias](local.json) share one span.
[141 distinct via faces](bore335_after.json) fall inside lands, with
four shared labels and zero partial bore intersections. Verify filled,
capped construction, the [26 assembly reviews](local.json), the remaining
mask and pad findings and every component rotation at JLCPCB.

## Comparison and hold

| Case | Baseline mV | Selected mV |
| --- | ---: | ---: |
| [CPU at 1 A](rail_cpu.json) | 27.175 | 27.228 |
| [System at 1 A](rail_sys.json) | 21.736 | 21.736 |
| [3.3 V, module and 100 mA PG load](rail_pg.json) | 43.108 | 43.266 |

These are sensitivity calculations at 85 °C copper with a 20 µm
plated wall. The table uses 0.045 mm cells. The 0.090 mm replay
also meets the 0.5 mV per-load regression and refinement checks.
The absolute rail budget, dynamic regulation and startup remain open.

The [DDR comparison](ddr_after.json) still has 78 findings and the
[decoupling comparison](fixdec.json) has 32. [USB0 and USB1](compare_after.json)
retain both orientation passes. USB2 and USB3 remain open for review.
The [package check](package.json) passed. Regeneration from the clean
board archive matched 13 Gerbers and two drill files after normalizing
dates and matched the BOM and placement CSVs. All 40 six-layer tests
passed. These are engineering files with open circuits.

The Dec 23 [nominal stock snapshot](stock.json) covered 69 of 69 JLC
lines and 66 of 69 LCSC retail lines. [Fitted parts](availability.csv)
for five boards cost an estimated USD 216.84 before attrition or fees.
No supplier quote, reservation or order. Keep the 65 × 30 mm outline,
six-layer stack and external interfaces. Next route PC5 and the PMIC
interrupt without isolating either core rail.
