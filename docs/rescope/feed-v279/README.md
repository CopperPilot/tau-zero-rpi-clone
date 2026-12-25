# Partial PMIC input feed · fabrication hold

Compared with dbb23eb, board 58095957 closes five opens (174 to 169). Both saved and refilled checks show 155 warnings (previously 156), zero DRC errors and zero parity issues. ERC is clean. Across 1,062 pads, 479 connected groups became 474 with no split. All 79 DDR messages remain unchanged.

![Original, local tie and source connection](feed.svg)

## Escape and verification

The local tie alone left U6.6 isolated despite reaching 170 opens. A direct U2.2 via at (133.73, 99.35) shorted USB0_DP on In2 and violated USB0_DM clearance. A first source via conflicted with EF_OVLO. The back route collided with RP6 and ground, and the first inner route failed PMU_SCK and ground clearance.

Two U6.6 vias at X 133.755, Y 92.36 and 93.23 feed a 0.40 mm In4 path past PMU_SCK and ground. A 0.35 mm back connection links the PMIC inputs. The second inner branch feeds U2.17 directly. Removed two empty zone outlines after refill. No prior routes were ripped up.

Run REA v279 rail-islands on +5V with --source U6.6 and one --require-load per U2.17, U2.20, CP1.1, CP6.1 and CP9.1, then repeat with --refill. All five pass. Adding U2.2 fails. The rail fell from 15 islands to ten. Thirteen of 19 pads remain outside the source group. CP1.1 connectivity cannot establish bypass performance at U2.2.

## Resistive screening

At 85 °C and assumed 20 µm via plating, splitting 1 A equally across the two reached PMIC inputs gives a worst drop of 28.55 mV with one feed and 25.69 mV with two (0.055 mm mesh). At 0.09 mm the comparison is 28.47 to 25.62 mV. Separate 1 A screens show CPU unchanged at 28.061 mV, SYS worse from 10.231 to 11.047 mV and DRAM from 24.026 to 24.032 mV.

[27 cases](stress.json) pair 25/85/105 °C with 25/20/15 µm plating respectively, 20/50/80% to U2.17 and 1/2/2.5 A total. Drop spans 20.34–30.33 mV at 1 A and 50.84–75.82 mV at 2.5 A. Peak barrel current reaches 2 A. The upper stress consumes the entire nominal fuse budget at the PMIC alone, excluding the USB load. This partial copper model omits ground drop, transients, regulator dynamics and thermal feedback.

## Supplier regression

CopperPilot JLCDFM completed all 34 checks on both engineering archives. Danger flags rose from 859 to 865 and warnings from 786 to 790. Unnamed routing rows added four danger and three warnings, via-to-pad added one of each, and silk-to-hole added one danger. These counts require location review. Four new 0.30/0.15 mm vias bring the total to 723 drill hits and [174 possible via-in-pad sites](sites.csv) involving 183 lands. Verify fill and cap requirements before release.

[Scratch package](package.json) matched an independent replot of 13 Gerbers and two drill files. The 70-line BOM and 198 placements were byte unchanged. See [trial results, archive hashes and supplier rows](record.json). Published fabrication files remain frozen.

Next test an offset escape for U2.2 with USB0 locked. Compare the same source checks, SYS drop, supplier via-to-pad and silk flags before accepting. Finish the other rail islands and rerun the full checklist.
