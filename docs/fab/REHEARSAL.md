# Release rehearsal

**Rehearsal, not for order.** Run 1 on 29 Dec 2026: board D `d68_1_e71` (5d2fd909, 12 open), commit d50dc80 of `fab/rehearse-d`, pipeline v411.
Command: `tools/release.py`. Result: **FAIL, 33 of 101 rows; test suite 35 failed, 1286 passed.** The next full run waits for a board with 0 open.
The open nets are not listed. "Fixed" means fixed on this branch after run 1. Newer boards of D already mend part of group a; only the next run tells which.

## a) Must change in the layout

T = `python -m pytest tools/...`, G = gate in `release.py`.

| Item | Command | First line of the output |
|---|---|---|
| R1.02 | T `test_ball_vias_6l.py::test_the_board_itself`, `ball_vias.py`, G board.routability | Minimum through bore to array land gap 0.087689 mm below 0.1 mm (U1.L14) |
| R1.03 | T `test_process_6l.py::test_nominal_hole_to_trace_clearance` | drill on B.Cu to a WL line, pad to UART5_TX_PH2, more |
| R1.03, R8.02 | T `test_limits_6l.py::test_process_of_this_board`, `process_checks.py` | 1 drill circles cross individual top SMD land edges |
| R1.03, R8.02 | T `test_power_6l.py::test_bore_edges_on_both_faces_and_via_pair_spacing`, `test_process_6l.py::test_ddr_fill_after_refill` | 3 nominal via land pairs below 0.10 mm including 3 on one net |
| R1.02 | T `test_process_6l.py::test_jlc_process_and_array_escape` | board.routability FAIL, the U1.L14 bore again |
| R3.03 | T `test_fitted_parts_6l.py::test_fitted_pin_and_land_tables` | 3 front copper features inside package exclusion, TF1 area side_middle |
| R4.01 | T `test_power_6l.py::test_power_contacts_and_efuse`, `local_power.py` | U7.3 to RP4.2 3.56 mm, 2 allowed; no local track U8.10 to C48.1, U8.6 to C47.1 and C49.1 (U2.1 to LP2.2 is no longer asked for) |
| R4.06 | T `test_fitted_parts_6l.py::test_cc_diodes_and_ground_returns` | 9 signal vias to a CC clamp, 2 allowed; 146.6 mm to the load |
| R4.07 | G board.decoupling | supply vias: none joined at CP10, CS12, CS13, CS18, CS19; CC6 2.00, CC1 1.78, C43 0.82 mm of 0.7 (`cap_vias.py` on base_d24) |
| R4.09 | `make_critical.py`, radio reserve | 27.9 mV of 30 at UW1.9 (base_d24, not run 1) |
| R5.01 | T `test_control_paths_6l.py::test_controls_survive_refill_...`, `control_paths.py` | HSCL 166.7 and 138.2 mm of 95; whole SD clock 50.97 of 50.8 |
| R5.01 | T `test_cec_6l.py` | HDMI1.14 to ED7.4 25.56 mm, 22 allowed |
| R5.01 | T `test_rf_6l.py::test_local_bypass_and_phy_land_escapes` | CS9.1 gap 0.0948 mm, 0.10 needed |
| R5.01 | T `test_sd_protection_6l.py`, 2 tests | TF1.1 15.91 mm off the clock, 12.7 allowed |
| R6.02 | DRC saved and refilled | 14 warnings: isolated_copper 8, track_dangling 4, lib_footprint_mismatch 2 (U6, DP40) |
| R6.03 | T `test_dram_clock_6l.py`, `ddr_limits.py`, G board.ddr | DDR_DM1 2 vias, DDR_DQ10 0; DDR_DQ4 over joined antipads at (155.36, 106.03) |
| R6.03 | T `test_bus.py`, `vref_space.py`, `command_space.py` | pours at DDR_DQ12, DQ14, A3, USB0_DP, HTX0. DDR_VREF 0.159 mm to GND. DDR_RAS_N 0.100 mm to DDR_CAS_N |
| R6.04 | T `test_usb_6l.py::test_usb_c_physical_paths_and_sections` | longest gap 0.337 mm, 0.1 allowed |
| R6.06 | T `test_reference.py::test_actual_clock_reference_away_from_vias`, G board.high_speed | +1V8_AVCC fill on F.Cu 0.2255 mm from a controlled track (name cut off in the log), 0.3000 needed, at (160.7, 98.85) |
| R6.07 | T `test_orientation_6l.py::test_fixed_antenna_window_...` | U2 LX3 0.173 mm beside the feed, 0.26 held. Its length: see "To decide" |
| R6.12 | 3D check | no model on LP1 to LP3, L2, L3, U8, U10, ED20 to ED27: update these footprints from the library |
| R6.15, R8.09 | T `test_orientation_6l.py::test_board_level_pin_one_marks` | ED12: dot 3.15 mm from pin 1. U4: 2.12 mm, nearest to C1. Same on base_d24 |

T `test_header_6l.py::test_id_bus_...` fails for an open net only (I2C2).

## b) Described the old board

Each test whose expectation or input was changed:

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

### To decide, nothing changed

**Antenna feed length**, `test_orientation_6l.py::test_fixed_antenna_window_...`: 20.80 mm, 20.51 allowed. It costs 0.007 dB. A longer limit has no source ([COMMON_ROWS.md](COMMON_ROWS.md)): shorten it by 0.29 mm, or the owner decides.

**SMD lands beside plated holes**, `test_control_paths_6l.py::test_moved_resistors_...` (since 30 Dec replaced by the record `rea/tht-smd-6l.json`): R6.2 to DP40.35 0.155 mm, RP7.2 to TYPEC2.1, more. 2.03 mm asked.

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
| R3.04 | G sourcing.bom | C5365289 (U1) stock unverified; C106226, C114218, C17531353 LCSC stock 0. Record the date |
| R6.08, R8.07 | G board.critical, board.prototype | missing review for 01.01, more; 174 open errors. Needs the fingerprint |
| R8.01, R8.08 | JLCDFM | not run on this board |
| R8.03, R8.09 | `review_package.py` | OPEN: no record of JLCPCB's preview of this CPL. 46 parts to look at |
| R8.04, R8.11 | `review_package.py` | fab/SHA256SUMS is not that of this export |
| R8.04 | G fab.package | Stale side, pad or legend UUID for ED17.1, ED11.1, ED12.1, ED15.1: run again after the profiles are synced |
| R8.12 | `python tools/rescope/branch_rows.py` | prints drafts of waiver rows C1 to C6 with the board's values, or says what is over |
| R2.04, R8.13, R8.14, R8.15 | full run on the release commit | - |

Drafts of the checklist reviews (R8.07), unsigned: `rea/reviews/*.md`, written by `python tools/review_drafts.py CPL.csv`. Run it again on the final board.

Written evidence that `release.py` cannot prove itself (R3.01, R4.04, R4.05, R4.08, R4.10, R5.02, R5.03, R5.06, R5.07, R7.01 to R7.04) is open in its list and has to be checked by hand.
