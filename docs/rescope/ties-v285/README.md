# Direct supply connections and endpoint precision

Engineering draft 2f55be45 against aec71499. Fabrication on hold.

![Actual tracks and vias on In4](map.svg)

The prior factory report flagged 0.09 mm from a 5 V drill to its own trace and 0.15 mm on the DRAM supply. Join the first via directly to the 0.40 mm In4 trunk at Y 99.35 and the second to the adjacent DRAM via on F.Cu with 0.25 mm copper. No placement, stack, hole or part changes.

## Electrical comparison

The [5 V diagnostic](five.json) injects 1 A at U6.6 divided equally across U2.2, U2.17 and U2.20 at 85 °C copper, 20 µm plating and 0.045 mm mesh. The direct trial reduces worst drop from 24.49 to 22.50 mV. The previous 0.30 mm neck trial gives 25.17 mV. The full network solver rejected disconnected ports. The diagnostic excludes 12 disconnected pins listed in the result, including both USB switches. No full-load claim.

The [output rail screen](power.json) uses 0.09 mm mesh with the same temperature and plating, 1 A per rail from LP2.2, LP1.2 and LP3.2 to corresponding U1 and UD1 loads equally. CPU and SYS remain at 37.05 and 19.26 mV, still worse than before LX2 routing. DRAM changes from 22.56 to 22.54 mV, too small to claim a meaningful benefit.

## Verification

[REA v285](https://github.com/CopperPilot/rea-hardware/pull/151) preserves six decimal places for routed coordinates. The [endpoint changes](snap.json) align 59 track endpoints to unique same-net vias less than 1.1 µm away. Removed 38 zero-length tracks including one present before alignment. The initial rounded tie trial introduced two off-centre warnings. [Final KiCad checks](checks.json) show zero ERC, parity and DRC errors, 160 opens and 108 warnings saved and refilled, down from 126 warnings. All 1,062 assigned pads retain their 465 groups. The 79 DDR findings are identical and [USB0](pair.json) retains 4.412 mm skew and 64.6% coupling.

A [separate alignment trial](extra.json) on the remaining 11 off-centre warnings produced 97 warnings after refill with 160 opens and no errors. [USB0 skew](extra-pair.json) changed to 4.405 mm. DQS0 estimated gap changed from 0.211 to 0.212 mm, still about 118 Ω. Keep this trial separate until critical pair geometry and all pad groups are verified. The remaining 97 warnings cover 80 dangling vias, ten dangling tracks and seven isolated islands. Check intended routing before deleting escape copper.

[Independent package check](package.json) matched 13 plotted layers and two drills. BOM and placement CSVs are byte-identical to v284. This checks exports only. Supplier stock, rotation, process acceptance and electrical qualification remain open.

## Factory comparison

CopperPilot MCP confirmed login. The viewer loading overlay initially blocked DFM Check. The completed job on the same engineering upload matched the Tau6L-2f55be45-DFM-ONLY label. [Both reports](factory.json) cover 34 checks. Danger counts fell 878 → 874 and warnings rose 823 → 825. Plated-hole to trace danger fell 2 → 0 and warnings rose 157 → 158. Pad spacing changed from 56 to 55 danger and from 184 to 185 warnings. An unlabeled routing row lost one danger. These overlapping flags do not prove unique defect counts. No assembly files submitted. Next verify DQS0 and USB0 after centering, restore output copper and connect the excluded 5 V loads before repeating the power solve.
