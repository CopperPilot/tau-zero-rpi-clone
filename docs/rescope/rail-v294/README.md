# U2.15 to U1 · 6L draft f09cfa74

**Fabrication hold.** [KiCad](checks.json) reports 142 → 141 opens, 85 warnings (73 dangling vias, ten dangling tracks and two isolated copper regions), zero DRC errors and zero parity errors both saved and refilled. ERC returned zero findings. All [1,062 assigned pads](stable.json) retain their groups on refill.

![In4 tracks before and after, excluding pours](map.svg)

The previous west detour split CPU copper. Two parallel 5 V branches blocked the direct crossing. Retaining the rear feed and removing five In4 segments opened a path from the regulator via to the D11 group. The new [11 segments](metrics.json) span 10.391 mm at 0.10 mm for the first three segments and 0.15 mm for the remaining eight, with 1.353 mm outside the ground projection on each of In1 and In3. No via changes. Removed the empty +1V8 In4 outline 0e573d6f so extraction now uses the entire saved board.

REA v294 pad-regressions --require-source-complete U2.15 rejects the [baseline](baseline-source.json) at 2/11 and passes [saved](saved-source.json) and [refilled](refill-source.json) at 11/11. No other pad groups split. Electrical and manufacturing reviews remain open.

## Power tradeoffs

Using 85 °C copper and 20 µm plating, [1.8 V](diagnostic.json) loses 21.82 and 21.87 mV to D18 on 0.09 and 0.045 mm meshes at an assumed 20 mA per U1 pin. The regulator now supplies the modeled 140 mA. The previous detached CS12 injection cannot serve as a baseline. Run [drop.py](drop.py) with the current PCB named final.pcb.

The [SYS comparison](sys.json) at 1 A distributed across U1 shows 19.29 → 24.46 mV and 19.48 → 24.86 mV to F13 at the same two resolutions. Reproduce with [sys.py](sys.py) using the parent board as orig.pcb. The regression persists on mesh refinement. A bounded 0.025 mm grid search found no direct SYS bridge between (132.175,102.790) and (140.4544,105.2959) on F, B or In2 at 0.18, 0.12 or 0.10 mm. Next test shorter parallel paths into intermediate SYS vias and restore 5 V cross-section. Retain the prior checkpoint for comparison.

At [previous loads](../feeds-v288/README.md), [5 V](ccfive.json) loss to U2.17 at 1 A rose from 22.45 to 25.37 mV. Worst loss at 2.15 A remains 114.49 mV to U5.B1. [CPU and DRAM](fixpower.json) are 37.05 and 22.53 mV, [Wi-Fi](ccthree.json) 34.61 mV. These DC estimates exclude transient, thermal and regulator tolerance effects. No operating margin claimed.

[USB0](pair.json), [DQS0](dqs.json) and [selected references](planes.json) match the parent. DDR and decoupling counts remain 79 and 37. The [scratch package](package.json) matched 13 Gerbers and both drills on replot. BOM and CPL bytes match the previous draft. No updated stock, quote, assembly orientation approval or manufacturing release.

## Factory review

On parent 2d57deae, CopperPilot returned two trace-spacing rows. [73 danger markers](markers.json) belong to the first row, with 17 displayed at 0.09 mm and 56 at 0.1 mm. The second row lists 53 more. The viewer reports truncation. Coordinates use Gerber X and inverted Y, without a second origin offset. The nearest track edge was within 0.1 mm for all 73. Neither of the two closest tracks at any captured point was +1V8. Proximity does not establish the offending pair or clear the other row.

## Factory experiments

The [first 1.8 V bridge](narrow.json) with 17 segments at 0.10 mm increased [factory counts](narrow-factory.json) from 876/862 to 906/888 (danger/warning). Of 30 additional danger flags, 13 were trace width and 17 lacked a name. Plated-hole clearance added nine warnings.

![TYPEC2 copper shift](mask.svg)

The parent [solder mask markers](mask-markers.json) included B.Cu item 4 near TYPEC2.4. Shifting the three rear segments without changing endpoints or length increased the [pad edge gap](gap.json) from 0.1009 to 0.2559 mm. Closest unrelated via edge remained 0.1095 mm to TV_OUT. The [mask-only revision](mask-checks.json) reached [905/887](mask-factory.json) after retrying a detection timeout. Mask exposure warnings fell 58 → 57. Via-in-pad fell by one with no via moves, one unnamed warning appeared and one unnamed danger disappeared. Treat these as viewer counts. Marker identity on the new revision remains unconfirmed.

A full 0.15 mm bridge yielded [20.31 mV](wide-drop.json) on the finer mesh but created two isolated CPU copper warnings. Rejected. The mixed width route avoids those islands, cuts [narrow bridge loss](narrow-drop.json) by 3.80 mV and adds 0.11 mV to the finer [SYS result](narrow-sys.json). The package builder refilled the working copy. KiCad and source coverage checks were repeated on its saved board f09cfa74. All 427 shared mappings and 198 cached part screens reproduced the previous results including open reviews.

## Next supplies and Y3

[+3V3](L2.2.json) reaches 35/50 physical pads from L2.2. [IO](U2.12.json) reaches 3/21 from U2.12. Together they account for 27 opens. U1.D7 remains outside the main 3.3 V group. IO misses U1.D10, F5, J6 and M18.

Y3 is [C2901615](https://item.szlcsc.com/3151428.html). The [linked SCTF sheet](https://datasheet.lcsc.com/datasheet/pdf/dd97b9e0e6b66bfd6e90e984cff4896a.pdf) pages 1 and 3 give the 1CKM OE/GND/OUT/VDD assignment. SHA256 8e3d4e019e49cb8fd3e63a121de8b00b285e6afdd9afe4bdca14661bc60e44f8. Local 0.90 × 0.80 mm pads on 1.40 × 1.00 mm pitches match after bottom mirroring and 90° rotation. Pin 1 is enabled high or open. Pin 4 supplies 3.3 V within the 1.62–3.63 V range. Budget 5 ms startup to 90% amplitude and check the 15 pF load and radio input voltage separately. The 0.22361 mm cached-library mismatch requires checking JLC orientation and placement.

A [separate refill trial](osc-trial.json) linking pins 1 and 4 with a 1 mm, 0.16 mm rear segment reduced opens to 140 with 85 warnings and zero errors, reaching 36/50. Keep separate pending its own package and mask review. It satisfies the schematic OE tie, without supplying any additional radio power pin.

## Regression status

REA core, tuning, DDR and autoroute tests passed 458 with one skipped. Running pytest -q tools/test_*.py with tools and REA src on PYTHONPATH on both 428c2c4 and the revised hardware gave 11 passes and [the same 12 failures](failing-tests.txt). Some tests hardcode the retired ten-layer stack or missing U60. The CD2 spacing class conflict, land coverage, RF contact and silkscreen threshold failures also require review. Preserve the original tests and add six-layer checks based on the new BOM, references and stack before signoff.

## Draft decision

The [mixed-width upload](factory.json) completed all 34 checks at 891 danger flags and 876 warnings, down 14 and 11 from the mask trial. Trace width fell 163 → 153 and plated-hole clearance warnings 171 → 165. Compared with 2d57deae this is still 15 more danger flags and 14 more warnings. Retain only as a connected draft. Resolve the three additional width flags at the regulator exit and measure SYS recovery before release. Factory marker counts are not unique defect counts.
