# Processor 1.8 V distribution · REA v293

**Fabrication hold.** Draft 2d57deae joins the seven U1 supply pins and CS12/CS13. U2.15 still reaches only CP2.1. The processor would have no supply on this rail.

![Rear 1.8 V changes](map3.svg)

Starting at bfbd57c4, the rear connection from H17 to L14 [removed one open](h17.json). Connecting H20 to the H17 stub and CS12 [removed two more](h20.json). Linking L14 to the D11/D12 group [removed one more](checks.json). In total, [16 segments added 16.662 mm](metrics.json) with no via change. The 0.10 mm final escape reaches nominal 0.20 mm hole clearance with no extra margin. Each of In1 and In3 lacks projected ground under 2.530 mm of the new path. This projection alone cannot establish return impedance.

Saved and refilled checks agree on 146 → 142 opens, 87 → 85 warnings (73 dangling vias, ten dangling tracks, two isolated regions), zero DRC errors and zero parity errors. ERC has zero errors. Across 1,062 assigned pads the group count fell from 451 to 447 with no splits. REA pad-regressions with --require-source-gain U2.15 passes the previous [saved](prev-saved.json) and [refilled](prev-refill.json) change from one to two pads. It fails this [saved](current-saved.json) and [refilled](current-refill.json) change correctly. Six 1.8 V groups became two but the source still has two pads.

An In4 D18 to H20 alternative failed LINEOUTL clearance. A separate 0.10 mm In4 source detour joined the rail but split +0V9_VDD_CPU and left DXOUT hole gaps of 0.1986 and 0.1951 mm and USB0_DM at 0.1989 mm. Both were discarded. Next, move the layer transfer outside the regulator via field and test a local redistribution of supply copper around the USB boundary. Require all 11 pads on U2.15, no other splits, clean clearances, preserved signal references and a new loaded drop comparison.

## Electrical limits

The empty In4 +1V8 zone prevents normal extraction. The [diagnostic](island.py) reads the board as final.pcb and omits the empty outline in memory only. Injecting 140 mA at CS12 into the detached group and drawing an assumed 20 mA per processor pad at 85 °C and 20 µm plating gives [6.312 and 6.318 mV](diagnostic.json) worst drop to D12 at 0.09 and 0.045 mm mesh. Actual regulator drop remains unknown.

Under the [previous loads](../feeds-v288/README.md), [CPU, SYS and DRAM](fixpower.json) remain at 37.05, 19.29 and 22.54 mV, [Wi-Fi](ccthree.json) at 34.61 mV and [5 V](ccfive.json) at 114.49 mV. [USB0](pair.json), [DQS0](dqs.json), [reference projections](planes.json), 79 DDR findings and 37 decoupling findings remain unchanged. Startup, thermal, SI and RF validation remain open.

## Factory and assembly

CopperPilot returned 34 completed JLCDFM checks for each trial. Danger flags and warnings went from 875/863 to [875/862](first.json), then [875/863](record.json), then [876/862](factory.json). The last step increased trace spacing flags from 125 to 126 and reduced via-in-pad warnings from 57 to 56. Compared with the start, trace spacing is unchanged, one unnamed routing danger was added, one unnamed routing warning disappeared and mask exposure warnings rose from 57 to 58. Locate the changed markers before accepting the geometry for release. Counts alone cannot identify the responsible features.

The [scratch package](package.json) matched 13 Gerbers and both drills on independent replot. The 70 BOM lines and 198 placements were unchanged. The 427 shared pin mappings and 198 component screens reproduce the prior audit with its outstanding reviews. Live supply, pricing and factory acceptance remain unverified. Published manufacturing files are unchanged.
