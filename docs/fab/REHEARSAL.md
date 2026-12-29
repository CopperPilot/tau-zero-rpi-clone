# Release rehearsal

**Rehearsal, not for order.** Run 2 on 29 Dec 2026: board D `g1` (md5 2d774d7c, 0 open), commit e4eed70 of `fab/trial-g1`, pipeline v411.
Command: `tools/release.py`. Result: **FAIL, 28 of 102 rows; test suite 22 failed, 1402 passed.** DRC 0 errors, 0 unconnected, parity 0, ERC 0.
The board carried R40/R41 = 137k/30k, which is parked since. **r40** marks what those values caused. Run 1 (board `d68_1_e71`, 33 of 101 rows) is in the history of this file.

Who cures: **layout** = D's last changes. **rows** = a draft in [COMMON_ROWS.md](COMMON_ROWS.md) that needs review and the owner; until then the limit stands and the row fails.
**done** = cured on a branch, the cure named. **last** = only possible on the final board. **decide** = open question.

## The 28 rows

| Item | Row | What it says | Who cures |
|---|---|---|---|
| R6.10, R8.14 | Copper kept, zones refilled | 2 of 618 zones differ | **done**: KiCad with one thread, `tools/one_thread.py` (fab/release-noise). 7 refills gave one md5 |
| R8.04 | Package: Zones | the same 2 zones | **done**, the same |
| R8.04, R8.11 | Package: Two exports have identical checksums | Gerber zip differs | **done** by the same cure: identical with one thread |
| R8.04 | Package: Gerbers and drill, second plot (G fab.package) | incomplete plotted dots, B_Cu.gbl differs | **done**: one thread for B_Cu, ten pin 1 dots moved, see "After the run". The dots must be placed again on the final board |
| R8.04 | Package: Privacy | zip contains 'h@gsx.eA' | **done**: random match in packed bytes, the check now reads the unpacked files (fab/release-noise) |
| R6.02 | DRC saved | 15 warnings: isolated_copper 6, track_dangling 8, lib_footprint_mismatch 1 (DP40) | DP40 **done** (library land as on the board). The other 14: **layout**, places below |
| R6.02 | DRC refilled | the same 15 | the same |
| R6.02 | check_kicad.py | the same 15 | the same |
| R4.09 | rail_case.py | U8.10 at 5.1 V: -1.608 mV | **r40**. With 45.3k/10k 5.6 mV are left on this copper (fab/true-power, not reviewed). **Layout** adds +5V copper |
| R5.05 | Firmware pin check | U3.5 3.340 V, not 3.30 V within 1 % | **r40**. 45.3k/10k gives 3.318 V |
| R6.03, R6.11 | ddr_limits.py | DDR_DM1 2 vias, DQ10 0; DDR_A0 2, A1 0. Warning: joined antipads 1.50 mm on In1 at (146.19, 105.28) | **rows** B7, B8 |
| R6.11 | G board.ddr | the same | the same |
| R6.03 | vref_space.py | 31 places, nearest 0.141 mm to DDR_A15, 0.202 mm to GND; 4 widths asked | **rows** V1 to V4 |
| R6.03 | command_space.py | 24 nets at 1.03 to 1.73 widths, 2 asked | **rows** B1b |
| R6.11 | G board.high_speed | spread DDR_CA 9.65 mm (waiver 1 allows 10.0), byte 0 2.96, byte 1 2.74 mm of 1.25 | **rows** B5, B6 |
| R6.03 | G board.route_quality | 19 errors: DQS1 pair 0 % side by side and a hairpin; A10, A11, A12, BA1 2.56 to 3.27 times the shortest way, 2.5 allowed; via counts; CA 66 % on F.Cu; 9 lines with odd angles; USB1_DP 2 acute bends | detour **rows** B4, vias B7, B8. Angles, bends, hairpin: **layout** |
| R4.07, R5.01 | control_paths.py | C43.1 to U1.D7 on +3V3: no local route within 11 mm | **rows** B16 (fab/vcc-pg, not reviewed), one cause with C12: the VCC_PG island |
| R4.07 | G board.decoupling | C12 +3V3 6.24 mm, CS13 +1V8 2.14, CS19 VCC_IO 4.23, CS17 GND 1.04 mm to a via, 0.7 allowed | C12 with the row above. CS13, CS19, CS17: **layout** |
| R6.08 | G board.edge_clearance | RE1 0.735 mm from the edge, 1.0 asked | **layout** |
| R3.06 | G kicad.parts | CP26 (C696794) "not its footprint" | **decide**: the land is KEMET's own (parts-audit.md), the gate has no answer for it |
| R3.04 | G sourcing.bom | C106226 LCSC 0 (JLC has 101k); C114218 (TF1) LCSC 4, JLC 0; C17531353 (ANT1) 0 | C106226 **done**: JLC's own stock answers it (fab/jlc-stock, not reviewed). TF1 and ANT1 are real shortages |
| R6.08, R8.07 | G board.critical | 161 open errors: 67 unsigned reviews, 48 pours near controlled tracks, 25 DDR spacing, 24 start sequences, more | reviews **last**. Pours: **layout**, list below |
| R6.08, R8.07 | G board.prototype | 154 of the same | the same |
| R8.07 | G review.design | no review recorded | **last** |
| R8.07 | G schematic.review | no review recorded | **last** |
| R8.09 | Package: Pin 1 seen in JLCPCB's preview | no record of the preview, 46 parts | **last** |
| R8.11 | fab/ in the commit is this export | another export | **last** |
| R8.15 | Test suite | 22 failed | next table |

## The 22 failed tests

T1 = `test_control_paths_6l.py`, T2 = `test_fitted_parts_6l.py`, T3 = `test_sd_protection_6l.py`.

| Item | Test | What it says | Who cures |
|---|---|---|---|
| R6.03 | `test_bus.py::test_no_local_pour_encroachment` | pours beside DDR_DQ12, DQ14, A3, USB0_DP, HTX0, more | **layout** |
| R6.03 | `test_dram_clock_6l.py::test_kept_limits_on_this_board` | via counts, as ddr_limits.py | **rows** B7, B8 |
| R3.03 | T2 `test_fitted_pin_and_land_tables` | TF1 side_middle: 2 copper features in the package exclusion | **layout** |
| R4.06 | T2 `test_cc_diodes_and_ground_returns` | 9 signal vias to a CC clamp, 2 allowed; 134 mm | **layout** |
| R5.01 | `test_header_6l.py::test_id_bus_geometry_...` | form of the I2C2 path | **layout** |
| R6.07 | `test_orientation_6l.py::test_fixed_antenna_window_...` | 2.59 mm, 2.23 allowed | **layout** |
| R1.03, R8.02 | `test_power_6l.py::test_bore_edges_...`, `test_process_6l.py::test_ddr_fill_after_refill` | 9 via land pairs of one net below 0.10 mm | **layout** |
| R1.03 | `test_process_6l.py::test_nominal_hole_to_trace_clearance` | drill to HSDA on B.Cu | **layout** |
| R6.06 | `test_reference.py::test_actual_clock_reference_...` | +1V8_AVCC 0.2255 mm from a controlled track, 0.3000 asked, at (160.7, 98.85) | **layout** |
| R5.01 | `test_rf_6l.py::test_local_bypass_...` | CS10 track 0.20 mm wide, 0.25 asked (waiver 5) | **layout** |
| R5.01 | T3, 2 tests | SDC0_D2 TF1.1 to ED9.4 changes layer 2 times, 1 allowed; 3 of 2 | **layout** |
| R4.09 | `test_five_volt_6l.py`, 2 tests at 5.1 V | U8 share 8.2 mV of 10; lowest rail 8.4 mV of 15 | **r40**. With 45.3k/10k both pass on this copper (fab/true-power, not reviewed) |
| R8.12 | `test_first_board_6l.py::test_the_limits_...` | R9.12 says 4.65, 4.64 calculated | **r40** |
| R5.01 | `test_cec_6l.py` | HDMI1.14 to D17.1 11.08 mm, 5.5 allowed. Behind it, found later: HDMI1.14 to the clamp ED7.4 26.4 mm, 22 allowed | D17.1 **done** on fab/cec-usb, not reviewed. ED7.4: **layout** |
| R6.04 | `test_usb_6l.py::test_usb_c_physical_paths_...` | gap 0.337 mm, 0.1 allowed | **layout**, unless row B15 gets a figure from the reference board |
| R4.07 | T1 `test_controls_survive_refill_...` | C43 to U1.D7 | **rows** B16 |
| R8.06 | T1 `test_moved_resistors_keep_clear_...` | R6, R4, more beside plated holes of DP40 | **decide**, see below |
| R3.03 | `test_stencil_6l.py` | 14 parts C170153, 13 written | **done** here: CS7 is C170153 since 29 Dec |
| R3.03, R8.03 | T2 `test_supplier_orientation_maps_...` | 63 maps, 64 written | **done** here: CS7 lies on the standard land of its new part and needs no map |

## Places for the layout

Isolated copper: slots 280, 103, 102, 101 (GND, F.Cu), VDD_CPU and VCC_IO on In4.
Dangling ends: GND F.Cu (132.42, 101.58), TYPEC1_VBUS (135.655, 96.541), +5V In4 (134.912, 96.621), +3V3 F.Cu (163.04, 94.12), ACC_5V F.Cu (164.981, 116.662), VDD_SYS B.Cu (134.900, 109.006),
+1V8 F.Cu (145.75, 95.55), USB1_DM In2 (137.91, 96.406).
Pours too near a controlled track: +1V35 to DQ12 0.160 and DQ14 0.138 mm of 0.2925; +1V8 to A3 0.218 of 0.2925; GND on B.Cu to all eight HDMI lines at y 98.5 to 98.9, 0.179 to 0.194 of 0.300;
GND on F.Cu to RF_LINE 0.128 of 0.366, to DQ8 0.106, DQ10 0.156, DQ13 0.187 of 0.2925, CAS_N 0.214 of 0.3375; UART0_TX on In2 to USB3_DM 0.103 of 0.324.

## After the run

Package made again from the same copper (`review_package.py`, one KiCad thread):

| Run | Result |
|---|---|
| Before the dots moved | Zones, Privacy and "Two exports" pass, B_Cu.gbl no longer differs. Left of the second plot: 10 pin 1 dots cut by mask openings, 37 to 96 % of the ink there |
| Dots of ED10, ED11, ED12, ED15, ED17, U5, U6, U7, D1, D2 moved to free places, `--once` | second plot passes. DRC 0 errors, 14 warnings, parity 0. Two exports not compared in this run |

Open in the package: only the look at JLCPCB's preview, on the final board.

**LRADC, not among the 28 rows:** run 2 used the 120 mm of an earlier state of fab/quiet-limits. The limit is 95 mm again. g1 has 100.2 mm from U1.L18 to ED17.2 and 95.5 mm to J1.14: **layout**.

**LP1 in the CPL:** 90 degrees on top, the same as the footprint on g1 and on base_d21, and as LP2 and LP3. Pad 1 is LX1 on both. The part has two equal lands and no polarity. Nothing to correct.

## b) Changed so that the checks describe this board

Run 2, on this branch: the counts of `test_stencil_6l.py` (13 to 14) and `test_fitted_parts_6l.py` (64 to 63), both because of CS7. No limit changed.

Run 1:

| Test | Was | Now | Reason |
|---|---|---|---|
| `test_spec_6l.py::test_interface_rotation`, 6 cases, one cause | TYPEC1 at 11.40 mm | 11.09 mm | Moved 0.31 mm west on 28 Dec so that two plugs fit, docs/STATE.md. The other five places are unchanged |
| `test_jlc_preview_6l.py::test_every_part_with_a_direction_is_listed` | its own parts list held unfitted parts | parts marked "do not populate" are left out | CW28 and CW29 are not in the CPL. The expected list is unchanged |
| `test_answers_6l.py::test_the_gate_measures_the_capacitor_...` | every finding on a +3V3 capacitor is about distance | only distance findings are compared | CC1, CC6 and C43 also have no near via. That finding stays unanswered and is in group a |
| `test_answers_6l.py::test_a_half_without_copper_outside_...` | "100%" | the share printed, 50 to 100 | 94 % on D. The 50 % limit is unchanged |

Fixed without touching a test, by `sync_profiles.py` and the merges: `test_manifest_faces_and_dots...`, `test_jlc_6l_placement_axes`, `test_supplier_orientation_maps...` and
`test_placement_export...` ("ED20: stale, duplicate or unsupported supplier pad map"). Run it after every new board.

Also fixed: parity (Description of U9, `sync_board.py`), README, spec.yaml, mechanical.md, hard-constraints.md, TABLES.md.
Left: R3.06, G kicad.parts "1 parts sit on a footprint that is not theirs: CP26 (C696794)". The land is KEMET's own (parts-audit.md); the gate has no answer for it.
Firmware (R5.05): the pin swap needs no new device tree, U-Boot source or image. Both firmware rows pass.

### SMD parts beside plated holes: to decide, nothing changed

`test_control_paths_6l.py::test_moved_resistors_...`: R6.2 to DP40.35 0.155 mm, RP7.2 to TYPEC2.1, more. 2.03 mm asked.

| What JLCPCB publishes | Figure | Page |
|---|---|---|
| Wave soldering | 2.5 mm between SMD and through-hole parts, "should" | blog, mixed-technology-pcb-assembly-combining-smt-and-tht, 24 Aug 2026 |
| Selective soldering | 5 mm round each through-hole pad, 3 to 4 mm "with proper validation" | blog, selective-soldering, 30 Nov 2026 |
| Soldering by hand | none found | - |
| Table for SMD parts | says nothing about through-hole parts | help, minimum-spacing-for-smd-components, 9 Sep 2026 |
| JLCDFM "tht to smd" | danger under 2.03 mm, warning under 3.05 mm | viewer, read 21 Dec 2026 |

**Which method they use is not clear from their pages.** The assembly FAQ (9 Sep 2026) says parts marked "wave soldering" in the library "will be assembled manually" and charges a hand-soldering fee per joint.
The capability page says through-hole parts "are assembled using wave soldering". The fixtures page (9 Sep 2026) has fixtures that cover SMD parts in the wave, without a distance.
If it is by hand, no published figure is broken. If it is the wave or a selective nozzle, the layout misses 2.5 or 5 mm by far, and 2.03 mm would not be enough either.

`base_d24`, SMD parts under 2.03 mm from a plated land of another part (77 different parts, some near two connectors). Solder side is B, all four connectors stand on F:

| Holes of | Solder side: parts, under 1 mm, under 0.5 mm, nearest | Component side: the same |
|---|---|---|
| DP40 | 19, 10, 2, 0.155 mm (R6) | 6, 4, 1, 0.220 mm (UW1) |
| TYPEC2 | 18, 8, 4, 0.274 mm (CE1) | 7, 4, 1, 0.312 mm (U6) |
| TYPEC1 | 15, 6, 2, 0.409 mm (TP8) | 3, 2, 0, 0.551 mm |
| HDMI1 | 11, 5, 2, 0.105 mm (CC7) | 5, 4, 1, 0.301 mm (RP3) |

DP40 is the only part with nothing but plated holes. The other three are SMD parts with plated shell tabs. Whether JLCPCB solders those tabs in the reflow oven or afterwards is not published either.
Earlier JLCDFM runs always rated this check: 95 danger and 5 warning on the board of `edge-v299`, 78 and 22 on `pwm1-v384` and later, 84 and 16 on M of 28 Dec. The two always add up to 100, so the list is cut off there and the true number is higher.
None of the runs was a refusal by JLCPCB: it is their automatic screen. On the Kononenko-K board 25 parts stand under 2.03 mm, the nearest (0.35 mm) at a test point, which nobody solders. So it is no precedent for a header.
**Question for JLCPCB, asked by the owner with the order (R8.06):** how DP40 and the shell tabs are soldered when SMD parts stand within 2.5 mm on the solder side.

## c) Only on the final board

| Item | Command | First line of the output |
|---|---|---|
| R1.01, R1.05, R8.06, R8.10 | quote page | order settings and price not recorded |
| R3.04 | G sourcing.bom | stock on the day of the order. Record the date |
| R6.08, R8.07 | G board.critical, board.prototype | missing review for 01.01, more; 161 open errors in run 2. Needs the fingerprint |
| R8.01, R8.08 | JLCDFM | not run on this board |
| R8.03, R8.09 | `review_package.py` | OPEN: no record of JLCPCB's preview of this CPL. 46 parts to look at |
| R8.04, R8.11 | `review_package.py` | fab/SHA256SUMS is not that of this export |
| R8.12 | `python tools/rescope/branch_rows.py` | prints drafts of waiver rows C1 to C6 with the board's values, or says what is over |
| R2.04, R8.13, R8.14, R8.15 | full run on the release commit | - |

Drafts of the checklist reviews (R8.07), unsigned: `rea/reviews/*.md`, written by `python tools/review_drafts.py CPL.csv`. Run it again on the final board.

Written evidence that `release.py` cannot prove itself (R3.01, R4.04, R4.05, R4.08, R4.10, R5.02, R5.03, R5.06, R5.07, R7.01 to R7.04) is open in its list and has to be checked by hand.
