# Connect PWM1 and clear the new drill and pad flags

**Fabrication hold on db985286.** Compared with [d8800b34](../audio-v377/README.md),
the saved board and an independent refill each go from 28 to 27 opens.
[ERC, parity, warnings and other errors](checks.json) remain zero.
[Another refill](repeat.json) gives the same saved copper fingerprint.

![PWM1 from the H616 to DP40 pin 32](pwm1.svg)

## Keep the header identification bus intact

The [new pin requirement](controls-old-plan.json) fails on the old board.
An earlier escape joined pin 32 while breaking the ID data line rules
in [13 places](rejected-id.json). The replacement keeps SDA at 0.13 mm
on the permitted layers and preserves its two 0.35/0.15 mm through vias.

![Old, rejected and selected ID bus escapes](escape.svg)

All [152 contact and 114 path checks](controls_after.json) pass.
The [edit scope](scope.json) records 87 added segments and 11 added
vias including replacements. Net via count increases by two to 696 on
one span. No placement or process change.

| Endpoint pair | Board length, mm | Project limit, mm |
| --- | ---: | ---: |
| K4 to DP40.32, PWM1 | 20.757 | 21.5 |
| L5 to DP40.27, ID data | 15.700 | 16 |
| L4 to DP40.31, PI15 | 16.436 | 16.5 |
| K6 to DP40.37, PI16 | 25.779 | 26.5 |
| E5 to DP40.7, PWM3 | 38.487 | 39 |

## What the factory viewer changed

CopperPilot ran the same 33 JLCDFM checks on three DFM-only archives.
[Earlier trial](factory-development.json) and [selected board](factory.json)
include archive and board fingerprints. The counts overlap and include
rules that still require review against the six-layer process.

| Board | Opens | Dangers | Warnings | Pad spacing dangers | Via to pad dangers |
| --- | ---: | ---: | ---: | ---: | ---: |
| d8800b34 | 28 | 589 | 905 | 2 | 0 |
| 63b15654 | 27 | 588 | 918 | 3 | 1 |
| db985286 | 27 | 585 | 919 | 2 | 0 |

The [coordinates](factory-sites.json) isolate both new dangers.
The first trial brought the ID via too close to U1.L4. Move the via
31 µm and simplify the nearby PWM4 line. Nominal ring clearance to
the land grows from 0.1014 to 0.1205 mm. Both remaining pad dangers
are at the antenna footprint. Check its recommended land pattern
before considering any copper change.

![The ID via beside the BGA](land.svg)

At C43.2 the annulus intersected ground copper, hiding a 0.041842 mm
hole-to-land gap from a screen that measured only separated rings.
Move the ground via and bend PC12 and PC15 to clear its drill. The gap
is now 0.142009 mm. With a project review limit of 0.100 mm,
[REA v381](https://github.com/CopperPilot/rea-hardware/pull/246)
reports [36 adjacent pairs](bore-lands-sf3771.json), then
[37](bore-lands-jb3783.json), then [36](bore-lands-bj3840.json).
This is a nominal geometry check. Tolerances still matter.

![Relocated C43 return and nearby GPIO traces](ground.svg)

The [first spacing row](spacing.json) loses one danger at (141.92,
111.19) mm on the PC12 and PC15 diagonals. The [second](spacing-secondary.json)
retains 39. No new danger location appears on either row. Sampled
[detail](factory-details.json) and [capped rows](modal-after.json)
do not identify every change. In particular, two 0.12 mm top silk
warnings remain, at (141.40, 113.15) and (171.05, 94.02) mm.

The [contained inventory](bore335_after.json) still has 142 distinct
faces and zero partial bores. [56 matched warnings](via-before.json)
became [55](via-after.json). C17.2 disappeared from the warning list
with no corresponding via removal. Keep all 87 unmatched faces in
the fill and cap review.

## Tradeoffs and repeat checks

- The [0.102 mm screen](margin.json) removes six close approaches
  without additions. The [0.200 mm drill check](drill-gap.json)
  passes. At [0.201 mm](sensitivity-drill.json) 161 pairs become 159.
- [CPU](refined_cpu.json), [system](refined_sys.json),
  [3.3 V](refined_3v3.json) and [1.8 V](refined_1v8.json) stay within
  the 0.5 mV change screen on the selected fixed loads. Nearest
  connected ground via distances increase from 0.76 to 0.78 mm at
  C43 and from 0.94 to 1.02 mm at CP7. Both already exceeded the
  0.7 mm project preference. Decoupling and transients remain open.
- [DDR reference coverage](projection.json) shows no regression on
  52 nets across 94 layer comparisons. [Byte groups](byte-after.json)
  and [SD clock](group_after.json) remain inside the project screens.
  [DDR](ddr_after.json) still has 74 errors, with [high-speed](high_speed_findings_after.json)
  and [geometry](route_quality_findings_after.json) findings also open.
- KiCad 10.0.4 and a clean archive of 38958e3 reproduced
  [15 machine files](normalized-archives.json) after normalizing dates,
  plus the BOM and CPL. [Package](package.json) covers 199 placements,
  50 front and 149 rear. All 46 six-layer tests passed. The
  [component screen](parts.json) retains 25 assembly pairs for review.
  [Stock](stock.json) uses the previous catalog snapshot. No supplier
  quote, order or manufacturing package update.

Next, connect LRADC and protect its flex branch. Check the video
protection path and its coupling to audio. [Release register](../CHECKLIST.md).
