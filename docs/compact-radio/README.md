**Superseded by the [H616 review](H616.md). The 15 mm memory package collides with DP40. Keep fabrication on hold.**

# Top-side radio and LPDDR4 routing experiment · 18 December 2026

**Fabrication hold.** The [KiCad probe](../../hardware/) has zero unconnected items on both the saved board and a fresh zone refill. The experimental schematic and board agree on connectivity. Electrical validation, part qualification and routing remain incomplete. Do not generate a BOM or assembly files from it. The current design is in `hardware/`. The archived `fab/` outputs belong to a different revision.

The working design keeps the 65 × 30 mm outline, existing external ports, ten copper layers and first-order HDI process. It trades 5 GHz for a top-side 2.4 GHz radio with Bluetooth and an onboard antenna. All 195 prospective component placements are on top. TP1 is bare underneath. A smaller radio removes the need to mate a cable beside J1. See the [original Zero W comparison](../assembly-stock/README.md) for the different antenna technology.

The [USB-C host controller](USB-HOST.md) connects both CC lines and retains the 0.83 A switch. The current-setting resistor is connected. The protected input reaches U4. The switched output reaches both TYPEC2 contacts. The [spacing report](spacing.json) flags 34 pairs across 160 screened packages. Another 35 need manual classification.

## Critical design gate

[The first placement and power trial](CRITICAL.md) removed seven spacing flags and one missing pad via. The strict gate remains blocked. The preceding KiCad audit below records the earlier revision.

## Full KiCad warning audit · 18 December

Open [the complete KiCad project](../../hardware/). The [earlier hardware directory](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/a1e55ef4dfc4a1b7d664b38bb2c01ec2f909c97d/hardware) reproduced 342 warnings on both passes. The 155 off-center tracks, 137 footprint library differences, 17 dangling vias, 16 silk-to-copper conflicts, 13 close hole pairs and four coincident holes all belong to that two-sided layout. Its files in `fab/` are unchanged. The current source supersedes that layout with the verified top-only checkpoint. These designs have different placements and circuits.

The previous top-only configuration ignored footprint-filter mismatches and set silk clearance to zero. A 0.10 mm project minimum and explicit warning levels revealed four silkscreen issues, nine footprint mismatches and seven four-way junctions. The 0.10 mm minimum is a local review criterion. Every ERC and DRC category is now active. [ERC](checks/tauerc.json), [saved DRC](checks/tausaved.json) and [refilled DRC](checks/taurefill.json) show zero findings, zero exclusions and empty ignored-check lists. Schematic parity passes. Run `python3 tools/check_kicad.py` from the repository root.

![Top silk viewed at matching scale](silk18.png)

The U60 edge moved inward 0.04 mm, clearing two conflicts with CW5. Its nearest gap is now 0.1302 mm. Moving the L4 corner stroke 0.14 mm leaves 0.127 mm between the drawn ink edges at FL1. The board dot beside C5 moved nearer ED11 pin 1, leaving at least 0.22 mm to the nearest land. Matching footprint artwork was updated in the project library.

Seven local symbol variants declare the exact selected footprints for CP26, FB1, L2–L4, LP1–LP3 and DP40. Six wire crossings became staggered T junctions and a zero-length wire at #PWR208 was removed. Exported schematic netlists match by name and pin membership across 327 nets. Compared with the preceding top-only checkpoint, only the front silk changed across 17 Gerbers and three drill files after timestamp normalization. The [regenerated local package](checks/package.json) matches independent saved-board plots. All 195 placements remain on top. No supplier submission or release.

## USB host routing review · 18 December

The [two copper trials](USB-ROUTES.md) remain outside the probe. The second improved skew in both plug orientations and reached 53.1% coupled length, but the longest estimated branch to ED12 rose from 11.86 to 19.07 mm.

The retained probe passed the [package check](checks/package.json) and [live BOM check](checks/live.json). REA [v214](https://github.com/CopperPilot/rea-hardware/pull/79) now directs top-only assembly from the CPL. [v215](https://github.com/CopperPilot/rea-hardware/pull/80) recognizes the TUSB320 as a CC controller. The autonomous PD check is inapplicable here. Supplier approval, functional checks and the routing issues below remain open.

## Historical clean KiCad checkpoint · 18 December

Against the [zero-open checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/67), warnings fall from 99 to zero. [ERC](checks/tauerc.json), [saved DRC](checks/tausaved.json), [refill DRC](checks/taurefill.json) and schematic parity pass in KiCad 10.0.4. No DRC exclusions were added. That checkpoint ignored footprint filter mismatch. The current one checks it. The 327 pad-net groupings are unchanged.

![Mating areas](matview.png)

[REA v213](https://github.com/CopperPilot/rea-hardware/pull/78) puts the five connector exclusion polygons at their installed positions. Correcting the library coordinates alone left the board polygons at the drawing origin. The actual keepouts exposed RE1, RE2 and RP3. Moving those parts and CP11 clears all three. The 200 kΩ RP3 now uses the existing EasyEDA 0201 pattern. C138163 data gives 0.303 × 0.324 mm lands on 0.48 mm centers, within 0.004 mm of this pattern. Restored library pad orientations on C41 and eight protection devices. RP3 to U7 spacing improves from 0.128 to 0.245 mm, CP11 to U6 drops from 0.275 to 0.128 mm, and RE1 and RE2 each sit 0.713 mm from U6. All four are below the 1 mm recommendation. The process is unchanged.

![HDMI launch](tnview.png)

Snapping every endpoint directly caused four clearance errors. Moving selected bends, centering endpoints and removing redundant USB stubs clears 85 warnings. Retuning the existing HDMI features reduces lane 0 and 1 modeled skew from 0.716 and 0.396 ps to below 0.001 ps each. Modeled impedance is 98.1 and 99.0 Ω. DQS2 rises from 0.010 to 0.062 ps, DQS3 falls from 0.297 to 0.244 ps. [Reference changes](centering-gaps.txt) are in mm. The [routing screen](checks/routing.json) still reports 36 errors and 11 warnings. The AM62x screen has 36 findings. Neither establishes H616 timing.

### Manufacturing rehearsal only

The initial rehearsal used the earlier top-only checkpoint. All 17 Gerbers, three Excellon files and job metadata matched an independent saved-board export after stripping generation times. Direct hole checks matched 302 front-to-In1 microvias, 802 plated through holes, 12 plated slots and 10 nonplated holes. The 72 BOM lines contain 71 codes because C106224 spans two patterns. Every placement matches the KiCad position export including side, coordinates and rotation modulo 360°. JLCPCB library orientation and assembly acceptance still require review.

The [18 December stock snapshot](provisional.csv) covers 975 components before attrition. Both sites met nominal quantities. ANT1 has 88 at JLCPCB and nine at LCSC. U60 has 32 at each. First-tier parts total $248.49 across five boards. This excludes setup, boards, assembly, attrition, shipping, tax and any HDI premium. No quote or order. The old $704 estimate used another design.

The restored STEP set includes U7 and U61. Both USB-C models retain the [documented peg alignment correction](../top-only/README.md). REA flags their difference from the download. Recheck mechanical fit, header and plug access, DDR control length spread (20.08 mm against a 15 mm screen), USB1 pair geometry, decoupling and RF before release. The historical routing plan and locked project contract include obsolete radio assumptions. Measurements below are prior experiments.

## HDMI hot-plug at G18

On the [one-open board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/66), audio L occupied the only practical exit. Moving audio to a laser and a through via between the SoC and PMIC interrupts frees its previous site. Matched bends add 0.133 mm on each HDMI clock leg, retaining 0.445 ps modeled skew, 98.3 Ω, 97.9% projected coverage and 100% coupling by the pair proximity screen. PMIC IRQ grows by 0.132 mm. HHPD rises from 27.932 to 65.564 mm and six vias.

![HDMI detect escape](hzview.png)

An In5 route split the DRAM supply. Another trial connected everything but added 2.21 mm of missing reference beneath USB1 D−. The chosen audio path restores that projection at a cost of 57.138 mm total versus 40.839 mm originally, seven vias versus five. Its In3 run at y=93.72 is near the antenna. Check RF and noise performance. [Projected gap changes](hpd-gaps.txt) include 0.47 mm extra on SD D0, 0.49 on CC1, 0.005 on CS1 and 1.48 on IRQ.

Only HHPD newly connects. ERC and parity pass. Both DRC runs have zero opens, zero errors and 99 warnings, including 85 off-center tracks and 14 footprint mismatches. The 1,064 vias use the same four sizes and two spans. The 36 DDR findings, assembly spacing, source validation and fabrication review remain open. Same process and parts, no quote. All evidence below describes historical experiments.

## Header pins 31 and 32

The [L15 checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/65) trapped K4 above ODT0 and L4 between card and DDR routes. Shifting the ODT0 bend keeps 43.716 mm. PWM4 grows by 0.96 mm. Two top lasers feed PWM1 and PI15, each with three additional through transitions. A 0.86 mm top ground connection between ED10 pads 3 and 8 restores continuity to a 1.3 mm² island. Removed a redundant PI15 drill.

![Header escape](qpview.png)

The 13.67 mm PWM1 trial added 4.94 mm of ground gap beneath SPI0 MISO. The 17.93 mm alternative avoids that. The short In8 PI15 trial cut reference under six DDR signals. The selected 41.60 mm detour preserves their projections but needs shortening. [All projected gap changes](header-gaps.txt) are in mm, before and after. SPI1 MOSI loses 3.61 mm of coverage, card clock loses 0.90 mm across two layers and command loses 0.57 mm. Card clock arrival stays at 304.83 ps in the length model. The 36 DDR findings and return risks remain unresolved.

Only GPIO_PI15 and PWM1_PI11 newly connect. Both KiCad passes show one HHPD open, 99 warnings and zero other errors. ERC and parity pass. Same parts and process, no quote.

## DDR calibration at L15

From the [clock checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/64), moving RD5 from (124.98,119.39) to (152.04,96.15) and shifting UART5 TX and the 3.3 V I/O rail allows 12.125 mm of SZQ copper and two through vias. TX grows by 0.342 mm and the rail by 0.319 mm. The In5 path has a 0.030 mm jog to clear the REXT and rail holes. Straightening it failed clearance.

![SZQ copper](szview.png)

The 13.81 and 17.98 mm trials each added 0.331 mm of ground gaps under CS1, DQ16 and DQ22. The shorter of those also added two assembly flags. The selected route leaves the 39 spacing flags and DDR projections unchanged. Gaps under the In6 rail increase from 2.83 to 7.40 mm and VRA2 from 0.64 to 2.01 mm. Check analog sensitivity, power integrity and calibration against H616 requirements. The DDR benchmark still has 36 findings. Only SZQ newly connects. ERC and parity pass. Saved and refilled DRC each report three opens, zero other errors and 99 warnings. Same HDI and parts, no quote.

## PMIC clock at C18

The [data checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/63) left C18 behind the 1.8 V feed. Branching the rail on In1 and shifting CEC and LRADC frees a clock escape to In5 and In2. The transition moved 0.08 mm away from the TYPEC2 hole after a clearance failure. Clock copper grows by 13.38 mm and two through vias. Rail copper grows by 1.66 mm, CEC by 0.079 mm and LRADC by 0.046 mm. Recheck rail impedance and bypass loops before release.

![C18 copper](pkview.png)

A direct In4 route raised the LINEOUTL reference gap from 1.48 to 7.25 mm. The selected path keeps the USB and DDR projections stable but adds projected gaps under TV_OUT (0.47 mm), the In6 rail (0.81 mm), top CEC (0.72 mm), PH4 (0.55 mm), LRADC (0.06 mm), LINEOUTL (0.22 mm) and clock (0.85 mm across F and In2). This geometric screen does not establish return quality. The DDR benchmark still has 36 findings. Only PMU_SCK newly connects. Saved and refilled DRC each show four opens, zero other errors and 99 warnings. ERC and parity pass. Process and parts unchanged, no quote.

## PMIC data at B18

On the [K18 board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/62), USB0 D− crossed the B18 drill. Moving both USB legs, the 1.8 V and Ethernet RX+ vias and PMU IRQ frees a through via to a 4.92 mm bottom connection. The first via placement violated drill clearance. A later DRC pass still had 0.00012 mm² of the USB0 D− projection outside ground. Shifting the bend by 0.020 mm restores full local width coverage with a 0.0554 mm centerline margin. USB2 D− falls to 0.0504 mm locally. These margins are small.

![USB0 and PMU SDA at the H616](pspic.png)

USB0 D− grows 0.153 mm. Modeled differential impedance holds at 89.3 Ω, coupled share at 100% and projected coverage at 94.5%. Gap standard deviation falls from 0.268 to 0.262 mm. Modeled A6/A7 skew improves from 0.81 to 0.25 ps while B6/B7 increases from 13.94 to 15.00 ps. Ethernet RX at J1 shifts from 1.20 to 1.27 ps, 94.3 to 94.4 Ω, with 98% coupling and 95.6% projection. The second USB orientation and local reference margins need review.

Only PMU_SDA changes pad grouping. Clock C18 is still open. Saved and refilled KiCad results agree on 6 → 5 opens, zero other errors and 99 warnings. Clean parity and ERC. 3,703 segments, 1,046 vias, 36 DDR findings and 39 spacing flags. Parts and process unchanged. No quote.

## K18 and HDMI lane 1

The [supply board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/61) left K18 trapped between USB, the analog reference and card data. Forcing a via at (143.645, 100.11) displaced USB3 D+ and blocked VRA2. A site at (143.68, 100.415) keeps USB and card routes intact. It required local changes to LRADC, VRA2, CC1 and ODT0. ODT0 shortens by 0.034 mm with 36 DDR screening findings still open. Projected gaps increase on CC1 from 2.87 to 5.67 mm and on VRA2 from 0.621 to 0.639 mm.

![K18 escape and HDMI tuning before and after](rtpic.png)

A search toward the original RS8 site needed 30.97 mm before completing the land connection. The new route uses 5.192 mm and two through vias. The first northern placement hit the U1 courtyard. Moving the resistor 0.11 mm while retaining the drill position clears KiCad. Widening the In7 tuning bend with angled corners holds HTX1_N at 25.694 mm. The lane 1 model holds at 98.8 Ω, 0.396 ps skew, 100% coupled share and 97.7% projected coverage, with four vias across the pair. These aggregate values do not qualify the local discontinuity.

**Review before release.** RS8 to U1 measures only 0.171 mm against the 1 mm assembly recommendation. Its land is 0.276 mm from the antenna feed. Review placement tolerance, drill registration, coupling and RF performance. Assembly flags rise from 38 to 39. No process or component changes. No quote.

Only REXT changes pad grouping. KiCad reports 7 → 6 opens, zero other errors and 99 warnings saved and refilled. Clean ERC and parity. 3,692 segments and 1,045 vias.

## Two supply capacitors

The [audio board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/60) still needed CS4 and CS8. An earlier 17.64 mm CPU connection on In5 disrupted DDR and HDMI coverage. CS4 now takes the former CS8 area beside CP7. Card detect separates the capacitors, so it moves around CP7 and grows by 0.254 mm. A 0.18 mm supply trace required 10.29 mm of local card detect routing. Using 0.12 mm on the 2.51 mm top branch brings that detour down to 6.69 mm. Card clock and data stay fixed.

![CPU branch and card detect](c4pic.png)

Moving CS4 farther south to meet the 1 mm spacing recommendation overlapped the header courtyard. Its 0.679 mm gap to U1 adds one flag. CS8 moves next to CW4. Its ground drill is offset by 0.075 mm to clear the SYS rail. Shifting BT enable by the radio adds 0.203 mm and frees the second DXLDO drill.

![CS8 alongside the PMIC and radio](dxpic.png)

The 0.16 mm In8 experiment gave 13.21 mm total for DXLDO and 4.15 mm of projected UART0 RX gaps. The 0.12 mm internal route gives 11.66 mm including the 0.09 mm top link, 1.13 mm of UART0 RX gaps and 1.12 mm of SPI clock gaps, up from 0.63 mm. Assess bypass inductance and the reference cuts before release. No DDR or HDMI projection loss.

Only the CPU rail and DXLDO change pad grouping. Saved and refilled KiCad agree on 9 → 7 opens, zero other errors and 99 warnings. Clean ERC and parity. 3,672 segments, 1,043 vias, 36 DDR findings and 38 assembly flags. Same parts and process. No quote.

## G20 and G21 escape

The [video board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/59) left right audio and HDMI control data competing for one drill site. Even with PMU IRQ and VRA1 lifted, the sampled sites spanned just 0.347 mm. A 0.17 mm shift of AC_VRA1 on In4 and local edits on In3 and In7 separate the new drills by 0.430 mm. PMU IRQ gains 0.219 mm, VRA1 loses 0.033 mm and AC_VRA1 length holds.

![Separate audio and control escapes](iqview.png)

Routing audio first took 37.38 mm for that branch and raised the projected CC1 gap to 8.00 mm. HSDA first took 24.25 mm for audio. Adding 0.50 mm to the northern antenna exclusion cost HSDA 0.47 mm and brought the CC1 gap to 2.87 mm from 2.40 mm initially. Straightening the audio trace between CC2 and VBUS broke clearance. Two small bends remain. Total HSDA is 49.755 mm and LINEOUTR is 36.69 mm. The two analog reference traces now overlap in projection and VRA1 projected gaps rise from 1.58 to 3.60 mm. Check coupling and audio noise before release.

Only HSDA and LINEOUTR change pad grouping. The high-speed pairs stay fixed. Saved and refilled KiCad results agree at 11 → 9 opens with zero other errors and 99 warnings. Clean ERC and parity. 3,658 segments, 1,041 vias, 36 DDR findings and 37 assembly flags. Same process and parts. No supplier quote.

## Composite video to J1

The [PI16 board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/58) had J1.20 connected to ED18 but U1.J21 was isolated. The 1.8 V bend crossed a possible drill site between USB vias. Moving that bend on In2 preserves its 0.12 mm width and 3.27 mm length while freeing a through via. The projected 1.8 V gap drops from 2.238 to 2.216 mm. USB traces stay fixed.

![1.8 V rail and composite video exit](tvview.png)

The 43.39 mm trial joined the connector directly, leaving ED18 on a branch. The 46.637 mm route goes through ED18 on the way to J1. Removing two short jogs failed ground clearance. TV_OUT has five vias and 5.06 mm of cumulative adjacent pour gaps across four layers. Analog performance and video impedance are open questions. Other signal projections hold.

Only TV_OUT changes pad grouping. KiCad reports 12 → 11 opens, zero other errors and 99 warnings saved and refilled. ERC and parity clean. 3,605 segments, 1,035 vias, 36 DDR findings and 37 spacing flags. No placement, cost basis or process change. No supplier quote.

## GPIO PI16 to header pin 37

On the [C17 probe](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/57), SD D0 on In3 and I²C2 SDA on In1 occupied the same potential drill site. Sliding both bends together hit DQ15 or the card command and D3. Routing the two bends independently around (144.36, 107.90) freed the site without moving DDR. SDA grows from 12.685 to 12.954 mm. D0 remains 59.133 mm total and 46.465 mm on the measured card path, with 295.90 ps modeled delay. All six card path estimates and critical projected coverage hold.

![PI16, SD D0 and I²C2 SDA on separate layers](pi16view.png)

The first 35.26 mm PI16 path increased the projected gap under card D0 by 0.47 mm. A 39.86 mm path restored D0 coverage but left 5.21 mm uncovered on the 32 kHz clock. Protecting both costs another 0.22 mm and holds the clock gap at 0.55 mm. The 40.086 mm trial uses two through vias and cuts 27.75 mm into In4. Projected gaps on PI0 rise from 5.04 to 7.15 mm and on 3V3 from 2.12 to 4.11 mm. Return paths and tight drill clearances still require review.

Only PI16 changes pad grouping. KiCad reports 13 → 12 opens, zero other errors and 99 warnings saved and refilled. ERC and parity clean. 3,580 segments, 1,032 vias, 36 DDR findings and 37 spacing flags. Same parts and process. No quote.

## Audio reference connectivity trial

The [CEC board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/56) left U1.C17 behind USB2, GPIO PH4 and the I/O rail. Two CS11 orientations near the PMIC at (131.49, 104.42) failed to route. The first northern trial missed drill clearance by 0.003 mm. Bringing the laser 0.005 mm closer to C17 leaves just 0.002 mm above the 0.20 mm rule. This needs fabrication review.

![C17 route and USB2 pair](acview.png)

CS11 is at (145.26, 94.23). Only AC_VRA1 changes pad grouping. **Connectivity trial only.** Four through vias and a laser connect this 1 µF capacitor over 23.69 mm. The shorter 23.42 mm variant used In2 near the USB corridor. The chosen trial keeps that segment on In3. Rework the long bypass path before release. Neither capacitance at bias nor analog noise is verified.

The local projected USB0 and USB2 trace widths remain over ground. USB2 D+ still has 0.0536 mm centerline margin. Projected gaps increase from 1.12 to 3.27 mm on I2C1 SCL In2 and 2.43 to 3.87 mm on UART5 RX top. ERC and parity are clean. Saved and refilled KiCad checks report 14 → 13 opens, zero other errors and 99 warnings. There are 3,551 tracks, 1,030 vias, 36 DDR findings and 37 spacing flags. No parts or process change. No quote.

## HDMI CEC

On the [recovery board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/55) a connection to RH6 in place took 66.09 mm of HCEC. Moving RH6 near ED12 brought this to 19.56 mm but increased the projected gap under CC1 from 2.11 to 13.75 mm. Protecting CC1 and routing through In3 adds 1.50 mm to HCEC and preserves CC1 coverage. The connector branch shrinks from 54.69 to 31.55 mm. A second site near the antenna required another via and cut the reference along the antenna boundary.

![CEC route and resistor move](hcecview.png)

RH6 sits at the 0.30 mm board edge clearance limit. ED12 moves 0.040 mm, L2 moves 0.025 mm and the nearby 3V3 bend shifts 0.050 mm to clear both lands. RH6 to ED12 improves from 0.1705 to 0.2105 mm. Review the tight L2 to ED12 gap of 0.10 mm separately as L2 is outside the assembly screen. Signal tracks on USB and DDR hold. In3 projected gaps on +5V rise from 1.89 to 7.58 mm. This requires power and return review.

KiCad reports 15 → 14 opens with zero other errors saved and refilled. ERC and parity are clean. Warnings rise from 97 to 99 with two more off-center tracks. There are 3,515 segments, 1,025 vias, 36 DDR findings and 37 assembly flags. Parts and process unchanged. No supplier quote.

## Recovery input

The [reset board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/54) left U1.B17 trapped between the I/O rail and GPIO PH4. Centering a laser drill on B17 broke the hole clearance to the rail. Shifting PH4 by 0.092 mm then conflicted with a ground drill. Moving that drill by 0.041 mm and placing the B17 laser 0.084 mm off center connects FEL to TP1 and RS9. PH4 remains 34.40 mm. Verify via-in-pad registration with the fabricator. The green and yellow routes cross on different layers.

![B17, PH4 and the two fixed USB pairs](felview.png)

An early trial moved USB2 by 0.10 mm. The retained board keeps both pairs fixed. The entire projected 0.09 mm width of both USB pairs stays over ground in the local 137.6–139.6 by 99–101 mm window. The minimum USB2 D+ centerline distance from the ground boundary remains 0.0536 mm. This small margin requires review.

FEL grows from 9.47 to 40.26 mm including the test branch. Its new route cuts ground on In1, In4 and In8. Projected gaps increase for PI3 from 1.33 to 3.34 mm and PC5 on In3 from 0.57 to 2.22 mm. Critical pair and DDR projections hold. KiCad reports 16 → 15 opens, 97 warnings and zero other errors saved and refilled. ERC and parity are clean. There are 3,510 segments, 1,022 vias, 36 DDR findings and 37 assembly flags. No placement, parts or process change. No quote.

## Reset and I2C1

[Previous probe](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/53) → this board. Early searches sent both I2C1 signals through (140.53, 109.76) mm on In2. Routing SDA to its existing via at (159.03, 116.30) first and taking SCL to RC4 from the north separates the exits. A16 now reaches reset. The resulting copper lengths including branches are 37.54 mm for reset, 48.05 mm for SDA and 80.74 mm for SCL. Each uses one new laser escape. Verify loading, edge rates and coupling near the antenna.

![Reset and I2C1 copper before and after](rppic.png)

The initial In6 clock path projected 27.40 mm outside adjacent pours. Ground tied to the TYPEC2 and HDMI1 shield contacts on In5, on either side of the antenna reserve, reduces that to 0.98 mm. The alternate 46.15 mm clock branch cut 13.83 mm across In4 and increased the projected gap on TYPEC1_CC1 to 9.30 mm. The retained 52.87 mm branch preserves CC1 coverage. Pin 8 coverage still degrades from 0.62 to 5.35 mm of gaps and GPIO PI0 from 1.43 to 5.04 mm. The clock changes references. These projections do not verify continuity. No change to projected DDR, USB data or HDMI pair coverage.

KiCad confirms 19 → 16 opens, zero other errors and 97 warnings on disk and after refill. ERC and parity are clean. The probe has 3,485 segments and 1,017 vias. The same 36 DDR findings and 37 assembly flags remain. No change to placement, BOM or process. No quote.

## PMIC pull-ups, DRAM feed and I2C2

From [the RTC probe](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/52), adding the PMIC bus vias isolated both LP3 drills on a 0.98 mm² DRAM island. Moving both within the same pad permits a 2.34 mm shorter 5 V feed at the existing 0.60 mm width. The In5 DRAM pour is again one polygon at 1,231.26 mm². Its current distribution still needs checking.

![In5 supply copper before and after fixing LP3](lppic.png)

A local PMU_IRQ_N adjustment makes room for SDA. RP7 reaches U2.5 in 47.03 mm on In7. RP5 reaches U2.6 in 37.09 mm including 9.20 mm on In4. The first SCK route used over 27 mm on In4. Penalizing distance on reference layers reduced the cut at the expense of three extra through vias. U1.B18 and U1.C18 stay open. Check rise time and capacitive loading.

![PMIC bus and pin 27 before and after](pview.png)

I2C2 SDA reaches pin 27 in 12.69 mm. A signal microvia uses the existing F to In1 span. The first 1.96 mm on In1 reaches a through via and the remaining 10.73 mm runs on In4. These cuts in ground require review. In4 remains a single filled polygon, shrinking from 1,548.33 to 1,540.45 mm². GPIO PI4's projected gap grows from 1.33 to 5.24 mm, TYPEC1_CC1 from 1.24 to 2.11 mm, SPI1 MOSI from 1.89 to 2.35 mm and PWM4 from 0.28 to 0.69 mm. Projected DDR, USB data, SD and HDMI pair coverage stays unchanged. This check cannot validate return currents.

KiCad reports 22 → 19 opens, 97 warnings and zero other errors saved and refilled. ERC and parity are clean. There are 3,416 track segments and 1,003 vias on two drill spans. DDR screening retains 36 findings. No placement, parts or process change. No quote.

## RTC supply and recovery probe

The [PC9 board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/51) put 5 V below U2.7. A 2.62 mm detour at the original 0.60 mm width admits an RTC via. CP11 now connects in 6.47 mm on In2 and top. RP6 at the header was blocked by the I/O supply. A placement by the radio added a spacing flag. The selected site near J1 connects through 25.16 mm on In6 and top without that extra flag. Review the long branch, regulator stability and capacitor DC bias. CP11 to U6 measures 0.275 mm against a 1 mm recommendation, bringing the total to 37 flagged pairs.

TP1 moved from (134.88,112.50) to (142.28,112.60) mm on the underside, outside the two header rows. It remains bare copper. RS9 reaches it in 9.47 mm. Check access after header installation. FEL still needs U1.B17. Other trial sites between header pins shortened this path to 3.39 mm but compromised probe access.

![RTC rail and recovery test pad before and after](pmview.png)

Saved and freshly filled checks give 25 → 22 opens, zero other errors, 97 warnings, clean parity and clean ERC. There are 3,362 segments, 994 vias and two drill spans. Adjacent pour gaps increase from 2.52 to 4.11 mm on the I/O supply. RTC adds 3.71 mm and FEL adds 1.05 mm. No change to projected DDR or pair coverage. DDR screening still reports 36 findings. No BOM or process change. No quote.

Two rejected In1 trials illustrate the return path constraint. A laser escape on I2C1 SCL added coverage gaps to DDR DQ26, DQ27 and ODT0. I2C2 SDA reached pin 27 in 8.83 mm but increased the uncovered length on ODT0 from 1.10 to 1.43 mm and on SDC0_CLK from 0.65 to 1.12 mm. Both are excluded.

## PC9 escape and UART detour

The [header checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/50) has UART5 RX in the PC9 escape. Moving UART5 RX gives U1.F1 an 18.80 mm connection to R42 with two through vias. Keeping the first UART via blocked restoration. Releasing GPIO PI1 as well proposed 29.33 mm for UART but failed to restore PI1, so that trial was discarded. Lowering the transition penalty saved about 1.2 mm at the cost of another via.

![PC9 and the longer UART path](pc9draw.png)

The retained probe has a significant detour. UART5 RX grows from 30.79 to 65.91 mm and three to five vias. Review crosstalk, return paths and edge rates before release. The projected gaps grow from 1.95 to 3.82 mm. PC9 adds 0.83 mm. Other net projections stay unchanged. The board has 3,329 segments and 989 vias. The minimum different-net hole gaps are 0.250 mm between mechanical vias and 0.275 mm for pairs including laser vias. These checks do not certify DFM.

Both KiCad runs give 26 → 25 opens, 97 warnings and zero other errors. ERC and parity are clean. DDR screening retains 36 findings. No change to components, placement, drill sizes or stack. No supplier quote.

## Header pull-up and TV protection

From the [SPI checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/49), two branches close. Both nets still need processor escapes. Moving the 0.12 mm bottom 5 V trace locally by 0.13 mm permits a drill at RC5. The pull-up to pin 3 uses 15.30 mm and three vias. Shifting the middle via 0.045 mm restored the original SD command projection after the first trial added a 0.063 mm gap.

![RC5 and header pin 3](i2pic.png)

ED18 was beside the far mounting hole. Positions south of J1 conflicted with H3. Moving the diode below RP2 and shifting the local TYPEC1_CC2 branch by 0.10 mm clears the lands. ED18 reaches J1.20 in 4.30 mm through two vias. Verify ESD performance and ground return. U1.J21 and U1.E6 remain open.

![TV diode and CC2 before and after](eview.png)

KiCad saved and refilled results give 28 → 26 opens, 97 warnings, zero other errors and clean parity. ERC is clean. The probe has 3,295 track segments and 985 vias. Added projected gaps are 0.83 mm for TV and 2.66 mm for SDA. Other projections are unchanged. All 36 DDR findings remain. Parts and HDI are unchanged. No supplier quote.

[REA v212](https://github.com/CopperPilot/rea-hardware/pull/77) now recognizes U7's X2QFN package. Both boards have 160 classified parts and 36 flagged pairs. The previous screen missed the 0.1275, 0.150 and 0.159 mm gaps to RP3, CU7 and RP4. [JLCPCB recommends 1 mm](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) for these pairs. ED18 is still unclassified. The spacing report is a partial screen.

## Two SPI1 chip selects

[CP12 checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/48) → this probe. The escape to header pin 26 was blocked. For each 0.01 mm grid trial, release one net, search for CS1 and try restoring the displaced connection. The initial 9 mm margin failed to restore CS0, clock or MISO. A wider 15 mm search proposed paths of 52.92, 54.73 and 56.94 mm respectively. Those alternatives were discarded before board verification.

![Before and after the coordinated GPIO PI2 and CS1 reroute](hrpic.png)

Releasing GPIO PI2 connects both signals within the smaller window. U1.A12 to DP40.26 takes 34.89 mm and three vias. PI2 grows from 17.35 to 38.75 mm and two to four vias. The projected length outside adjacent pours is 6.60 mm for CS1 and grows from 1.33 to 3.01 mm for PI2. Review these detours before signoff. Clock, data, CS0 and differential routes are unchanged.

KiCad reports 29 → 28 opens, 97 warnings and zero other errors both saved and refilled. ERC and parity are clean. The probe has 3,278 track segments and 980 vias. The 36 DDR findings remain. No placement, parts or fabrication process change. No quote.

## Power controller GPO

The [previous location](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/47) put CP12 above the Ethernet transmit pair. A through via there would hit both traces. The first move overlapped C5's courtyard. Moving too far west overlapped ED11. Centering CP12 at (128.54, 98.12) mm with pad 1 north clears KiCad's courtyards and connects U2.8 with 5.08 mm of 0.09 mm copper. Two added through vias take the total to 975. The ground microvia follows pad 2.

![Top view of CP12 and Ethernet before and after](mpview.png)

Both saved and refilled results give 30 → 29 opens, zero other errors and 97 warnings. ERC and schematic parity are clean. Projected adjacent pour gaps change only for GPO, adding 0.28 mm on top and 1.21 mm on In6. No critical pair moved. There are still 36 DDR findings and 33 flagged assembly pairs. CP12 is absent from that list. Recheck the tight fit during supplier review. No BOM or HDI change. No quote.

## System supply capacitors

[PC5 checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/46) → this probe. CP4's via collided with LINEOUTR. A local audio detour on In6 clears it. The processor audio endpoint remains open. Three new through vias and 0.22 mm branches on In5 reach CP4, CS6 and CP5. CP5 goes around the CPU pour because the short approach split that pour. Tracks rise from 3,208 to 3,234 and vias from 970 to 973. The long connections need power integrity review.

![Before and after system rail routing](syview.png)

KiCad saved and refilled checks give 33 → 30 opens, 97 warnings and zero other errors. ERC and schematic parity are clean. Projected adjacent pour gaps for AP_WAKE_BT grow from 1.63 to 5.69 mm and GPIO_PI2 from 0.80 to 4.08 mm. DDR and HDMI projected gaps stay unchanged. The DDR benchmark still reports 36 findings. This screen does not verify impedance or return current. No placement, BOM or process change. No quote.

### Rejected CPU branch

A 17.64 mm In5 branch to CS4 reduced opens to 29 but increased projected gaps for DDR_CA3 from 0.83 to 6.88 mm, DQ22 from 0.55 to 4.46 mm and each HDMI clock leg by 0.52 mm. Four alternative destinations on signal layers at 0.15 mm were blocked. CS4 stays open in the probe.

![Rejected CPU trace in yellow](cpureject.png)

## PC5 pull-down and expansion routing

The [indicator checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/45) left U1.D3 isolated. Moving PC16 out of the escape connects R19 in 19.06 mm. PC16 grows from 26.26 to 29.54 mm. An independent PH10 reroute cuts 41.58 to 24.02 mm. Letting PC15 yield instead took 19.63 mm for PC5 and added 3.99 mm to PC15. Yielding only PH10 or BT_ENABLE took 34.31 or 36.55 mm for PC5.

![Before and after with highlighted PC5, PC16 and PH10 copper](vpic.png)

KiCad reports 34 → 33 opens, zero other errors and 97 warnings saved and refilled. ERC and parity are clean. Tracks rise from 3,189 to 3,208 and vias from 963 to 970. The projected length outside adjacent pours rises from 0.62 to 1.90 mm for PC16 and 0.67 to 1.74 mm for PH10. PC5 adds 1.42 mm. This geometric screen cannot establish return continuity. DDR, USB and HDMI pairs retain their geometry. All 36 DDR findings remain. Placement, parts and HDI process are unchanged. No supplier quote.

## Indicator placement and status signal

At [the regulator checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/44), R4 was more than 30 mm from D1 and the status input at U1.G3 was blocked by GPIO_PI2. Using the two positions vacated by the feedback divider moved the power indicator from the USB edge to the expansion header edge. D1 and R4 now join with 0.575 mm on top. D2 stays beside the card slot. Confirm sight lines with the intended case and an installed header.

![Power and status LEDs](ledpair.png)

Moving GPIO_PI2 and HDMI_SCL locally on In6 allowed a 25.03 mm status connection to R7. GPIO_PI2 holds length. HDMI_SCL grows by 0.41 mm with 0.02 mm more projected reference gap. The status trace has about 1.97 mm of projected gaps. No differential geometry or placement of ports changed. Tracks rise from 3,164 to 3,189 and vias from 958 to 963. Existing spans and parts are unchanged.

KiCad saved and refilled checks have 34 opens, no errors, 97 warnings and clean parity. ERC is clean. The assembly screen still flags 33 pairs and DDR screening still has 36 findings. Fabrication remains on hold.

## Buck feedback and USB enable

From [the card checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/43), the R40 and R41 feedback divider sat past the header. Placing it to the east of U3 violated courtyards. Using In1 on the west side cut the reference under DDR including DQS3. Moving R44 to Q2 instead freed a top path for the 3.3 V sense trace from L2 and 5.60 mm of feedback copper. USB enable falls from 15.32 to 6.71 mm. The old 3.3 V via at R40 became redundant and was removed while preserving its bottom connection. Check regulator stability, noise near L2 and load response on hardware.

![R40, R41 and R44 before and after](fbpic2.png)

The three added assembly flags bring the total to 33. R40 and R41 have 0.296 mm land spacing to U1 and R44 has 0.411 mm against a 1 mm screening recommendation. U7 remains unclassified. These need JLCPCB review. No process or BOM change. No new projected gaps under critical routes. Tracks rise from 3,161 to 3,164 and vias fall from 959 to 958. Both checks have 36 opens and 97 warnings, zero errors, clean parity and ERC. DDR screening retains 36 findings. Fabrication remains on hold.

## Card command

The [HDMI checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/42) left U1.K3, ED10.2, RC1.2 and TF1.3 disconnected. A 39.41 mm solution cut the In1 reference below DDR_ODT0 and DDR_DQ2 and added 4.74 mm of projected gap below SPI1_MOSI. A signal-layer detour took 77.34 mm. Reordering the I²C clocks on In6 and In7, moving the existing D3 via by 0.08 mm and using an F to In1 laser at ED10 reduced the command copper to 48.54 mm. The selected route preserves projected coverage under DDR and adds 0.55 mm of gap under SPI1_MOSI and 0.81 mm under card detect.

![Short and selected command routes](sdcpic.png)

Estimated arrival at TF1 is 334.74 ps versus 304.83 ps for the clock. D3 shifts from 294.26 to 292.41 ps. Data spread holds at 91.81 ps. The board model excludes package timing. Validate command loading, branch reflections, setup and hold before release. DDR screening still has 36 findings.

Saved and refilled KiCad checks have 38 opens, zero errors and 97 warnings. ERC and parity are clean. Tracks rise from 3,110 to 3,161 and vias from 952 to 959 with unchanged spans and diameters. No placement or BOM change. Fabrication remains on hold.

## HDMI control and peripheral branches

The [SPI checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/41) had 52 opens. HSCL initially crossed a TYPEC2 locating hole. Adding hole clearance to the route search and moving a 14.64 mm In6 segment to In2 cut its projected gap from 14.64 to 0.55 mm for 0.09 mm extra copper. The entire 47.40 mm HSCL net now connects. HSDA, HHPD, I2C1_SCL_PI7 and LINEOUTR each gained one branch but all four still need U1. Reset now joins RS1, CS3 and RS7. A separate attempt to reach U1.A16 crossed LINEOUTR and opened 0.40 mm under RF_LINE and gaps under USB0 and USB2. Discarded.

![Clock and partial branches](s3pic.png)

An intermediate checkpoint had 44 opens. Joining HDMI1.14, ED7.4, D17.1 and RH6.2 closed three more. HDMI_CEC uses four through vias and 54.69 mm with about 1.67 mm of projected gaps. HCEC on the other side of RH6 is still open. The long paths need electrical review including bus loading and ESD performance.

![CEC connection on the connector side of RH6](cecpic.png)

Both KiCad checks report 41 opens, no errors and 97 warnings. Schematic ERC and parity are clean. Tracks rise from 3,009 to 3,110 and vias from 933 to 952, using the existing process. Existing differential geometry is unchanged, with no new projected gaps under those pairs. DDR screening retains 36 findings. No placement or BOM changes. Fabrication remains on hold.

## Radio power, card protection and SPI chip select

Starting at [the PWM checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/40), widening the search margin from 4 to 9 mm admitted a route from U1.B14 to DP40.24. SPI1_CS0_N uses 32.63 mm and five vias with 4.03 mm of projected reference gaps. SPI1_CS1_N still needs the same corridor. Neither order closed both.

The three remaining 3.3 V opens were U60.F7, CS15 and ED10. A centred F7 drill conflicts with 1.8 V. An offset through via reaches In7 with an adjusted Wi-Fi enable trace on In2. WL_REG_ON changes by under 0.001 mm with 0.11 mm more projected reference gap. CS15 connects on top. Validate supply droop and via filling under U60 before release.

![F7 escape and enable trace](radpic.png)

ED10 protects the supply near the card signals. A 20.63 mm detour ran past the DDR field. A shorter In1 trial cut reference coverage under PWM4 and PH4. A two-layer alternative put a via 0.145 mm from the header hole, below the 0.20 mm requirement. Connecting directly to that same plated 3.3 V pad instead needs 3.53 mm of 0.12 mm top copper. GPIO_PH4 takes one additional transition and gains 0.003 mm. Transient performance is untested.

![ED10 route alternatives](edpic.png)

KiCad saved and refilled checks have 52 opens and 97 warnings each, zero errors, clean parity and clean ERC. Tracks increase from 2,971 to 3,009 and vias from 926 to 933. No new drill spans or changes to component placement or pricing. Critical pairs retain geometry and projected coverage. DDR screening still has 36 findings. Fabrication remains on hold.

## PWM routes and PC6

The [power button checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/39) had 60 opens. The first search found legal layer transitions and then joined the transitions on each layer. Its PWM3 route wandered across the top side. Including trace length and bend costs during transition selection shortened PWM3 from 40.71 to 32.21 mm with five vias. PWM4 changed from 17.32 to 17.31 mm with two vias. Both connect to DP40. Independently routing GPIO_PI16 crossed both routes and conflicted at a via. That trial was discarded.

![Two solutions for the expansion header and local R20](pwpic.png)

R20 at the north edge would need a 51.17 mm PC6 route in one search. Moving it beside C43 instead let PC6 reach the pull-up with 3.00 mm on top and no new via. Its supply reaches the existing C43 via. Initial positions failed clearance to SPI0_MISO or C43. The selected placement retains 30 spacing flags and adds none at R20. No change to parts, placement side, interfaces or drilling process.

Tracks rise from 2,919 to 2,971 and vias from 919 to 926. Projected uncovered lengths total 3.54 mm for PWM3 and 2.16 mm for PWM4. The new 3.3 V branch adds 0.28 mm of projected gap. Existing pair geometry and projected coverage hold. DDR screening still has 36 findings. Both saved and refilled probes have 56 opens, zero errors, clean parity and 98 warnings. ERC is clean. Fabrication remains on hold.

## PMIC power button

From [the capacitor checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/38), U2.14 was trapped between RF copper and adjacent pads, above the Ethernet TX pair. The first via had only 0.166 mm hole clearance to pin 15. Moving it and bending both bottom traces together freed the In7 path to ED17. CP13 and CP14 join on top. All five PWRON pads including J1.18 now connect.

![Projected geometry at pin 14 across the top, In7 and bottom](poweron.png)

TX gained about 0.27 mm per leg. Median gap stays 0.155 mm at 0.095 mm width. Modeled differential impedance holds at 99.9 Ω and coupled share stays 100%. Projected coverage rises from 95.6 to 95.7%. Estimated skew at J1 goes from 0.27 to 0.28 ps. The approximately 53.8 ps ED16 branch asymmetry remains unresolved. These are geometric screens. The switch signal adds about 2.25 mm of projected gaps across four layers. Tracks rise from 2,894 to 2,919 and vias from 915 to 919 on existing spans. No placement or BOM change.

KiCad saved and refilled reports have 60 opens, zero errors and 98 warnings each. ERC and schematic parity are clean. Fabrication remains on hold.

## CPU and system supply capacitors

The [host power checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/37) left four opens on each 0.9 V supply. CP7 reversed in place with a small shift, CP8 and CS5 moved south of U1, and CS7 moved beside LP1. Earlier positions for CP8, CS4 and CP5 overlapped the header or neighbouring courtyards. Moving GPIO_PI2 on In6 and GPIO_PC12 on In3 freed drill sites without adding signal transitions. The three new CPU vias use the existing 0.25/0.15 mm through geometry. CS7 uses a 1.15 mm top connection.

![CPU vias and GPIO detours](corepic.png)

Both saved and freshly filled KiCad checks give 64 opens, zero errors, 98 warnings and clean schematic parity. ERC is clean. CS4 on CPU and CP4, CP5 and CS6 on SYS remain disconnected. Tracks rose from 2,886 to 2,894 and vias from 912 to 915. DDR screening still has 36 findings. Critical pair geometry is unchanged. Projected uncovered SPI1_MISO length on In6 rose from 1.77 to 2.94 mm. The CPU bottom branch has 0.57 mm uncovered and the system top gap grew by 0.85 mm. These geometry checks do not establish return current or decoupling performance. CS5 adds a spacing flag by U1. The board needs assembly review and power integrity validation. Parts and fabrication process are unchanged.

## USB host power and microSD

[The HDMI checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/36) left the USB1_VBUS switch output, both connector contacts, ED12, CP27 and R49 isolated. All six share one group. No other pad grouping changed. The board has 2,886 tracks and 912 vias. Both KiCad runs have 68 opens, 98 warnings, no other errors and clean parity. ERC passes. DDR still fails with 36 findings.

![Host power with one or two SD traces rerouted](usbpic.png)

Freeing UART5 and SD D1/D2 did not open a path. Moving SD D0 alone let the 0.22 mm feed loop south under the SoC. Moving both D0 and D3 shortened switched copper from 53.70 to 44.10 mm including branches. The first D3 trial clipped the HDMI mounting hole clearance and was discarded. D0 total copper rises from 58.14 mm to 59.13 mm relative to PR 36. D3 rises from 51.99 to 57.20 mm. Neither gains a via. The modeled card arrivals change from 289.01 to 295.90 ps for D0 and 247.33 to 294.26 ps for D3. D1 and D2 bound the spread at 91.81 ps throughout. These are board path estimates without package, setup or hold analysis. The clock model begins at RS4, so it cannot validate clock alignment.

D3 gains 0.34 mm of projected reference gap across its two inner layers. D0 gains 0.62 mm on In2. USB data, HDMI and DDR clock and strobe skew estimates hold. CP27 and R49 move from the west edge toward the connector. The first sites hit RF_LINE and USB1_DM. The last CP27 via move widens the minimum gap between switched top copper including via lands and RF_LINE traces from 0.204 to 0.444 mm. Check RF coupling, output capacitance, attach, discharge, loaded voltage and temperature. No change to the BOM, nominal host limit or fabrication process.

## HDMI switch output

![HDMI 5 V before and after with the existing TMDS traces](hdimage.png)

[PR 35](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/35) left seven HDMI_5V pads isolated. The first route passed only 0.098 mm from an HDMI mounting hole against the 0.20 mm rule. Adding the hole clearance to the search and testing transitions from U5 gave a 36.64 mm path to HDMI1 pin 18. The alternative through RH4 took 48.19 mm just to reach RH4. The supply corners the memory package on In3 and In7. The short CC8 and RH2 branches use the existing 0.09 mm minimum. A 0.31 mm increase in main 5 V copper clears the CC8 drill.

HDMI_5V now shares one group across 67.90 mm of copper. Only this net changed pad grouping. No other net lost projected reference coverage. Modeled HDMI skew and the 36 DDR findings are unchanged. The board has 2,838 segments and 905 vias. The seven new drills use the existing through geometry. Saved and refilled checks give 73 opens, zero other errors and 98 warnings. ERC and parity are clean. Check the voltage at the connector under load and qualify decoupling placement. No changes to parts or fabrication process.

## Protected 5 V supply

![Protected main supply before and after](fivepic.png)

All 19 +5V pads now share a KiCad group. No other pad grouping changed from [PR 34](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/34). This closes eleven opens, leaving 79 on the board. HDMI_5V and USB1_VBUS were separate open switch outputs at this checkpoint. ERC and parity pass. Both DRC runs have 98 warnings and zero other errors. The DDR benchmark still fails with 36 findings.

![Rejected split in the In5 reference and replacement path](kpic.png)

A 0.45 mm route on In5 connected the switch inputs and U3 in two vias. It also increased the projected gaps under USB3 DM from 1.44 to 8.32 mm and under DDR_DQ16 from 0.55 to 3.39 mm. A search limited to one additional transition could not avoid the split. Linking reachable regions across multiple layers allowed a 0.32 mm feed through In6, In3, In2 and the bottom. The switch branch to U5 uses 0.20 mm copper. This first replacement also gave 88 opens with seven added vias. No other net lost projected reference coverage. USB, HDMI and memory strobe and clock skew estimates stayed unchanged.

The U6 to U3 escape path measures 30.91 mm, about 0.10 Ω of trace at 15.2 µm inner and 35 µm outer copper before adding the parallel In7 connection. The header branch widens to 0.60 mm at the east edge. A 0.10 mm local offset of LRADC makes room for the ED11 feed, adding 0.083 mm to LRADC. CC4 and CC7 stay at the lower edge after alternative locations overlapped DP40 and H4. Check effective decoupling at the loads, barrel resistance, simultaneous load, voltage drop and thermal margin before release. The total 5 V network measures 190.12 mm.

There are 2,793 tracks and 898 vias, up 13 through vias from PR 34. The existing bore and pad sizes are unchanged. No component, stack or assembly change.

## I/O supply escape

All 20 pads of +3V3_VCC_IO now share one KiCad group. This is the only change to pad groups since [PR 33](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/33). Both checks fall from 109 to 90 opens, with the same 98 warnings, zero other errors, clean ERC and clean parity. The 188 mm I/O network needs load and drop analysis. No stack, BOM or assembly change.

![PMIC escape under USB0](iopic.png)

A first pass left the source at U2 pin 12 isolated. The In2 pair occupied the only practical via site. The first offset reduced modeled differential impedance to 88.4 Ω. A 0.21 mm shift with 0.17 mm median edge gap restores the 89.3 Ω estimate at the original width and layer. Projected reference coverage rises from 94.4% to 94.5%. Sampled coupled share holds at 1.0. Worst modeled branch skew drops from 14.435 to 14.149 ps, while another branch rises from 13.651 to 13.937 ps. The new In6 and In3 link feeds the adjacent SoC group directly through a via at x 136.79, y 97.76.

![SD, PWM and SPI at the final I/O ball](jpic.png)

A direct via at J6 conflicted with SDC0_D2. Moving D2 further east shorted DDR_ODT0 and SDC0_D1. A smaller via pad worked in isolation. The selected design retains the original 0.38 mm D2 pad and 0.15 mm drill. Moving its center 0.038 mm and adjusting PWM2 and SPI1_MISO frees the site. D2 grows by 0.058 mm and loses 0.012 mm of projected reference coverage across both outer layers. PWM length stays constant and MISO adds 0.041 mm. Verify the tight J6 escape against supplier tolerances. The board now has 2,703 tracks and 885 vias. The 18 added through vias use the existing 0.25/0.15 mm geometry. No unlike-net laser via gap below 0.24 mm was found. DDR still fails with 36 findings.

## Main 3.3 V distribution

![3.3 V before and after distribution](rail3pic.png)

From [the switch checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/32), only +3V3 changed pad groups. Opens fell from 30 to four on this rail and from 135 to 109 overall. U60.F7, CS15.1, ED10.5 and R20.1 remain isolated. U3 feedback is still open. The separate +3V3_VCC_IO net was unfinished here.

The first 0.18 mm pass reached 112 opens but added 46 warnings. Re-centering removed 41. Two redundant drills in plated DP40 holes accounted for four warnings and an unused via at Q2 for one. Reusing the header holes and connecting Q2 directly on top removed all five. Two 0.12 mm resistor branches reached 109. The new feed starts at L2 rather than at the CC pull-up. The wider sections use 0.21 to 0.45 mm copper.

![Northern radio supply compared with the southern path](north3.png)

The southern path alone takes 117.22 mm between the L2 and U60.B7 escape vias. A 0.45 mm northern trial found no single transition in the search window. A 0.35 mm path on In2 and In3 via x 146.27, y 94.97 makes that connection in 33.36 mm. The south path remains in parallel. Using 0.01724 Ω mm²/m and 15.2 µm inner or 35 µm outer copper, summing length divided by section gives roughly 0.535 Ω south and 0.108 Ω north individually. This excludes via barrels, temperature, plane effects and simultaneous loads. Verify distribution, regulator stability and voltage drop before release.

The resulting 236.14 mm network brings the board to 2,577 tracks and 867 vias, up 21 through vias of the existing size. No foreign-net laser hole gap below 0.24 mm was found in the via screen. Projected reference gaps did not increase on other nets. USB, HDMI and DDR clock and strobe model skews stayed unchanged. Both KiCad checks retain 98 warnings, with zero other errors. ERC and parity pass. The DDR benchmark still fails with 36 findings. No part, stack, assembly or quoted price change.

## USB host switch

![Enable and current-setting routes before and after](switchpic.png)

[The controller checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/31) left R44 and R45 on the opposite end of the board. Two local attempts overlapped Q2 or UD1. Two further trials each completed only one of the two resistor nets. Moving CS8 toward U1 freed its site for R45. CS8 is still open at U1.D13. R44 now sits above L2.

Flipping R45 avoids two layer changes. Its 5.58 mm current-setting trace stays on top. Enable copper drops from 55.15 mm and four vias to 15.32 mm with none. The projected gap beneath enable drops from 0.338 mm to zero. U3 and U4 share a 0.52 mm wide 5 V link, still isolated from the main feed. The board drops from 137 to 135 opens and from 850 to 846 vias. The same 98 warnings, 29 spacing flags and 36 DDR findings remain. Check noise coupling near the regulator, actual overload behavior and input voltage drop. No component or process change.

## Complete ALDO1 connectivity

[PR 28](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/28) left seven isolated +1V8 pads. KiCad now groups all 23 pads with U2 pin 15. No other net changed pad groups. This is a connectivity result. Verify transient response, current budget and voltage drop on the 130.15 mm total network. The 0.10 mm bottom branch to the two pull-ups joins the existing supply at x 140.515, y 102.785.

![Radio supply, pull-ups and clock before and after](pfp.png)

A 6.04 mm In3 supply route to U60 F6 trapped the clock at F5. Routing the clock first and feeding F6 from In6 reduced AP_CK32KO from 13.195 to 12.703 mm. A through via on RW1 replaces a duplicated section on In2. The first R5 and R6 placement gave only 0.55 mm to U60. Moving both up 0.454 mm cleared the 1 mm screen. RTS shortens by 3.37 mm and CTS grows by 0.43 mm. Their top escapes lose 0.31 and 0.28 mm of projected ground. The RF feed geometry is unchanged.

At H17 the LINEOUTL and VRA1 vias move south 0.120 and 0.112 mm, keeping their diameters. TYPEC1_CC1 grows 0.045 mm. The first CS12 via missed USB1 clearance by 5 µm. Offsetting DP and DM locally by 42 and 32 µm clears both and reduces modeled USB1 connector mismatches from 11.13 and 1.44 ps to 11.03 and 1.33 ps. USB1 still runs on separate layers with poor coupling. No USB, HDMI or Ethernet conductor lost projected plane coverage. DDR clock and strobe skew remain unchanged.

There are 2,387 segments and 837 vias. Four net new through vias use the existing process. No change to parts or published manufacturing files. The spacing screen flags 30 pairs and the DDR benchmark still fails with 36 findings.

## Earlier ALDO1 escape and partial 1.8 V distribution

The [previous board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/27) had 23 isolated +1V8 pads. An In5 pour split the 1.1 V supply and added 1.10 and 1.23 mm of uncovered USB3 DM and DP. An In1 laser escape from U2 pin 15 cost 0.567 mm of USB2 reference on each conductor. Both trials were discarded.

![PMIC via and symmetric Ethernet pair bends](ethpic.png)

Matched bends on B.Cu TX and In7 RX clear a through via in U2 pin 15. Bluetooth UART TX shifts locally, and the CTS via moves 0.006 mm. TX adds 0.087 mm per leg and RX adds 0.108 mm. Modeled skew at J1 stays within 0.01 ps of the preceding values. The estimated differential impedances change from 103.1 to 99.9 Ω and 94.7 to 94.3 Ω. The projected reference stays at 95.6% and coupled fractions stay at 100% and 98%. Both gap standard deviations are unchanged to 0.001 mm. The asymmetric branches to ED16 remain a risk. Other projected coverage loss measures 0.0025 mm on Bluetooth CTS and 0.0039 mm on I²C2 SCL.

![Two boards with equal connectivity and different power routing](powercompare.png)

A shared transition at x 139.13, y 109.15 replaces a 29.315 mm bottom detour. Total +1V8 copper falls from 114.36 to 101.69 mm at 0.12 mm width. This checkpoint has 2,348 segments and 833 vias. All 14 new vias are existing 0.25/0.15 mm through geometry. No process or BOM change. KiCad connects U2 pin 15 to RD6, seven SoC balls and seven other pads. U60 F6, U1 H17, RW1, CS12, CS13, R5 and R6 remain open. Check voltage drop, local decoupling, regulator load and timing before release. Only +1V8 changed pad groups.

## 1.8 V memory supply

[PR 26](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/26) left eleven separate pads on VDD18_LPDDR. The first two layer sets failed at CD11. A 5 µm escape search joined ten pads, leaving UD1 T4 trapped between PMU_IRQ_N and DDR_CKE1. A local In6 detour on CKE1 cleared the last through via. It adds 0.328 mm and 2.27 ps to each modeled load. The clock and DQS skew results are unchanged. The upstream +1V8 side of RD6 was open at this checkpoint.

![Supply routing from RD6 to CD11, CD12 and all eight DRAM balls](mw32mem.png)

The first complete layout ran 14.277 mm around the south side. Searching for a via accessible from both ends on different layers reduced that bridge to 4.172 mm across In2 and In3. Widening the In6 feed in place to 0.24 mm caused five SPI and I²C clearance errors. Rerouting at 0.32 mm gives 11.336 mm from RD6’s via to CD12’s via, or 35.4 copper squares compared with 92.5 at 0.12 mm. The short 0.10 mm escape at RD6 and shared 0.12 mm branches still require voltage drop and transient checks.

The board has 2,216 segments and 819 vias. All eleven added drills use the existing 0.25/0.15 mm through geometry. Only VDD18_LPDDR changed pad groups. No other net lost projected reference coverage above 0.0001 mm on its adjacent plane. This projection ignores return path detours. The TI benchmark still fails with 36 findings in total. Assembly spacing still flags 30 pairs. No BOM, outline, stack or published fabrication changes.

## 1.1 V memory supply

[The preceding layout](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/25) left 22 gaps on +1V1_VCC_DRAM. Straight and single-bend connections closed two. A 5 µm search for a local route to a connected pad or a legal through via in the In5 pour closed 21 from the same checkpoint. The final escape connects all 67 pads, including LP3 and U2 pin 4. At that checkpoint VDD18_LPDDR still had ten gaps.

![Top copper at W1 and CD5 before and after moving the DQ5 trace](wpic.png)

A laser bridge to CD5 cost 0.361 mm of ground coverage on each of DQ5 and DQ10. Reassigning the upper DQ5 via to W1 and relocating the DQ5 via increased modeled delay by 6.13 ps. The accepted route moves CD5 left 0.07 mm and keeps both DQ5 transitions in place. DQ5 length grows 0.223 mm and delay rises 1.27 ps. Its uncovered top length drops from 1.123 to 1.102 mm, and DQ10 retains its ground coverage. Only the 1.1 V rail changed pad connectivity in the KiCad comparison. The TI DDR screen still reports 33 errors and one warning.

The 1.1 V checkpoint had 2,149 segments and 808 vias. The 14 added through vias use 0.25 mm pads and 0.15 mm drills. The board uses two spans, F.Cu to In1 and F.Cu to B.Cu. Verify shared 0.12 mm supply branches including U3 and AA3 on UD1 for voltage drop and decoupling. Assembly flags remain at 30. No part or process change.

## Centered routes and DDR strobes

![DQS0 and DQS1 before and after local tuning](dstune.png)

Starting at [PR 24](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/24), the first endpoint snap increased segments more than 0.1° from multiples of 45° from 43 to 115. [REA v208](https://github.com/CopperPilot/rea-hardware/pull/73) moves shared bends with each via endpoint. The final centering trial took 12.07 s of 45 s with the [selected nets](centered-nets.txt), F.Cu, In2, In3, In6, In7 and B.Cu and the antenna reservation. DQS3 stayed fixed because its load and total copper delay estimates disagreed. DQS2 also stayed fixed.

The first DQS0 correction raised gap standard deviation from 0.129 to 0.198 mm. A narrower chamfered detour near the DRAM end holds it to 0.178 mm. Projected coverage remains 97.0% and estimated impedance goes from 98.1 to 97.9 Ω. DQS1 coverage remains 93.7%, gap deviation rises from 0.075 to 0.087 mm and impedance from 107.1 to 107.2 Ω. Both retain four vias per pair. The coupling screen still reports 100% sampled share, which misses the local separation visible here.

Modeled source-to-load skew falls from 6.901 ps on DQS0 and 0.205 ps on DQS1 to below 0.001 ps on each. The earlier whole-copper DQS1 estimate was 0.004 ps. Off-center endpoints explain why the two metrics need separate checks. Neither captures package delays or production tolerances. HDMI clock mismatch falls from 0.576 to 0.445 ps. The largest HDMI mismatch remains 0.716 ps.

Removing 28 dangling signal vias and cleaning residual stubs leaves 794 vias and 2,091 segments. All 320 named pad nets retained their KiCad pad groupings. The angular count is now 27 and the reported off-center count fell from 199 (possibly capped) to 84. Fourteen local library mismatches remain. The TI benchmark fell from 47 errors to 46 after tuning and to 33 after removing unused vias, with one warning. Cost basis and HDI process are unchanged.

## Regulator placement and silkscreen

![U3 enable and switch routing before and after swapping U3 and U4](sw.png)

On [the previous board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/23), U4 separated U3 from L2. The first swap shorted U4 to DDR_CA5. Shifting L2 up 0.285 mm shorted it to USB1_DM. L2 stays fixed. The accepted swap and rotation connect U3 pin 3 to L2 on top using a 1.555 mm × 0.55 mm trace. Moving R39 and R46 reduces enable copper from 27.31 to 2.50 mm and removes four vias. USB1_VBUS_EN grew from 62.53 to 62.71 mm. U3 input, output distribution and feedback remain open. The DDR benchmark still fails with 50 findings.

At this stage the spacing screen flagged 30 pairs, down from 34. U3 to U4 and Q2 to U4 measure 0.133 and 0.174 mm against 0.4 mm. Both SOT-23-5 switches are nominally 3.0 mm wide in a 4.929 mm gap between the SoC and memory. Meeting the 1 mm recommendation on both sides will require a placement or part change.

![Silkscreen around the switcher before and after moving conflicting marks](silk.png)

The placement added four warnings overall. Moving conflicting outline graphics to F.Fab in the probe and local libraries, moving three references to F.Fab and adding seven board-level orientation dots cleared all 136 silk warnings. Recheck orientation marks if parts move. Use the assembly drawing for dense locations such as ED5. No DRC setting changed. The earlier 243 warnings cover 199 off-center track connections, 28 dangling vias, 14 footprint mismatches and two dangling tracks. The board has 2,095 segments and 822 vias. BOM and process are unchanged.

## Assembly clearance at U6

![USB connector mounting pads and eFuse lands before and after the spacing revision](slot.png)

[The previous board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/22) had 0.150 to 0.210 mm clearance from U6 to the four resistors. The nominal 0201 lands were too long to place two horizontal rows in the 2.33 mm slot. The EasyEDA R0201 entries for [C327390](https://easyeda.com/api/products/C327390/components?version=6.4.19.5), [C166360](https://easyeda.com/api/products/C166360/components?version=6.4.19.5) and [C106224](https://easyeda.com/api/products/C106224/components?version=6.4.19.5) share 0.303 × 0.324 mm pads on 0.483 mm centers. The local footprint uses these lands and matching paste apertures. Moving U6 up 0.275 mm and turning the resistors gives 1.018 to 1.023 mm clearance with both USB connectors fixed.

OVLO shrank from 4.50 to 4.05 mm. ILIM grew from 1.87 to 2.33 mm and EN from 0.97 to 1.59 mm. All three nets remain complete. The board has 2,106 segments and 826 vias. Check the narrow spacing margin, 0.378 mm land to board edge, via filling and stencil with JLCPCB. No BOM, layer or process change.

[REA v207](https://github.com/CopperPilot/rea-hardware/pull/72) flagged 34 pairs, down from 38, against [JLCPCB's recommendations](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). The updated [full report](spacing.json) covers 159 classified footprints and lists 35 unclassified including TP1. U3 to Q2 and U3 to U4 each measured 0.115 mm against 0.4 mm. This is an incomplete assembly screen. The USB shells and other unclassified parts still need separate mechanical review.

## Regulator feedback

![PMIC feedback before and after offset escapes beside USB2](feedback.png)

At [203 opens](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/21), USB2 passed under U2 pin 16. Moving CP1 by 0.15 mm shorted it to BT_PCM_SYNC. A 0.022 mm move cleared DRC but cost 0.0105 mm² of projected USB2_DP reference copper. The accepted trial shifts CP1 by 0.075 mm and the Bluetooth via by 0.065 mm on each axis. The projected USB2 copper coverage and centerline coverage are unchanged from the starting board.

Two offset laser vias lead to 6.90 mm SYS and 7.50 mm CPU feedback paths including top escapes. U2 pins 16 and 1 join their corresponding inductor output and all U1 loads, leaving eight capacitor connections open on these rails. Total vias rise from 824 to 826. The In1 routes reduce projected ground beneath other traces. The uncovered portions of BT_PCM_CLK and BT_UART_CTS_N grow by 0.80 and 0.88 mm, and LX2 loses 0.41 mm. Check feedback noise and return paths before release. The DDR benchmark remains at 50 findings. The parts and fabrication process are unchanged.

## Earlier CPU and system power distribution

[The radio checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/20) had 221 opens. In3 fragmented the pours and left 207. The first In5 version reached 205 but LP2 was isolated and DDR_CS1 projected over 4.6 mm of CPU copper. Trimming the east edge, shifting PH10_IR_RX 0.10 mm locally and adding a via in LP2 cleared the source path. A 1.56 mm top route connected L8 to J8. KiCad now groups LP1 with all 11 system balls and LP2 with all seven CPU balls. U2 pins 16 and 1 and eight capacitor pads remain disconnected on these rails. Do not power this board.

![First and revised In5 pours with chip select superimposed](supplies.png)

The final design has 203 opens, 2,092 segments and 824 vias, up 14 through vias. DDR_CS1 again projects onto the original DRAM copper for 20.572 of 21.679 mm. The In6 HDMI clock and USB3 pair retain their measured coverage. WL_SDIO_D3 moved from In6 to In3. Its trunk shortened from 7.088 to 6.790 mm while projected coverage changed from 91.6% over DRAM to 91.0% over ground. Nine other In6 signals overlap the new pours, including SPI1_MISO and EPHY_RTX. Review their return paths. The TI-based DDR screen still fails with 50 findings including informational messages.

Extending CPU copper south from y = 109.45 to 111.85 mm reduced the modeled resistance of the pour by 23%. A four-neighbor resistor grid on the filled polygon used equipotential via contacts with the inductor at 1 V and all load vias at 0 V. At 25 and 12.5 µm grid spacing, the original path measured 6.95 and 6.77 squares and the wider one measured 5.35 and 5.22. SYS stayed at 5.51 and 5.47 squares. These are comparative sheet estimates. Check single source vias, via fill, narrow surface links, voltage drop, regulator stability and heating separately. No change to component cost or stack-up.

## Radio supplies

![Radio supply escape and restored ground on the actual board](rails.png)

[The eFuse checkpoint](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/19) left four separate pad groups on each rail. Eight F.Cu to In1 laser vias and 6.68 mm of RF_CORE and 14.72 mm of RF_LN copper joined both supplies. Moving the M3 via by 26 µm right and 20 µm up and adjusting RF_XOP cleared a nearby drill and the crystal trace. Review the offset land and via fill with the fabricator.

The first refill isolated D4 and E3, leaving 222 opens. A 0.966 mm top bridge to G2 restored ground and reached 221. In1 ground area fell from 1,589.19 to 1,580.62 mm². The full 35.50 mm RF_LINE centerline still projects onto ground. The uncovered area within a 54 µm radius of that centerline stayed at 0.00164 mm². HDMI and USB0/1 main-layer reference coverage, pair measurements and modeled path delays were unchanged. Local return currents, rail noise and RF matching remain unverified. The parts list and process are unchanged.

## USB input protection and HDMI ground

[The 232-open board](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/18) used a 23.27 mm × 0.09 mm link between U6 and F1. A single [TPS259470ARPWR](https://www.ti.com/lit/ds/symlink/tps25947.pdf) replaces both parts. RE2 sets a nominal 3334 / 1330 = 2.51 A active limit. The 374 kΩ and 100 kΩ divider sets a nominal 5.69 V overvoltage threshold. The input absolute maximum falls from 36 to 28 V. Check transients, automatic retry, startup with dVdt and ITIMER open, C5 effective capacitance, USB source capability and thermal margins before release.

![USB input and downstream copper before and after integrating the fuse](efuse.png)

Both VBUS pads reach U6 pin 5. The new output trunk runs 7.03 mm at 0.60 mm on In5 to the PMIC cluster. The endpoints changed, so the old link and new trunk are different electrical paths. The divider route measures 4.50 mm. Check the narrower 0.35 mm sections and via current capacity under load. Eleven +5V gaps remain. The relocated HDMI level shifters retain HDMI_SDA and HDMI_SCL. HSCL, HSDA and TYPEC2_CC1 still need routing.

The power revision reached 229 opens. Two 0.25/0.10 mm laser vias from HDMI1 pins 1 and 7 to In1 closed the last two ground gaps, reaching 227. The board has 802 vias and 2,042 track segments. The revised five-board parts estimate rose by $5.54. Assembly and process costs remain unquoted.

## Earlier DDR escape and clock revision

[The prior design](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/17) had 240 opens. The U3 enable and U6 feedback trials closed four gaps. Their provisional routes are 27.31 and 54.42 mm long. The U6 output to F1 is a 23.3 mm, 0.09 mm wide route across three layers. These lengths and the supply cross section require a placement and power redesign before fabrication.

![Four open DDR nets before and after local routing](links.png)

The general grid closed none of four signals. A 0.65 mm via pitch leaves just 10 µm of trace-center freedom with 0.15 mm drills, 0.20 mm hole clearance and a 0.09 mm line. [REA v205](https://github.com/CopperPilot/rea-hardware/pull/70) closed all four with no new vias. In the first solution DQ10 lagged DQS1 by 23.54 ps. Putting DQ10 first on In2 and DM1 on the bottom reduced the worst absolute offset of the four to 14.19 ps. All placements remain on top.

| Net | Layer | Offset to mean DQS (ps) | Projected ground |
| --- | --- | ---: | ---: |
| DQ3 | In7 | −9.64 | 96.3% |
| DQ10 | In2 | +9.64 | 94.9% |
| DQ11 | Bottom | +14.19 | 94.9% |
| DM1 | Bottom | +13.97 | 95.1% |

![Clock topology at the two loads](loads.png)

[REA v206](https://github.com/CopperPilot/rea-hardware/pull/71) recognizes the [actual Hynix MPN](https://www.lcsc.com/product-detail/C2912103.html). The previous total copper estimate of 22.35 ps hid opposite branch order at UD1. Each conductor now visits the J row first. Both use the same In8 ground reference from In7 to the bottom. One 45° detour adds 0.464 mm on CK_P. The isolated 0.09 mm wide bottom pair section has a 0.11 mm edge gap and an estimated 96.3 Ω. Projected ground coverage is 96.9% for the In7 trunk but only 84.3% on the bottom arm including via clearances. The whole-pair gap standard deviation rose from 0.068 to 0.146 mm. The In3 alternative matched the delay equally well but changed ground reference.

Both load mismatches are below 0.005 ps in the board model. This does not establish real timing accuracy. The AM62x benchmark dropped from 49 errors to 47 with one warning. H616 package delays, via discontinuities, return paths and crosstalk remain unverified. The saved project has 2,087 segments and 805 vias using the original via sizes, with no supplier quote or process change.

## Previous schematic synchronization trial

![Routing comparison](compact.png)

[PR 16](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/16) had 378 opens. MicroSD closed 15 gaps, header signals 20, radio rails 14, control lines 14, DRAM supply 25, ground 9, USB-C data 16, and two mixed control and status passes another 25. Correcting the antenna ground via geometry preserved the connectivity of the automatic ground trial. The final design has 2,015 segments and 798 vias. The 3,885 mm planar total includes experimental branches.

![DRAM plane connections on the isolated branch](rail.png)

On the isolated branch, 17 through vias and 13.95 mm of short top traces closed 27 gaps. On the combined branch, earlier control traces limited the same strategy to 25. Check current density, regulator sensing and decoupling before accepting these supply paths.

![Antenna pad and ground correction](lands.png)

The old laser via ended in the In1 plane cutout. The new via lands left of the clearance window. The four lands measure 0.25 × 0.30 mm with 0.10 mm separation across the columns. The feed and ground connections are intentional. The [Johanson mounting diagram](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3) also shows copper shaping and matching that need RF review.

The USB-C trial reaches both connector orientations and both protection devices. USB0 on In2 estimates 89.3 Ω and 94.4% projected reference coverage. USB1 has no coupled samples on the main layer. Constraining USB1 to In3 alone closed four of eight gaps. In6 and In7 each closed none. ED12 is over 12 mm from TYPEC2 in X. Revisit the placement before tuning. SDC0_CMD is open at four endpoints. The centered ED10 via hit DDR_DQ12 and DDR_DQ0. Moving it 0.30 mm along the pad hit DDR_DQ13 and DDR_DQ0. Both attempts were discarded.

KiCad 10.0.4 ERC reports zero violations. Three power flags mark supplies after L3, FB1 and RW7. The upstream sources are U60.A6, D6 and E7 respectively. Verify values, voltage drops and startup in hardware. The exported XML netlist and board match on all 229 multi-pad nets. Correcting stale power instance references removed the netlist annotation warning. The experimental symbols and land patterns include provisional adaptations of the component libraries. The symbol variant for ED5 and ED6 reverses the four channel assignments. The schematic uses 1.8 V I/O. Verify the H616 bank settings and the radio reference circuit before release.

The project still reports 199 off-center tracks, 106 silkscreen over copper, 36 dangling vias, 32 silk overlaps, 14 footprint mismatches, one silk edge violation and one dangling track. The 240 opens include DDR_DQ3, DDR_DQ10, DDR_DQ11 and DDR_DM1. KiCad parity checks design consistency only. No supplier acceptance, timing signoff or fabrication export follows from this result.

## Previous power, USB and clock checkpoint

The preceding 404-open board is preserved in [PR 15](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/15). This revision closes 26 gaps and adds 70 warnings. It has 1,069 segments, 621 vias and 2,059.201 mm of planar traces. The new RF feed measures 35.504 mm with continuous projected In1 ground. The routing results below the checkpoint describe earlier trials.

![Relocating three inductors](pmic.png)

The original inductor placements left switch connections up to 39.73 mm away. The first local layout shortened LX1–3 to 1.31, 3.11 and 1.97 mm but the nearest input capacitors were 9.53–11.00 mm from VIN.

![Repacking the input capacitors](vin.png)

The revised VIN distances are 1.03, 1.20 and 2.04 mm to the closest capacitor. VIN3 is 2.67 mm from CP9. LX1–3 now run 3.95, 5.66 and 1.97 mm on top. Check the unfinished return loops, regulator feedback, copper width and thermal performance against the [AXP313A layout guidance](https://widora.cn/_media/axp313a_datasheet_v0.1-20201105.pdf#page=28). CW3 uses C335103 in 0201. Check DC bias. ED11 uses [USBLC6-2P6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf) C15999.

![Crystal feedback relocation](xo.png)

RS3 moved between the load capacitors. The SPI flash stays at 16 MB. An In7-only SPI clock trial failed after [REA v204](https://github.com/CopperPilot/rea-hardware/pull/69) corrected layer enforcement. Explicit In2 routing connected U61.6 to U1.B1 in 14.063 mm with no additional vias.

Both expansion USB pairs reach J1 and ED15. Moving USB3 from In3 to In6 separates it from USB2 on In2. The main-layer estimates are 90.65 and 90.49 Ω with 0.11 mm median edge gaps. Projected plane coverage is 96.6% and 94.8%. In6 faces a split power layer. Both pairs miss the 0.25 mm matching target with 1.135 mm mismatch to J1 and have long unequal protection branches. Ethernet TX and RX mismatch to J1 measures 0.048 and 0.103 mm respectively with 95.6% projected plane coverage. These geometric checks leave signal integrity unresolved.

## Radio escape

We checked the [CYW43438](https://www.lcsc.com/product-detail/C2951523.html) ball map against all 63 symbol pins. Four rotations completed the seven-net bus and clock test after [REA v200](https://github.com/CopperPilot/rea-hardware/pull/65) began attaching branches to the actual simplified copper. The shortest rotation was 270°. The earlier run left two incomplete nets including U60.H7. Closing both cost 2.156 mm and no extra vias.

![SDIO branch comparison](branches.png)

The [Johanson mounting drawing](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3) guided the SMD lands and 5 × 3 mm window. [REA v201](https://github.com/CopperPilot/rea-hardware/pull/66) enforced the reserved area on the 25-second F.Cu trial. RF_LINE overlap fell from 0.09402 mm² to zero. Moving R10 another 0.12 mm initially left a 36.205 mm feed with 0.108 mm width. The In1 ground fill covers its projected copper. This check excludes the intentional antenna connection beyond R10. A simple microstrip estimate gives approximately 50 Ω. Confirm with the fabricator and evaluate insertion loss, matching and enclosure effects. The long feed and absence of optional matching pads remain risks.

![RF feed at the antenna](antenna.png)

## Memory and power

The radio and ground checkpoint had 518 opens. Clock and strobe routing brought it to 506. Adding 29 data and mask nets brought it to 477. Command and address routing reached 452. An 85-second budget with six signal layers recovered DQ6, DQ29 and DQ31 in 10.4 seconds. Three layers recovered only DQ29. DQ3, DQ10, DQ11 and DM1 still lack paths to UD1. Try escaping these before the adjacent byte routes.

![Strobe tuning comparison](mem.png)

Tuning added 2.685 mm across three pairs without changing the 525 vias or 449 opens. DQ13, DQ15, DQ6 and DQ7 constrain DQS0_P on In3. DQS3 still has two more vias on N than P. The CK pair reaches both destinations but its estimated P/N delay differences are 3.993 and 42.014 ps by destination. The TI AM62x comparison limits of 0.75 ps for CK and 1.5 ps for DQS are provisional. Byte timing, coupling, H616 package delays and signal integrity remain unresolved.

Adding through vias to all 67 DRAM supply pads after routing created 78 errors, including shorts to CS1 and ODT1. Keeping 25 legal sites and the In5 supply pour closed 24 gaps. The initial probe has 789 segments, 550 vias and 1,502.352 mm of planar traces. We used 0.25/0.15 mm through vias and 0.25/0.10 mm F to In1 microvias. Via filling and capping require process confirmation.

Verify current files from this directory with `sha256sum -c SHA256SUMS`. The historical run below recorded 68 opens, 98 warnings and zero other errors. For earlier dense probes the CLI stopped at 499 listed opens. [REA v199](https://github.com/CopperPilot/rea-hardware/pull/64) uses KiCad connectivity to recover the full count.

## Supply and electrical limits

The [provisional crosswalk](provisional.csv) records a stock snapshot for 975 placements across five boards. All 71 exact codes met nominal demand separately at JLCPCB and LCSC. The radio showed 32 at each and ANT1 showed 88 and 13 respectively. First-tier component prices total about $248.49 before attrition, board fabrication, setup, assembly, freight and tax. No inventory is reserved. The previous $704 estimate covered a different configuration. Neither figure is a quote.

Validate reduced passive ratings and effective capacitance, particularly C3 on 5 V and C4 on 3.3 V with 6.3 V parts. Review CP11 on RTCLDO, U61 exposed pad, radio straps, regulators, crystal drive, firmware and RF tuning. Reconcile the schematic and footprints before ERC, parity, placement verification, DFM and supplier review. No fabrication or bring-up has occurred.

## Boot strap and memory drill repair

[CYW43438 tables 18–20](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf#page=56) describe SDIO selection and the debug modes. RW4 pulls SDIO D2 high. GPIO1 has a pull-down. GPIO2 is listed without a pull in the Bluetooth-only strap state. An external 10 kΩ pull-down on L5 selects normal operation with GPIO1 low and JTAG_SEL low. RW6 reuses C106225 and adds $0.0075 across five boards before fees. The dedicated crystal makes the shared-clock request unnecessary. Confirm boot sequencing and firmware on hardware.

![Wake trace and GPIO2](strap.png)

The new through via hit WL_WAKE_AP on In7. Replacing that signal shortened it from 11.382 to 10.247 mm. The new GPIO2 trace measures 6.882 mm. [REA v202](https://github.com/CopperPilot/rea-hardware/pull/67) removed a duplicate drill. A second trial using B.Cu left a dangling end after cleanup and was rejected.

![DDR_CA1 drill clearance](joint.png)

The two holes on CA1 had only 0.062 mm between edges. Extending In2 to the other via removed one transition while retaining 13.329 mm of planar trace and connectivity to J2 and P2 on UD1. The resulting checkpoint had 425 opens and 352 warnings.

## Expansion Ethernet

![Ethernet endpoints](eth.png)

With a 75-second budget per attempt, both layer selections completed all four nets including ED16. The 38.6-second F/B/In7 run reduced opens from 425 to 417 with 12 additional vias. The six-layer run used In2 and In3 for its long runs and saved 0.262 mm overall. The first run gave lower TX mismatch at J1 (0.28 versus 1.26 ps) with RX at 1.20 ps in both. It was retained. Main-layer differential estimates are 103.6 and 94.7 Ω, sampled median edge gap 0.155 mm and projected ground coverage 95.5% and 95.6%. The much larger ED16 branch skews of about 54 and 60 ps still warrant moving protection closer to J1. TXN now connects U1.A20, ED16.4 and J1.11.

## HDMI protection, routing and tuning

![HDMI relocation](hd.png)

The initial three-layer attempt failed every pair in 34 seconds. ED5 and ED6 were over 33 mm from the connector. Direct relocation caused 29 errors. We moved CD2, CD4–7 and CC1 and rerouted DQ24. That net went from 25.369 mm and five vias to 18.564 mm and three vias. Three previously connected DRAM rail pads lost their connections. Recheck the decoupling distances and power integrity. Shifting the horizontal RF_LINE run by 0.05 mm cleared two SoC drills with unchanged length and projected ground coverage.

The rotated protection arrays use the four channel pads facing HDMI and leave 6, 7, 9 and 10 isolated. The active channels are reversed within each array. The schematic must reflect that permutation. Verify the [actual C907837 part](https://www.lcsc.com/product-detail/C907837.html) before signoff. The eight signal connections terminate about 1.2 mm from the HDMI pad centers. All four pairs connected when pre-escaped at both ends. The three-layer group used 580 board vias, a broader pass used 576 and independent per-pair layers used 575. All reached 404 opens. Preserve the final via sites when comparing layer choices.

| Pair | Layer | Connector mismatch before → after tuning (mm) | Estimate (Ω) | Adjacent plane coverage |
|---|---|---:|---:|---:|
| Data 2 | B | 1.406 → 0.038 | 104.8 | 97.8% |
| Data 1 | In7 | 0.894 → 0.057 | 98.8 | 97.7% |
| Data 0 | In2 | 0.304 → 0.103 | 98.1 | 97.9% |
| Clock | In6 | 0.915 → 0.083 | 98.3 | 97.9% |

The path comparison uses U1 to HDMI1 with layer depth included, excluding the protection stubs. Each conductor has two transitions. Main traces are 0.09 mm with 0.095 mm local branches. The clock references the In5 DRAM pour, which needs return-path review. Coverage measures centerline projected onto filled copper including via clearances. The geometry estimates do not establish signal integrity. The final probe has 944 segments, 1,822.374 mm of planar copper, 575 vias and 388 warnings including 32 dangling vias. No new process or supplier quote.
