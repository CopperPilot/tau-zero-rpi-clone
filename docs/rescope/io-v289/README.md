# I/O supply escape · REA v289

**Fabrication hold.** [Saved and refilled checks](checks.json) on 16edaff1 reduce 152 opens to 151. ERC, DRC and schematic parity have zero errors. Both boards have 96 DRC warnings. All 1,062 assigned pads retained their identities, with 457 groups falling to 456 and no splits. +5V retains all 19 pads. This is a partial +3V3_VCC_IO route with 16 opens remaining.

![U2 pin 12 and CP3 connection](map.svg)

The right escape at (131.93, 98.94) mm shorted U2 ground. The left escape at (130.38, 98.55) hit LP1 and CP4. A single filled through via at (131.29, 98.55) directly joins U2.12 to CP3.1. The 0.35/0.15 mm class already had 89 instances. Retain filled and capped via review on both sides. The hole center is only 0.0485 mm inside CP3's lower pad edge, so the drilled circle crosses that edge. Verify solderability and mask registration before release.

## Rejected routes

The 0.15 mm In4 route to U1.D10 via the west side of LP1 reduced I/O opens by one but added two SYS and one CPU open for 153 total after refill. Branching to E18 also added three hole clearance errors. Both were discarded. [Protected search](kept) on a 0.025 mm grid in the 125.29–147 by 92.55–112 mm window found no In4 route to either target at 0.15, 0.12 or 0.10 mm with existing CPU and SYS fills locked. Next try an In2 escape from U2 and transfer to In4 beyond the regulator area. Require zero splits and compare rail losses before promotion.

## Engineering evidence

- [Recovered f13b4ca6 factory report](baseline.json) increased pad spacing warnings by four over 65527573. [Current comparison](record.json) shows 875 danger flags unchanged and 860 → 859 warnings. Both uploads passed REA detection and both viewer labels matched with all 34 checks analyzed. The via-within-pad category decreased 57 → 56 despite the added via. Counts alone cannot verify this feature.
- [Scratch package](package.json) matched 13 plotted layers and two drill files. The BOM and CPL are unchanged. Repeated pin and placement screens matched [v288](../feeds-v288/README.md), including its unresolved reviews. No supplier quote or live stock confirmation.
- Same load cases as v288. [SYS](fixpower.json) at 1 A increased 19.256 → 19.294 mV. CPU and DRAM remain at 37.05 and 22.54 mV. [Wi-Fi](ccthree.json) remains at 34.61 mV and [5 V](ccfive.json) at 114.49 mV worst under the assumed 2.15 A case. These are DC estimates only.
- All 79 DDR messages and the 37 decoupling findings are unchanged. [USB0](pair.json), [DQS0](dqs.json) and [selected plane coverage](planes.json) match the prior checkpoint. No timing, thermal, startup or RF signoff.
