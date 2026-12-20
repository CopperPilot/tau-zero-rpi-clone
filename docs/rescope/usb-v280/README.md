# U2 pin 2 and USB0 · fabrication hold

![Board overlays](bend.svg)

Compared with 947bd52, two attempts to preserve straight USB0 tracks shorted the CPU rail or CP1 ground (7 and 14 DRC errors). A matched 0.345 mm lateral shift on In2 clears the 0.30/0.15 mm through via at (133.8, 99.35) connecting U2.2 to CP1.1. This adds a filled and capped via site on two lands.

[KiCad checks](checks.json) show 169 → 168 opens, 155 warnings, zero DRC errors and zero parity findings both saved and refilled. ERC is clean. All six targeted loads connect to U6.6 and none of 1,062 pad identities lost prior connections. The 79 DDR messages are unchanged.

[REA v280](pair.json) measures an extra 0.285808 mm on each USB0 leg, a 0.104071 mm minimum same-layer track gap (previously 0.104100), eight unchanged USB vias and sampled coupling of 64.6% versus 64.0%. Aggregate length difference remains 4.412 mm. This includes branches and cannot establish receiver skew. [Local ground coverage](planes.json) gives total and uncovered centerline lengths in mm inside X 132.8–134.7, Y 98–100. Neither adjacent plane has an uncovered interval. This does not quantify impedance or return current around antipads.

With 1 A shared equally across three inputs at 85 °C and 20 µm assumed plating, [fine mesh](bend0.055.json) worst drop is 25.62 mV versus [25.55 mV](bend0.09.json) on the coarser mesh. The previous two-load screen used different currents. Twelve 5 V pads remain unreachable. Check the remaining loads and their realistic simultaneous current before thermal validation.

[Scratch package](package.json) matched 13 Gerbers and two drill files. The 70-line BOM and 198 placements are byte unchanged. Published files remain frozen.

[Matched JLCDFM uploads](record.json) completed 34 checks each. Danger flags fell from 865 to 864 in unlabeled routing rows. Warnings rose from 790 to 800, including four trace spacing, two via-in-pad, two plated-hole to trace and two unlabeled routing flags. Counts alone do not localize these findings. Review locations before release. The added via center intersects U2.2 and CP1.1, bringing the inventory to 175 potential sites on 185 lands.

Remaining opens include 17 on +3V3_VCC_IO, 12 on +3V3, nine on +1V8 and eight on +5V. Next trace the input from TYPEC1_VBUS (five opens) to U6 before relying on a powered PMIC.
