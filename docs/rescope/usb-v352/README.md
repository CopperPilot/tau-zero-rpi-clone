# Flex USB protection and the AP6212 escape

**Engineering hold on 18257d36.** Six fewer [KiCad opens](checks.json)
leave 39. Both saved and independently refilled checks have zero other
errors, warnings or schematic differences. ERC is clean. The same 1,064
assigned pads now form 344 groups, down from 350. The [route audit](scope.json)
requires all six new joins and preserves all previous pad connections.
Only one existing In4 ground zone was allowed to change. It now extends
under the USB escape. The outline and six-layer process are unchanged.

| Candidate | KiCad opens | JLCDFM danger | Warning | Through vias |
| --- | ---: | ---: | ---: | ---: |
| 2914f468 · PC5 | 45 | 657 | 788 | 670 |
| 93096a7c · ED15 and RTS | 41 | 660 | 789 | 674 |
| f79a0193 · TX | 40 | 658 | 792 | 676 |
| 18257d36 · clock | 39 | 652 | 791 | 675 |

[Saved and refill results](trials.json) and [all 33 factory rows for each upload](factory.json)
are bound to the board and plot hashes. The short file labels identify
engineering uploads. The manufacturing release remains unchanged.

## Two partial USB nets

![J1 and ED15 escape before and after](usb.svg)

J1.4 now reaches ED15.2 and J1.3 reaches ED15.1. These are USB 2.0
signals on controller port 3. **U1.L20 and U1.L19 remain disconnected.**
The [first route](usb_early.json) had 5.13 ps skew to the clamps.
Moving both transitions reduced skew but [uniform 0.125 mm conductors](usb_uniform.json)
reached 105.18 Ω where the reference moved away. In the [retained layout](usb_after.json)
local sections widen to 0.16 mm. The modeled 5.415 mm of paired line
spans 90.21–93.57 Ω. About 1.10–1.24 mm per leg is outside that model.
To ED15, D+ is 8.154 mm and D− is 8.023 mm including the via spans.
Estimated skew is 0.709 ps, and the worst projected reference gap is
0.0654 mm. The narrowed gap and skew are local results. End-to-end SI
and compliance remain open. USB0 and USB1 retain both orientation
passes. USB2 retains 17.206 ps skew and a 10.641 mm protection branch.

![Silk clipping at the new vias](legend.svg)

The 41-open trials had identical copper. Via clearance erased the ED17
mark and clipped ED15. The first relocation still lost 29.5% of the
ED15 dot. The [final package check](package.json) verifies all 21 marks.

## Complete radio nets

![Bluetooth escape and pull-up](tx.svg)

The intermediate 40-open trial joined TX and both branches of RTS. The
D1 bend moved out of the way of TX. Moving the RTS via near UW1.41
introduced a new 0.09 mm pad-spacing danger. The rear pull-up and via
then moved again. At 39 opens the [measured paths](signals_after.json)
are 7.858 mm for U1.B4 to UW1.42 and 7.364 mm for U1.B3 to UW1.41,
up from 7.195 mm in the [TX trial](signals_tx.json). R5.2 is joined at
both ends. Bluetooth RX and CTS remain open.

![SDIO clock and R33 placement trials](clock.svg)

The radio side of R33 was already joined. Joining U1.A6 to R33.2 on
the [front](clock_front.json) used zero transitions but brought R33 within
0.442 and 0.212 mm of U1 and UW1 against the 1 mm [spacing screen](front-spacing.json).
The [rear placement](clock_after.json) gives up 3.343 mm and adds two
layer changes relative to that trial. Its total 17.094 mm, 101.955 ps
includes both copper paths and excludes the device, resistor and load.
Command length rose from 19.036 to 19.984 mm. Data 2 is still open.
[113 saved/refilled contacts and 79 path budgets](controls_after.json) pass.

## Factory and electrical limits

- CopperPilot read each named JLCDFM upload. The [detail reader](details-after.json)
  matches all 61 displayed danger locations in trace-spacing row 4 and
  both front pad-spacing dangers in row 12. The latter persist at board
  coordinates (146.45, 90.69) and (146.45, 91.29) mm, displayed as 0.10 mm.
  The added UW1.41 site at (136.05, 105.99) is gone. The [TX change](spacing_tx.json)
  removed two trace markers. The [clock change](spacing_after.json)
  shifted one marker on the existing rear command/data gap. Factory
  details remain incomplete because of [unnamed checks and display limits](modal-after.json).
  Dangers fell by five overall while warnings rose by three.
- [Local checks](local.json) retain 26 spacing pairs among 182 screened
  SMD bodies. Seventeen placements are outside this screen. No new
  via size or layer span. [Bore review](bore335_after.json) finds no
  partial intersections, 141 distinct contained contacts and four
  additional labels on shared bores. Fill, plating, mask and assembly
  acceptance remain open.
- The 0.045 mm [DC mesh](rails_after.json) at 85 °C puts estimated
  CPU loss at 27.446 mV and SYS at 21.850 mV at 1 A each, up 0.061
  and 0.114 mV from the [prior board](rails_before.json). The 500 mA
  module case falls from 35.944 to 35.759 mV. With 100 mA at VCC_PG,
  the 3.3 V maximum falls from 43.266 to 43.082 mV. These are assumed
  static loads. Input transients, startup, thermal and RF remain open.
- [DDR](ddr_after.json) retains 75 errors and a worst projected reference
  gap of 0.551 mm. [Decoupling](fixdec.json) retains 32 findings.
  [Part checks](parts.json) cover 30 pin tables and 16 land patterns.
  The BOM did not change. [Only R33 and R5 changed in the CPL](copper.json).
  Of 199 placements, 51 are front and 148 rear. Check all in the
  factory assembly preview. [Prior stock snapshot and estimate](../catalog-v349/README.md)
  need refreshing at release. There is no supplier quote.

## Reproduction

Using KiCad 10.0.4, [REA v352](https://github.com/CopperPilot/rea-hardware/pull/217),
[v353](https://github.com/CopperPilot/rea-hardware/pull/218) and
[v354](https://github.com/CopperPilot/rea-hardware/pull/219) in the 23 Dec workspace:

- `bash check354 at3540` exited 0. The completed measurement retains
  [39 unconnected items](checks.json). `python proof354 pz83 at3540`
  exited 0 and [retains every required join](scope.json).
- `bash paths354 pz83 ao3540 aj3532 at3540` exited 0 and recorded
  `rea-hw route-paths` exit 1 on each board for open D2.
  `bash posit354` exited 0 for the three completed paths on each clock trial.
- `bash get351 354d 18257d36 f79a0193` and the read-only CopperPilot
  `bash route354detail` exited 0. The REA `check-jlcdfm` commands for
  [the summary and details](details-after.json) and [modal identification](modal-after.json)
  returned 1. The location extracts do not cover all warning tabs.
- `bash reverify 354 at3540` on the archive of 6b185e0 exited 0.
  All 15 timestamp-normalized Gerber and drill outputs and the BOM
  and CPL matched. `python -m pytest -q tools/test_*_6l.py` passed all
  40 tests on that archive. The earlier replays at 17160da and 77e7dd0
  also passed 40 tests each. The published package was not replaced.
