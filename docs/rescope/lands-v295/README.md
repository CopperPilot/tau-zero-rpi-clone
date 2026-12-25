# Y3 enable and bottom-side lands · 9dccea40

**Fabrication hold.** The [oscillator drawing and pin review](../rail-v294/README.md) established that Y3.1 accepts a high enable. Y3.4 already reached the supply. A 1 mm by 0.16 mm rear trace ties them together as specified by the schematic. No new vias or placement changes. The radio still needs clock voltage, capacitive load and startup validation.

![Rear connection to the oscillator enable pad](map.svg)

[Saved](gain-saved.json) and [refilled](gain-refill.json) comparisons show 35 → 36 of 50 physical +3V3 pads reachable from L2.2. Only Y3.1 was gained. U1.D7 remains open. [Refill](stable.json) preserves connectivity of all 1,062 assigned pads. [KiCad](checks.json) reports zero ERC findings, 141 → 140 opens, no DRC errors or schematic parity errors, 73 dangling vias, ten dangling tracks and two isolated copper warnings on both checks.

## Exact code and side audit

The legacy HDI assignments include obsolete references and assume top-side assembly. [Frozen six-layer assignments](../../../rea/lands-6l.json) reuse drawings only for exact supplier codes. The [regression](../../../tools/test_lands_6l.py) checks each expected side and supplier code against the board. It mirrors local Y on the bottom and checks copper, mask and paste against the top-view drawing. REA v295 rejects an undeclared flip, an unmirrored pin 1 or a wrong mask side.

[13 registered drawings](lands.json) cover 124 placements, 49 front and 75 rear. These also match the scratch BOM and CPL side. [74 placements across 37 supplier codes](remaining.csv) lack coverage by this check. Start with C170153 (nine), C970028 (eight) and C907837 (six). A geometry pass does not validate the symbol, electrical choice, factory orientation or printed mark. All 427 shared pin mappings and 198 cached screens reproduce the parent results, including the Y3 library discrepancy.

REA core, tuning, DDR and routing passed 459 tests with one skipped. Tau tools passed 12 tests including the new regression. The [same 12 parent failures](../rail-v294/failing-tests.txt) remain. Keep the HDI tests intact and resolve the six-layer equivalents.

## Regression screens

[USB0](pair.json), [DQS0](dqs.json) and [selected reference projections](planes.json) match the parent. There are still 79 DDR messages and 37 decoupling findings. Under [previous assumptions](../rail-v294/README.md), [CPU, SYS and DRAM](fixpower.json) losses are 37.05, 24.46 and 22.53 mV, [1.8 V](diagnostic.json) 21.87 mV on the fine mesh, [Wi-Fi](ccthree.json) 34.61 mV and [5 V](ccfive.json) 114.49 mV at the higher load. The 3.3 V estimate covers the connected island only.

The [scratch replot](package.json) matches all 13 Gerbers and two drills. The 70-line BOM and 198 placements remain byte-identical. Stock, price and assembly acceptance remain open. Published fabrication files are unchanged.

## Open capacitor review

All [nine C170153 occurrences](c170153.json) use 0.46 × 0.40 mm copper lands at ±0.320 mm and 0.318 × 0.360 mm stencil apertures at ±0.345 mm. The stencil is intentionally modeled separately on the board. Its centers differ by 0.025 mm from the copper centers. REA currently supports centered separate apertures only. Do not silently recenter these in the checker.

The [Samsung catalogue supplied for C170153](https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf) page 76 gives general land proportions relative to component width and thickness. It does not establish this stencil offset. Obtain the part-specific recommendation or justify and test a separate stencil design before qualifying the pattern. PDF SHA256 96baebe4bd0ce363e87be28b5b003f511f1502e084a6fc4f02333ded56c808f6.

[Local assembly spacing](spacing.json) from tools/rescope_spacing.py covers 150 placements and leaves 48 unclassified. Eleven pairs fall below recommendations, including U2 to UW1 at 0.2175 mm against 1.0 mm. These are advisory local geometry comparisons. The assembly review remains open independently of Gerber DFM.

CopperPilot confirmed the six-layer 65 × 30 mm upload. The first viewer launch timed out. After retry the project label matched Tau6L-9dccea40-DFM-ONLY. A temporary 30-row screen had every check unanalyzed. The [completed report](factory.json) returned 34/34 checks, 891 danger flags and 876 warnings, with unchanged aggregate categories. This is not approval.
