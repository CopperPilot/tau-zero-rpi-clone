# LX2 and SYS continuity · engineering draft only

![In4 switch routing with rear SYS overlay](map.svg)

Baseline e72a536 (e661e7ce). Routing LX2 on In4 from U2.19 to LP2.1 alone cut SYS in two. The [control](control.json) had zero DRC errors and still had 161 opens. The rear bridge from (131.49, 100.50) to (132.175, 102.79) restores the connection across the cut. The PMIC clock moved locally to clear it. U2.20's 5 V via moved 0.07 mm right and the nearby ground via moved from (131.185, 100.21) to (131.117, 100.166), changing from 0.45/0.25 to the existing 0.40/0.20 mm through-via size. No new drill class. No component movement.

[Trials and verification](checks.json) show 161 → 160 opens. Both saved and refilled have 126 warnings, zero DRC errors and zero parity findings. ERC is clean. All 1,062 assigned pads retain their previous groups except for the intended join, 466 → 465, no split. The 79 DDR messages persist. [USB0 geometry](pair.json) and [USB0 and USB2 In2 centerline coverage](planes.json) stayed unchanged. These tests do not establish switch noise or coupling margins.

## Cost of the route

At 85 °C copper, 20 µm plating and 1 A shared equally among processor and memory loads on each output, the [0.09 mm mesh](power.json) predicts CPU worst drop 28.06 → 37.05 mV, SYS 14.78 → 19.26 mV and DRAM 22.56 mV unchanged. The [fill comparison](fills.json) shows losses of 3.54 mm² CPU and 2.62 mm² SYS. The [switch path](metrics.json) is 9.53 mm of track, two through vias, 0.22 mm escape and 0.42 mm trunk. The isolated 1 A DC screen gives 42.47 mV at 0.045 mm mesh. Actual switch current is pulsed. This does not establish transient, EMI or thermal behavior.

[Width trials](sweep.json) at 0.09 mm mesh varied the long straight section. Narrowing to 0.26 mm lowered CPU drop to 34.83 mV but increased LX2 drop to 53.23 mV. Widening to 0.47 mm increased CPU drop to 38.06 mV while reducing LX2 to 41.14 mV. The 0.58 mm trial failed three clearances. Keep the 0.42 mm compromise for comparison only. Next test a shorter escape and additional output copper before signoff. The previous routing is preserved at e72a536.

## Manufacturing

[Scratch package](package.json) replot matched 13 Gerbers and both drills. The 70-line BOM and 198 placements were byte unchanged. Four through vias added including potential fill and cap sites on U2.19, LP2.1 and U2.16. Published files remain frozen.

[Prior viewer coverage](coverage.json) records a capped silk-to-hole detail list on e661e7ce. The danger-only request captured 50 top and 23 bottom rows, excluding five bottom warnings. REA v284 now verifies upload identity, counts, and viewer limits before interpreting item-level evidence. See the [net inventory](inventory.json) for remaining routing work.

### JLCDFM on aec71499

CopperPilot MCP confirmed the six-layer 30 × 65 mm engineering upload. After the initial viewer launch failed, the retry used the same upload. The returned label matched Tau6L-aec71499-DFM-ONLY. [Both reports](factory.json) completed 34 checks. Danger flags rose from 866 to 878 and warnings from 806 to 823. Ten additional danger flags have blank routing labels, one is plated-hole to trace clearance (1 → 2), and one is silk to hole (73 → 74). Warning increases include five pad spacing and four plated-hole to trace flags. These counts are viewer flags and can overlap. The detail cap prevents inferring complete locations from the returned rows. The 15-file engineering archive excluded assembly data. No assembly acceptance or supplier quote.

Next isolate the extra plated-hole clearance flag against the prior board and compare a shorter LX2 path with restored CPU/SYS copper. Require no pad splits, no additional opens, no new clearance violations and improved rail drops at identical mesh and loads before promotion.

### Plated-hole detail and isolated trial

CopperPilot captured both danger rows, excluding warnings. Its automatic KiCad offset placed both outside the board. Using the raw X and negated Y instead, the reported drill/track diameters and clearances match the following geometry by point-to-segment distance minus drill and track radii.

* In4 at viewer (133.68, −99.35) matches the +5V drill at (133.80, 99.35), diameter 0.15 mm, and 0.40 mm +5V track at X 133.435. Gap 0.090 mm, newly introduced.
* F.Cu at viewer (158.96, −107.06) matches the DRAM supply drill at (159.10, 107.00), diameter 0.15 mm, and its own 0.25 mm supply track ending at (158.779429, 107.15091). Gap 0.1543 mm on both boards.

These are same-net manufacturing flags, with no evidence of a cross-net short at either location. Viewer thresholds are 0.18 and 0.23 mm. In a disposable copy move the In4 vertical segment to (133.35,98.65)–(133.35,100.57), moving the joining endpoints too. At 0.34 mm width the LX2 drill clearance fails at 0.185 mm against 0.200 mm. At 0.30 mm width the LX2 clearance becomes 0.205 mm and the +5V gap 0.225 mm, still inside the warning band. Saved and refilled KiCad each returned 160 opens, 126 warnings, zero errors and zero parity findings (trial 3b19875b). Do not promote yet. Check current density and drop against a wider local connection to the same-net via, then repeat factory review.
