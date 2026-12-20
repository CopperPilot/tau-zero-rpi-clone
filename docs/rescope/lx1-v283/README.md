# PMIC LX1 routing · fabrication hold

![Switch routing and SYS plane](map.svg)

Compare f777feb (16bfadef board) with e661e7ce. The [two-node trial](rejected.json) joined both LX pins to their inductors but split SYS and failed one hole clearance. Both that trial and the selected layout showed 161 opens. The additional net breakdown in REA v283 distinguishes them.

[Verification](checks.json) shows U2.18 to LP1.1 joined, 467 → 466 groups across 1,062 pads, no split, 162 → 161 opens, unchanged 126 warnings, clean ERC, zero DRC errors and zero parity findings both saved and refilled. U2.19 to LP2.1 remains open. The 5 V diagonal now turns earlier to clear LX1. The selected route uses two 0.30/0.15 mm through vias in lands, a 0.25 mm escape and a 0.52 mm trunk on In4. No process change. Keep this as experimental copper pending switch-loop and rail review.

## Electrical tradeoffs

[DC screening](metrics.json) uses 85 °C, 20 µm via walls, 1 A per test and 0.070 and 0.045 mm grids. On the finer grid, the 4.897 mm route drops 20.90 mV compared with 28.24 mV for the uniform 0.28 mm trial. The partial 5 V feed with equal draw at three PMIC inputs improves from 25.89 to 24.68 mV. The SYS supply loses 4.20 mm² of [saved fill](fills.json) and worsens from 11.19 to 14.92 mV with equal U1 loads. CPU and DRAM worst drop change by less than 0.001 mV in a separate [0.09 mm check](power.json). This does not model ripple, loop inductance, transient losses or thermal rise.

The [first wider trial](intermediate.json) raised uncovered USB0 DM centerline length from 0.620 to 0.784 mm on each adjacent ground plane. Moving the LP1 via from (129.92, 98.78) to (129.85, 98.735) restored [prior coverage](planes.json). [USB0 copper geometry](pair.json) and all 79 DDR messages are unchanged. Coverage alone cannot establish coupling to the switch node.

## U2 audit

The [AXP313A V1.0 datasheet](https://github.com/YuzukiHD/YuzukiChameleon/blob/45c131bf828dbd401102a70109ff82ea67550f5a/Datasheet/AXP313A_Datasheet_V1.0_cn.pdf) table 4-1 matches all 20 numbered functions in the cached symbol, including IRQ after stripping KiCad overbar markup. [Pin and land record](u2.json) includes the PDF hash. Figure 9-1 shows nominal 0.40 mm pitch, 0.20 mm lead width and 1.65 mm exposed square. The board has 0.40 mm pitch, 0.20 × 0.665 mm lands and a grounded 1.65 mm center pad numbered 21. Package dimensions do not establish stencil or solder-joint compliance. Pin 1 is at (133.91, 99.75), southeast of the package center. Verify that corner against the JLC placement preview for the 90° CPL entry.

Section 8 calls for at least 150 mil (3.81 mm) for DC/DC input and output conductors and shielded feedback. This is not an explicit LX trace specification. Review plane necks, local breakouts and feedback shielding before release. Do not infer compliance from DC loss.

[Scratch fabrication verification](package.json) matched all 13 Gerbers and both drills. The 70-line BOM and 198 placements were byte unchanged. The published package stays frozen. Compare a rebuilt SYS path with local rear-side rerouting for LX2. See [remaining nets](inventory.json).

## LP2 placement screen

A [bounding box screen](placement.json) used KiCad footprint extents excluding text, no other component motion, a 123–140 by 95–107 mm search window and both axis orientations. The nearest front-side center at a 0.20 mm box gap remains 5.99 mm from U2.19. The rear candidate at (130.665, 103.305) reduces center distance to 3.70 mm but is under the Wi-Fi module. The gap is an experiment setting, not factory approval.

[Both rear orientations](lp2.json) produced 162 opens, 14 DRC errors and 126 warnings before rerouting. Pad 1 faced right in near and left in back. PMU_SCK, AP_WAKE_BT and ground copper conflict. Neither is in the candidate. The next test should restore the CPU output and bound switch coupling to the radio before judging a shorter rear route.

## Factory regression

[Matched CopperPilot JLCDFM reports](factory.json) cover all 34 checks on 16bfadef and e661e7ce. Danger rose 863 → 866 (two silk-to-hole and one unlabeled routing). Warnings rose 802 → 806 (two plated-hole-to-trace and three unlabeled routing additions, one fewer via-in-pad). Inspect both new via locations against the plotted legend and actual drill clearances. The aggregate counts do not prove the locations. The intermediate c14d9a1c upload did not return board detection and was excluded. The selected archive was detected as six layers and 30 × 65 mm. This is a routing experiment, not a factory clearance.
