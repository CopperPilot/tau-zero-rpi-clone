# Six-layer drill audit and PMIC escape experiments

**Hold fabrication.** Board 47db2c13 remains unchanged. ERC 0. Saved and
refilled KiCad checks each returned 179 opens, 547 warnings, zero errors
and zero parity findings. The [REA v274 package check](package.json)
matched 13 Gerbers and two drills after refill. Independent board counts
match 656 through vias, 40 plated round holes, 12 plated slots and 10
non-plated holes. Factory plating interpretation still needs review.

[Land inventory](sites.csv) from [inventory.py](inventory.py) identifies
168 distinct through drills touching 176 SMD lands. On the front 96
centres are on lands and 11 more drill edges touch. On the back these
counts are 63 and 6. These are copper geometry candidates for filling
and capping review. Confirm mask openings and process coverage before
release. The viewer's 54 via-in-pad warnings use different counting.

## Supplier feedback

CopperPilot MCP uploaded only the engineering plot archive. The viewer
showed Tau6L-safe-DFM-ONLY, six layers and 30 × 65 mm detected on upload.
[All 34 checks completed](supplier.json). Compared with f61c9d19, danger
flags rose 888 → 889 and warnings 779 → 805. Aggregated by displayed label,
pad spacing accounts for +1 danger and +15 warnings, exposed traces +5
warnings, trace spacing +3, vias within pads +2 and negative mask expansion
+1. Counts can be capped, repeated or unlabeled. Obtain locations before
attributing them to individual traces. No assembly upload or quote.

## LX1 and LX2 trials

![PMIC pad geometry and experimental stagger](escape.svg)

Both nets failed targeted completion with the existing copper locked.
U2.18 faces UW1.3 across 0.2175 mm, below even 0.09 mm plus two 0.09 mm
clearances for a track passing between them. Moving UW1 by +0.5 mm in Y
produced 188 opens and 96 errors including shorts to DP40. Rejected.

Two 0.30/0.15 mm vias aligned at Y 100.36 mm violated hole clearance.
Staggering at (132.50,100.46) and (132.90,100.21) mm cleared those
errors. The same 35 s completion search then joined U2.19 to LP2.1,
leaving U2.18 to LP1.1 open. Refilled KiCad found 178 opens and no
errors. Rejected because LX2 took 17.083 mm of 0.10 mm track across
both faces with two vias, and LX1 retained a dangling via. No switch
current or loop validation supports this geometry. Neither trial was
promoted. Next test a joint U2 and LP1/LP2 orientation change with the
input bypass capacitors, keeping UW1 and DP40 fixed. Compare switching
loop area and current capacity before accepting any connectivity gain.
