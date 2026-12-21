# Wi-Fi pull-ups and C16 · 7bf9007b

**Fabrication hold.** [KiCad](checks.json) shows 140 → 137 opens, 85 warnings, zero errors, zero parity issues and zero ERC findings. [Saved](gain-saved.json) and [refilled](gain-refill.json) source reach grew from 36 to 40 of 50 physical +3V3 pads. There were no splits. [All 1,062 assigned pads](stable.json) retain the same 442 groups after refill.

![Rear copper, original left and trial right](map.svg)

The source at C17 now reaches RW3 and the previously joined RW2/RW1 group. This [first trial](rw.json) removed two opens. Connecting C16 to CW23 removed one more. KiCad confirms [both sides of C16](capreturn.json) reach the radio supply and ground respectively. The [seven new segments](metrics.json) add 6.997 mm of 0.20 mm rear copper, no vias or placement changes. Each of In1 and In3 lacks projected ground under 0.426 mm. This is not a loop inductance result.

RW4/RW5 on SDIO D2/D3 remain isolated. D3 crosses the direct RW5 to RW1 path. A 0.025 mm grid search with fixed copper found no rear route at 0.20, 0.16 or 0.12 mm to RW1, CW23, CW24 or CS15. Next test moving the D3 escape or a local layer transfer with timing and reference checks. U1.D7 also remains disconnected.

## Electrical screens

[DC sensitivity](loads.json) uses the [connected-island model](loads.py) with 85 °C copper, 20 µm plating and 500 mA distributed to U7 and UW1. With CMD, D0 and D1 all held low, each nominal 10 kΩ pull-up adds at most 0.33 mA at 3.3 V ignoring tolerance. UW1.9 drop increases from 34.61 to 34.70 mV at 0.09 mm pitch and 34.67 to 34.75 mV at 0.045 mm. This does not model C16 inrush, Wi-Fi bursts or supply sequence. Use final.pcb for the saved board when rerunning.

[USB0](pair.json), [DQS0](dqs.json), [selected references](planes.json), 79 DDR messages and 37 decoupling findings remain unchanged. [CPU, SYS and DRAM](fixpower.json) drops remain 37.05, 24.46 and 22.53 mV under previous assumptions. [1.8 V](diagnostic.json) remains 21.87 mV on the fine mesh and [5 V](ccfive.json) reaches 114.49 mV at 2.15 A.

## Stencil and package

[REA v296](https://github.com/CopperPilot/rea-hardware/pull/162) checks declared offsets against rounded land edges. The [C170153 regression](../../../tools/test_stencil_6l.py) uses the previous board dimensions as an engineering baseline. [All 18 apertures](stencil.json) have 0.020 mm nominal minimum copper inset despite a 0.025 mm center shift. These nine placements remain in the [74 awaiting drawing review](../lands-v295/remaining.csv) pending supplier evidence and process tolerance review. All 124 placements covered by registered drawings pass the geometry check. REA tests 460 passed and one skipped. Tau tests 13 passed with [12 unchanged failures](../rail-v294/failing-tests.txt).

The [scratch package](package.json) matched 13 Gerbers and both drill files on replot. BOM and CPL bytes match the parent. All 427 shared pin mappings and 198 cached screens reproduce earlier results. Outstanding orientation reviews, stock, pricing, electrical and assembly qualification remain open. Published manufacturing files are unchanged.

## Factory comparison and excluded trial

CopperPilot detected a 65 × 30 mm six-layer upload. The first viewer timed out. After retry the label matched Tau6L-7bf9007b-DFM-ONLY. The [completed 34 checks](factory.json) returned 891 danger flags and 878 warnings versus 891 and 876. Both mask exposure and via-in-pad rose from 57 to 58. No vias or pads moved in this draft, so a count change alone cannot establish a new hole inside a land. Locate the markers before release.

A separate D3 transfer at (124.48,106.17) shorted to UW1.16. Moving it to (124.51,105.75) preserved the RW5 to UW1.15 connection and reached 42/50 +3V3 pads [saved](d3-saved.json) and [refilled](d3-refill.json), with 136 opens, zero refill DRC errors and 85 warnings. [D3 geometry](d3-geometry.json) shortened from 3.846 to 0.954 mm with one unchanged-size via. Projected ground gaps decreased from 0.644 to 0.604 mm but now occupy most of the shortened branch. The drill overlaps RW5.2. Keep this trial out of the draft. Next test a transfer outside the land or shift RW5 and preserve the CMD escape. D3 here only covers the local pull-up branch.
