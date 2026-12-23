# Bluetooth RX and local CPU decoupling

**Engineering checkpoint d5329c26 remains on hold.** [KiCad 10.0.4](checks.json)
reports 37 unconnected items, down from 38. Schematic ERC is zero. Both
saved and freshly refilled boards have zero other DRC errors, warnings
or schematic differences. The [scope report](scope.json) verifies U1.A4
to UW1.43 in both states. One complete net was gained across 1,064
assigned pads. No previous connection split.

![Front and inner copper on the two RX trials](rx.svg)

## Freeing the corridor at the radio

The [previous revision](../sdio-v355/README.md) connected all six
SDIO lines. SPI select lines and the UART escapes still boxed in RX.
Exchanging the inner SPI lanes, moving TP1, R4 and R5, and changing
the TX and RTS exits let RX use two transitions. The [first routed
attempt](overlength-checks.json) reached 37 opens but put the R5.2
branch at 7.556 mm and CS0 at 23.281 mm. Both exceeded the [existing
budgets](overlength.json). A [shorter trial](jog-checks.json) left
a [47.126° segment and 0.050 mm retrace](jog.json). Both were rejected.

[REA v356](https://github.com/CopperPilot/rea-hardware/pull/221) now
checks headings and retracing on changed lines. The [revised
geometry](geometry_after.json) uses 0.10 mm RX traces on F.Cu and
In2.Cu. Of 7.696 mm of planar copper, 6.567 mm projects onto at least
one nominated ground plane. Transitions and plane voids need review.
The nominal single-ended estimates are 60.9 and 57.9 Ω respectively.
[Pad-to-pad measurement](signals_after.json) gives 9.075 mm and 61.68 ps
including via travel. These calculations exclude package and receiver
behavior. RX is single-ended.

| Board path | [Previous mm](signals_before.json) | [Current mm](signals_after.json) | Local limit mm |
|---|---:|---:|---:|
| U1.A4 to UW1.43, RX | open | 9.075 | 10 |
| U1.B3 to R5.2, RTS branch | 6.995 | 6.994 | 7 |
| U1.B3 to UW1.41, RTS | 7.364 | 7.713 | 8 |
| U1.B4 to UW1.42, TX | 7.974 | 7.873 | 8 |
| U1.B14 to DP40.24, CS0 | 22.776 | 22.985 | 23 |
| U1.A12 to DP40.26, CS1 | 22.880 | 22.934 | 23 |

[REA v357](https://github.com/CopperPilot/rea-hardware/pull/222) counts
0.6897 mm of barrel to the front face of each header pin. The remaining
CS0 margin is only 0.0154 mm. These are comparison limits on this layout.
The [control checks](controls_after.json) pass 117 contacts and 83 lengths.

## Resolving the new factory danger

![Front CS5 pad clearance and matched rear connections](caps.svg)

The first RX layout moved a ground via to make room for the SPI escape.
JLCDFM identified a [0.03 mm gap at x 139.32, y 111.73](pad-33b116fc.json)
by CS5.2. A front-side trial moved the capacitor farther from the CPU.
Placing CS5 beneath U1 instead shares two existing through vias. The
nearest supply ball moves from 6.616 mm away to 0.908 mm. The supply and
ground pad-to-via distances increase from 0.266 and 0.445 to 0.503 mm
each. The wider matched 0.24 mm connections have [verified feeds](fixdec.json).
The CPU now has one local 100 nF capacitor within the 5 mm screening
radius. Decoupling findings fall from 32 to 30. Placement alone cannot
establish transient impedance.

At the refined 45 µm mesh, maximum incremental drops are −0.0034 mV on
[CPU](refined_cpu.json), +0.0974 mV on [SYS](refined_sys.json) at 1 A each
and +0.0723 mV on [3V3](refined_3v3.json) with the 100 mA PG load case.
All pass the 0.5 mV change and mesh sensitivity screens. These are
steady-load copper calculations at 85 °C with a 20 µm plated wall.
Startup, return impedance and thermal behavior remain separate work.

| JLCDFM review | Dangers | Warnings | Pad spacing dangers |
|---|---:|---:|---:|
| 8ce11911 before | 649 | 793 | 2 |
| 33b116fc RX, CS5 on front | 650 | 799 | 3 |
| d5329c26 RX, CS5 on rear | 649 | 800 | 2 |

Each [factory review](factory.json) completed all 33 rows. The [remaining
two pad sites](pad-d5329c26.json) are at ANT1. The seven additional
warnings comprise four pad spacing, one via within pad and two openings
exposing trace. There are [60 trace spacing danger sites](spacing_after.json)
in row 4. Additional [detail](factory-details.json) is partial due to
viewer limits and [unnamed groups](modal-after.json). CopperPilot MCP
confirmed the active label and retrieved the detail views. The authenticated
DFM upload used a 15-file Gerber and drill archive without BOM or CPL.
For the intermediate 33b116fc run the first browser upload returned the
JLCPCB quote page. Receipt there could not be established. The guarded
retry and the d5329c26 upload were restricted to the named JLCDFM page.
No order or quote was requested.

The [local screen](local.json) has 25 tight pairs among 182 classified
placements, down from 26. CS5 to U1 had only 0.414 mm on the front.
[Trace pairs below 0.10 mm](route-gaps.json) fall from 49 to 46.
[Same-net via-to-land gaps](via-land.json) below 0.10 mm fall from
59 to 58, while all gaps below 0.15 mm rise from 267 to 271. The
[676 through vias](bore335_after.json) include 142 fully contained
via faces, up from 141. R5.2 uses a centered bore. Fill, capping,
solderability and unreviewed factory findings still block release.

## Verification and remaining work

- The lab run used `bash check357 db3570` with `bo3550` as baseline.
  The exporter stopped at a stale CS5 side declaration. Both the
  manufacturer and supplier maps now specify bottom placement.
  `bash rerun357 db3570` passed the corrected export. The regression
  compares the board side of every declared six-layer land assignment.
- `python proof357 bo3550 db3570`, `bash paths357 db3570` and
  `bash onetime356 db3570` cover scoped changes, terminal paths and
  rail comparisons. [DDR](ddr_after.json) retains 75 errors with
  a maximum 0.551 mm projected gap. [USB2](compare_after.json)
  exceeds skew and branch targets. [USB3](usb_after.json) has two
  open controller legs. [RF geometry](aperture.json) passes its local
  window check. No measurement of radiation efficiency is available.
- `bash reverify 357 db3570` on a clean archive of 3f4727c reproduced
  all 15 normalized plots and drills, BOM and CPL. All 40 six-layer
  tests passed. [Three fitted positions changed](copper.json).
  The [package](package.json) has 50 front and 149 rear placements,
  64 supplier angle matches and an [unchanged BOM](bom_changes.json).
  [Stock evidence](stock.json) is the archived 69-line estimate.
  LCSC retail is short on three lines. Five-board parts estimates
  remain $216.84 fitted and $229.29 with allowance. The factory
  has supplied no confirmed price. Published manufacturing data
  remains untouched.
