# PMIC reference bypass and zone cleanup · fabrication hold

![Reference via and adjacent DRAM supply](compare.svg)

Starting from 3a9d0e4, setting 38 zone island removal modes from 1 to 0 dropped isolated copper warnings from 36 to seven while retaining 163 opens. Adding a 0.30/0.15 mm through via at (132.50, 97.73) through U2.8 and CP12.1 then closed VREF. No signal routes moved. The site needs fill and cap. Review the remaining seven warnings separately as KiCad did not mark those contours as isolated in the saved fill data.

[Saved and refilled verification](checks.json) confirms 162 opens, 126 warnings (80 dangling vias, ten dangling tracks, 29 off-center tracks and seven isolated copper), zero DRC errors, zero parity issues and clean ERC. Across 1,062 pads the group count fell from 468 to 467 without a split. All 12 prior U6 load checks remain connected. [USB0 geometry](pair.json), [In2 centerline coverage](planes.json) and 79 DDR messages remain unchanged. This leaves electrical timing open.

## Supply checks

REA v282 fill-changes compares [saved pours](fills.json), excluding explicitly marked islands. DRAM gained 0.916 mm² and lost 0.022 mm². Each ground plane lost 0.388 mm² and IO supply lost 0.304 mm². Smaller than 0.000001 mm² differences can reflect contour rounding. At an assumed 1 A per rail distributed evenly among U1 and UD1 loads on that net, 85 °C copper and 20 µm plating, the [0.09 mm mesh](power.json) gives DRAM worst drop 24.032 → 22.559 mV. CPU and SYS stayed within 0.001 mV of 28.061 and 11.047 mV. The [0.055 mm mesh](fine.json) gives DRAM 24.185 → 22.711 mV. These are DC screens from inductor output pads only. The switch loops, dynamics, returns and temperature rise remain unverified.

## Supplier evidence

The preceding 4b7f3d7c viewer still had 30 unanalyzed rows. [Comparison](record.json) therefore uses the last completed 191f15f4 upload. CopperPilot JLCDFM analyzed 34 checks on 16bfadef. Danger flags fell 864 → 863 in unnamed routing rows. Warnings fell 803 → 802 with one fewer missing plated hole. Multiple edits separate these uploads, so causality remains uncertain.

The two [missing plated hole warnings](drill.json) pair a 1.50 × 0.60 mm rectangle with a rear D21 rounded rectangle. Likely matches in the Gerber attributes are UW1.38 and UW1.39 above CP5.1 and CP5.2, centers offset 0.041 and 0.032 mm. The top pads are assigned NC. The bottom pads carry SYS and ground. Do not add plated connections. Confirm the viewer locations and the module NC requirements before closing these flags.

[Scratch exports](package.json) matched 13 Gerbers and two drills. The 70-line BOM and 198 placements remain byte unchanged. Published fab files are frozen. Next prioritize U2.18 → LP1.1 and U2.19 → LP2.1, keeping switching copper away from USB0. [Open net inventory](inventory.json) also includes reset, PMIC data, WL_REG_ON and RF_LINE.
