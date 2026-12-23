# RF feed and H616 analogue escape · ce0853ce

**Fabrication hold.** The engineering branch closes six nets between
24215716 and ce0853ce. [KiCad 10.0.4 checks](checks.json) give 85 → 79
opens, 390 → 384 connected pad groups, no splits, and no ERC, parity,
other DRC errors or warnings. All 1,064 assigned pads have the same
partition after a fresh refill. The connectivity gate still fails.

## First restore the feed

![Front copper before and after routing the AP6212 feed](routing.svg)

The two front passives above the processor left insufficient room to
continue from the host breakout towards R10. CS9 and RS8 now sit on the
rear. The first attempt joined the intended groups with eight other
violations. Moving the PMU clock crossing to the rear restored the route
past the feed. The [trial register](trials.json) includes the temporary
loss of that connection, the first clean RF feed at 9b5f0c1b and the
later inductor trials. Only ce0853ce is the proposed board.

[REA v328](https://github.com/CopperPilot/rea-hardware/pull/193)
measures front-copper clearance to each declared switching node.
From UW1.2 to R10.1, the line is 20.509 mm long, 0.155 mm wide,
entirely on F.Cu with no vias and no bend over 45°. The trace width
projects onto In1 ground throughout. The [nominal plane margin](aperture.json)
is only 0.036 mm. All six layers keep the antenna window clear outside
the allowed launches. UW1 and ANT1 stay fixed. R10 moves 0.060 mm
inboard to clear the 1 mm engineering edge check.

## Minimize the run beside DCDC3

![LP3 and RF line at the same scale on two routed trials](spacing.svg)

The switching side of LP3 feeds the DDR regulator inductor. The
[first routed feed](first_feed.json) clears LX3 by just 0.1625 mm.
[A smaller move](intermediate.json) increased the gap to 0.2619 mm
but lengthened the exposure within 0.50 mm from 4.328 to 4.376 mm.
Moving LP3 by −0.100 mm in X and −0.240 mm in Y and moving CP11
allowed [the better route](spacing.json). The final minimum is
0.2625 mm with 2.226 mm of exposure. This is a geometric screening
distance. The switching waveform and receiver susceptibility are unknown.

## Close the short branches at the same escape

![H616 bypass and bias contacts with layer projections](bypass.svg)

[CS8, CS9, CS10, CS11 and RS2](analogue.json) started 4.40–8.90 mm
from their assigned balls, with open connections. Each now has one
0.30/0.15 mm through via, with 0.447–0.502 mm of signal trace.
RS8 drops from two vias and 5.025 mm to one via and 3.443 mm.
The first CS8 ground drill had only 0.1867 mm hole-to-copper
clearance near C14 and D14. The second layout passed DRC but the
edge of CS9's ground drill projected 0.029 mm outside the nominal
land. Recentering the paired vias leaves 0.075 mm of land around
each CS9 bore. CS10 shares the ground return with CS9. Some local
ground returns are now shared with processor ground vias. Verify
loop impedance, analogue noise and filled-via planarity.

The [copper and placement delta](copper.json) records nine changes
to the CPL, an unchanged 69-line BOM and 659 → 657 vias on one
span. The new traces include PMU_SCK, LINEOUTR, local power, one
Ethernet segment and the host breakout. [Check the power paths](local_screen.json)
and [connected radio supply and control pins](radio.json) separately
from live rail sequencing and loaded operation. The [before](rails_before.json)
and [after](rails_after.json) fine-mesh estimates at 85 °C are 36.791 mV
on 3.3 V for 500 mA, 44.499 mV with 100 mA extra on PG, 33.215 →
32.695 mV for CPU at 1 A, 24.347 → 24.353 mV for SYS at 1 A, and
21.865 → 21.866 mV on 1.8 V with 20 mA per modeled load. The small
differences are comparable to numerical variation. DDR and decoupling
screens retain 78 and 34 findings respectively.

[USB0 and USB1](compare_after.json) retain both connector orientations.
Compared with the [parent](compare_before.json), USB1 coupling rises
from 0.549 to 0.554, modeled paired length from 3.781 to 3.831 mm
and physical mismatch from 0.031 to 0.04971 mm. Estimated delay
mismatch falls from 0.00333 to 0.00016 ps. Do not interpret that
precision as manufacturing accuracy. Local reference gaps remain.
USB2 still fails the skew, protection branch and impedance screen.
USB3 still has four opens. No USB compliance result is claimed.

## Bounded feed study

[Uniform cross-section sweep](sensitivity.json) uses the saved
0.035 mm outer copper, 0.0994 mm prepreg, nominal Dk 4.1 and
0.010 mm mask. The mask Dk of 3.8 is assumed. Vary trace width
by ±0.015 mm, prepreg by ±10%, Dk by ±0.2 and coating from
0.005 to 0.015 mm. These are engineering samples. The hypothetical
symmetric grounded guards bracket a second geometric case only.
The adjacent LX3 conductor is active.

Nominal isolated and guarded results at resolution 32 are 51.37 and
50.65 Ω. Doubling the resolution changes either by less than 0.08 Ω.
The sampled geometries span 44.21–58.79 Ω, extending past 45–55 Ω.
Over 2,400–2,484 MHz in 1 MHz steps the worst lossless input return
loss with 50 Ω at R10.1 is 16.01 dB. With nine assumed loads spanning
25/50/75 Ω and −25/0/+25 Ω reactance it falls to 5.42 dB at
25 − j25 Ω. The unknown antenna and launch impedance materially change
the result. No supplier tolerance, radiation efficiency, enclosure,
module port, full-wave model or transmission test is implied. Obtain
the finished stack and controlled impedance, then measure the launch,
tune with the actual enclosure and check receive sensitivity during
DDR load before production.

## Rear return clearance

![Rear copper between CS9 and CS10](return.svg)

The first shared ground segment passed the project rules at
[0.08953 mm](return.json) to CS9.1. A 0.10 mm screen on other-net
traces at the ten newly moved rear lands failed there. Offset both
ends of the diagonal and widen it from 0.125 to 0.165 mm. The
resulting gap is 0.18974 mm. The tightest of the ten is now CS8
at 0.10503 mm. This is an engineering clearance screen. It omits
zones, drills and same-net features.

[REA v329](https://github.com/CopperPilot/rea-hardware/pull/194)
also fixes the interpretation of an omitted pad angle on a rotated
footprint. [Before](ang328.json) there were 23 discrepancies against
KiCad, including false overlap of UW1.16 and UW1.17 with FPC_GPIO_PC16.
[After](ang329.json) all 1,075 angles agree and the track has 0.155
and 0.145 mm clearance. This check establishes angle parity only.

## Factory and assembly

[Authenticated JLCDFM runs](factory.json) used the identical 13 Gerbers
and two drill files from each scratch package. Each completed 33 rows.
The totals are portal counters, with duplicate labels and limited
result lists. They cannot be used as a complete defect inventory.

| Board | Dangers | Warnings | Pad spacing dangers | Via in pad warnings |
|---|---:|---:|---:|---:|
| 24215716 | 702 | 770 | 53 | 54 |
| 9b5f0c1b | 694 | 776 | 45 | 55 |
| c905e617 | 696 | 794 | 45 | 59 |
| ce0853ce | 695 | 795 | 45 | 59 |

Between the parent and the revised board, pad spacing dangers fell
from 53 to 45, but warnings rose from 186 to 198. The count of
plated hole to trace warnings rose from 163 to 168. The two mask
bridge dangers and 88 through-hole to surface-mount dangers persist.
Between c905e617 and ce0853ce only the [unnamed routing row](row11.json)
at zero-based index 11 changed. Bottom copper went from 46 to 45
dangers and four to five warnings. The modal lists 0.10 and 0.15 mm
thresholds and shows up to 50 entries per layer. The portal supplies
no location tying this change to CS9. DFM remains open.


[Local assembly checks](local.json) reduce the classified body-spacing
flags from 25 to 24 across 178 placements, including removal of RS8
against U1. Twenty-one parts remain unclassified. Through-hole
proximity flags fall from 71 to 69. Panel handling and 24 courtyard
findings remain open. [Stencil and mask openings](mask_web_after.json)
cover 712 front and 425 rear lands with no webs below 0.10 mm.
[The parts audit](parts.json) and [shared pins](shared.csv) are partial.
The independent CS11 stencil check now expects the rear side.

[Scratch package](package.json) has 55 front and 144 rear placements,
21 plotted marks, 13 Gerbers and two drills. A clean source export
matched all 15 machine files after date normalization, plus the exact
BOM and CPL. [Nominal five-board stock replay](availability.csv)
uses the 05:14 UTC capture. JLC 69/69, LCSC 67/69. C59461 has 0/20
and C17531353 has 2/5. The $216.84 fitted-parts estimate excludes
attrition, PCB, assembly, setup, freight and tax. No process change,
supplier quote, order or released package.

## Reproduction

Run from a clean source archive with REA v329 on PYTHONPATH and
KiCad 10.0.4. The parent board is the hardware file in 0509e814.

- `python tools/rescope/checkpoint.py --root . --baseline <parent.kicad_pcb>`
  gives [checks.json](checks.json). Exit 1 is expected with remaining opens.
- `python tools/rescope/antenna.py` and `python tools/rescope/rf_sensitivity.py`
  exit 0, producing [geometry](aperture.json) and [sensitivity](sensitivity.json).
- `python -m pytest -q tools/test_*_6l.py` exits 0 with 25 tests, including
  bottom stencil, refill, branch lengths, drill fit and cross-section checks.
