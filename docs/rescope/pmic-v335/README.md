# PMIC placement and PWRON · f63c51ef

**Hold for engineering.** This is a review build based on [49ca7956](../cec-v334/README.md).
[KiCad 10.0.4](checks.json) verifies 65 → 64 opens and no other DRC errors,
warnings, ERC or parity issues. All 1,064 assigned pads agree between the
saved file and a fresh refill. PWRON goes from two groups to one. No old
group splits. The [trials](trials.json) include a rejected short at ED17.10.

![Measured inductor and return geometry](lp.svg)

## Manufacturer audit

LP1, LP2 and LP3 had inherited a Sunlord WPN252012H pattern with
1.10 × 1.80 mm lands at ±0.95 mm. The fitted C435392 is a Murata
DFE252012F-1R0M=P2. The [Murata drawing, page 1](https://www.murata.com/~/media/webrenewal/products/inductor/chip/tokoproducts/wirewoundmetalalloychiptype/m_dfe252012f.ashx)
shows 0.80 × 2.00 mm lands with 1.20 mm between inside edges and 2.80 mm
across outside edges. All three now have that copper, paste, body and
courtyard geometry. Pin 1 stays on LX. The part is nonpolar. Rotating LP2
brings its switch pad closer to U2. U2's pin-one mark clears LP3.
The [part sheet](https://datasheet.lcsc.com/datasheet/pdf/0dc89483a78e98ffcb2e4fafa3d565e2.pdf?productCode=C435392)
identifies the 1 µH ±20% value. The drawing and part sheet SHA-256
prefixes are `6175add0e7dc8af3` and `b08089f378818729`.

[Pin and land checks](parts.json) now cover 238 pins on 21 independently
checked parts in addition to [427 shared pin checks](shared.csv).
Registered drawing coverage is 142/199 after deduplication. For [the old
board](parts_before.json) and the revision the same maximum-body comparison
screen uses the 1206 category as a conservative proxy for these inductors.
It covers 182 placements, leaving 17 unclassified. The flags fall from
28 to 27. LP1–LP2 grows from 0.190 to 0.350 mm. LP1–U2 grows from
0.1075 to 0.2015 mm while LP3–U2 falls from 0.3075 to 0.2075 mm.
Both IC gaps remain below the 1 mm placement guidance. The [plated
land screen](tht333_after.json) retains 250 close pairs across 67 parts.
Factory assembly review remains open.

![CPU supply and switching path comparison](cpu.svg)

## Connections and sensitivity

[All 38 control routes](controls_after.json) pass. From U2.14, PWRON
reaches J1.18 in 26.134 mm, ED17.1 in 15.494 mm, CP13.1 in 18.500 mm
and CP14.1 in 20.886 mm. The [local power screen](local_screen_after.json)
checks 29 contacts and 24 explicit paths. With the added switch and feedback
budgets the [previous layout](local_screen_before.json) failed LX2 at
13.139 mm. It is now 12.662 mm against a 13 mm engineering budget.
The feedback path length increased from 10.014 to 11.541 mm.
The LX2 trunk grew from 0.420 to 0.465 mm. The SYS rear bridge widened
from 0.240 to 0.320 mm. The [copper inventory](copper.json) records 49.303 mm
and 14 vias removed, 66.704 mm and 15 vias added.

Each case below applies a separate unit current to the saved forward copper
with REA `dc_drop.extract`, a 0.045 mm mesh, 85 °C copper and an assumed
20 µm barrel wall. The switch cases sink 1 A at the stated land. The supply
cases divide 1 A equally among U1 balls on the rail and report the largest
drop. [Baseline](buckdc_before.json) and [revision](buckdc_after.json)
use the same loads and mesh.

| Path | Before, mV | After, mV |
|---|---:|---:|
| LP2.2 → CPU | 32.805 | 26.994 |
| LP1.2 → SYS | 24.353 | 21.700 |
| U2.19 → LP2.1 | 42.473 | 35.135 |
| U2.18 → LP1.1 | 20.904 | 21.176 |
| U2.3 → LP3.1 | 2.703 | 2.792 |

[Other sensitivity cases](rails_after.json) regress slightly. The 1.8 V case
at 20 mA per U1 rail ball moves from 21.866 to 22.114 mV. The 500 mA module
case moves from 36.766 to 36.908 mV. These are separate, uncalibrated
copper estimates. They omit the ground return, inductor DCR, feedback,
load transients and startup. CP10's rail via is now 0.654 mm away.
[Decoupling findings](fixdec.json) fall to 33 from 34. The capacitor remains
about 8.9 mm from the processor.

## JLCDFM and release gates

[All four reviews](factory.json) compare the exact 15 machine files after
date normalization with the corresponding local export. Only the reviewed
Gerbers and drills went to JLCDFM. The current archive also matches before
normalization. Each review ended with 33 rows analyzed and none pending.

| Review | Dangers | Warnings | Decision |
|---|---:|---:|---|
| 49ca7956 | 692 | 786 | Baseline |
| e546df35 | 697 | 777 | Reject a 0.16 mm clearance at the CP1/CP9 returns |
| 2e0a5a35 | 693 | 781 | Join the two ground vias with 0.25 mm copper |
| f63c51ef | 693 | 780 | Increase the CP1 lower mark from 0.12 to 0.17 mm |

The [viewer detail samples](viewer_details.json) retain raw viewer coordinates
and thresholds. Lists capped by the viewer cannot establish that every
reported site was inspected. The PTH-to-trace danger on e546df35 cleared.
Versus 49ca7956, PTH warnings rise 168 → 171, trace-width dangers 153 → 154
and pad-spacing dangers 45 → 46. Via-to-pad dangers fall 7 → 4. Two
unnamed rows change from 32 → 28 and 82 → 88 dangers. Their identities
remain unresolved. The final silk-only change clears the last line-width
warning. The [local mask check](mask_web_after.json) passes separately.

[REA v335](https://github.com/CopperPilot/rea-hardware/pull/200)
counts partial drill intersections independently of viewer labels. The
[prior 37 bores crossing 38 lands](bore335_before.json) fall to
[32 crossing 32](bore335_after.json). A further 128 contacts are contained
and 22 are ring-only. All 657 vias are through holes. Fill, capping,
tight spacing and plating still need acceptance on the selected six-layer
process. [DDR](ddr_after.json) retains 75 errors and a 0.551 mm longest
projected gap. [USB0 and USB1](compare_after.json) pass geometry in both
orientations. USB2 fails with 2.424 mm skew and a 10.632 mm protection
branch. USB3 remains open. Radio, startup, SI and thermal signoff are open.

The [69-line BOM](copper.json) changes only the inductor footprint text.
The four placement changes are LP1, LP2, LP3 and CP9. The [package](package.json)
has 53 front and 146 rear placements with 64 automatic angle comparisons.
The [23 December 05:14 UTC snapshot](availability.csv) covers all 69 lines at
nominal five-board JLC quantities and 67/69 at retail LCSC. C59461 had
0/20 and C17531353 had 2/5. The parts estimate is $216.84 before attrition,
setup, assembly, PCB, delivery and tax. No quote.

From an archive of the hardware commit with REA v335 on PYTHONPATH,
`python -m pytest -q tools/test_*_6l.py` passed all 34 tests.
All 13 Gerbers and two drill files matched independent regeneration after
date normalization. BOM and CPL matched byte for byte. The published
fabrication package is unchanged.
