# USB-C ports and plated shell slots · 24215716

**Fabrication hold.** Both ports stay in place. All 85 opens remain.
The saved and freshly refilled layouts have zero other KiCad rule
errors, warnings or parity discrepancies. ERC is clear. The board
is a routing checkpoint with unverified mating and electrical margins.

![Two layouts of the USB-C host with the same scale per row](ports.svg)

## Source and deliberate deviations

[HRO TYPE-C-31-M-12, component-side layout and terminal table](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf)
gives twelve contact lands, four shell slots and two peg holes per
connector. The eight 0.30 and four 0.60 mm wide lands are 1.14 mm long
(1.64 less 0.50). Prior outer pads were about 0.70 mm wide. The new row
sits 0.04 mm farther from the locator axis than nominal, inside the
drawing's ±0.05 mm layout allowance. The depth leaves a nominal 0.030 mm
minimum margin at the narrow end of the STEP contact projection. This
small margin warrants assembly review.

The existing 5.80 mm peg pitch, 8.66 mm shell pitch and 0.65 mm slot
width compare with 5.78, 8.65 and 0.60 mm on the drawing. Existing slot
lengths match the 1.40 and 1.70 mm callouts. The 1.06 mm wide copper is
larger than the suggested 0.90 mm. We lengthened the longer land to
2.10 mm for 0.20 mm minimum end rings on both slot sizes. See
[JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities).
A shaped courtyard now includes the contacts and all four slots.
These are recorded as engineering adaptations.

The model front extends 1.360 mm beyond the 90 mm board edge. The
rear contact land ends 6.57 mm inboard, compared with HRO's 5.79 mm
example. The project retains the original port centers. Check actual
plug insertion, available cable grip and enclosure clearance before
release. The fitted model is nominal. No tolerance or shell insertion
test has been performed.

[Contact measurements](contact-fit.json) use KiCad 10.0.4 STEP export
of TYPEC1 and TYPEC2 alone with the board body omitted, the tracked
LCSC model and the same board coordinates. The 24 flat 0.85 mm long
contact faces at exported Z 1.529086 mm were projected onto the
front mask openings. All 24 projections fit. The first narrower-land
trial exposed two VBUS drills across aperture edges. Relocating them
and centering the CC2 via puts all seven overlapping copper disks
inside their lands, one tangent. Filled and plated vias are still
required. See [JLCPCB's via-in-pad guide](https://jlcpcb.com/help/article/via-in-pad-pofv-guide).

[Pin and drawing checks](parts.json) use [REA v327](https://github.com/CopperPilot/rea-hardware/pull/192).
All 32 numbered pins, including eight connected shields, and four
isolated peg holes pass. CC1, CC2, VBUS, ground, both data polarities
and all four isolated SBU pins agree with the audited tables. This
brings dedicated coverage to 230 pins on 17 devices. Including shared
land checks, 138 of 199 placements have registered drawings.

## Routing comparison

The first attempt with the new openings and rings had 15 KiCad
violations. A replacement return via crossed LINEOUTR and inherited
that net after refill. Moving it clear restored USB0. A length-matched
host trial lost coupling. The selected In2 breakout brings the traces
together earlier. [ED14 moved 0.070 mm and RS8 moved 0.150 mm](copper.json).
The board has the same 659 vias and eight changed via positions. Total
changed track length is 61.203 mm added and 61.451 mm removed.

| Two-orientation estimates | 36cf0076 | 24215716 |
|---|---:|---:|
| USB0 skew, mm / ps | 0.00024 / 0.0017 | 0.00024 / 0.0017 |
| USB0 coupling | 77.5% | 77.5% |
| USB0 longest protection stub, mm | 1.875 | 1.937 |
| USB1 skew, mm / ps | 0.03760 / 0.3291 | 0.03100 / 0.0033 |
| USB1 coupling | 53.7% | 54.9% |
| USB1 longest protection stub, mm | 1.805 | 1.838 |
| USB1 modeled paired length, mm | 3.372 | 3.781 |

[Before](compare_before.json) and [after](compare_after.json) include
the reference gaps, transitions and partial impedance estimates.
The modeled inner host section is 89.50 Ω. Roughly 8 mm on each host
leg remains outside the impedance model. The longer branches remain
inside the 2 mm engineering screen. USB2 still exceeds skew and branch
limits. USB3 still lacks a complete path. [CC protection](cccheck_after.json),
[radio controls](radio.json), [local power](local_screen.json) and
the [lower plane path](planescreen.json) retain their local passes.
The [antenna window](aperture.json) remains clear but its feed is open.
The 78 DDR and 34 decoupling screen findings are unchanged.

## Manufacturing review

[All 33 viewer rows](factory.json) are associated with the exact
15-file archives. The sequence was 711 dangers / 774 warnings,
702 / 772 on 8e69437e, and 702 / 770 on 24215716. One unnamed row
gained a danger in the first revision. Pad spacing gained eight
warnings and lost four dangers. The viewer counts are subject to
limits on displayed findings. JLCDFM is still failing.

[Mask output](mask_web_after.json) shows all 720 front and 417 rear
openings meeting 0.10 mm. Both USB gaps went from 0.099976 to
0.200000 mm. The viewer's bridge row fell from six to two dangers.
Its two front entries each report 0.10 mm between 0.25 × 0.30 mm
rectangles. The only matching apertures are ANT1.3–2 and ANT1.4–1,
which follow [Johanson page 3](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3).
Treat that as a geometric match to the displayed dimensions.
No factory waiver or coordinate confirmation is inferred.

[KiCad checks](checks.json) retain all 390 pad groups across 1,064
assigned pads. [Assembly review](local.json) still flags tight
spacing, edge handling and through-hole neighbors. The [scratch
package](package.json) covers 199 placements, 69 lines and 21 plotted
marks. The BOM changes only the connector footprint name. The
[stock replay](stock.json) retains two retail shortages and uses the
earlier snapshot. No part, stack or via process cost change is
assumed. No quote, order, new message or released package.
