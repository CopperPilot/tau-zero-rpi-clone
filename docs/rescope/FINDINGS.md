# Open findings of the release runs, 30 Dec 2026

Kept current for h12b and h13. h13 is not released yet and has not been measured; h14 follows it and is planned as the board to be ordered.

Run: `relh9` (v420, commit d08624f): FAIL, 18 of 103 rows, 57 tests failed. "h12b" is the run `relh12` on D's board h12b (md5 1b384b66, v420, commit c7541c3, before the merges of 30 Dec), finished: FAIL, 22 tests failed and 1579 passed. Its values are measured, not expected.
Reference: Kononenko-K H616_DDR3, boots by its author's report, 4 layers, 0.55 mm thick. It shows that a value can work, not how much margin it leaves. "B" rows are drafts in COMMON_ROWS.md; none is accepted.

## 1. Copper

| # | Finding on h9 | Measured h9 / h12b | Limit | Class |
|---|---|---|---|---|
| 1 | C12, no joined +3V3 via | none / none | 0.7 mm | **goes to D for h13.** Fallback draft B16 (VCC_PG at most 5208 mOhm; 2149 on h10): calculated from an average load of 12 mA, not a published limit |
| 2 | CS13, supply via | 2.07 / 1.25 mm | 0.7 mm | **goes to D for h13.** D sees no place. No row drafted |
| 3 | CS19, no joined via | none / none | 0.7 mm | **goes to D for h13** |
| 4 | DDR_VREF to a GND pour, (158.69, 106.61) | 0.190 / 0.190 mm | 4 W; reference 0.254 mm | **goes to D for h13.** No support under 0.254 mm |
| 5 | DDR_VREF to a GND pour outside the ball fields, (160.01, 103.56) | 0.315 / 0.315 mm | 0.40 mm (4 W) | **goes to D for h13** |
| 6 | DDR_VREF, 27 other gaps in the ball fields | GND 0.967 W, +1V35 1.102 W, signal copper 0.154 mm, signal pad 0.141 mm / the same | 4 W | **draft rows V1 to V4** (0.656 W, 1.012 W, 0.14 mm, 0.103 mm), source: reference board only. The guide itself asks 4 W. Inside: **yes** |
| 7 | DDR_DQ13 beside +3V3 on F.Cu | 0.801 / 0.941 W | 2 W; B1a 1.02 | **goes to D for h13.** Not inside B1a |
| 8 | DDR_DQS0_P beside STATUS_LED on In2 | 1.36 / 1.59 W | 4 W; B2 2.0 | **goes to D for h13.** Not inside B2 |
| 9 | DDR_DQS1_P beside its neighbour | 1.377 / 2.028 W | 4 W; B2 2.0 | **cured in h12** as far as B2 goes; B2 is still needed |
| 10 | Other data lines under 2 W | least 1.026 W / the same | 2 W | **draft row B1a** (1.02), source: reference 1.026. Inside: **yes** |
| 11 | Command lines under 2 W, 24 of 25 on h12b | least 1.031 W / the same | 2 W | **draft row B1b** (1.016), source: reference 1.016. Inside: **yes.** These lines are not trained |
| 12 | Other DDR pairs under 4 W | least 2.028 W / the same | 4 W | **draft row B2** (2.0), source: reference 1.202 on CK_P. Inside: **yes** |
| 13 | 52 DDR vias far from a GND via | 2.272 mm / the same | 0.635 mm | **draft row B3** (review: only 2.32), source: reference 2.632, 53 vias. Inside: **yes.** Its board is 0.55 mm thick, ours 1.0 mm, so our via inductance is about twice as large; the row must say so. Coordinator decides with the reviewer's word |
| 14 | Longest detour in the command group (A10, A11, A12, BA1 are over the limit) | 2.56, 2.98, 2.87, 3.27 / the same | 2.5 | **draft row B4** (3.74), written as the figure of the group. Source: reference 3.744 (BA1). Inside: **yes**, our longest is BA1 3.27. A10 and A11 alone are longer than there (2.431 or less) |
| 15 | Byte 0, length spread | 2.96 / 2.96 mm | 1.25 mm | **draft row B5** (3.0), source: reference 3.12. Inside: **yes** |
| 16 | Byte 1, length spread | 2.74 / 2.74 mm | 1.25 mm | **draft row B6** (3.0), source: reference 6.22. Inside: **yes** |
| 17 | Byte 1, via counts (DM1 2, DQ10 0) | 2 / 2 | 0 | **draft row B7** (2), source: reference 2, the same lines. Inside: **yes** |
| 18 | Commands, via counts (A0 2, A1 0) | 2 / 2 | 1 | **draft row B8** (2), source: reference 2. Inside: **yes** |
| 19 | DDR_CA on its main layer | 66.3 / 66.3 % | 70 % | **draft row B19**, being written; source: reference 65.9 %. Inside: **yes.** No standard asks for the 70 % |
| 20 | Holes in the DDR reference plane from joined antipads | 2.275 and 1.61 mm / the same | none | **draft row B20** (2.28), being written; source: reference 2.36 mm. Inside: **yes** |
| 21 | C54 (47 uF, VDD_SYS) to its ball | 4.1 / 4.1 mm | 3 mm | **goes to D for h13.** Draft B17b is **rejected**: 5 mm was our own number, without support |
| 22 | CS6 (10 uF, VDD_SYS) to its ball | 3.05 / 3.05 mm | 3 mm | **goes to D for h13.** Draft B17c is **rejected**, as 21. It lacks 0.05 mm |
| 23 | C53 (22 uF) to the SoC, no capacitor at LP2 | 3.4 mm / moved to LP2 | 3 mm | **cured in h12** |
| 24 | CP7 (10 uF, VDD_CPU) to its ball | 6.0 / 3.4 mm | 3 mm | **goes to D for h13** |
| 25 | CP10 (10 uF, +1V35) to the SoC | 9.0 mm / no longer reported | 3 mm | **cured in h12.** B17d is not needed |
| 26 | HTX0_P, HTX1_N, HTX2_P, HTXC_N not over GND | 0.70 / 0.70 mm | 0.5 mm | **goes to D for h13** |
| 27 | WL_SDIO_CLK over supply planes instead of GND | 12.5 / 12.5 mm | 0.5 mm | **draft row B23, calculation only. Not applied, stays red. Another route is being tried on a copy, else a question for the owner.** No path over GND in h13. Overshoot 0.04 to 0.81 V of 0.5 allowed, by the driver assumed: not provable. Hold is not provable either. Two published guides allow a supply plane with capacitors at the ends; VDD_CPU has none nearer than 8.9 mm. First board: BRINGUP 11.16 |
| 28 | Bodies of DP40 and UW1 | 0.14 / 0.14 mm | 0.2 mm, the pipeline's own allowance without a publisher | **question for the owner (B24, figures in COMMON_ROWS.md).** Shorter lands on UW1 (B25) are refused. UW1 cannot move, so h13 and h14 keep 0.14 mm. Worst corner by the drawings -0.035 mm, with the header held away +0.02 to +0.06. JLCPCB's article asks 0.3 mm and it stocks no narrower header |
| 29 | CS11 land to a foreign track | 0.0894 / 0.0965 mm | 0.10 mm | **goes to D for h13** |
| 30 | SD clock, layer changes | 3 / 3 | 2, our own figure of 24 Dec | **draft row B22** (3), for the number of vias of the clock only, not for the 4 of D0 and CMD. The coordinator applies it with the figure of the release board. Calculated: the three vias add at most 0.08 V of peak and 77 ps. **Open beside it, not provable:** peak voltage (up to 1.54 V over VDD of 0.3 allowed, by the driver assumed; 0.58 V with RS4 = 33 ohm, decided for h14), hold, set-up of D0 (5.93 of 6 ns in one corner; 6.28 without vias). First board: scope at TF1.5 |
| 31 | SD_D3, contact to clamp ED9 | 2 layer changes / passes | 1 | **cured in h12** |
| 32 | I2C2 (ID bus) | 0.10 mm wide and on In3 / 0.13 mm, still on In3 | 0.13 mm; F.Cu, In2, B.Cu | **goes to D for h13** (layer; the width is cured) |
| 33 | Via lands of one net too close (2 tests) | 11 pairs / 1 pair, +5V at (131.77, 100.13) and (131.77, 100.50), 0.07 mm | 0.10 mm | **goes to D for h13** |
| 34 | USB3 over a slot in In3 | 0.337 / 0.337 mm | 0.1 mm | **draft row B15** (0.35), source: USB 2.0 7.1.6.2, 70 to 110 ohm at 400 ps; the 0.35 is our calculation from it. Inside: **yes** |
| 35 | R6, R4 beside DP40 | R6 0.28 mm (h9) / R6 0.38, R4 0.68 mm | 2.03 mm | **explained, not ordered from D** (coordinator, 30 Dec). The 2.03 mm is JLCDFM's display, no limit of JLCPCB; no hard figure was found. Explanation in COMMON_ROWS.md, "tht to smd". Since 30 Dec each part under 2.03 mm stands in `rea/tht-smd-6l.json`; a new or nearer one fails |
| 36 | RP7 beside TYPEC2 | under 2.03 mm / 0.79 mm | 2.03 mm | **explained,** as 35. "Cured in h12" was wrong here |

New on h12b, not on h9, all with D for h13: U2.4 taps +1V35 at the inductor and at two places; +1V8 to CS13 0.138 mm wide (0.25); CP15 9.1 mm from its ball; vias of CD11 0.97, CC6 1.05 and CP7 0.72 mm (0.7); CW29 "0.3 mm" from the board edge (that is its courtyard; body 0.635, land 0.40 mm; limit 1.0 mm, our own rule; draft row B21 is not supported, by the reviewer. D is asked whether it can move inwards); slivers at ANT_FEED; DDR_VREF 0.351 mm from ED16 (0.40).

**Package of the h12b run:** the export, BOM, CPL, zip and mask webs pass. Three rows fail: the dots at pin 1 of D1 and D2 are cut by 0.03 and 0.3 % because they stood under 0.20 mm from their own pad (cured in the script that places the dots, tried on h12b: 22 of 22 marks whole); there is no record of JLCPCB's preview; and fab/ in the commit still holds the old export.

## 2. Tools and tests

| # | Finding on h9 | Class |
|---|---|---|
| 37 | `command_space.py` measures nothing, 42 tests | **tool fault, fab/command-v417**, in fab/release. On h12b it measures |
| 38 | `control_paths.py` asks for C43 at U1.D7 | **tool fault, fab/row-b16**, in fab/release. Passes on h12b |
| 39 | `test_both_faces`: USB3 share 0.931 against 0.932 | **test fault, fab/time-limit** (reviewed), in fab/release e3fb01c, not in the h12b run |
| 40 | `test_sd_lengths_of_the_soc_layout_guide`: KiCad stopped after 120 s | **test fault, fab/time-limit**, as 39. On h9 it passes with more time |
| 41 | board.prototype "local_power not measured" | **tool fault, fab/time-limit**, as 39: the same 120 s. Nothing is missing to measure it: board.critical measured it on h9, and the reviewer saw it measured in board.prototype with the longer time |
| 42 | `test_answers`, SD card capacitor; `test_limits`, name waived by accident | **test fault**, cured in fab/release: both files pass there but for one check of the old board |
| 43 | Package: "incomplete plotted dot" | **tool fault, fab/trial-h7:** rings are filled now. The package row of h12b has to confirm it |

New on h12b: `test_antenna_loop_6l.py`, 8 tests. They draw their own ground loop over a board that now has one. The check of the board itself, `test_the_board_has_the_loop`, passes. **Test fault, cured by fab/loop-test 7839bd3** (reviewed), in fab/release. The reviewer had all 13 loop tests pass on h12b.
New on h12b: `check_pinmaps.py` at ED16. **Tool fault, fab/ds-parts cc537da**, in fab/release e3fb01c.

## 3. Not copper

| # | Finding | Class |
|---|---|---|
| 44 | TF1 (C114218): 5 listed, 0 orderable at 06:29; 0 at LCSC and 0 at JLCPCB in the h12b run, 5 needed | **signature, last step** (08.01). This is supply, not paper: no signature cures it. Fallbacks: fab/tf1-21, fab/tf1-40 |
| 45 | ANT1 (C17531353) without stock | **cured in h12** by fab/ant1-abracon; C50311081 had 40 orderable |
| 46 | Pin 1 in JLCPCB's preview, 46 parts | **signature, last step** (02.06) |
| 47 | `fab/` is not this export | **signature, last step** (08.04) |
| 48 | review.design, schematic.review | **signature, last step**, see section 4 |
| 49 | 67 checklist reviews in board.critical, 60 in board.prototype | **signature, last step**, see section 4 |
| 50 | 24 power sequence steps and the jitter of the 32 kHz clock | **neither accepted nor waiting yet.** No signature turns them green. Section 4, group C |
| 51 | `rea/margins.json`: 6 DDR cases, 4 USB eyes, PDN | as 50 |

Sum of the 162 in board.critical: 69 of copper (rows 1 to 28 cover them) + 67 reviews + 24 steps + jitter + margins.

## 4. Who signs what

**Rule of the gate:** each signature holds a fingerprint of everything in `hardware/`, `fab/` and `rea/` except `rea/reviews/`. One changed track voids all of them. So a reviewer can **read and write the evidence (`rea/reviews/NN.NN.md`) now**, but the signature files are written once, on the final commit.
**Order on the final commit:** first the ten cases in `rea/evidence/` and `rea/prototype.json` (skeleton is there, nothing accepted), then the checklist signatures. Authors stand in `rea/prototype.json`. Signers, by the coordinator: a3bbfee8b8d12b761 for ddr-bringup, usb-channel, sensitivity and pinout, a65091782ca08a87b for the other six. The checklist's fingerprint covers `rea/prototype.json` and `rea/evidence/` too, so the other order voids them.
The signer has to be somebody who did not make the part he signs. "Reviewer" below is a fresh one.

**A. Can start now: does not depend on h13's copper**

| Items | Evidence asked | What is missing |
|---|---|---|
| schematic.review | `build/rea/schematic-review-<board>.json`, bound to the schematic | A look at all sheets, block by block. **The schematic is final when R33 is in, so this comes first** |
| 01.02 Operating envelope | Requirements with source and test | One table: ambient, enclosure, airflow, lifetime, least performance |
| 01.03 Specification conflicts | Exception list | Connector functions read once more |
| 02.01, 02.02 Sources and symbols | Page per part; independent pin table | Codes changed since 29 Dec; second reader for the pins of J1, DP40 and the DDR names of U1 |
| 02.03 Land patterns | Overlay per footprint | ANT1, LW1 and all marked NOT VERIFIED; TF1's keep-out waits for h13 |
| 02.05 Loaded components | Derating table | Bias curve of GRM035R61C225ME01D, ageing, pulse rating of resistors, sheet of CP26 |
| 02.08 Special items | List of parts not placed | The list itself |
| 03.03, 03.05 Converters, start-up | Corner analysis | Items STARTUP.md names as open |
| 04.01 to 04.07 Start, straps, clocks, boot, DRAM, recovery | Timing tables, ball map | Matrix of boot media; second reader of the ball map. Reset length and stray capacitance wait for h13 |
| 05.01 Stackup | Stack drawing | The item's wording is confirmed; the maker confirms with the order |
| 05.05, 05.07 USB-C, connector J1 | Truth table, pinout | Contact 1 and contact side of J1 are in no sheet |
| 05.09 Uncertainty | One list of assumptions | The list itself |
| 06.01, 06.02 Heat | Balance per device | Heat per device; there is only a lumped estimate |
| 06.04, 06.06, 06.07 Radio | Comparison, link budget, risk matrix | Risk matrix is not written; no radiation model exists |
| 07.08, 07.09 Panel, inspection | JLCPCB's drawing and list | Must come from JLCPCB |
| 08.06 Bring-up | Procedure | Stop conditions and owners read once more |

**B. Needs the final copper**

| Items | Evidence asked |
|---|---|
| review.design | Datasheet-level review of the whole board, `build/rea/review-<board>.json`; runs after the electrical gates pass |
| 01.01, 01.04, 01.05, 01.06 | Manifest, all remaining findings with reasons, KiCad and REA reports of the release commit |
| 02.04, 02.06, 02.07 | Netlist against board; signed placement checks with JLCPCB's preview. The item says 201, the CPL has 225 and more: the text needs correcting |
| 03.01, 03.02, 03.04, 03.06, 03.07, 03.08 | Supply copper, losses, impedance, clamp distances |
| 05.02, 05.03, 05.04, 05.06, 05.08 | Planes, DDR, USB, HDMI, slow buses |
| 06.03, 06.05 | Heat margins, antenna |
| 07.01 to 07.07 | JLCDFM, drills, vias in pads, copper, solder, spacing, 3D fit |
| 08.01 to 08.05 | Stock, CPL, archive, quote |
| board.prototype, own record | `rea/prototype.json`, written on the final commit, with ten reviewed cases (kicad, fabrication, assembly, sourcing, pinout, power-sequence, ddr-bringup, usb-channel, sensitivity, risk-register), each with a file in `rea/evidence/` |
| 08.07 | Approval of the prototype by the user, against the hash of the archive |
| 09.01 to 09.06 | On the boards themselves; the gate asks for them only in board.critical |

**C. No signature helps: needs a bound or a decision**

Classes of the 24 steps, from the author of the tables. The bounds came into fab/release on 30 Dec, after the run on h12b, which still counts all 24 as open.

| Class | Steps |
|---|---|
| Bound by data sheet or firmware, 7, reviewed | sdio-io, vbat-wl, vbat-bt, vddio-wl, vddio-bt, lpo-before-wl, lpo-before-bt |
| Moved to R9 by the owner on 28 and 29 Dec, 6. The gate stays red | io-pll, dram-stable, reset-pll, reset-io, reset-sys, reset-cpu |
| DDR3L start, 6. The owner moved "DDR3L start" to R9 on 30 Dec. That it covers these six is the reading of the author of the tables (TABLES.md 2a: supply, RESET, CKE, clock). The gate stays red | ddr3-ramp, ddr3-reset-low, ddr3-cke-low, ddr3-cke-active, ddr3-clock, ddr3-txpr |
| **Open:** SoC RESET against +1V35. The owner's decision does not name it. Draft row B26 was refused by the coordinator on 30 Dec | reset-dram |
| **Open,** no bound found. Unmeasured counts as a fail by the brief, so the gate stays red until the coordinator or the owner says how they close | ramp-vbat, ramp-io, oscillator, radio-restart |

Also needs the owner: jitter of the 32 kHz clock, the eyes of usb0 to usb3, the six ddr3l margins, pdn-impedance. Nobody has written `rea/margins.json`.

- **24 sequence steps.** The gate accepts only bounds from a data sheet or a calculation in `rea/critical.json`. Where no sheet gives one (start order of the AXP313A, reset delay, radio enable, DDR3 start by firmware), only the first board can: BRINGUP.md 11.2, 11.10, 11.18.
- **Jitter of the 32 kHz clock.** No bounded period jitter is recorded for Y3.
- **Margins.** The gate wants a positive worst case for each. TABLES.md section 9 has USB receiving at 136 to 138 mV against a recommended 150 mV, so the four USB cases cannot honestly be filled in against that figure.
- **So board.critical and board.prototype stay red for every step that only the first board can settle, whatever D does.**
