# PMIC, Bluetooth and microSD routing trials

**Fabrication hold.** Starting board f61c9d19 at 8dff7b1. The accepted
board 47db2c13 has 179 open connections, down from 190. We used two
targeted completion runs, each with a 35 s search budget and a separate
wall-clock limit of 85 and 75 seconds respectively. No existing copper
was removed. The accepted changes add 116 tracks and vias in total.

![Selected control nets before and after](map.svg)

| Net | Opens before → after | Total track mm | Total vias |
|---|---:|---:|---:|
| ILIM | 1 → 0 | 2.681 | 2 |
| BT_REG_ON | 1 → 0 | 4.515 | 1 |
| PMU_SCK | 2 → 0 | 44.134 | 4 |
| SDC0_DET_N | 4 → 0 | 44.015 | 6 |
| PMU_IRQ_N | 2 → 1 | 17.928 | 2 |
| PWRON | 3 → 1 | 10.478 | 1 |

The card detect line reaches all five pads. This does not verify the SD
bus. U2.11 and U2.14 remain open on the two partial nets. Moving RP5
toward the PMIC at (132.13, 96.5525) mm conflicted with TYPEC1 shield
pad 4 and disconnected RP5.1 from its I/O supply island. Keep the long
pull-up branch for now and review it with the I/O plane split. The router
rolled back TYPEC1_CC1 on DRC. PMU_SDA and WL_REG_ON still need escapes.
The LX1 and LX2 power connections are outstanding.

The first trial reached 182 opens. The second added SDC0_DET_N and
reached 178. A Bluetooth CTS via near (137.74, 100.225) mm pushed the
modeled DRAM supply drop from 24.026 to 26.342 mV. Removing PMU_IRQ_N
in isolation did not improve this. Removing the new CTS branch instead
restored 24.027 mV. CPU changed 27.079 → 27.245 mV and SYS changed
10.428 → 10.474 mV. These are normalized independent 1 A supply-only
models using equal load shares, 0.09 mm mesh, 20 µm via plating and
85 °C copper. No regulator, ground, transient or thermal signoff.

KiCad saved and freshly refilled checks gave zero DRC errors, zero
schematic parity issues and 547 warnings. ERC zero. 1,062 pads and
495 → 484 groups with no splits. The DDR screen output remained
identical (79 messages). Independent replot matched six copper layers,
seven other Gerbers and two drill files. This engineering review excludes
BOM and placement files. [Verification data](verification.json).

## Assembly export

The earlier C2912103 Hynix 200-ball rotation map blocked the six-layer
export. Replaced it with C2940213 (96 Samsung lands) and added C2798300
(47 AP6212 lands) from the cached EasyEDA exports. The map includes
source file hashes. Unique top-side rotations within the REA 0.025 mm
tolerance are UD1 180° and UW1 270°. This verifies supplier footprint
coordinates against PCB lands, not datasheet pin functions or actual
assembly orientation at the factory.

The [scratch package check](package.json) passed with 70 distinct LCSC
codes and 198 placements (92 top, 106 bottom). CopperPilot offline
preflight returned zero errors and warnings with those CSV files. No
BOM or CPL was sent. Stock, price, supplier DFM and signoff remain open.
The old published fab/ files were left unchanged.

## Supplier review remains open

CopperPilot submitted only the 15-file engineering archive for 47db2c13.
JLCPCB detected six layers and 30 × 65 mm on the first upload. The
Gerber Viewer did not open within 60 s. On retry the upload command
reported success with no detected board and the DFM click timed out
after 10 s. The account was still signed in. REA rejected that result
as invalid. No current defect count is available.

An intermediate 182-open trial also returned all 30 checks unanalyzed
after 240 s. REA v273 now rejects this as evidence of completed analysis.
Keep the prior findings tied to f61c9d19. On the next review confirm
the archive identity and detected stack before opening the viewer,
then verify check coverage before comparing individual findings.
