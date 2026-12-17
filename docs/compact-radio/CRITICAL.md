**Superseded by the [H616 review](H616.md). The 15 mm memory package collides with DP40. Keep fabrication on hold.**

# Critical design gate • fabrication hold

Run `python3 tools/check_design.py` with KiCad 10 and [REA v219](https://github.com/CopperPilot/rea-hardware/pull/84) installed. The command first checks every sheet, saved and refilled copper, parity and project exclusions. It then requires `board.critical` to pass. For a fast electrical trial use `rea-hw gates . --only board.critical --offline --json`. The [profile](../../rea/critical.json) records each endpoint and limit. Only one main PCB is supported.

## Historical v219 decision

[The critical check failed](checks/v219.json). On unchanged 65e69ef copper, reviewing the actual refill raises decoupling findings from 45 to 50. Of 38 capacitors, 30 exceed the distance screen. Fourteen pads miss the local via screen and six rails lack local coverage. There are still 34 spacing pairs, 35 footprints awaiting classification, 31 DDR findings, 18 USB findings, one unresolved group impedance and eleven missing electrical cases.

![CP4 and CP8 via positions relative to the In5 fill](fill-contact.png)

The previous check credited any via spanning a plane layer. CP4, CP5, CP7, CP8 and CS6 have nearby vias outside their rail fills. The nearest qualifying vias to CP4 and CP8 are 10.72 and 1.60 mm from the pads. The image measures a different distance, from the nearby via center to the nearest fill edge. These components may feed a regulator or a remote load through traces. Check their function and loop before relocating them. A separate 0.01 mm grid search inside 0.69 mm of CS4, CD1, CD3, CD8 and CD9 found no clear direct through-via placement into the existing fill with other copper fixed.

## Baseline and first intervention

Compare the [33b02ab measurements](checks/critical-before.json) with [the trial](checks/placement.json) using the same code and limits. Each electrical run took under eight seconds locally. None of the following rows may be waived by a clean KiCad result.

| Check | Before | After | Required |
|---|---:|---:|---|
| JLCPCB spacing pairs below guidance | 41 | 34 | 0 |
| Unclassified footprints | 35 | 35 | Resolve every applicable part |
| DDR geometry and timing findings | 33 | 33 | 0 plus vendor margins |
| USB path findings across four pairs | 18 | 18 | 0 plus eye evidence |
| Group checks | 2 | 2 | 0 |
| Decoupling findings | 46 | 45 | 0 plus power integrity evidence |
| Missing channel and power cases | 11 | 11 | 0 |

![Top copper before and after](critical.png)

The first seven placement changes left one CD8/CD9 courtyard overlap and four hole-clearance violations. Moving CD8 with CD9 cleared the overlap. The UART5 RX and 3.3 V vias needed a 0.047 mm shift on each axis. Moving CS11 left then fouled HSDA and ground. Moving it up 0.075 mm cleared the pair. CS10, CS12, CS13, CS15, R18, R33 and CD9 meet the screened setback. CS12 is slightly farther from its supply ball. The two BGA bodies leave 4.92883 mm across the U4/U5 corridor. A 3 mm body with 1 mm each side requires 5 mm. Centering alone falls short by 0.07117 mm.

CD4 kept its direct connection to UD1. A 0.25/0.15 mm plated through via in the existing trace lands inside the In5 DRAM fill. Pad-to-via distance fell from 1.088 to 0.299 mm. The adjacent GND void under the supply trace grew by 0.574 mm. No change in projected gaps on high-speed nets or in DDR and USB gate metrics. Total vias rose from 1,064 to 1,065. The same 1+8+1 stack, ten layers, 65 × 30 mm outline, BOM and connector positions remain. No extra manufacturing process assumed. No quote.

KiCad ERC, schematic parity, saved and refilled DRC have no findings. Local rehearsal matched 17 Gerbers and three drills against independent exports, including 302 front microvias, 803 plated through holes, 12 plated slots and 10 nonplated holes. The package and sourcing checks passed. Published fabrication files remain historical.

## DDR routing trial • current hardware

[REA v218](https://github.com/CopperPilot/rea-hardware/pull/83) separates the path to memory from the resistor branch and counts via travel consistently. This corrected the original 20.08 mm control spread to 15.45 mm on unchanged copper. Compare [2bef391 remeasured](checks/ddr-before.json) to the [same-version result](checks/ddr-after.json) with identical limits.

![Top projection of the two data paths and ODT1](ddr-paths.png)

| Board measurement | Before | After |
|---|---:|---:|
| DQ17 length and estimated flight | 19.238 mm, 131.0 ps | 14.747 mm, 101.7 ps |
| DQ19 length and estimated flight | 17.263 mm, 117.2 ps | 11.620 mm, 80.3 ps |
| ODT1 path to UD1 | 35.481 mm | 30.435 mm |
| Control spread, 15 mm limit | 15.45 mm | 10.40 mm |
| DDR findings | 33 | 31 |
| Group findings | 2 | 1 |
| Route quality errors and warnings | 36 and 11 | 34 and 11 |

The data routes changed layers mid-run. Connecting the existing ends on In6 for DQ17 and In2 for DQ19 removed four vias. DQS2 stays at 88.27 and 88.34 ps. Absolute differences from mean strobe flight fell from 42.7 and 28.9 ps to 13.4 and 8.1 ps. DQ19 now arrives earlier in this estimate. Byte 2 main-layer share fell from 88.9% to 81.5%. Uncovered centerline over adjacent ground fell from 1.102 to 0.551 mm on DQ17 In6 and rose from zero to 0.562 mm on DQ19 In2 near the transitions. The group screen reports zero DDR plane misses. Neither metric establishes return-path inductance.

ODT1 formerly ran down to the pull before turning toward memory. Moving the junction up on In7 shortens the memory path but increases planar copper from 35.909 to 37.962 mm. The longer RD2 branch needs a reflection check. No timing signoff. A further DQ18 trial shortened flight from 149.7 to 115.3 ps but cut byte 2 main-layer share to 70% and introduced a detour warning. It was rolled back. DQ24 added a layer allocation error. The 110 second search on a 0.005 mm grid found no direct escape for DQ4, DQ5, DQ21 or DQ23 with adjacent copper fixed.

All 327 net memberships match. ERC, parity, saved and refilled DRC have zero errors, warnings or opens. The [package rehearsal](checks/package.json) matched independent plots of 17 Gerbers, the job and three drills after timestamp normalization. The drill comparison matched 302 laser holes, 799 plated through holes, 12 plated slots and 10 nonplated holes. All 195 top placements matched the 72 BOM lines and KiCad coordinates and rotations. [Sourcing records](checks/live.json) are a snapshot. No BOM, process, outline, connector or published package changes. No supplier quote. Spacing, USB, decoupling and missing evidence remain as above. Fabrication stays blocked.

## Acceptance criteria and evidence limits

- Screen land and body edges against [JLCPCB spacing guidance](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). Unclassified parts remain visible. Some, including the bare test point, require assembly applicability checks.
- [REA v216](https://github.com/CopperPilot/rea-hardware/pull/81) recognizes 38 audited capacitors instead of 18 after separating stencil apertures from terminals. The first placement trial had 30 distances over 3 mm, nine misses by layer span and six array rails short of the 5 mm coverage target. The refill check above supersedes that via count. Distance alone cannot establish loop inductance or PDN impedance. Review rail ownership before moving shared-rail bulk capacitors.
- Use the TI AM62x benchmark as a layout screen. The remaining DDR flags cover via count, lane transitions and spacing. The current control spread passes the 15 mm screen. H616 package delays, operating rate, training, process corners and LPDDR4 read, write and command margins still need validation.
- Local USB review limits are 0.25 mm and 2 ps within each orientation, 50% minimum weaker-leg coupling outside the ball field, 90 Ω nominal and 2 mm maximum estimated branch. These are project screening criteria. The graph measures all protector pads, including the far one. USB1 has 6.1% coupling, 16.35 ps worst skew, a 14.16 mm maximum branch and unresolved impedance. The earlier study reported only the nearest protection pad. Measure eye margins using the actual termination, package, protection, connector and channel.
- The profile lists eleven simulation cases. REA checks the input digest, declared margins, units, model identifiers and report hashes. This validates supplied evidence metadata only. It does not run a solver or review the report. No results were supplied. Require model-backed analysis and independent review before release. No physical build or bring-up has occurred.
