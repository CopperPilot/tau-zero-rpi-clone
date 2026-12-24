# Left audio from U1.G19 to the flex connector

**d8800b34 stays on fabrication hold.** Both saved and freshly filled
boards go from 29 to 28 opens with zero other KiCad errors, zero warnings,
zero parity findings and clean ERC. The [earlier checkpoint](../dq7-v375/README.md)
already had copper to the flex connector from the protection array.
The two [missing contacts](controls-old-plan.json) were both on the
same disconnected net.

![Matched inner copper views and the processor escape](audio.svg)

## Routing and verification

Move HSCL one 0.65 mm ball pitch to free a through-via location.
Route left audio beside the video output on In2. Move EF_OVLO slightly,
using a 0.30/0.15 mm through via in place of 0.40/0.20 mm, and adjust
the 0.17 mm rear VCC_IO trace. The [edit scope](scope.json) and
[copper comparison](copper.json) cover just these five nets. All
component locations, CSP and BGA lands, layers and process stay fixed.

| Measured board path | Before, mm | After, mm |
| --- | ---: | ---: |
| G19 to ED17.4 | open | 28.866 |
| G19 to J1.22 | open | 41.441 |
| G20 to ED17.5 | 25.977 | 25.977 |
| G20 to J1.23 | 41.131 | 41.131 |
| HSCL F19 to Q4.2 | 17.973 | 18.244 |

All [151 contacts and 113 lengths](controls_after.json) pass. The
[separate video measurement](linecheck-after.json) confirms TV_OUT
continuity in both states but fails to extract delay at the custom
ED18.1 land. No video timing pass is claimed. The four [DC comparisons](rails_after.json)
keep the selected loads within the cumulative 0.5 mV change budget.
This sample excludes the moved VCC_IO track. The [52 protected nets](projection.json)
and [two byte groups](byte-after.json) retain their previous results.
The [0.102 mm screen](margin.json) loses one pad and one via proximity.
The independent [0.200 mm drill screen](drill-gap.json) is clear.

## Analog exposure to review

Left audio runs parallel to TV_OUT within 0.300 mm on In2 for
[24.900 mm](av-after.json), up from [7.760 mm](av-before.json).
Minimum parallel edge spacing drops from 0.1177 to 0.103 mm. The
longest new run measures 9.182 mm. Keeping this connection is an
engineering checkpoint while a wider video path is tested.

[Before](avmodel-before.json) and [after](avmodel-after.json) estimate
mutual capacitance at 0.196 and 0.582 pF. Each 0.100 mm trace uses
15.2 µm copper, ideal plane separations of 0.1088 and 0.55 mm, and
relative permittivities of 4.16 and 4.6. Use half the difference
between odd and even modal capacitance per metre from REA's
electrostatic solver and multiply by each parallel length in metres.
Increasing mesh resolution from 12 to 20 changes the final estimate
by about 1.4%. The larger domain at resolution 20 gives the same
three-decimal result.

For an assumed 1 V peak-to-peak, 5 MHz sine, 2πfCV gives about 18.3 µA
peak-to-peak. A 10 Ω shunt gives 0.183 mV peak-to-peak. A 1 kΩ shunt
gives 18.3 mV. These illustrate dependence on the unknown victim
impedance. This calculation excludes plane voids, package, return
inductance, other traces and nonparallel coupling. It gives no
audio noise guarantee. Compare the next candidate with a wider
search radius to keep distant parallel spans in the calculation.

## Factory and regression evidence

CopperPilot matched 33 completed [JLCDFM rows](factory.json) to each
engineering archive. The totals change from 590 dangers and 898
warnings to **589 dangers and 905 warnings**. The [first](spacing.json)
and [second](spacing-secondary.json) trace-spacing rows still match
all 58 and 39 danger locations respectively. The four extra pad-spacing
warnings are one per inner layer. [Samples](factory-details.json)
and [limited viewer rows](modal-after.json) do not establish a
physical cause for each changed flag. Do not credit the lower danger
count as a verified repair.

[REA v377](https://github.com/CopperPilot/rea-hardware/pull/242)
matched [55 warnings before](via-before.json) and [56 after](via-after.json).
The only reappearing callout is C17.2 at (121.686, 110.238) mm on
the rear. Both layouts have 142 physical bore faces inside lands.
Keep all 142 for fill and cap confirmation, including the 86 without
a unique viewer warning. There are 694 through vias on one span.

KiCad 10.0.4 [checks](checks.json) and a clean archive regeneration
matched 15 machine files after normalizing timestamps, BOM and CPL.
The [assembly package check](package.json) covers 199 placements,
50 front and 149 rear. All 46 six-layer tests passed. Remaining
[DDR](ddr_after.json), [high-speed](high_speed_findings_after.json),
sourcing, sequencing, thermal, RF and process checks are on the
[register](../CHECKLIST.md). No order, quote or release package.
