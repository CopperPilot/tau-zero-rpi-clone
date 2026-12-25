# Local power and switch layout

**Engineering only · 5e290101 · fabrication on hold.** [KiCad 10.0.4](checks.json)
reports zero ERC, parity, rule and warning findings, with **87 unconnected
items** on the saved and freshly filled boards. This is a failed connectivity gate.

![Local copper and placement at the buck and switches](buck.svg)

## Electrical changes

The [prior design](power_before.json) failed three placement checks. One
capacitor identified for U4 was at the other end of the power bus. Move
U3 and its passives away from the edge, place the U5 programming resistor
beside its switch, then give U4 its own input bypass. [All 23 selected
physical connections, 18 explicit routes and switch placement checks](power_after.json)
pass. The local budgets are engineering limits. Full system power validation remains open.

| Path or measurement | e10d3553 | 49cececd | 5e290101 |
|---|---:|---:|---:|
| U3 LX to L2 including barrel distance (mm) | 8.832 | 3.093 | 3.093 |
| U3 FB to R40 / R41 (mm) | 1.818 / 5.408 | 0.859 / 2.596 | 0.859 / 2.596 |
| U5 ILIM planar length (mm) / vias | 6.337 / 2 | 1.000 / 0 | 1.000 / 0 |
| U4 ILIM planar length (mm) / vias | 4.032 / 2 | 4.032 / 2 | 1.075 / 0 |
| U4 input pad to bypass center distance (mm) | 24.576 | 23.652 | 0.770 |
| Nonconnector edge flags | 3 | 0 | 0 |
| Through vias | 669 | 662 | 658 |

See [before](paths_before.json), [intermediate](paths_intermediate.json)
and [after](paths_after.json). Missing paths in the explicit trace search
can include plane connections. The pad groups are checked independently.
The LX route now stays on the rear layer at 0.52 mm width, replacing a
0.10 mm route and two vias. The U5 input bypass route increases from
2.190 to 2.570 mm, with the center distance still within 2.5 mm at 2.054 mm.
The U4 supply and ground connections at CU4 are 0.770 and 1.002 mm.
The first CU4 position gave 0.992 mm to the board edge. A 0.028 mm
shift raises it to 1.020 mm. Allow for manufacturing tolerances.

[REA #186](https://github.com/CopperPilot/rea-hardware/pull/186) checks
[the two declared pads](../../../rea/cu4-additions-6l.json) against their
exact existing groups, CU4.1 with U4.B1 and CU4.2 with U4.C1. All 1,062
previous pads remain on their nets with no splits. There are now 1,064
assigned pads in 392 groups. The [CPL and copper comparison](copper.json)
identifies nine placement changes and one addition. The board lost 7.93 mm
of planar copper and eleven vias. The connectors, outline, stack, through-via
sizes and memory placement are unchanged.

## Component evidence and limits

[Pin tables and land comparisons](parts.json) now cover 196 functions on 14
references. The union with prior drawing checks covers 135 of 199 placements.
[Shared comparisons](shared.csv) cover 427 pins with overlaps. The additional
19 checks use the [Silergy SY8089AAC](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf)
pages 2, 8–9, the [Chilisin HEI252012A-2R2M-Q8](https://datasheet.lcsc.com/datasheet/pdf/da990aa7bb045a9a3e5896c9529471e6.pdf)
and [TI TPS22950](https://www.ti.com/lit/ds/symlink/tps22950.pdf)
pages 4, 17 and 21–23. Check package orientation in the assembler preview.
Generic passive pin types on U3 limit ERC. The independent pin register
checks the named functions and connected nets. The 2.2 µH inductor has
83 mΩ maximum DCR, 3 A saturation and 2.5 A RMS ratings. Check ripple,
current derating and temperature under the actual load.

[CU4](https://jlcpcb.com/partdetail/C15525) is a nominal 10 µF, 6.3 V
X5R already on the BOM. Effective capacitance at 5 V, transients and
inrush need validation. The switch model gives U4 a 0.545–0.994 A limit
and U5 a 0.145–0.308 A limit. Check fault coordination and voltage drop
with the 2.183–2.845 A input limit across supply and thermal corners.

[Before](rail_before.json) and [after](rail_after.json) supply-only
sensitivity at 0.045 mm grid gives 44.973 → 44.721 mV module loss at the
assumed 0.5 A load, 60.342 → 60.040 mV with a further 100 mA at U1.D7.
SYS and CPU at 1 A give 24.347 and 33.107 mV. These small differences
are comparable to discretization uncertainty. Ground, transient, regulator
and thermal effects remain outside this model.

[USB0 and USB1](usb_after.json) retain the prior [orientation results](usb_before.json).
[CC clamps](contacts.json) and [23 radio connections](radio.json) pass the
selected checks. USB2 skew and branch length, USB3 opens, the 78 DDR findings,
[34 decoupling findings](fixdec.json), radio startup and RF remain open.

## Assembly and factory

The [local checks](local.json) retain 25 body pairs among 178 classified
parts, 72 through-hole proximity flags, 27 courtyard flags and a TYPEC1
panel requirement. [Plotted silk](plotted_silk.json) retains 0.200 mm
spacing to rounding. The [package comparison](package.json) verifies 13
Gerbers and two drills. There are 59 top and 140 bottom placements. No
manufacturing files are released.

[CopperPilot and JLCDFM](factory.json) returned 33 analyzed rows on
e10d3553 and 49cececd. The intermediate buck and HDMI revision reduced
720 dangers and 789 warnings to 714 and 780. The latter counts belong
only to 49cececd. For 5e290101, the first upload left dimensions blank.
JLCPCB identified the same archive on retry as six layers and 30 × 65 mm.
The linked analysis still showed 30 unanalyzed checks on the second
read. Zero reported findings during processing are unusable. Keep that
review open and do not start another copy of the same job.

[Captured component pricing and counts](availability.csv) give a nominal
**$216.84** for parts for five boards, up $0.0685 for five extra capacitors.
The JLC assembly snapshot covers nominal quantities on 69 lines. [LCSC
retail](stock.json) falls short for C59461 (0/20) and C17531353 (2/5).
Recheck attrition, replenishment and rotations before release. No allowance
for setup, panel, PCBs, assembly, logistics or taxes. No supplier quote.


## Reproduce

Use KiCad 10 and REA v321. Set PREVIOUS to the e10d3553 board beside its
project and rules. Expect the complete checkpoint and USB checks to fail
while work remains.

```sh
python tools/rescope/checkpoint.py --baseline "$PREVIOUS" --additions rea/cu4-additions-6l.json
python tools/rescope/parts.py
python tools/rescope/local_power.py
python tools/rescope/clamps.py
python tools/rescope/usb.py
python -m pytest -q tools/test_*_6l.py
```
