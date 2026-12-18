# P8 BGA escape · hold for engineering review

The selected board is P8. It retains the 65 × 30 mm outline, ten copper layers, original drill sizes, 201 top placements and connectors of [T0](../v235/README.md). Nothing under fab/ was replaced. No order or quote.

## Why the first approach was rejected

![Land clearance from T0 to B9](gapview.png)

Twelve H616 lands and nine Hynix lands had a foreign trace closer than the 0.10 mm project screen. [REA v236](https://github.com/CopperPilot/rea-hardware/pull/101) adds a separate clearance target for each pin. A first plan moved 94 copper points and affected HDMI and multiple DQS pairs. Locking all paired routes [blocked the solve](B3-conflict.json) at the DDR_DQ20 via beside DDR_DQS2_N. The [B9 run](B9-trial.json) locked 236 items but freed DQS2, reaching 0.100202 mm on the targeted pins.

B9 narrowed the strobe gap on In6 from 0.105003 to 0.098882 mm. The [B9 JLCDFM report](factory-B9.json) raised the trace-spacing danger count from 30 to 31. The layer table isolated the increase on In6, from six to seven. Three DQS2 segment combinations passed below 0.10 mm along that one channel. The supplier tool rounds its display and does not export the KiCad net names.

## A bend instead of a pair shift

![In6 strobe clearance and front DQ20 at two scales matched across the panels](p8view.png)

[REA v237](https://github.com/CopperPilot/rea-hardware/pull/102) supports a tangent to a particular ball. A trial that minimized transverse travel alone took up the entire 30 µm horizontal allowance. Penalizing excess endpoint travel reduced the shift to 9.692 µm for the 0.1002 mm target. [P8](P8-trial.json) increases the target to 0.102 mm. A single elbow on DQ20 moves horizontally 12.502 µm. The affected line now deviates 0.858° from 45° against 0.600° previously. Both DQ20 vias stay in place.

* The 21 targeted gaps reach at least 0.102002 mm. The screen found no front BGA lands below 0.10 mm, including the radio. These are nominal layout dimensions. Fabrication registration, mask and solderability remain open.
* P8 moves 77 points affecting 95 segments and 11 vias, with 259 items locked. Board length increases 0.014 mm relative to T0. Counts stay at 3,853 segments and 1,066 vias. All nine measured pairs match T0 for timing, coupling, geometric impedance estimate and projected reference coverage. H616 channel timing remains open.
* [KiCad](../../../../rea/evidence/ki237/) reports no warnings, errors, parity differences or opens. All 231 pad-connected groups and ten filled contours match before and after refill. [Prototype](prototype.json) fell from 183 to 182 errors and [production](critical.json) from 222 to 221. The one improvement removes a grouped BGA flag. Only checklist review 01.05 was accepted.
* [Export comparison](package.json) passed all 17 plots and three drills. The [artifact manifest](export-sha256.json) binds the isolated export to the P8 PCB. BOM, CPL and [placement checks](placements.csv) are byte-identical to T0. The [parts estimate](../v234/README.md) remains timestamped and unreserved.

## Factory comparison

The [P8 review export in JLCDFM](factory-P8.json) maps all 201 placements across 73 lines. The [layer breakdown](trace-layers.json) shows six trace-spacing dangers on In6 after P8, matching [T0](../v235/factory-T0.json). The board totals for danger, warning and good were 30/119/111 on T0, 31/118/111 on B9 and 30/119/112 on P8. Select P8 for the ball clearance gain and preservation of critical pairs. Total trace-spacing dangers remain unchanged against T0.

JLCDFM still reports 430 trace width and 43 pad spacing dangers, 20 component collision and 35 component edge dangers. The same 20 pairs remain. Component spacing has zero dangers. The viewer limits some detail lists to 50 and uses generic thresholds. Keep the HDI stack, filled vias, hole interpretation, component envelopes, paste and lead solderability checks open. No manufacturer acceptance follows from this comparison.

## Reproduction

Extract the T0 hardware at ae87ec5 and run the commands below in the P8 checkout with KiCad 10.0.4 and REA f4e8b4a. [First run](P8-trial.json) and [replay](P8-replay.json) exit 0 in 48.13 and 45.57 seconds. The PCB SHA-256 is cc10de284900d34c7db309dd639e2fe0747322814cde5b9f880cf4269502a799. The design reviews correctly exit 1. Use new destinations for each run.

```sh
d=docs/compact-radio/checks/v237
tmp=$(mktemp -d)
git archive ae87ec5 hardware | tar -x -C "$tmp"
OPENBLAS_NUM_THREADS=1 python -m rea_hardware.fit_trial "$tmp"/hardware/*.kicad_pcb "$d/P8.json" --max-seconds 120 --trial-dir "$tmp/P8"
python tools/check_kicad.py
python tools/review_package.py "$tmp/review"
python tools/check_design.py --prototype
python tools/check_design.py
```

Reproduce the earlier trials by substituting [B3](B3.json) or [B9](B9.json). B3 should report a conflict and preserve T0. B9 should pass local geometry and fail the comparative supplier screen.
