# Hynix escape with fixed GPIO and HDMI

**Keep fabrication on hold.** The local fit check passes. The [prototype](checks/prototype.json) and [production](checks/critical.json) gates both fail. The files in fab/ still describe the earlier design.

![Actual copper, lands, holes and nominal bodies before and after the escape change](escape.png)

## What changed

The [previous board](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/63463b4/hardware) placed a nominal 15 mm Hynix body in a 14.990 mm corridor. The memory crossed the fixed header by 0.045601 mm. The previous footprint also used a three-edge triangular courtyard. Checking just its extents would have missed the absent corner. The PCB and library now have the full 15 × 10 mm Fab rectangle and a rectangular courtyard with 0.08 mm extra on each side. The pad array is unchanged.

The first repair moved UD1 toward HDMI by 0.105 mm and ED5/6 by 0.120 mm. KiCad passed, but it left only 0.059399 mm at the header and 0.050601 mm at the arrays. A maximum-length RAM alone consumes 0.05 mm per edge. Reject that trial. [REA v223](https://github.com/CopperPilot/rea-hardware/pull/88) now checks a declared engineering allowance separately from actual overlap. We chose 0.20 mm to reserve 0.05 mm for RAM size and 0.15 mm for the neighboring part and relative placement. Factory tolerance confirmation remains open.

The selected trial moves UD1 north 0.250 mm, CD4 north 0.186 mm, CD7 north 0.260 mm and CD11 north 0.120 mm. Eight top-side C970028 clamps replace ED5/6 at the original TMDS signal land centers. Each has a short return through an F.Cu to In1.Cu microvia. The [Tech Public drawing, pp. 1 and 4](https://xonstorage.z8.web.core.windows.net/pdf/techpublic_tpesd0p2rf02ls_apr22_xonlink.pdf) gives a bidirectional part, 0.2 pF typical and 0.30 × 0.25 mm lands on 0.40 mm centers. Clamping behavior, solder process and HDMI eye still need validation. The new footprint uses nominal geometry without a supplier STEP model.

| Local gate | Before | Selected |
|---|---:|---:|
| UD1 to DP40 nominal body gap | −0.045601 mm | 0.204399 mm |
| UD1 to closest HDMI clamp body | 0.035601 mm | 0.215601 mm |
| UD1 to CD7 land | 0.195601 mm | 0.205601 mm |
| Vias, all nets | 1,061 | 1,066 |
| Route length | 3,987.69 mm | 3,983.36 mm |
| Geometry screen errors / warnings | 34 / 11 | 34 / 12 |
| H616 DDR nets flagged for spacing | 43 | 43 |

The local optimization moved connected copper together, constrained track angles and clearances, penalized new close neighbors and preserved pair lengths. Each solve had a 25 second solver limit. A trial matching planar lengths exactly left DQS3 with 0.3584 mm of endpoint skew because its legs use different via spans. The selected 0.165 mm planar offset leaves 0.1934 mm including vias, within the 0.20 mm project screen with only 0.0066 mm spare. Modeled delay skew improved from 0.2442 to 0.0797 ps. DQS2 fell from 0.0622 to about 0.0003 ps. CK and DQS0/1 remain below 0.001 ps in the board model. No package delays are included.

The [route audit](checks/routing.json) shows DQS1 coupled share rising from 76% to 80% and DQS3 from 84.5% to 87.1%. DQS0 still scores zero. CK falls from 93.5% to 93.2%, DQS2 from 69.2% to 69.1%, and the fourth HDMI pair from 94.0% to 93.6%. The DDR plane screen reports zero misses, but a stricter centerline test against the filled adjacent layer finds DQS3_N on In2 outside In1 copper for 1.7955 mm versus 1.3279 mm, including antipads. DQS1_N on B.Cu goes from 0.6510 to 1.0088 mm outside In8 copper. Review returns and transition stitching before signoff. Impedance remains conditional on factory stack-up and actual coupled geometry.

## Release decision

The [JLCPCB spacing table](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) recommends 1.0 mm between a chip 0201 and BGA. CD7 measures 0.205601 mm. The eight two-pin DFNs are outside the automatic spacing classification. Their closest land is 0.190601 mm from the memory body. Applying the chip recommendation provisionally would flag all eight. The fixed HDMI pad edge at Y 97.520 and RAM edge at 98.785601 leave 1.265601 mm. Even with zero connector clearance, a 0.65 mm vertical land pattern plus 1 mm needs 1.65 mm. This rules out satisfying that proxy in this row. Ask the assembler for the appropriate DFN class and acceptable BGA proximity before relying on it. A different placement topology remains possible.

The [finding register](checks/register.csv) contains 89 requirement or guidance rows, 140 heuristics and 68 missing evidence rows. The nominal collision is resolved. There are 38 spacing recommendations below target and 41 unclassified SMDs, up from 35 after replacing two arrays with eight DFNs. USB1 still lacks a computable differential impedance, and the eight USB conductors have three or four vias each including branches. Decoupling still flags 30 distant capacitors, 13 pads without a local via and six rail shortfalls. The 31 TI DDR comparisons remain heuristics for this controller.

[Updated sensitivity](checks/sensitivity.json) uses the [earlier assumptions](H616.md#clock-choice-and-bounded-sensitivity). Worst data-to-strobe mismatch decreases from 104.65 to 103.33 ps. The command/address upper bound increases from 107.76 to 109.75 ps. At 792 MHz and 50 ps assumed uncertainty the read, write and CA residuals are +6.04, +93.57 and +246.56 ps. At 100 ps the read residual is −43.96 ps even at 600 MHz under the fixed-bin assumption. These estimates cannot establish a safe boot rate or production electrical margin.

## Verification and cost

Run `python3 tools/check_memory_body.py`, then `python3 tools/check_design.py --prototype` and `python3 tools/check_design.py` with KiCad 10.0.4 and REA v223. The last two should fail while the above gates remain open. [ERC](checks/tauerc.json), [saved DRC](checks/tausaved.json) and [fresh refill](checks/taurefill.json) have zero warnings, errors, opens or parity findings. Saving the refill reproduced the exact PCB hash.

The isolated [engineering export](checks/escape-manifest.json) retains the 65 × 30 mm outline, ten layers, existing via sizes and first-order HDI. [Package checks](checks/package.json) compare 17 plots including all ten copper layers and three drill files against a fresh export. All 201 placements are top-side and match 73 BOM rows. Factory-specific rotation, paste and via fill still need review. The export is withheld from fab/.

[Stock snapshot](provisional.csv) and [five-set gate](checks/live.json) cover 72 distinct codes including 68 extended parts, without loss allowance. C970028 had 183 JLCPCB and 180 LCSC parts against 40 needed. Five sets of clamps cost $2.104 versus $0.383 for the removed arrays, a $1.721 increase, plus 30 extra placements and one extra extended code. The refreshed parts-only total is $252.17 at first-tier prices. No new PCB process is assumed. Boards, assembly, setup, loss, tax, shipping and test are excluded. No supplier quote, order or bring-up result.
