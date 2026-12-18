# Preliminary JLCDFM review · 18 December 2026

**Fabrication hold.** Automated factory-tool results only. No engineer disposition, order or confirmed quote. Use the [board at 430c194](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/430c194/hardware) for this comparison. No copper changed.

## Placement export defect

JLCPCB detected 30 × 65 mm and ten layers. The original package passed the local check, but the shared placement preview showed every component translated away from the PCB. The [REA v224 correction](https://github.com/CopperPilot/rea-hardware/pull/89) matches the CPL origin to the absolute Gerbers and drills. For this board add 116 mm to X and subtract 90 mm from Y. UD1 goes from (42.9833, −16.2856) to (158.9833, −106.2856) mm. The [new package comparison](checks/jlcdfm/package.json) confirms zero stale placements and no plot mismatches. The regenerated CPL is byte-identical to the corrected upload. [All 73 matched lines](checks/jlcdfm/bom-map.json) agree with the intended LCSC codes at all 201 references. This does not prove rotation, pin numbering or solderability.

The [file hashes](checks/jlcdfm/manifest.json) separate the original upload, coordinate fix and rotation experiment. Do not send the historical fab/ files or the original outline-relative CPL to production. The older [escape report](ESCAPE.md) documents why the new memory and protection geometry was chosen.

## Bare-board interpretation

The [viewer mapping](checks/jlcdfm/initial-mapping.json) lists all three drill layers as plated. The actual Excellon headers specify non-plated holes, plated through holes, and 307 blind 0.10 mm laser holes from F.Cu to In1.Cu. Verify the CAM mapping before changing copper to satisfy any drill finding. The board contains 756 through vias at 0.15 mm and three at 0.33 mm. We found 397 through-via centers and 300 blind-via centers within top SMD lands. Confirm the fill, cap and planarization process.

The [PCB report](checks/jlcdfm/pcb-first.json) uses generic alert thresholds and caps displayed results. A [trace width sample](checks/jlcdfm/width.json) flags 0.09 mm against a 0.10 mm danger threshold. The first [mask clearance danger](checks/jlcdfm/mask.json) reads 0.07 mm. Investigate copper and mask tolerances with the selected process. The automated panel counts cannot be treated as exhaustive or as approved HDI limits.

The [online calculation](checks/jlcdfm/quote-observed.json) showed $406.79 for five bare boards at 1.6 mm, ten layers, one-step HDI, ENIG and 0.15/0.25 mm mechanical vias. It retained 1 oz inner copper despite the design's 15.2 µm copper. Lamination and buried vias showed manual quote. Do not use this as a confirmed price or impedance stack. It excludes assembly and shipping.

## Assembly findings

The [SMT summary](checks/jlcdfm/smt-summary.json) lists 24 collision and 18 spacing dangers. The [collision test](checks/jlcdfm/collisions.json) inflates packages. Inspect the [spacing distances](checks/jlcdfm/spacing.json) separately. UD1 accounts for eight zero-gap pairs and the clamp group has four zero-gap pairs and one 0.02 mm result. The other five spacing dangers are DP40/D1, CP26/D17, DP40/D2, DP40/ED4 and ED12/ED7. [Pin-to-pad results](checks/jlcdfm/pin.json) are capped at 50 displayed rows out of 66. Verify part orientation and supplier model axes before moving the BGA or changing any interface.

## Isolated rotation test

![Same land centers overlaid with two sets of body axes](checks/jlcdfm/placement.png)

The first project continued to report the old geometry after a replacement CPL. For an independent comparison we uploaded the byte-identical Gerber ZIP and BOM to a second JLCDFM project and used only the corrected coordinates and trial supplier rotations. UD1 changed from 270° to 0° and ED20–27 from 0° to 90°. The illustration reconstructs nominal projections from pad coordinates and the two orientation hypotheses. It is not a supplier rendering.

| JLCDFM displayed dangers | Absolute coordinates | Rotation trial |
|---|---:|---:|
| Component spacing | 18 | 9 |
| Collision under inflation | 24 | 21 |
| Pin without pad | 50 displayed of 66 results | 0 |
| Component to edge | 35 | 35 |
| Lead to hole | 50 | 50 |
| Lead area overlap | 50 | 50 |

[Second SMT report](checks/jlcdfm/smt-rotated.json) and [spacing rows](checks/jlcdfm/spacing-fresh-project.json) put UD1 to DP40 at 0.20 mm and UD1 to seven clamps at 0.22 mm. All displayed zero-gap pairs disappeared. The five other dangers remain, plus ED24/25, ED26/27, ED20/21 and ED22/23 at a displayed 0.20 mm. Threshold rounding and component-specific tolerances need a factory decision. The [inflation screen](checks/jlcdfm/collision-rotated.json) still flags UD1 against DP40. A positive nominal gap alone does not settle this.

The [hole check](checks/jlcdfm/hole.json) shows zero distance from UD1 leads to 0.10 mm holes. This is consistent with intentional laser via-in-pad construction. The [lead overlap check](checks/jlcdfm/lead.json) shows 0.64 for U1 against a 0.75 danger threshold. Ask CAM to verify BGA land and solder-mask geometry before resizing pads. The [inner edge](checks/jlcdfm/inner.json) and [board edge](checks/jlcdfm/edge.json) results remain open. The displayed tables are capped and cannot establish the total number of defects.

**Do not apply these angles globally.** Zero pin misses cannot distinguish a 180° reversal of a symmetric ball grid. Verify the supplier model against UD1 A1 at (154.583260, −99.465601) mm in the front copper Gerber and obtain CAM confirmation. The trial CPL stays outside the published package. No supplier acceptance of the spacing, HDI or electrical design is implied.

## Numbered pad check and fresh browser run

**Use the [REA v225](https://github.com/CopperPilot/rea-hardware/pull/90) angle calculation for engineering review.** The 90° trial above reversed the two clamp pad numbers. Bidirectional protection made this invisible to the missing-pad check. The [project pin maps](../../rea/tau-zero-rpi-clone.jlc-pads.json) bind the supplier part and footprint to specific references. Compare all numbered centers in KiCad coordinates against the corresponding EasyEDA library geometry. Only one quarter-turn orientation may match within the 0.025 mm engineering tolerance. This tolerance compares library geometry only.

| Part | Angle used in review | Maximum center error | Error after 180° reversal |
|---|---:|---:|---:|
| C2912103 UD1, 200 balls | 0° | 0.020 mm | 16.241 mm |
| C970028 ED20–27, two terminals each | 270° | 0 mm | 0.400 mm |

UD1 A1 is upper left, at X154.583260 Y−99.465601 in the copper plot. The supplier library places A1 at (−4.40, −6.83) mm relative to its center in Y-down coordinates. The browser did not show a usable UD1 body marker. The library result still needs production orientation confirmation. The pink clamp markers in these JLCDFM captures move from the RAM side to the HDMI signal side.

![90 degree trial with lower pin markers](checks/jlcdfm/angle-90.png)
![270 degree trial with upper pin markers](checks/jlcdfm/angle-270.png)

A new JLCDFM project named tau-pinmap used the original Gerber ZIP under a new filename, unchanged BOM and the v225 CPL. The [local package check and upload hashes](checks/jlcdfm/numbered-package.json) cover 201 top-side placements, 17 plots including ten copper layers and three drills. All 73 BOM rows matched the previous supplier codes. The [browser report](checks/jlcdfm/numbered-summary.json) still shows zero pin-without-pad dangers, [nine spacing dangers](checks/jlcdfm/numbered-spacing.json) and [21 inflation dangers](checks/jlcdfm/numbered-collision.json). See also [lead overlap](checks/jlcdfm/numbered-lead.json) and [lead to hole](checks/jlcdfm/numbered-hole.json). This is an assembly rerun on identical copper. No clearance improvement is claimed. Only the nine explicitly mapped placements have the new pin-map gate. Keep fabrication on hold.
