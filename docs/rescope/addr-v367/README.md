# A15 tuning and factory spacing

**Fabrication hold.** Six-layer checkpoint dfcab2de has 33 unconnected
items. [KiCad 10.0.4](checks.json) found zero other errors, warnings
and parity differences as saved and on refill, and ERC is clean.
The [net and layer comparison](scope.json) limits the change to the
copper between two fixed A15 through vias. Samsung's fitted 4 Gb
variant leaves M7 unconnected at the die. This route reserves the
existing footprint option. The comparison makes no claim about timing
inside a memory package or compatibility with another part.

![A15 on B.Cu and In2, plotted from the two boards](a15.svg)

## What changed

The rear path used 73 segments, with repetitive 0.0975 mm clearances
between adjacent turns. A same-net gap can disappear in fabrication
even when the netlist remains unchanged. The In2 path uses 18 segments
and 0.134 mm width. Earlier trial shapes conflicted with DDR_ODT.
The selected shape preserves all other nets, placements and vias.

| Measurement | [c30870c8](geometry-before.json) | [dfcab2de](geometry-after.json) |
|---|---:|---:|
| Between-via length | 18.743 mm | 12.004 mm |
| Nominal impedance of that section | 60.88 Ω | 49.96 Ω |
| Board flight, including via travel | 135.766 ps | 101.537 ps |
| Difference from CK mean | +33.661 ps | −0.568 ps |
| Unused barrel per through via | 0 | 0.814 mm |
| Total parallel gaps below 0.102 mm | 43.546 mm | 37.026 mm |
| Single-ended DDR copper outside nominal band | 715.421 mm | 696.678 mm |
| DDR errors with every routed width checked | 75 | 74 |

The impedance calculation assumes uniform cross sections. The remaining
1.168 mm of A15 on F.Cu is still outside the 45–55 Ω band. The earlier
dominant-width check reported 73 DDR errors on this candidate. The
[revised parent](ddr_before.json) and [candidate](ddr_after.json)
include each width and layer, so A15 stays open for electrical review.
The unused plated tails, package delays, coupling and loads are excluded
from flight estimates. The longest A15 interruption on the moved layer
remains 0.276 mm at a via clearance. The 91 [other DDR projections](projection.json)
on 51 nets have no regression. USB still has [open work](compare_after.json).
The three [3.3 V](refined_3v3.json), [SYS](refined_sys.json) and
[CPU](refined_cpu.json) forward drop comparisons show no change against
the parent at either mesh pitch.

## Correlating the markers

[REA v367](https://github.com/CopperPilot/rea-hardware/pull/232) detects
[17 fewer close parallel segment pairs](parallel.json), all on A15.
The 0.102 mm diagnostic threshold is independent of factory acceptance.
Before the change, [54 of 61 markers](mapping.json) in the second
spacing row were within 25 µm of a parallel span, including 10 of the
11 on A15. The geometry screen excludes bends with no parallel overlap.

CopperPilot retrieved [33 completed JLCDFM rows](factory.json) on both
boards. Dangers fell from 615 to 604 and warnings stayed at 880.
[All 60 sites in the first spacing row](spacing.json) matched. In
[the second spacing row](spacing-secondary.json) 11 rear sites vanished
and zero new sites appeared. All 50 remaining danger locations were
read back. Only the B.Cu and In2 plots differ in the [archive comparison](normalized-archives.json).
Three other [detail tables](modal-after.json) still have display limits.
The totals describe viewer findings. They do not establish factory disposition.

A clean checkout reproduced [all 15 machine files, BOM and CPL](package.json)
after normalizing export times. The 41 board tests passed. Both focused
DDR tests also passed after adding an A15 spacing regression. Parts,
assembly sides, stack and process remain unchanged. There is no updated
supplier price or release package.
