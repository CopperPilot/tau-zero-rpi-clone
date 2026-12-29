# s2: DDR3L gate findings on board A, reference board, verdicts, copper fixes

Board A = `base/hardware/tau-zero-rpi-clone.kicad_pcb` (md5 84fc3205, unchanged). Pipeline = `/media/NG/tau-fab/rea` (v405).
Fix copy of the tool = `s2/tool`. Raw gate output in `s2/logs`, sources in `s2/dl`, solver output in `logs/field2d*.txt`.

## 0. Result

| Board | board.ddr errors, stock tool | board.ddr errors, zone fix | board.high_speed errors | DRC errors | unconnected |
|---|---|---|---|---|---|
| A as received | 73 (+1 warning, 2 info = 76) | 54 | 11 | 0 | 22 |
| `fixes/board_3313` (stackup unchanged) | 72 | 50 | 10 | 0 | 22 |
| `fixes/board_1080A` (JLC06161H-1080A) | **30** | **8** | **6** | 0 | 22 |

- No gate is green yet. "Zone fix" is a checker correction with a failing-first test. It has NOT had the independent review the brief requires.
- The 8 left on 1080A: 5 spacing length, 2 via count, 1 plane (CS_N, 0.2 mm at its ball via). The 7 spacing/via errors need waivers or a re-route.
- 1080A is an ordering change. `board.jlc_6l` goes PASS -> FAIL (5 errors) because that gate accepts only JLC06161H-3313. Price is unknown (no login).

## 1. Breakdown of board A

Limits live in `rea/src/rea_hardware/gates/ddr.py` (rule set `micron-tn4113-ddr3`, l.86; PLANE_EDGE l.42, RETURN_VIA l.43, Z_TOL l.45) and `base/rea/spec.yaml` (groups from l.290).

| Finding | Count | Nets | Measured | Limit | Source given | Does the source contain it? |
|---|---|---|---|---|---|---|
| z_se | 42 | all A0-15, BA0-2, RAS, CAS, WE, CS, CKE, DQ0-15, DM0-1 | mostly 61-62 ohm (0.0975-0.10 mm outer); A0 58, WE 58, A1/BA0 56 | 45-55 | Allwinner H616 guide s2.4 | 50 ohm yes; +-10 % is the pipeline's |
| plane | 23 | A2, BA0-2, CAS, CKE, CK_P/N, CS_N, DM0-1, DQ0-7, DQS1_P/N, RAS, WE | 3.0-18.9 mm per net, B.Cu over In4 | 12 mil inside plane edge | Rockchip RK3588 guide 3.4.3.2 items 4/6 | yes, but for RK3588 LPDDR on 8 layers |
| spacing length | 5 | A12, A11, A14, A5, A10 | 19.04, 16.07, 16.01, 15.60, 15.28 mm under 3w | 12.7 mm | Micron TN-41-13 / Allwinner | **No.** 12.7 mm (500 mil) is TI SPRAD06C, LPDDR4 on AM62x. Allwinner asks 2W gap |
| via count | 2 | byte 1 (DM1 2, DQ10 0); CA (A0 2, A1 0) | 2 and 2 | 0 and 1 | Micron / Allwinner | **No numbers.** Micron: same count preferred, <=20 ps per via |
| z_diff | 1 | DQS0 In2 0.09/0.192 | 118 ohm by formula, 104 by solver | 90-110 | Allwinner s2.4 | 100 ohm yes |
| return via (warning) | 1 | 54 signal vias | none within 25 mil | 25 mil | RK3588 item 2 | yes, other SoC |
| info | 2 | - | - | - | - | - |

`board.high_speed` (11 errors):

| Finding | Count | Measured | Limit | Source of the number |
|---|---|---|---|---|
| group impedance (same copper as z_se) | 3 | 21 CA, 9 byte-0, 8 byte-1 nets | 45-55 ohm | Allwinner s2.4 |
| length spread CA / byte 0 / byte 1 | 3 | 10.11 / 6.50 / 3.41 mm | 2.5 / 1.25 / 1.25 mm | **none**; cited guide has no matching numbers |
| P/N skew DQS0 | 1 | 0.23 mm | 0.1 mm | **none** |
| pair impedance | 4 | DQS0 118, USB0 107, USB1 102, USB2 114 ohm | 100 and 90, +-10 % | Allwinner; USB 90 |

Delay checks that PASS on board A: DQ/DM to DQS -21.4..+17.8 ps (limit 22); CA to CK -11.5..+40.7 ps (44); CK P-N -0.03 ps; DQS P-N -0.01 / 0.17 ps (2); DQS to CK -7.5 / +0.5 ps (312). DM1 (21.4 of 22) and A2 (40.7 of 44) have little margin.

## 2. Reference board (Kononenko-K H616_DDR3), same code

**Evidence it works:** author's comments of 2026-10-01 and 2026-11-04, https://github.com/Kononenko-K/Allwinner_H616_Devboard/issues/2 : built, "boots Linux reliably", stock `orangepi_zero2_defconfig`, **720 MHz** (1440 MT/s), K4B8G1646D (2 ranks), also Hynix H5TQ2G63DFR. **Limits of this evidence:** no memtester, stress-ng or long run; "only basic bring-up validated"; different DRAM part from ours.
**Stackup as built** (same thread, NextPCB): 4 layers 0.6 mm; outer Cu 0.035, 1080 0.077, core 0.4. Dk not given (4.2 assumed). The KiCad file says 0.08 / Cu 0.018 / Dk 4.5.
**Tool:** stock tool refuses arcs; 912 arcs were linearised (length 136.164 -> 136.119 mm).

| Parameter | Limit | Board A | Reference, file stackup | Reference, as built | board_1080A |
|---|---|---|---|---|---|
| SE impedance, IPC formula | 45-55 | 61-62 | 57 (44 errors) | ~51.6 (0 errors) | <=55 on all 703.5 mm |
| SE impedance at 0.0975 mm, 2-D solver | 45-55 | 62.6 | 56.0 | 54.3 (52.9-55.9 for Dk 4.5-3.9) | 55.6 |
| DQ/DM-DQS worst, ps | 22 | 21.4 | 44.3 | 43.1 | 21.0 |
| CA-CK worst, ps (CS1/CKE1 excluded) | 44 | 40.7 | 84.0 | 80.1 | 39.4 |
| DQS0 P-N, ps | 2 | 0.01 | 15.8 | 15.4 | 0.05 |
| Spread CA / byte 0 / byte 1, mm | 2.5/1.25/1.25 | 10.11/6.50/3.41 | 15.48/3.12/6.44 | 15.26/3.12/6.22 | 10.05/6.50/3.34 |
| Nets over 12.7 mm at <3w | 0 | 5, max 19.04 | 9, max 19.04 | 9, max 19.04 | 5, max 19.04 |
| Below 2w | 0 | 0 | 1 (A10, 0.194 mm) | 1 | 0 |
| Via count difference byte / CA | 0 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |
| Signal vias without near GND via | warning | 54 | 53 | 53 | 54 |
| Neighbour coupling Kb, 0.1975 mm pitch | - | 0.109 | - | 0.087 | 0.087 |

Per net the reference is longer at <3w on every one of our five: A12 19.040, A11 17.549, A14 16.269, A5 17.486, A10 15.991 mm.
**The transplant lost one thing: impedance.** The copper was drawn for a 0.077 mm dielectric and now sits on 0.0994 mm.

## 3. Clock and timing budget

- Clock: our defconfig used 648 MHz at the time of this report (tCK 1543 ps, UI 772 ps); since 29 December 480 MHz (2083 ps, 1042 ps). DDR3-1333 is 667 MHz (UI 750). The reference ran 720 MHz (UI 694).
- **Superseded by [TIMING.md](TIMING.md), which uses the data sheet of the fitted part.** At the time of this report the K4B4G1646E PDF could not be downloaded. Values are from a sibling Samsung part, K4B2G1646F, same JEDEC DDR3L speed bin: 1333 tDS(AC135) 45, tDH(DC90) 75, tDQSQ 125, tIS(AC160) 80, tIH(DC90) 150, tDQSS +-0.25 tCK. **Check against the K4B4G1646E sheet before sign-off.**

| Budget | 667 MHz | 720 MHz | Copper mismatch, board A |
|---|---|---|---|
| Write DQ, UI - tDS - tDH | 630 ps | 574 ps | 21.4 ps (3-4 %) |
| CA at 1T, tCK - tIS - tIH | 1270 ps | about 1159 ps (AC160), 1034 ps (AC135) | 40.7 ps (3-4 %) |
| DQS to CK, 0.25 tCK | 375 ps | 347 ps | 7.5 ps |

These budgets are before controller skew, jitter, crosstalk and ISI, none of which are published for the H616.

- **Training:** `dl/h616.c` trains read and write per bit (8 DQ + DM) when TPR10 bits 22 and 23 are set, write levelling bit 20, read calibration bit 21. DDR3 commands run 2T, except CS, ODT and CKE.
- **Package delays: unknown.** Not in the guide or the datasheet. Training absorbs them for DQ. Nothing trains them for CA.
- **Boot risk found:** `firmware/u-boot/configs/tau-zero_defconfig` and the boot-v385 draft use TPR10=0x002f0006 with fixed TPR11/12. These are YuzukiChameleon's per-bit delays, for different copper, with write levelling and read/write training off. The reference trains instead (TPR10=0xf83438). Use 0xf83438 at 648 MHz for first bring-up. Every "training covers it" argument below depends on this change.

## 4. Verdicts: (a) real, (b) limit supported for change, (c) checker error

| Finding | Verdict | Reason and action |
|---|---|---|
| z_se 42 + 3 group errors | **(a)** | 62 ohm against 50. The working board is ~52-54, so it does not excuse us. Micron allows 60 ohm "if enough margin", but no net of ours is under 60 everywhere. Fix: stackup 1080A plus width edits. Widening alone on 3313 fails: ball escapes and 0.2 mm lanes cannot take 0.125 mm |
| plane, 19 of 23 | **(c)** | The gate cuts the +3V3 zone (priority 97) out of +1V35_VCC_DRAM (priority 105), although the higher priority fills. Real fill gap is <=0.551 mm by the pipeline's own `ddr_fill`. Test: 2 failed before, all pass after (21 with `test_ddr.py`) |
| plane, 4 of 23 (CS_N 11.1, BA1 1.4, DQ7 1.1, A2 0.3 mm) | **(a)** | Tracks run too near the In4 supply plane edge. Moving the zone outline closes 3 and leaves CS_N 0.2 mm |
| z_diff DQS0 | **(a), small** | Solver says 104 ohm, inside the limit, but P and N are mostly uncoupled there. In2 width 0.09 -> 0.105 mm passes both ways |
| spacing length 5 | **(b), only with 1080A** | Number comes from an LPDDR4 guide. Working board is longer on the same nets. On 3313 our coupling is 25 % higher (0.109 vs 0.087), so the comparison does not hold there; on 1080A it is equal |
| via count 2 | **(b), with a caveat** | Working board has the same 2 / 2. Barrel delay is already in the ps check, which passes. Caveat: the reference is 0.6 mm thick, ours 1.6 mm, so our barrels are longer |
| skew DQS0 0.23 mm | **(c)** | P uses more F.Cu (5.76 ps/mm), N more In2 (7.10 ps/mm). Time skew is -0.01 ps. Matching the mm would create skew |
| spread CA, byte 1 | **(b)** | mm limits have no source. Working board is wider (15.26, 6.22 mm). ps limits stay and pass |
| spread byte 0 (6.50 mm) | **(b), weaker** | NOT covered by the reference (3.12 mm, widest byte 6.22). Rests on the ps limit (20.0 of 22 ps) and the budget above |
| USB0, USB1 | **(c)** | Solver: 90.7 and 90.1 ohm. The closed formula overstates In2 pairs |
| USB2 | **(a)** | Solver: 104 ohm on 3313, limit 99. On 1080A 98.6 (borderline). Widen towards 0.12 mm; not done |
| return vias (warning) | open | Tool placed 2 of 55 and added 2 DRC warnings; not kept. Needs hand work |

The closed formula reads LOW on outer layers. On 1080A, 273.5 mm of 0.0975 mm track passes the gate at 52.7 ohm but the solver gives 55.6 (0.6 over the limit). s1's solver gives 55.0 for 0.098 mm. JLC's own tolerance is +-10 %.

## 5. Copper fixes, ranked by gain

All on copies. Footprints, vias, nets and layers are identical to A, and rules files are unchanged.

| # | Fix | Effect on board.ddr errors | Status |
|---|---|---|---|
| 1 | Stackup 3313 -> JLC06161H-1080A **and** SE width 0.10-0.12 mm, A0 In2 0.11-0.12 | -42 (and -3 in high_speed) | done, `build_1080A.sh` |
| 2 | In4 +1V35 outline moved outward (north, west notch, corner), +0V9 edge back 0.14 mm | -3 with zone fix (stock tool hides it) | done, both boards |
| 3 | DQS0 In2 0.09 -> 0.105 mm | -1 (and -1 in high_speed) | done, both boards |
| 4 | HDMI pairs to 0.105, RF_LINE and ANT_FEED 0.155 -> 0.125 mm | needed by fix 1 (RF 44.7 -> 49.8 ohm) | done on 1080A |
| 5 | Widen on 3313 only | 0 at 3w (73); at 2w 79, worse | rejected |
| 6 | Spread the 5 CA lanes; lengthen DM0; GND vias; USB2 width | up to -5, others not in board.ddr errors | **not tried**, needs re-routing |

Fix 1 changes 879 widths on 59 nets and moves one A0 leg by 0.012 mm (hole clearance to the ODT via).
Before adopting 1080A: JLC quote, add 1080A to the `board.jlc_6l` gate, re-check HDMI, USB and RF with JLC's calculator, and check RF_LINE/ANT_FEED at the matching parts and antenna.

## 6. Draft lines for docs/WAIVERS.md (not approved)

| Limit | Old | New | Source | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|
| DDR3 CA length at <3w (`space_relax_mm`); **valid only with 1080A** | 12.7 mm | 19.04 mm | Old number is TI SPRAD06C (LPDDR4). Kononenko-K H616_DDR3 at 720 MHz: 19.040 mm, same code | 19.039 mm (A12) | Crosstalk on A5, A10, A11, A12, A14, which are not trained. Start at 648 MHz and run memtester; drop the clock if it fails |
| DDR3 via count difference, byte / CA | 0 / 1 | 2 / 2 | Same board: 2 / 2. Micron TN-41-13: <=20 ps per via, no count limit | 2 / 2; delay 21.0 of 22 ps, 39.4 of 44 ps | Our board is 1.6 mm, the reference 0.6 mm. DM1 has 1 ps margin. Needs write training on |
| Length spread DDR_CA (spec.yaml) | 2.5 mm | 10.2 mm, ps limit 44 kept | No source for the old number. Same board: 15.26 mm / 80 ps | 10.05 mm / 39.4 ps | Low. H616 package delay unknown |
| Length spread DDR_BYTE1 | 1.25 mm | 3.5 mm, ps limit 22 kept | Same board: 6.22 mm / 43 ps | 3.34 mm / 21.0 ps | Low with training on |
| Length spread DDR_BYTE0 | 1.25 mm | 6.6 mm, ps limit 22 kept | JEDEC DDR3L-1333 budget 630 ps (sibling datasheet). NOT the reference board (3.12 mm) | 6.50 mm / 20.4 ps | Low to medium. Weakest support here; confirm with the K4B4G1646E sheet |
| P/N skew DDR_DQS0 | 0.1 mm | judge in ps, limit 2 ps | mm ignores layer velocity. Same board: 2.63 mm / 15.4 ps | 0.23 mm / 0.05 ps | None expected |

Checker changes, not waivers. Each needs an independent review:
1. Zone priority: `fixes/zone_priority.patch` and its test.
2. In2 pair impedance formula: demonstrated by the solver, no patch or test written.
3. The spacing message says "5w (others)" but the DDR3 rule checks 3w. Text only.

Impedance is **not** proposed for a waiver.
