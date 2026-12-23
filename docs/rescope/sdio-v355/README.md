# Wi-Fi SDIO escape and rear copper spacing

**Engineering checkpoint 8ce11911, held from fabrication.** KiCad reports
[38 opens](checks.json), down from 39. Both saved and freshly refilled
copies have zero other errors, warnings or parity differences. ERC is
zero. The [scope check](scope.json) sees the same 1,064 assigned pads
and one fewer disconnected group, with no split and no zone edits.

![Front escape and rear command and data changes](d2.svg)

## Where the extra route fits

The [previous board](../usb-v352/README.md) left H616 C5 isolated
from RW4.2 and radio pin 14. Borrowing the rear command corridor
gave [four shorts and five other findings](shorts-checks.json).
Rearranging the clock escape, data 0, data 3 and the wake lines opened
a front exit between ball rows. A through via near x 128.713, y 106.483 mm
lets D2 approach RW4 on the rear. A second transition on the existing
branch reaches UW1. The [first clean route](overlength-checks.json)
missed [two previous length budgets](overlength.json). TX measured
8.097 mm against 8 and data 0 measured 20.033 mm against 20. Moving
the TX via and simplifying the D0 exit recovered both.

The [narrow trial](signals_narrow.json) still had an extended command
and D0 gap below 0.10 mm. The [next pass](signals_middle.json) moved
the rear run but left a tight spot beside CS6.2. Moving the PCM data
via cleared it. R33 is the only [placement change](copper.json), at
137.232, 107.848 mm on the rear. BOM and layer count are unchanged.
Via count rose from 675 to 676 on a single through span.

| Path | Prior mm | Current mm | Estimated copper delay ps |
| --- | ---: | ---: | ---: |
| U1.A6 to UW1.17 through R33 | 17.094 | 17.554 | 104.60 |
| Command | 19.984 | 19.976 | 118.55 |
| D0 | 19.383 | 19.912 | 118.18 |
| D1 | 14.842 | 14.842 | 85.48 |
| D2 | open | 20.064 | 119.10 |
| D3 | 14.978 | 15.503 | 89.28 |
| Bluetooth TX | 7.858 | 7.974 | 53.46 |

[Previous](signals_before.json) and [current](signals_after.json)
measurements include layer spans. The [control budget](controls_after.json)
covers 116 connections and 82 paths. C5 to RW4.2 is 18.437 mm,
RW4.2 to UW1.14 is 1.626 mm. These limits guard routing regressions.
Delays omit device, package, resistor and receiver effects. The clock
to data difference ranges from about −19 to +15 ps using data minus
clock. The [geometry screen](geometry_after.json) estimates about
61 Ω for 0.10 mm D2. Its front centerline projects onto 10.865 mm
of ground along 11.140 mm. The 5.794 mm rear section faces In4,
a split supply layer. The ground or DRAM supply projection there is
zero. Other supply copper and displacement current paths need separate
review. The pad center paths above include offsets that a sum of raw
track primitives omits. SDIO timing and return paths remain open.

## Factory evidence

CopperPilot read [both 33-row JLCDFM reports](factory.json) for the
corresponding archives. Dangers fell from 652 to 649, warnings rose
from 791 to 793. Trace spacing moved from 61/66 to 60/67. An unnamed
row moved from 104/85 to 102/87. The via-in-pad warning count fell
from 56 to 55. The [location comparison](spacing_after.json) matches
60 old and new trace danger markers within 0.025 mm. The sole missing
one was on the rear at 133.33, 107.84 mm. The [detail extraction](details-after.json)
and [modal reading](modal-after.json) remain incomplete. Warning
locations are missing and the unnamed row is kept by index.

[REA v355](https://github.com/CopperPilot/rea-hardware/pull/220)
measured the 7.714 mm parallel stretch at a 0.0927 mm edge gap before
the change. The new gap is 0.111 mm. Total [parallel exposure](route-gaps.json)
below 0.10 mm fell from 36.095 to 28.381 pair-mm. Five object pairs
cleared the screen, none entered. There are still 792 segments below
0.10 mm width, 49 tight segment pairs, 22 tight track-to-pad pairs
and 11 tight track-to-via pairs. The separate [via/land screen](via-land.json)
finds 59 same-net gaps below 0.10 mm. [Bore checks](bore335_after.json)
report 141 contained via faces and no crossing bores. There are
[26 tight pairs among 182 checked parts](local.json). No clearance
exception or factory approval is assumed.

Both front pad-spacing dangers are 0.10 mm at x 146.45 mm and y 90.69
or 91.29 mm. These match ANT1.2/3 on ground and ANT1.1/4 on the feed.
Centers are 0.35 mm apart along x with 0.25 mm wide lands. This agrees
with the [Johanson drawing, page 3](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3)
referenced in [the antenna record](../../../rea/antenna-6l.json).
The [JLCPCB capability table](https://jlcpcb.com/capabilities/pcb-capabilities)
specifies the 0.15 mm SMD spacing for different nets. Keep the two
same-net alerts open and preserve the manufacturer's land pattern.
Confirm the mask, paste and joint geometry at release.

## Power, package and repeatability

The 45 µm mesh at 85 °C with 20 µm via walls predicts peak [SYS drop](refined_sys.json)
of 22.212 mV at 1 A versus 21.850 mV previously. The worst increase
at any SYS load is 0.405 mV on U1.F8, within the 0.5 mV comparison
limit. [CPU at 1 A](refined_cpu.json) moves from 27.446 to 27.351 mV.
[3V3 at 0.6 A](refined_3v3.json) stays near 43.08 mV. These are
comparisons at assumed steady loads. Cold start, rail tolerances,
transients and passive cooling at 45 °C still need qualification.

- KiCad 10.0.4 and REA v355 were used in the 23 December workspace.
  `bash check355b bo3550` produced the saved, refill and export checks.
  `python proof355 at3540 bo3550`, `bash paths354 bn3550 bh3550 bo3550`
  and `bash onetime355 bo3550` produced the scoped, path and power reports.
  The [DDR screen](ddr_after.json) retains 75 errors. [USB](usb_after.json)
  still has USB2 timing and branch issues and two open USB3 controller legs.
- `bash get351 355a 8ce11911 18257d36` and `bash route355detail` read
  factory results. `rea-hw check-jlcdfm` exits 1. `rea-hw route-gaps`
  exits 1 with the residuals above. The [factory details](factory-details.json)
  retain counts even where actual locations were unavailable.
- `bash reverify 355 bo3550` exited 0 on the archive of a53657b.
  All 15 timestamp-normalized machine outputs, BOM and CPL matched.
  `python -m pytest -q tools/test_*_6l.py` passed 40 tests. The
  [package](package.json) has 51 front and 148 rear placements.
  [Catalog estimates](../catalog-v349/README.md) still apply to the
  same 69 lines. Live availability must be refreshed for release.
  No quote, order or publication of fabrication data.
