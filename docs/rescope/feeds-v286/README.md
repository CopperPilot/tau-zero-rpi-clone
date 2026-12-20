# 5 V feeds on the six-layer engineering draft

**Fabrication hold.** KiCad 10.0.4 [saved and refilled results](checks.json) agree across all four checkpoints. No ERC, parity or DRC errors. Every accepted step retains all 1,062 assigned pads without splitting a group.

| Checkpoint | Opens | Warnings | Assigned groups | Pads reachable from U6.6 |
|---|---:|---:|---:|---:|
| orig · 2f55be45 | 160 | 108 | 465 | 7 |
| new · 3a10292e | 159 | 97 | 464 | 8 |
| next · 6092ec11 | 158 | 97 | 463 | 8 |
| trunk · 82376297 | 157 | 97 | 462 | 12 |

[REA v286](https://github.com/CopperPilot/rea-hardware/pull/152) lists the UUIDs and names of the physical pads joined at each step. The [5 V inventory](islands.json) still shows six groups. C3.1 and DP40.2/4 share a group. CC4.1, CP26.1, ED11.5 and J1.1 are separate. None of those seven pads reaches U6.6.

## U4 and existing escape alignment

![5 V branch comparison](map.svg)

The direct In4 shortcut shorted the TYPEC2 ground mount. A widening under the mount also collided with the DRAM rail. Exit on a 0.25 mm trace then widen to 0.40 mm beyond the mounting holes. No new via here. [Diagnostic](five.json) worst drop to U4 fell from 41.07 to 35.72 mV under equal PMIC loads totaling 1 A plus 0.5 A at U4.B1.

Aligning the remaining off-centre endpoints removed 11 warnings. [USB0](pair.json) skew fell from 4.412 to 4.405 mm at 64.6% coupling. [DQS0](dqs.json) fell from 0.225 to 0.222 mm with coupling 48.0% → 48.2%. Via counts and minimum pair gaps stayed fixed. [In2 centerline checks](planes.json) show USB0 DM uncovered length on In3 increased 0.006 mm. The 79 DDR findings persist including DQS0 around 118 Ω. The gap estimate went from 0.211 to 0.212 mm. No claim of signal integrity compliance.

## U5 connection

![U5 branch and ILIM reroute](u5.svg)

The rear shortcut crossed L2 pad 2 on 3.3 V. The first new via crossed the U5 limit resistor trace. Move that trace locally on In2 and add one existing-class 0.30/0.15 mm through via at (166.205, 92.975) to reach CC7 on In4. The [second power screen](nextfive.json) still excluded U5 because this only joined it to U3, C40 and CC7.

## Reconnecting the U3 and U5 island

![Selected planes and supply traces](bus.svg)

Both [0.50 mm](rejected-trunk.json) and [0.30 mm](thin-trunk.json) In4 trials connected 5 V but split CU7.1, Q2.2 and U7.12 from 3.3 V. Neither reduced total opens. In2 hit HDMI HPD, and the front path crossed U7 pads. Keep the 0.50 mm feed and restore 3.3 V on the rear with a 0.20 mm bridge between existing vias. [At 100 mA](rail3.json), modeled L2.2 to U7.12 loss rises 1.39 → 1.92 mV on a 0.065 mm mesh. Test a wider bridge before signoff.

### Power limits

[Partial 5 V solve](trunkfive.json) and [sensitivity sweep](sweep.json) use U6.6 as the source. Assume 1 A total split equally between U2.2, U2.17 and U2.20, 500 mA at U4, 50 mA at U5 and 200/600/900 mA at U3. These are diagnostic scenarios. They exclude the seven detached pins, upstream voltage losses, load transients and return-path drop. Compare 25 °C copper with 25 µm plating against 85 °C with 20 µm plating. At 2.15 A total the latter gives 114.52 mV loss to U5 and 67.65 mV to U4. The 0.065 and 0.045 mm meshes differ by under 0.21 mV on worst drop across the sweep. At 2.45 A the hot case reaches 150.87 mV and 1.39 A in one barrel. Validate actual loads, plating and temperature rise. Do not extrapolate this to thermal or eFuse approval.

The [first](power.json), [second](nextpower.json) and [final](trunkpower.json) output screens use 1 A per output equally distributed to U1 and UD1 loads, 85 °C, 20 µm plating and 0.09 mm mesh. CPU/SYS/DRAM remain at 37.05/19.26/22.54 mV to two decimals. The prior CPU and SYS regression remains open.

### Manufacturing

[U4](u4-package.json), [U5](u5-package.json) and [final](package.json) scratch packages each matched 13 independent Gerber replots and both drills. The final has 736 drill hits. BOM and placement files remain byte-identical across the trials, 70 lines and 198 placements. No part, interface or stack changes. Supplier rotation, availability, price and process acceptance remain open.

### JLCDFM and next experiment

CopperPilot MCP used engineering-only machine files. [U4 report](u4factory.json) completed 34 checks with 878 danger and 824 warning flags. The intermediate U5 viewer timed out during initialization. The [final upload](factory.json) matched Tau6L-82376297-DFM-ONLY and completed all 34 checks. Against 2f55be45, danger rose 874 → 875 and warnings 825 → 842. The extra danger and seven more warnings fall under unlabeled routing rows. Pad spacing warnings rose by eight, plated-hole clearance by two, via-to-pad by one, and trace spacing fell by one. Plated-hole clearance danger remains zero. Do not treat the viewer totals as unique violations or as assembly acceptance.

[Decoupling screen](decoupling.json) retains 42 findings across the accepted changes. Assess the intended load of each capacitor before changing placement. A separate trial 439353fd added five 0.30/0.15 mm vias. [37 findings remain](capdec.json). Power feeds at CD1, CD2, CD6 and CD13 and the ground feed at CD3 cleared the 0.7 mm proximity screen. The original seven-site test had eight drill clearance errors around CD9 and CD11. Saved and refilled checks with five sites retain 157 opens, 97 warnings and zero errors. [Saved groups](capgroups.json) did not split. This trial is excluded from the draft pending plane, timing, package and factory comparison. To replay in a disposable directory copy the verified board to trunk.pcb, copy the hardware directory under cap/, place [the candidate list](caps) beside [the script](cap-trial.py), run with REA v286 and refill. The script overwrites the board in cap/hardware.

Next isolate the unidentified DFM increase, review current density near U6 and the 0.25 mm neck, and compare the five new feeds. Remaining DRC warnings are 80 dangling vias, ten dangling tracks and seven isolated copper islands. Preserve escape stubs needed for unfinished routes.
