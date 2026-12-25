# U2.15 to CP2 · v292

**Fabrication hold.** Board bfbd57c4 connects the 1.8 V regulator output to its local capacitor. [Saved and freshly refilled checks](checks.json) show 147 → 146 opens and 87 warnings (75 dangling vias, ten dangling tracks and two isolated copper regions). ERC, DRC errors and parity are zero. [All 1,062 assigned pads](stable.json) kept their group membership on refill. The edit joined two groups without splitting any. [Six 1.8 V groups remain](islands.json). Only CP2.1 reaches U2.15. No processor pin on this rail is powered yet.

![PMIC and capacitor connections](map.svg)

The previous three candidate via locations conflicted with LP1, ground, the CPU feed or LX1. Reassigning the ground via at (131.117, 100.166) mm to 1.8 V preserved its 0.40/0.20 mm geometry. The initial rear diagonal violated SYS spacing. Keeping the first 0.397 mm horizontal cleared SYS. The shared ground return through CP6 alone increased CP2 ground drop. Adding a second path to CP4 improved all three ground contacts without moving any part.

## Electrical screens

The [0.20 mm mesh](return.json) models 100 mA separately between the PMIC ground pad U2.21 and each capacitor ground, 85 °C copper and 20 µm barrel plating. The original, shared-only and retained CP2 estimates were 0.442, 0.554 and 0.298 mV. [At 0.10 mm](fine.json), CP2 changed from 0.444 to 0.299 mV, CP6 from 0.371 to 0.257 mV and CP4 from 0.347 to 0.258 mV. This diagnostic covers the connected ground island. The return takes longer physical paths. DC resistance cannot establish high-frequency loop inductance, transient behavior or PMIC stability.

Under [previous assumptions](../feeds-v288/README.md), [CPU, SYS and DRAM](fixpower.json) remain at 37.05, 19.29 and 22.54 mV. [Wi-Fi](ccthree.json) remains at 34.61 mV and [5 V](ccfive.json) at 114.49 mV. [USB0](pair.json), [DQS0](dqs.json), [reference coverage](planes.json), 79 DDR messages and 37 decoupling findings are unchanged.

## Verification

The [scratch package](package.json) matched 13 Gerber layers and both drills on independent replot. BOM and CPL hashes did not change. All 427 shared pin mappings and 198 component screens reproduced the [prior results and open reviews](../feeds-v288/README.md). No supplier signoff or published package change.

## Rejected extension

The 0.025 mm grid search found no direct path at 0.16, 0.12 or 0.10 mm from the new source via to the selected D11 and D18 escapes on In2, front or rear. A 0.16 mm In4 extension to D11 closed one 1.8 V open but split both CPU and SYS. It had 147 opens, 86 warnings and zero errors after refill. Keep the source connection without that extension. Next test an intermediate transfer outside the LX1 region while locking CPU and SYS pours and checking USB0 reference continuity.

A second [transfer search](bounds.json) kept filled SYS, CPU and DRAM copper clear. On the 0.025 mm grid the source could not reach a new 0.30 mm clearance site on any of the four signal layers. The search included existing vias as obstacles for a new drill. This is a bounded search result, not proof of impossibility. Assess a short controlled crossing with rail-drop comparisons or an alternative source breakout before extending this trunk.

## Factory feedback

The first CopperPilot viewer launch timed out. The retry matched bfbd57c4, six layers and 30 × 65 mm. [All 34 checks](record.json) completed. Danger flags stayed at 875. Warnings rose 860 → 863, comprising pad spacing 197 → 199 and solder-mask exposure 56 → 57. No footprint or drill moved. Verify the locations against the copper and mask before attributing those changes. No manufacturing release.

REA v292 found that the [previous 57 warning rows](loc.json) had only [six usable coordinates](prior.json) in the default capture. The stricter mode checks for finite coordinates on supplied items independently of row count.

On the current upload, requesting up to 65 locations yielded [28 top and 29 bottom positions](current.json). After reversing the viewer Y axis, all 57 mapped to [distinct KiCad vias](positions.json) within 0.0057 mm. Pad candidates intersect the outer via disk on the reported side. TF1 accounts for eight items. Top item 13 at (146.275, 90.55) mm intersects ANT1.2 and ANT1.3. Verify the antenna land pattern and filled-via construction there. No reported position matched U2, CP2 or CP3 in this category. Absence from a viewer category is not a solderability clearance.

## Next checkpoint

A separate rear 0.16 mm trial from U1.H17 to U1.L14 follows (141.7544,100.0959), (142.6835,101.025), (143.865,101.025), (144.3544,101.5144), (144.3544,102.0459) mm. [Saved and refill](l14checks.json) show 145 opens, 86 warnings and no splits, errors or parity issues. [Replot](l14package.json) matched. Keep 5a3ec2b1 separate for rail, reference and JLCDFM comparison before promotion. It joins processor pads without yet feeding them from U2.
