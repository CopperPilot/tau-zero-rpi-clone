# PC5 strap and PMIC interrupt escape

**2914f468 remains on fabrication hold.** [KiCad 10.0.4](checks.json) reports
45 opens in both the saved and refilled board, down from 47. Both runs
have zero other DRC errors, warnings or parity differences. ERC has no
findings. All 1,064 assigned pads are accounted for in 350 groups, with
no splits. The 65 × 30 mm outline, external connectors, standard six
layers and through-hole process are unchanged.

## What connected

![Rear routing before and after the two joins](strap.svg)

R19 moved from the header edge to the rear of U1. The boot strap from
U1.D3 to R19.2 now measures 2.591 mm. The [92 contact checks and 59 path
limits](controls_after.json) include its ground return and the PC6 pull-up.
R42.1 now reaches U1.F1 in 5.045 mm. [REA v350](https://github.com/CopperPilot/rea-hardware/pull/215)
requires both specific joins in [the route audit](scope.json). It records
PMU_IRQ_N as partial because **U2.11 remains isolated**.

An [interrupt trial through the supply layer](rejected-irq.json) reached
the PMIC but split CPU into two pad groups and SYS into three. It had
47 opens and no other rule errors. It was rejected. The retained layout
leaves all zone outlines alone. Compared to the previous checkpoint,
the SD clock to RS4 shortens from 11.001 to 10.737 mm. The PC16 path to
the flex connector grows from 28.914 to 29.454 mm. [Track and placement
changes](copper.json) add three vias net. [Prior](geometry_before.json)
and [new](geometry_after.json) geometry include nominal impedance, vias,
layer lengths, estimated delay and reference coverage.

## Factory response

Each [JLCDFM result](factory.json) covers 33 analyzed checks. The 13
Gerbers and two drill files supplied for each check matched that board's
engineering export byte for byte. The [trial ledger](trials.json) keeps
the geometry and KiCad results with the factory counts. The trace column
uses the first of two different rows both named Trace spacing, index 4.

| Board | Opens | Dangers | Warnings | Trace dangers | Pad dangers | R4 to header, mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cbe24989 | 47 | 661 | 789 | 67 | 2 | 2.113 |
| dee0d037 | 45 | 662 | 790 | 68 | 2 | 2.113 |
| 0d932f16 | 45 | 658 | 788 | 63 | 3 | 2.113 |
| a2a27c96 | 45 | 658 | 788 | 63 | 2 | 1.994 |
| 2914f468 | 45 | 657 | 788 | 63 | 2 | 2.049 |

Spreading PC16 and PI15 on the rear and PH4 and SPI1 MOSI on In2
[removed five trace dangers](spacing.json) without introducing a new
one at that step. [All 63 surviving locations](retained.json) still match
within 0.025 mm on the selected revision. The [local segment screen](route-gaps.json) dropped
from 70 to 58 pairs below 0.10 mm. Its counts use individual KiCad
segments. They are independent of the factory viewer.

![The first R4 move increased clearance to the indicator via](led.svg)

The wider escape left a [0.04 mm factory pad danger](indicator.json)
at X 140.58, Y 111.80 in board coordinates. R4.2 and the via share a
net. [REA v351](https://github.com/CopperPilot/rea-hardware/pull/216)
measures 0.045 mm between their separate outlines. Moving R4 down
fixed that gap but [introduced a 1.99 mm header danger](tht.json)
and failed the 2.03 mm regression test. That placement was rejected.

![Clearance to DP40.27 in the rejected and selected layouts](clearance.svg)

The selected R4 placement gives 2.049 mm to pin 27 with only 0.019 mm
to spare. The indicator annulus overlaps the same-net D1.2 land by
0.030 mm. The bore remains 0.045 mm outside the land. [No bore cuts a
land edge](bore335_after.json). There are 141 distinct contained faces
and four repeated pin labels. Fill, cap and drill tolerances still need
process approval. Of the [61 positive via-to-pad gaps below 0.10 mm](via-land-after.json)
all are on the same net. Copper union can change what the viewer sees.
The two live pad spacing dangers remain on the front. [Some row captions
and detailed classifications remain unresolved](modal-after.json).
A lower count does not establish DFM clearance.

## Regressions and remaining gates

- [Refined CPU estimate](refined_cpu.json) at 1 A increases from 27.228
  to 27.385 mV. Peak SYS stays at 21.736 mV and the 3.3 V plus 100 mA
  VCC_PG case stays at 43.266 mV. [SYS](refined_sys.json) and
  [3.3 V](refined_3v3.json) share the same 0.09 and 0.045 mm meshes and
  0.5 mV change limit. These are DC estimates at assumed loads.
- [DDR](ddr_after.json) retains 75 errors. The longest projected
  reference gap is 0.551 mm. [USB0 and USB1 pass their geometry screens](compare_after.json).
  USB2 still has 17.206 ps skew and a 10.641 mm protection branch.
  USB3 remains open. [Local bypass review](fixdec.json) retains 32
  findings. Startup, thermal response, RF and channel performance
  remain open.
- [Part checks](parts.json) cover 30 pin tables and 16 land patterns.
  There are 26 spacing pairs among 182 screened surface-mount parts.
  The [package check](package.json) covers 199 placements, 52 front and
  147 rear. Only R19 and R4 moved. The BOM is unchanged.
- A fresh export from the archived board at 12edcb0 matched all 15
  machine files after normalizing creation metadata. BOM and CPL
  matched exactly. `python -m pytest -q tools/test_*_6l.py` exited 0,
  40 passed. [Sourcing](../catalog-v349/README.md) still has three
  LCSC shortages against the planned five-board quantity. The estimate
  remains USD 229.29 for parts with allowance. No supplier quote,
  purchase or change to the published package.

Next check the flex USB protection pair and Bluetooth handshaking.
Require the controller contacts separately before claiming a full port.
