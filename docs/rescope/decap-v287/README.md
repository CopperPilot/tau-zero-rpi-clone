# Supply routing and capacitor feeds · v287

**Fabrication hold.** [Saved and refilled KiCad 10.0.4 checks](checks.json) use the same schematic and 1,062 assigned pads. The six-layer board keeps the same parts, placements, board outline and drill classes. No published manufacturing files changed.

| Draft | Opens | Warnings | ERC / DRC errors | Assigned pad groups |
|---|---:|---:|---:|---:|
| 82376297 baseline | 157 | 97 | 0 / 0 | 462 |
| 439353fd five feeds | 157 | 97 | 0 / 0 | 462 |
| e69bb13e CP26 | 156 | 97 | 0 / 0 | 461 |
| dc1666e2 J1 | 155 | 96 | 0 / 0 | 460 |
| 89f11f15 CD1 clearance | 155 | 96 | 0 / 0 | 460 |

## Capacitor feeds

![Five local feeds before CD1 adjustment](map.svg)

[REA v287](https://github.com/CopperPilot/rea-hardware/pull/153) groups each capacitor by the supply and return paths found by the existing via screen. Five new 0.30/0.15 mm through vias at CD1, CD2, CD6, CD13 and the return of CD3 increase the count with both roles from 17 to 22 of 32. [37 findings remain](fixdec.json), down from 42. CD10, CP5 and C43 lack both roles. Twenty capacitors remain beyond the distance heuristic. Check their intended load before moving them. This is a geometric screen. It does not establish loop inductance or transient behavior.

## Power routes

![In4 alternatives](routes.svg)

[CP26](routes.json) connects to CC7 on In4. The 0.30 mm route (t3) uses 11.95 mm versus 13.59 mm for 0.40 mm (t2). A diagnostic 100 mA load at CP26 gives 16.88 vs 16.54 mV drop from U6.6. This is a test current, not capacitor DC consumption. The [3.3 V screen](three.json) favors t3. Worst drop to UW1 rises from 33.78 to 33.84 mV, versus 34.88 mV on t2. Assume L2.2 supplies 100 mA to U7.12 and 200 mA each to UW1.9 and UW1.22, 0.09 mm mesh.

All three direct J1 routes at 0.30–0.50 mm split SYS even though DRC found no errors. Two detours avoided splitting but [raised SYS drop](jpower.json) from 19.26 to 22.62 or 20.06 mV at 1 A. [Taking the branch earlier](hroutes.json) restored 19.26 mV and gives 5.00 mV to J1 at a 100 mA diagnostic load. This 0.40 mm path is 16.71 mm long. [3.3 V worst drop](hthree.json) stayed at 33.84 mV. Output screens use 1 A per rail equally split among U1 and UD1 loads, 0.09 mm mesh. [CPU, SYS and DRAM](fixpower.json) remain at 37.05, 19.26 and 22.54 mV. Unless stated otherwise, use 85 °C copper and 20 µm plating. The CP26 and J1 probes use 0.065 mm mesh.

[5 V load sweep](sweep.json) on dc1666e2 uses 1 A total at the PMIC, 500 mA at U4, 50 mA at U5 and 200/600/900 mA at U3. The 2.45 A, 85 °C case reaches 150.83 mV at 0.045 mm mesh. [Repeat at 2.15 A](southfive.json) on 89f11f15 gives 114.49 mV to U5. These diagnostics omit detached loads, upstream losses, return drop and transient effects. [Fourteen of 19 supply pads](islands.json) reach U6.6. ED11.5, CC4.1 and the C3.1/DP40.2/DP40.4 group remain detached. The attempted ED11 via at X 126.31 hit TYPEC1 SBU1, RP2 and LINEOUTR. Preserve USB until a joint escape is measured.

DDR retains 79 findings. [Selected In2 USB and DDR centerline coverage](fixplanes.json) is unchanged against the original board. Neither result establishes timing or SI closure. Remaining KiCad warnings comprise 80 dangling vias, ten dangling traces and six isolated copper regions.

## Factory review

[First upload](feeds-report.json) returned no analyzed checks. [The routed board](routed.json) completed 34 checks with 876 danger and 857 warning flags. CopperPilot [captured all seven via-to-pad danger rows](via.json), excluding warnings from that detail request. The new 0.06 mm bottom-side hit at X 157.46, Y 113.10 matches CD1.

![CD1 clearance fix](cd.svg)

Move the via from (157.566,113.100) to (156.526,112.980). Drill-edge clearance to pad 1 becomes 0.2975 mm from 0.0575 mm. The feed distance rises from 0.400 to 0.651 mm, still inside the 0.70 mm screen. [Scratch package](package.json) matched 13 Gerbers and both drills. 741 hits, 70 BOM lines and 198 placements. BOM and placement exports are byte-identical to the prior draft. No assembly approval, price, or stock confirmation is implied.

### Next checkpoint held separately

The [first GPIO feed](southgroups.json) split DP40.1 and C41.1 from 3.3 V. An In2 repair crossed SD signals. A 0.30 mm rear bridge from DP40.1 to a 0.40/0.20 mm via at (170.75,114.10) preserves the group. The [3.3 V diagnostic](souththree.json) rose from 33.84 to 33.95 mV on the earlier dc1666e2 trial. Replaying on 89f11f15 produced 154 opens, 96 warnings, no errors or pad splits both saved and refilled, and a [matching package](replay-package.json). To reproduce, copy hardware to scratch/hardware in an empty workspace, run [add.py](add.py) with REA v287 and refill. This trial still needs its own factory check and current-path review. No GPIO power budget is claimed.

The [CC4 extension](bgroups.json) on In4 broke the main 3.3 V plane. B.Cu conflicted with I2C1_SCL_PI7 and SDC0_DET_N, and In2 with HDMI_HPD and I2C1_SCL_PI7. Rejected all three. Next evaluate a short layer change around the crossing while preserving GPIO and Wi-Fi continuity.

![CC4 extension trial](header.svg)

A subsequent [two-via escape](cc4.py) from the replay crosses on the front between In2 and In4. This reaches [18 of 19 pads](nextislands.json) and leaves only ED11.5 on a separate 5 V island. Run this script once immediately after the add.py trial and refill in the same scratch workspace. KiCad saved and refilled results show 153 opens, 96 warnings, zero errors and no pad splits. [Replot](cc4-package.json) matched. The 79 DDR messages and [selected plane coverage](ccplanes.json) are unchanged. [3.3 V diagnostic](ccthree.json) worsens to 34.61 mV at UW1.9. [5 V diagnostic](ccfive.json) remains 114.49 mV at U5 with no external header load. Hold these two additional routes out of the draft for Wi-Fi rail review and a separate supplier run.

### Factory result on 89f11f15

The [initial response](initial.json) had zero checks analyzed. CopperPilot reloaded the same upload and the [completed retry](factory.json) matched the 89f11f15 label and analyzed all 34 checks. Via-to-pad danger fell from seven to six, via-in-pad warnings from 58 to 56 and solder-mask exposure warnings from 57 to 56. Total 875 danger and 854 warnings. Relative to the 82376297 starting point, danger is unchanged and warnings increased by 12. Supplier classifications may overlap.

[Local correlation](local.json) of the earlier seven bottom danger locations suggests checking CP9.1, C16.2, U4.C1, U5.C1, U5.A1 and CP9.2 next. These are nearest-pad candidates, not a factory disposition. A separate CP9 ground via move from (134.460,100.627) to (134.305,100.627) kept 155 opens, 96 warnings and zero errors after refill. It increases the CP9 return length and still needs a power and supplier comparison.
