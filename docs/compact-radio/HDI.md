# JLCPCB engineering review · fabrication hold

Use REA v226 or newer. Both [prototype](checks/hdiprofile/prototype.json) and
[production](checks/hdiprofile/critical.json) fail. Run tools/check_design.py
with and without --prototype. The comparison stack in rea/critical.json is
deliberately checked against the actual board. The mismatch blocks release.

## Placement

Baseline [f1aa6ff](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/f1aa6ff/hardware)
has [nine spacing dangers](checks/jlcdfm/numbered-spacing.json).
The same numbered placement angles and supplier codes were used in fresh projects.

![HDMI protection at identical scale](clamps.png)

Four pairs at 0.20 mm triggered spacing dangers. Trial A moved each pair apart
by 0.11 mm but left ED20 and ED27 only 0.21 mm apart. Trial B distributed the
space between pairs, moving the eight clamps and their ground microvias by
0.04 to 0.08 mm each. The four pair gaps became 0.32 mm and the minimum
across the row became 0.24 mm. Signal endpoints stayed inside their pads,
up to 0.08 mm off center. Track lengths, layers, coupling geometry along
the traces and via counts are unchanged. Check pad discontinuities separately.
[Five spacing dangers remained](checks/hdiprofile/clamp-spacing.json).

![Top copper in four local windows. Gold marks moved lands](details.png)

Trial C moved ED12 left 0.040 mm and cut the R49 allowance to 0.192499 mm.
Trial E limited this shift to 0.025 mm. D2 moved right 0.050 mm, ED4 left
0.050 mm, D17 up 0.054 mm and CP26 down 0.006 mm in board coordinates.
No signal trace or drill edit in this step. [JLCDFM](checks/hdiprofile/spacing.json)
shows gaps of 0.25, 0.25, 0.23 and 0.22 mm for D2/header, ED4/header,
ED12/ED7 and D17/CP26. D17/RH3 is close at 0.21 mm. The local package
recommendation screen stayed at 38 and 41 unclassified parts.

**One displayed spacing danger remains.** D1/header measures 0.15 mm.
A 0.065 mm shift outward violated the 0.30 mm copper edge rule. A smaller
0.055 mm shift would leave 0.3025 mm and worsen the existing edge flag.
Keep D1 in place pending a different location or a smaller LED.
The [SMT summary](checks/hdiprofile/summary.json) still shows 21 inflation
and 35 edge dangers. Zero pin-without-pad findings. Tables truncate at 50.
The 49 visible spacing warnings are only a sample. No engineer disposition.

KiCad 10.0.4 ERC and DRC including parity, both saved and refilled, were clean.
[Review package comparison](checks/hdiprofile/package.json) used the local
benchmark project spec for the package gate. 17 plots and three drills matched,
201 front placements, 73 BOM codes matched in the browser. No stock guarantee.
No update to fab/. No new part, drill size or fabrication process in this change.

## Stack sensitivity

The [JLCPCB impedance calculator](https://jlcpcb.com/pcb-impedance-calculator)
lists these HDI options for nominal 1.6 mm and outer 1 oz. Numbers below use
the B geometry with only gap and copper dimensions varied. KiCad material
permittivities held fixed to isolate dimensional effects. These are approximate
REA estimates, without supplier field-solver validation. The DDR findings
include comparative TI limits that do not establish H616 compliance.

| Case | Outer to center gaps in mm, mirrored | Inner copper µm | In7 90 µm trace Ω | High-speed findings |
|---|---|---:|---:|---:|
| Saved | .0764 .075 .2104 .075 .5208 | 15.2 | 49.64 | 1 |
| JLCH10161HN1-1078 | .0784 .25 .0708 .25 .0708 | 15.2 | 72.60 | 18 |
| JLCH101611N1-1078 | .071 .20 .074 .20 .178 | 30 | 65.45 | 18 |
| JLCH101611N1-1078D | .071 .10 .246 .10 .246 | 30 | 55.17 | 11 |

Screen the D variant first. Its laminated prepreg gaps comprise 0.071,
0.104 and 0.071 mm. No order or cost approval. Layer count alone cannot
fix local land or body spacing. All ten layers carry tracks and four have
reference or power planes. Dropping two would require a new escape and
return-path study. The [Orange Pi Zero 2W schematic](https://file1.elecfans.com/web2/M00/02/5E/wKgZoma7IIKAQdBFAAjYLi5kaM4604.pdf)
is useful for external LPDDR4 and PMIC architecture. We have no verified
eight-layer stack or native copper for that product.

[HDI rules](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq) permit
0.15/0.25 mm mechanical holes and lands. The [filled via guidance](https://jlcpcb.com/help/article/via-in-pad-pofv-guide)
gives 0.30 mm for this drill. No public HDI exception established.
On B, widening all 336 flagged through lands produced 201 hole clearance
and two centering findings. Rejected. 35 have nominal host support under
the v226 screen. Review the remaining 301 against actual copper and mask.

On the D dimensions, widening 294 inner DDR data, mask, CA and CKE segments
to 0.095 mm caused three KiCad violations. At 0.110 mm there were 75.
Stepping back only conflicting segments by 0.005 mm down to the original
width reached zero refill violations and zero opens. High-speed findings
fell from 11 to 6 and DDR findings from 69 to 47. However the below-2W
counter rose from 0 to 14 and vendor findings from 51 to 57. Rejected.

## Five-board sourcing snapshot · 18 December 2026

The [JLCDFM match](checks/hdiprofile/match.json) agreed with the generated
BOM by reference for all 201 placements. Its 73 rows use 72 distinct codes
because C106224 occurs under two footprints. The [live inventory observations](checks/hdiprofile/stock.csv)
aggregate demand by code. JLCPCB assembly inventory and LCSC stock both
covered all 1,005 pieces before attrition. ANT1 has the least headroom at
LCSC with eight available for five needed. No reservations were made.

Run python3 tools/check_hdiprofile.py to verify the saved snapshot. Refresh
both sources before ordering. The sum of first-tier unit prices times
nominal quantities is USD 252.17 for five boards. This excludes overage,
fabrication, assembly, setup, inspection, freight and tax. The earlier
USD 406.79 bare-board calculation used unresolved options. Neither figure
is a supplier quote.

The [BGA example](https://jlcpcb.com/help/article/bga-design-guidelines---pcb-layout-recommendations-for-bga-packages)
illustrates a 0.15/0.25 mm filled via, then recommends a 0.35 mm solder
land. The separate filled-via guide gives 0.30 mm minimum. The example
cannot establish which land is accepted on a particular ten-layer HDI job.

## Eight-layer feasibility screen

On the selected board, REA counted 482, 459, 506 and 501 segments on
In2, In3, In6 and In7 respectively. Keeping both surfaces and all four
reference or power layers, the two shortest inner signal layers by
summed endpoint distance are In3 and In6. Removing those would displace
965 segments spanning about 1,797 mm on 114 nets including 33 DDR nets.
This quantifies rerouting scope only. An eight-layer design could use
different placements, via strategies or references. It has no measured
cost or routing advantage yet.
