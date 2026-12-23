# Eight factory spacing sites · 16b438dc

**Fabrication hold.** From [8ebfa538](../arrays-v338/README.md),
the [33 completed rows](factory.json) change from 647 dangers and
782 warnings to **639 dangers and 789 warnings**. Pad spacing goes
from 7/197 to 2/202. Via to pad goes from 3/7 to 0/9. No other row
changes. A warning can still require rework.

![Front copper and two measured sites](sites.svg)

## Correlation with the supplier viewer

CopperPilot captured the ten danger locations before moving copper and
the two remaining pad locations after. The original-axis Gerber cursor
positions include the KiCad board offset. Invert Y only. Check the layer,
reported aperture class, sizes, sample point and rounded gap against
the matching board. The automatic local coordinate hint would add a
second origin offset. [REA v339](https://github.com/CopperPilot/rea-hardware/pull/204)
preserves ambiguous, missing and unsupported locations as unresolved.
It does not clear a hit based on connectivity. [The site record](locations.json)
contains the upload board hashes, viewer values, raw gaps and via IDs.

| Site | Feature | Old mm | New mm |
|---|---|---:|---:|
| U2.4 DRAM supply | Ring | 0.057522 | 0.157515 |
| ED24.2 GND | Ring | 0.080164 | 0.125000 |
| ED22.2 GND | Ring | 0.085000 | 0.115000 |
| UW1.19 SDIO D1 | Ring | 0.098304 | 0.127727 |
| R38.1 3.3 V | Ring | 0.094379 | 0.165221 |
| C43.1 3.3 V | Drill | 0.060000 | 0.180000 |
| CU4.2 GND | Drill | 0.036558 | 0.126193 |
| CP9.2 GND | Drill | 0.073025 | 0.113026 |

All were on the same net as the adjacent pad. UW1.19 and the ANT1 gaps
all displayed 0.10 mm in JLCDFM. Only the antenna measures exactly
0.100 mm in the CAD geometry. JLCDFM still flags ANT1.1–4 and ANT1.2–3.
Preserve the [Johanson drawing, p3](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3)
during this experiment. Review the printed tolerance, mask bridges and
RF launch separately. Do not count two same-net terminals as a waiver.

## Geometry and electrical regressions

[30 placement and route trials](trials.json) include development boards
with two earlier protection footprint variants. Twelve have no other
KiCad violations. The accepted eight-site pattern is replayed against
8ebfa538. The [route delta](copper.json) replaces 30 segments with 30
segments and adds 0.451 mm of planar trace overall. The 649 through vias
retain their original size and drill distribution. No components move.
[No bore crosses a land edge](bore335_after.json). There are 139 fully
contained terminal records on 136 distinct via faces. Keep the fill and
cap requirement. The 23 via pairs with nominal gaps from 0.10 to below
0.15 mm remain under review. ED21.2 has a ring-only overlap after the
ED22 move.

The [DRAM supply drop](vdc_after.json) at 1 A changes from 18.592 to
18.501 mV, [CPU at 1 A](rails_after.json) from 26.748 to 26.750 mV and
3.3 V at 500 mA from 36.826 to 36.828 mV. These are forward-path
sensitivities on the same 0.045 mm mesh. The small changes should not be
used as measured operating margins. [DDR](ddr_after.json) retains 75
errors. The [USB](compare_after.json), [27 assembly-spacing reviews](parts.json),
[32 decoupling findings](fixdec.json) and startup evidence are open.

## Reproduction

The [saved and refilled checks](checks.json) show 64 opens, zero other
errors, zero warnings, ERC and parity clean. All 1,064 assigned pads
remain in 369 groups. A clean git archive reproduced [13 Gerbers and
two drills](package.json) after normalizing creation dates. The BOM and
CPL matched exactly. All 38 six-layer tests passed. No change in the
69 fitted part lines, 199 placements or five-board parts estimate of
$216.84. [Stock replay](stock.json) still has two retail shortages.
Board costs, assembly, attrition, freight and taxes are additional.
There is no supplier quote or release. Continue with verified route
closures, preserving critical paths and local bore clearances.
