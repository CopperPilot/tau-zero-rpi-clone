# First processor I/O supply connection · v290

**Fabrication hold.** The six-layer draft d1c276ad joins U2.12 and CP3.1 to U1.E18. [KiCad verification](checks.json) shows 151 → 150 opens and 96 → 92 warnings, saved and after refill. ERC, parity and DRC errors remain zero. Four isolated copper warnings cleared. There are still 80 dangling vias, ten dangling tracks and two isolated copper warnings. The I/O supply has 16 groups and 15 opens. The other nets have no pad splits. [REA pad-refill](stable.json) checked all 1,062 assigned pads across 455 groups and required U2.12 to reach U1.E18.

![Prior board, rejected detour and retained route](map.svg)

The direct In4 crossing previously split SYS and CPU. The first In2 to rear route reached E18 but doubled back at the regulator. Both trials used one extra 0.30/0.15 mm through via. Moving the transition from (132.690, 96.025) to (136.590, 97.375) mm shortened the new copper from 25.54 to 11.64 mm and allowed 0.16 mm throughout. [Trace resistance estimate](lengths.json) assumes 18 µm copper, 85 °C, 100 mA and no parallel paths or via loss. Drop fell from 20.87 to 8.75 mV. These are sensitivity assumptions.

## Electrical limits

The original and edited files both contain an empty In4 I/O zone b7c65abb-b31c-49c4-8622-49d33094e024. REA refuses to extract this rail as saved. A diagnostic copy a292d2fe removed only that outline and refilled. [Plot comparisons](comparison.json) match all 15 machine files after volatile headers were removed. The [connected island model](mesh.json) gives 7.98 mV from U2.12 to U1.E18 at 100 mA with a 0.045 mm mesh, 85 °C and 20 µm plating. Other loads are disconnected. Keep the zone in the working design pending completion of this rail.

At the [previous assumptions](../feeds-v288/README.md), the [CPU, SYS and DRAM sweeps](fixpower.json) give 37.05, 19.29 and 22.54 mV. [Wi-Fi](ccthree.json) remains 34.61 mV and [5 V](ccfive.json) 114.49 mV at the higher load. [USB0](pair.json), [DQS0](dqs.json), [selected references](planes.json), 79 DDR messages and 37 decoupling findings are unchanged. No startup, thermal or SI signoff.

## Factory and assembly

[Matched JLCDFM reports](record.json) analyzed all 34 checks on both archives. Counts remain 875 danger and 859 warnings. CopperPilot confirmed the login and recovered the previous label before the new run. The new upload detected six layers and 30 × 65 mm. No supplier clearance is implied. [Scratch package](package.json) matched all 13 Gerber layers and two drill files on independent replot. The BOM and CPL hashes match the last draft. The 427 shared pin checks and 198 placement screens reproduced the [previous results and limitations](../feeds-v288/README.md). No published package changes.

## Next branch

A 0.14 mm In4 route from E18 to D10 cleared one I/O open but disconnected the DRAM supply between reported track ends (136.25, 100.47) and (144.0294, 103.0209) mm. Rejected despite 90 warnings and zero DRC errors. Locking the existing In4 DRAM fill yielded no path in the bounded 0.10–0.16 mm search. Next test the second E18 escape via against the rear and In2 corridors, preserving the current E18 source feed and checking DRAM connectivity after refill.
