# Open findings of the release runs, 30 Dec 2026

**State: h14, section 0. The board to be ordered is h15.** Sections 1 to 4 were written for h13 and are kept as the record; "goes to D for h14" there means what section 0 says now. No h13 or h14 board is built.

Run: `relh9` (v420, commit d08624f): FAIL, 18 of 103 rows, 57 tests failed. "h12b" is the run `relh12` on D's board h12b (md5 1b384b66, v420, commit c7541c3, before the merges of 30 Dec), finished: FAIL, 22 tests failed and 1579 passed. Its values are measured, not expected.
**h13 is the run `relh13`** (v420, commit 8d8d581 on fab/trial-h13, 30 Dec): **FAIL, 25 of 108 rows; 16 tests failed, 1716 passed.** The checked board has md5 e8b84262. It is D's h13 (f286568a) with these changes: C56, C57 and CS12 4.7 uF, CS19 1 uF, the land C_0201_0603Metric_C335103 at CS12, 1.0 mm thickness, 22 pin 1 marks, shorter silkscreen, zones filled again.
Reference: Kononenko-K H616_DDR3, boots by its author's report, 4 layers, 0.55 mm thick. It shows that a value can work, not how much margin it leaves. "B" rows are drafts in COMMON_ROWS.md; none is accepted.

## 0. h14, run `relh14`

v420, fab/trial-h14, board md5 43e7134c, 30 Dec: **FAIL, 17 of 109 rows.** Tests: 8 failed, 1849 passed. board.critical has 148 open errors: 67 checklist reviews, 17 sequence steps, the 32 kHz jitter, the margins file and 62 of copper. DRC is clean apart from two rules that `check_kicad.py` reads.

**The owner has accepted some points without proof** (BRIEF.md, Owner decisions, 30 Dec, second set). They stay red. RELEASE.md lists them in a group of their own from h15 on: ramp-io, ramp-vbat, jitter, USB eyes, reset-dram, oscillator, radio-restart, the 0.14 mm of DP40 and UW1, the six DDR3L cases. For the DDR3L cases the calculated margins on h15 have to be positive.

| Still red on h14 | Measured | Limit | State |
|---|---|---|---|
| Two GND zones on In4 with island removal mode 1 | 339324ef, 4c333c32 | our zone rule | D, h15 |
| DDR_DQ13 | 0.967 W; 1.0256 on `edce0245` | draft row 27: 1.025 W | row 27 in force, 1.0256 on `h15f` (md5 1980e4c3), no margin |
| CD11, supply via | 0.97 mm | 0.7 mm | D, h15. No row |
| CP7 to its ball | 3.4 mm | 3 mm | D, h15 |
| CP15 (1 uF, +1V35) to its ball | 9.1 mm | 3 mm | cured by its new place on the back, (143.81, 105.22), 0.36 mm from U1.L12. **Do not remove it again:** return path of the memory lines, see `ddr_gate.sh`. At the old place the smallest margin of the commands was 603 ps with it and 142 ps without, on the trial of `h15e`; at the new place, on `h15f` (md5 1980e4c3), it is 603 ps. It was out from 30 to 31 Dec, on a look at the supply only. Rule: no capacitor and no GND via leaves the board without a run of that gate |
| C54 to its ball | 4.1 mm | 3 mm | row 50 in force (4.08 mm), on two working boards (47 uF at 29.0 and 22.1 mm). No exchange with CP5 (0.79 mm short beside R33, 0.34 below it). The load step of VDD_SYS: 1 Jan, point A, Q1 |
| GND via at the VREF land of CD14.1 | 0.239 mm, `h15f` | 0.2 mm | named in `rea/vref-lands-6l.json`; the reference board has 0.235 at its C2.1. Passes only with row 47 in force |
| VREF lands TP9.1, RD2.2, RD3.1, nine places | see `vref_space.py` | 4 widths | D, h15 |
| +5V via lands (131.77, 100.13) and (131.77, 100.50), same net, 2 tests | 0.070 mm | 0.10 mm | open since h12b, D |
| HTXC_N and HTXC_P without GND beside them, `test_reference.py` | off the vias 0.101 mm on each line, in pieces of 0.05 mm; in all 1.73 and 1.58 mm, mostly at their vias | 0 and 0.60 mm, our own test. The gate allows 0.5 mm in one piece and passes | row 52 in force: 1.414 and 1.437 mm on `h15f` (md5 1980e4c3), 0 off the vias. One working board, H616Mini |
| I2C2_SDA_PI10 and I2C2_SCL_PI9 on In3, `test_header_6l.py` | 13.63 and 8.11 mm on In3, `h15f` | F.Cu, In2, B.Cu | **accepted by the owner with SD D0 and D1, not proven (1 Jan, point A, Q4), stays red.** On In3 they cut the GND under In2 lines: SD CLK, D0 and D1 0.335 mm, CMD 0.414, header lines PI3 9.24 and PWM4 3.76. 0.30 mm of PI4, a slow header line, has no GND on In3 or In1. A new or longer slot fails in a test of its own |
| CS8 (DXLDO_OUT) to its ball, `test_rf_6l.py` | 2.60 mm of track, one via | 0.51 mm, our own. The H616 guide names none | row 51 in force. The reference has 3.83 mm and one via. Six newer public boards have it nearer (0.38 to 1.15 mm straight, ours 1.88) |
| SD clock, layer changes | 3 | 2, our own | row 39 in force |
| USB3 over a slot | 0.337 mm | 0.1 mm | row 49 in force (0.35) |
| DDR signal vias far from a GND via | 50, farthest 2.272 mm (h14: 52) | 0.635 mm | accepted by the owner, not proven (1 Jan, point B, Q2), if the final board is not worse. Stays red, row 30 changes no limit |
| Other DDR geometry, CS13, CS19 | WAIVERS.md, drafts 28 to 37, 40, 41 | | rows 28, 29, 31 to 37, 40, 41 in force with the figures of `h15f` (md5 1980e4c3) |
| ANT1 to the edge | body 0.30, land 0.40 mm | 0.5 mm | accepted by the owner, not proven (1 Jan, point D, Q7), if JLCPCB confirms in writing. Stays red |
| 26 parts under 2.5 mm to the edge | `edge_rails.py` | JLCPCB's assembly terms | accepted by the owner, not proven (1 Jan, point D, Q7), if JLCPCB confirms in writing. Stays red |
| Supply impedance, `pdn-impedance` | | | VDD_CPU, VDD_SYS, +1V35, +1V8: accepted by the owner, not proven (1 Jan, point A, Q1). VCC_IO was in no question. Stays red |
| TF1 C114218 without stock | 0 | 5 | cured in fab/release: C49260564 |

**Cured since h13:** WL_SDIO_CLK over GND, HTX2_P, CS11, the antenna path beside LX3, the slit at ANT1, CP26. Row B23 is not needed.

### 0a. On the way to h15: `h15a` and `k3`, 30 Dec

Neither is a release board, and every figure is read again on h15.

**`h15a`** (md5 fb736464, with zones refilled 8b8db087), early run of the layout checks:
- The same 8 layout tests fail as on h14, no new one.
- Cured: the supply via of CD11 and the In4 zones. DDR_DQ13 is 1.026 W, draft row 27 asks 1.025.
- The GND via at the VREF land CD14.1 stands at 0.239 mm (h14: 0.158), over the 0.2 mm that draft row 47 allows at least. **It gets a name in `rea/vref-lands-6l.json` with h15's figure**, reason: GND, no signal. Until then it stays red.

**`k3`** (md5 77d96f45) is `h15a` with ten more GND vias, the base of layout D's `h15b`. The coordinator accepted it.

| | `h15a` | `k3` |
|---|---|---|
| DDR vias over 0.635 mm from a GND via, of 54 | 51 | 49 |
| Mean distance / farthest | 1.162 / 2.272 mm | 0.989 / 2.272 mm |
| Time left, commands / write / read | 113 / 118 / 91 ps | 603 / 131 / 92 ps |
| Supply margin, USB host | 91.5448 mV | **91.5373 mV, less** |
| Supply margin, HDMI | 112.2251 mV | **112.2231 mV, less** |
| Supply margin, ACC_5V | 193.8502 mV | **193.8477 mV, less** |
| Supply margin, DRAM / VCC-DRAM / CPU and SYS | | 0.056 / 0.067 / 0.008 mV more |

- **Three margins are a little smaller**, by at most 0.008 mV. The owner's condition was "without making anything else worse". The coordinator takes this as rounding of the GND reference in the calculation, and accepts it.
- The time left is calculated with the shipped settings and the assumptions of TABLES section 9. It is not provable, on either board.
- **What the 49 vias without a near GND via still cost on `k3`**, by the reviewer's run of the same model with a GND via at 0.635 mm from every signal via, least time left: commands 603 to 605 ps, write 131 to 144, read 92 to 95. With the planes joined the largest gain is 13 ps as well (write, 206 to 219). BA1 and A15 alone cost at most about 4 ps. Calculated, not proven; again on h15.
- 1.3 mm of +3V3_VCC_IO on B.Cu near (144.9, 100) is 0.15 instead of 0.20 mm wide. The margin of that rail is not lower.

**SD and SDIO lines without a complete plane beside them, measured on `k3`. Open.** Check: `tools/rescope/sd_plane.py`.

- **What the guide says:** H616 guide 2.9, Card (PDF p. 18): "the reference plane of the signal lines is complete". It does not say GND and gives no length. For the DRAM alone it names "a complete power plane or ground plane" (2.4, p. 16). For SDIO (2.10, p. 19) it says nothing about a plane.
- **What the reference board does:** all six card lines have GND beside them on both faces. None runs over a supply plane. It has no SDIO radio; that SDIO gets the same limits is our choice.

| Longest gap in the GND plane, mm | Reference = limit | SD card, `k3` | SDIO, `k3` |
|---|---|---|---|
| CLK | 0.43 | **1.59** | **0.71** |
| CMD | 0.86 | **18.57** | **15.28** |
| D0 | none | **9.07** | **12.04** |
| D1 | none | **1.34** | none |
| D2 | 0.52 | **0.88** | **6.84** |
| D3 | 0.79 | **18.65** | none |

- **Inner gaps** (In2 over In3) come from slow lines on In3: PWM4_PI14, I2C0_SDA_PI6, I2C2_SDA_PI10, PWM1_PI11 and others. The SERR layout takes them out, the clock first.
- **On the back** the lines run over supplies, and none of those planes is complete either: each run over 4 mm crosses two to four of them. On In3 D0 (longest gap 3.56 mm) and SDIO D2 have supplies beside them as well. **So neither the guide nor the reference supports a row.** Calculated timing alone is no support.
- D0 and D1 have no via on the reference. The exit of an own via, up to 0.43 mm as at the clock there, is allowed for ours.

## 1. Copper

| # | Finding on h9 | Measured h9 / h12b | h13 | Limit | Class |
|---|---|---|---|---|---|
| 1 | C12, no joined +3V3 via | none / none | none, 6.24 mm | 0.7 mm | **goes to D for h14,** a via is agreed. Draft B16 is not accepted |
| 2 | CS13, supply via | 2.07 / 1.25 mm | 1.27 mm | 0.7 mm | **goes to D for h14**. No row drafted |
| 3 | CS19, no joined via | none / none | none, 4.65 mm | 0.7 mm | **goes to D for h14** |
| 4 | DDR_VREF to a GND pour, (158.69, 106.61) | 0.190 / 0.190 mm | passes | 4 W; reference 0.254 mm | **cured in h13** |
| 5 | DDR_VREF to a GND pour outside the ball fields, (160.01, 103.56) | 0.315 / 0.315 mm | 0.308 mm at (159.33, 103.54) | 0.40 mm (4 W) | **goes to D for h14** |
| 6 | DDR_VREF, 27 other gaps in the ball fields | GND 0.967 W, +1V35 1.102 W, signal copper 0.154 mm, signal pad 0.141 mm / the same | GND 0.904 W, +1V35 1.102 W, signal copper 0.154 mm, signal pad 0.141 mm; 28 gaps | 4 W | **draft rows V1 to V4** (0.656 W, 1.012 W, 0.14 mm, 0.103 mm), source: reference board only. The guide itself asks 4 W. Inside: **yes** |
| 7 | DDR_DQ13 beside +3V3 on F.Cu | 0.801 / 0.941 W | 0.941 W | 2 W; B1a 1.025 | cured: 1.0256 W on `edce0245`, 31 Dec, no margin to B1a |
| 8 | DDR_DQS0_P beside STATUS_LED on In2 | 1.36 / 1.59 W | 2.009 W | 4 W; B2 2.0 | **cured in h13** as far as B2 goes; B2 is still needed |
| 9 | DDR_DQS1_P beside its neighbour | 1.377 / 2.028 W | 2.028 W | 4 W; B2 2.0 | **cured in h12** as far as B2 goes; B2 is still needed |
| 10 | Other data lines under 2 W | least 1.026 W / the same | 1.026 W | 2 W | **draft row B1a** (1.02), source: reference 1.026. Inside: **yes** |
| 11 | Command lines under 2 W, 24 of 25 on h12b | least 1.031 W / the same | 1.031 W, 24 of 25 | 2 W | **draft row B1b** (1.016), source: reference 1.016. Inside: **yes.** These lines are not trained |
| 12 | Other DDR pairs under 4 W | least 2.028 W / the same | 2.009 W | 4 W | **draft row B2** (2.0), source: reference 1.202 on CK_P. Inside: **yes** |
| 13 | 52 DDR vias far from a GND via | 2.272 mm / the same | 52 vias, distance not read again | 0.635 mm | **draft row B3** (review: only 2.32), source: reference 2.632, 53 vias. Inside: **yes.** Its board is 0.55 mm thick, ours 1.0 mm, so our via inductance is about twice as large; the row must say so. Coordinator decides with the reviewer's word |
| 14 | Longest detour in the command group (A10, A11, A12, BA1 are over the limit) | 2.56, 2.98, 2.87, 3.27 / the same | 2.56, 2.98, 2.87, 3.27 | 2.5 | **draft row B4** (3.74), written as the figure of the group. Source: reference 3.744 (BA1). Inside: **yes**, our longest is BA1 3.27. A10 and A11 alone are longer than there (2.431 or less) |
| 15 | Byte 0, length spread | 2.96 / 2.96 mm | 2.96 mm | 1.25 mm | **draft row B5** (3.0), source: reference 3.12. Inside: **yes** |
| 16 | Byte 1, length spread | 2.74 / 2.74 mm | 2.74 mm | 1.25 mm | **draft row B6** (3.0), source: reference 6.22. Inside: **yes** |
| 17 | Byte 1, via counts (DM1 2, DQ10 0) | 2 / 2 | 2 | 0 | **draft row B7** (2), source: reference 2, the same lines. Inside: **yes** |
| 18 | Commands, via counts (A0 2, A1 0) | 2 / 2 | 2 | 1 | **draft row B8** (2), source: reference 2. Inside: **yes** |
| 19 | DDR_CA on its main layer | 66.3 / 66.3 % | 66 % | 70 % | **draft row B19**, being written; source: reference 65.9 %. Inside: **yes.** No standard asks for the 70 % |
| 20 | Holes in the DDR reference plane from joined antipads | 2.275 and 1.61 mm / the same | 2.27, 1.97 and 1.61 mm | none | **draft row B20** (2.28), being written; source: reference 2.36 mm. Inside: **yes** |
| 21 | C54 (47 uF, VDD_SYS) to its ball | 4.1 / 4.1 mm | 4.1 mm | 3 mm | **goes to D for h14**. Draft B17b is **rejected**: 5 mm was our own number, without support. Draft B32 (4.1 mm) was not supported at first, then accepted on two working boards, see 0a. Not in force before the release board |
| 22 | CS6 (10 uF, VDD_SYS) to its ball | 3.05 / 3.05 mm | passes | 3 mm | **cured in h13.** Draft B17c is rejected and not needed |
| 23 | C53 (22 uF) to the SoC, no capacitor at LP2 | 3.4 mm / moved to LP2 | passes | 3 mm | **cured in h12** |
| 24 | CP7 (10 uF, VDD_CPU) to its ball | 6.0 / 3.4 mm | 3.4 mm | 3 mm | **goes to D for h14** |
| 25 | CP10 (10 uF, +1V35) to the SoC | 9.0 mm / no longer reported | passes | 3 mm | **cured in h12.** B17d is not needed |
| 26 | HTX0_P, HTX1_N, HTX2_P, HTXC_N not over GND | 0.70 / 0.70 mm | HTX2_P 0.70 mm at (160.3, 98.15), the others pass | 0.5 mm | **goes to D for h14** (HTX2_P) |
| 27 | WL_SDIO_CLK over supply planes instead of GND | 12.5 / 12.5 mm | 12.19 mm | 0.5 mm | **draft row B23, calculation only. Not applied, stays red on h13. Another route under UW1 is planned for h14:** its longest piece without GND is 0.41 mm, and the check passes with it on a copy. When h14 has it and passes, B23 falls away. Overshoot, clock low and hold: see COMMON_ROWS.md, B23. First board: BRINGUP 11.16 |
| 28 | Bodies of DP40 and UW1 | 0.14 / 0.14 mm | 0.14 mm | 0.2 mm, the pipeline's own allowance without a publisher | **accepted by the owner, not proven (30 Dec, second set, point B, Q8): R9.29, and JLCPCB's confirmation before the order, R9.01 (figures: B24 in COMMON_ROWS.md).** Shorter lands on UW1 (B25) are refused. UW1 cannot move, so h13 and h14 keep 0.14 mm. Worst corner by the drawings -0.035 mm, with the header held away +0.02 to +0.06. JLCPCB's article asks 0.3 mm and it stocks no narrower header |
| 29 | CS11 land to a foreign track | 0.0894 / 0.0965 mm | the same place as before: 0.0633 mm at CS11.2 by the test, which takes pads with sharp corners. With the rounded corners 0.1048; CS8.1 has 0.0944, really too near, on h12b as well | 0.10 mm | **goes to D for h14** |
| 30 | SD clock, layer changes | 3 / 3 | 3; spacing missed, see section 1a | 2, our own figure of 24 Dec | **draft row B22** (3), for the number of vias of the clock only. **Not applied, stays red (coordinator, 30 Dec):** its source condition was not met with the firmware before 30 Dec. With the 40 MHz image it is, by calculation on a route planned for h14, see COMMON_ROWS.md. Decided with h14's figures. Peak voltage, set-up and hold stay open beside it in TABLES.md. First board: scope at TF1.5 |
| 31 | SD_D3, contact to clamp ED9 | 2 layer changes / passes | passes | 1 | **cured in h12** |
| 32 | I2C2 (ID bus) | 0.10 mm wide and on In3 / 0.13 mm, still on In3 | 0.13 mm, still on In3 | 0.13 mm; F.Cu, In2, B.Cu | **goes to D for h14** (layer). D is asked whether In3 is meant |
| 33 | Via lands of one net too close (2 tests) | 11 pairs / 1 pair, +5V at (131.77, 100.13) and (131.77, 100.50), 0.07 mm | 2 pairs: +5V as before, 0.070 mm; GND at (143.294, 104.297) and (143.668, 104.300), 0.074 mm | 0.10 mm | **goes to D for h14** |
| 34 | USB3 over a slot in In3 | 0.337 / 0.337 mm | 0.337 mm | 0.1 mm | **draft row B15** (0.35), accepted, in force only with the release board's figure, source: USB 2.0 7.1.6.2, 70 to 110 ohm at 400 ps; the 0.35 is our calculation from it. Inside: **yes** |
| 35 | R6, R4 beside DP40 | R6 0.28 mm (h9) / R6 0.38, R4 0.68 mm | R6 0.38, R4 0.68 mm | 2.03 mm | **explained, not ordered from D** (coordinator, 30 Dec). The 2.03 mm is JLCDFM's display, no limit of JLCPCB; no hard figure was found. Explanation in COMMON_ROWS.md, "tht to smd". Since 30 Dec each part under 2.03 mm stands in `rea/tht-smd-6l.json`; a new or nearer one fails |
| 36 | RP7 beside TYPEC2 | under 2.03 mm / 0.79 mm | 0.79 mm | 2.03 mm | **explained,** as 35. "Cured in h12" was wrong here |

New on h12b, not on h9 (state on h13 below): U2.4 taps +1V35 at the inductor and at two places; +1V8 to CS13 0.138 mm wide (0.25); CP15 9.1 mm from its ball; vias of CD11 0.97, CC6 1.05 and CP7 0.72 mm (0.7); CW29 "0.3 mm" from the board edge (that is its courtyard; body 0.635, land 0.40 mm; limit 1.0 mm, our own rule; draft row B21 is not supported, by the reviewer. D is asked whether it can move inwards); slivers at ANT_FEED; DDR_VREF 0.351 mm from ED16 (0.40).

### 1a. What h13 added

**Cured since h12b:** U2.4 taps +1V35 in one place, +1V8 to CS13 is wide enough, VREF to ED16, `check_pinmaps.py`, the Gerber and drill package. HDMI beside the antenna path costs 1.2 dB instead of 34.1.
**From h12b, still there:** CP15 9.1 mm from its ball; vias of CD11 0.97, CC6 1.05, CP7 0.72 mm (0.7); CW29 (0.1 mm inwards is agreed for h14).

| New on h13, all with D for h14 | Measured | Limit | Fails |
|---|---|---|---|
| GND copper in the slit at ANT1 pins 2 and 3, F.Cu (146.2, 90.5) | 0.0030 mm2, 0.1 mm from its own net | 0.25 mm, none | `antenna.py`, `rf_sensitivity.py` (it stops at the same finding), `same_net.py`, 4 tests |
| DRC: end of the GND track (143.3794, 104.6209) and of WL_SDIO_CLK (124.529, 107.611) not centred on their vias; a copper sliver on In4.Cu | 3 warnings | 0 | both DRC rows, `check_kicad.py` |
| Bore of the via (143.852, 103.608) over the edge of CS12.1, B.Cu, same net | 0.031 mm | 0 | `process_checks.py`, 1 test. The take-over caused it: the land of the 4.7 uF part is 0.35 mm long instead of 0.46. On D's own h13 the bore was just inside |
| DDR_CS_N without a plane beside it, B.Cu (146.34, 97.71) to (145.63, 98.42) | 1.1 mm | none | board.ddr |
| Third hole in a DDR reference plane, In1 (145.43, 98.14), under A3 and CS_N | 1.97 mm | none; draft B20 2.28 | row 20 |
| All neighbours of the antenna path together | 3.2 dB, of it LX3 2.1 at 0.523 mm | 3 dB, our own | 1 test |
| Sharp bend on HTX2_N | 1 | 0 | board.route_quality |

**New rows that are no fault of the layout:**
- **Known fault CP26** (C696794 on +5V over the maker's recommended voltage) fails as ordered. C600583 (T520) replaces it in h14.
- **`power_screen.py`** expected 2.2 uF at C56. Cured in fab/release (f37989d).

**Open rows, not provable by calculation, no gate covers them.** Calculated by a85; the reviewer has repeated only the spacing of the SD clock.

| Open row | On h13 | Limit | Way out |
|---|---|---|---|
| **WL_SDIO_D0, overshoot at the radio** | Up to 2.05 V with a 15 ohm driver, 1.41 at 25, 0.91 at 35 (rough). With h14's planned route 1.96, 1.34, 0.85; with twice the return impedance 2.11 at 15 and 1.06 at 35. D1 up to 1.48. 11.42 mm of the planned route have no GND beside them | 0.5 V | No series resistor. Set-up 7.2 ns of 6; hold 2.1 to 2.2 ns of 2, from a typical delay. These figures are for the firmware before 30 Dec. **Since the 40 MHz image CMD and data have the lowest drive level: up to 1.02 V on h14** (35 ohm driver, D0), inside from about 50 ohm up; set-up at least 7.96 ns (D2), hold 3.72, with crosstalk. **With 100 ohm in each line (fab/serr, for h15) 0.15 V.** See TABLES.md, 2g and 9. First board: BRINGUP 11.16, parts 3 and 4 |
| **SD card, overshoot of CMD and D0 to D3 at the card** | Not calculated on h13 with the 40 MHz image. On h14 up to 1.29 V over VDD and mirrored below 0 V, with a 35 ohm driver: D3 1.29, D0 1.27, CMD 1.05. Inside from about 65 ohm up | 0.3 V | **With 120 ohm in each line (fab/serr, for h15) 0.24 V**, and set-up 6.26 ns of 6. To be calculated again on h15, see TABLES.md, 2g and 9. First board: BRINGUP 11.29 |
| **SD card, spacing of CMD and D0 to D3** | Under 2 widths (0.20 mm), pads, vias and fills counted, GND left out: CMD 17.1 mm, D0 18.5, D1 13.8, D2 19.3, D3 15.6. Least 0.095 mm between tracks. Pads are taken with sharp corners, so a gap to a pad can be up to 0.06 mm larger than counted | H616 guide 2.9: 2 widths | To be measured again on h14 |

**CP26 on h13, start of U8:** with T490 every corner of the calculation comes up, but U8 starts up to five times on the ramp; with C600583 (T520), which h14 gets, up to six in the finer sweep of 30 Dec. BRINGUP 11.18 records the count, it is no pass limit. Sources: the reviewer's model, /media/NG/tau-fab/chk-review/d10/latch.py; `tools/rescope/startup_sim.py` on fab/cp26-polymer, being reviewed. No h13 board is built, so this stays a note.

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
| 43 | Package: "incomplete plotted dot" | **tool fault, fab/trial-h7:** rings are filled now. **confirmed:** the package row passes on h13 |

New on h12b: `test_antenna_loop_6l.py`, 8 tests. They draw their own ground loop over a board that now has one. The check of the board itself, `test_the_board_has_the_loop`, passes. **Test fault, cured by fab/loop-test 7839bd3** (reviewed), in fab/release. The reviewer had all 13 loop tests pass on h12b.
New on h12b: `check_pinmaps.py` at ED16. **Tool fault, fab/ds-parts cc537da**, in fab/release e3fb01c.

**Tests that failed on h13 and are no copper:**
- `test_fitted_parts_6l.py` asked for 64 supplier angles and found 63: it checks 21 order codes now (f37989d, in fab/release).
- `test_stencil_6l.py`, C170153: the test does not know the placement of CS19, which is 1 uF now. **Open, needs a reviewed correction.**

## 3. Not copper

| # | Finding | Class |
|---|---|---|
| 44 | TF1 (C114218): 5 listed, 0 orderable at 06:29; 0 at LCSC and 0 at JLCPCB in the h12b run, 5 needed | **signature, last step** (08.01). This is supply, not paper: no signature cures it. Fallbacks: fab/tf1-21, fab/tf1-40 |
| 45 | ANT1 (C17531353) without stock | **cured in h12** by fab/ant1-abracon; C50311081 had 40 orderable. On 1 Jan 2027 it had 0 at 08:55 and 30 at 09:38: read it first on the day of the order. Fallback C43716014, angle not seen |
| 46 | Pin 1 in JLCPCB's preview, 46 parts | **signature, last step** (02.06) |
| 47 | `fab/` is not this export | **signature, last step** (08.04) |
| 48 | review.design, schematic.review | **signature, last step**, see section 4 |
| 49 | 67 checklist reviews in board.critical, 60 in board.prototype | **signature, last step**, see section 4 |
| 50 | 24 power sequence steps and the jitter of the 32 kHz clock | **neither accepted nor waiting yet.** No signature turns them green. Section 4, group C |
| 51 | `rea/margins.json`: 6 DDR cases, 4 USB eyes, PDN | as 50 |

h13: 155 open in board.critical and 148 in board.prototype (h12b: 164 and 157). Fewer by the seven bounded steps and three HDMI lines, more by DDR_CS_N.

Sum of the 162 in board.critical (h9): 69 of copper (rows 1 to 28 cover them) + 67 reviews + 24 steps + jitter + margins.

## 4. Who signs what

**Rule of the gate:** each signature holds a fingerprint of everything in `hardware/`, `fab/` and `rea/` except `rea/reviews/`. One changed track voids all of them. So a reviewer can **read and write the evidence (`rea/reviews/NN.NN.md`) now**, but the signature files are written once, on the final commit.
**Order on the final commit:** first the ten cases in `rea/evidence/` and `rea/prototype.json` (skeleton is there, nothing accepted), then the checklist signatures. Authors stand in `rea/prototype.json`. Signers, by the coordinator: a3bbfee8b8d12b761 for ddr-bringup, usb-channel, sensitivity and pinout, a65091782ca08a87b for the other six. The checklist's fingerprint covers `rea/prototype.json` and `rea/evidence/` too, so the other order voids them.
The signer has to be somebody who did not make the part he signs. "Reviewer" below is a fresh one.

**A. Can start now: does not depend on the final copper**

| Items | Evidence asked | What is missing |
|---|---|---|
| schematic.review | `build/rea/schematic-review-<board>.json`, bound to the schematic | A look at all sheets, block by block. **The schematic is final when R33 is in, so this comes first** |
| 01.02 Operating envelope | Requirements with source and test | One table: ambient, enclosure, airflow, lifetime, least performance |
| 01.03 Specification conflicts | Exception list | Connector functions read once more |
| 02.01, 02.02 Sources and symbols | Page per part; independent pin table | Codes changed since 29 Dec; second reader for the pins of J1, DP40 and the DDR names of U1 |
| 02.03 Land patterns | Overlay per footprint | ANT1, LW1 and all marked NOT VERIFIED; TF1's keep-out waits for the final board |
| 02.05 Loaded components | Derating table | Bias curve of GRM035R61C225ME01D, ageing, pulse rating of resistors, sheet of CP26 |
| 02.08 Special items | List of parts not placed | The list itself |
| 03.03, 03.05 Converters, start-up | Corner analysis | Items STARTUP.md names as open |
| 04.01 to 04.07 Start, straps, clocks, boot, DRAM, recovery | Timing tables, ball map | Matrix of boot media; second reader of the ball map. Reset length and stray capacitance wait for the final board |
| 05.01 Stackup | Stack drawing | The item's wording is confirmed; the maker confirms with the order |
| 05.05, 05.07 USB-C, connector J1 | Truth table, pinout | The contact 1 end of J1 is in no sheet. The contact side is the bottom, read from section A-A of Han's drawing: not stated in words, not yet seen on a part |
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
| DDR3L start, 6. The owner moved "DDR3L start" to R9 on 30 Dec. It covers these six: the row that was decided on, TABLES.md section 2a "DDR3L start: supply, RESET, CKE", names "the `ddr3-*` steps of `rea/critical.json`" itself, since d963597 of 29 Dec, before the decision. The gate stays red | ddr3-ramp, ddr3-reset-low, ddr3-cke-low, ddr3-cke-active, ddr3-clock, ddr3-txpr |
| SoC RESET against +1V35: accepted by the owner, not proven (30 Dec, second set, point A, Q7), R9.27. The gate stays red. Draft row B26 stays refused | reset-dram |
| Rise of +3V3 at the radio: accepted by the owner, not proven (30 Dec, second set, point A, Q1), R9.21. The gate stays red | ramp-vbat, ramp-io |
| Permanent known limits, in README: accepted by the owner, not proven (30 Dec, second set, point C, Q9a and Q9b). The gate stays red | oscillator, radio-restart |

Accepted by the owner, not proven (30 Dec, second set): jitter of the 32 kHz clock (Q2), the eyes of usb0 to usb3 (Q3), the six ddr3l margins (Q12). Since 1 Jan usb0 and usb1 stand under point F with a condition before the order. Still open: pdn-impedance, because of VCC_IO. Nobody has written `rea/margins.json`, so the gate stays red for all of them.

- **24 sequence steps.** The gate accepts only bounds from a data sheet or a calculation in `rea/critical.json`. Where no sheet gives one (start order of the AXP313A, reset delay, radio enable, DDR3 start by firmware), only the first board can: BRINGUP.md 11.2, 11.10, 11.18.
- **Jitter of the 32 kHz clock.** No bounded period jitter is recorded for Y3.
- **Margins.** The gate wants a positive worst case for each. TABLES.md section 9 has USB receiving at 136 to 138 mV against a recommended 150 mV, so the four USB cases cannot honestly be filled in against that figure.
- **So board.critical and board.prototype stay red for every step that only the first board can settle, whatever D does.**
