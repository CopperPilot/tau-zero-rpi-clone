# Rows that fail on both layouts

29 Dec 2026. Boards: D `base_d9` (md5 2df50623) and M `n6p` (md5 0c6ddb28), both checked with `release.py --base`. A row here is a finding that both have. Each has one of three answers:

| Class | Meaning | Rows |
|---|---|---|
| **A** | The checker is demonstrably wrong. Fixed, with tests that failed before | **8** |
| **B** | The limit has no source, or is stricter than its source, and a working H616 board measured with the same tool supports a new value. **Drafted, nothing applied** | **36**, in 9 draft lines |
| - | Waiver 1, accepted before (DDR command spread). It reaches the gates now | 1 |
| **C** | A real fault, or a limit that nothing supports changing. The fix is named | **15** |

Left out: the eight `local_routes` rows of the owner's decision (docs/BRIEF.md, last section), applied on `fab/owner-decisions`. Rows that wait for something else are at the end.

**Reference board:** H616_DDR3 of Kononenko-K, boots Linux at 720 MHz [by its author's report](https://github.com/Kononenko-K/Allwinner_H616_Devboard/issues/2). No memory stress test is known. It has 4 layers and is 0.6 mm thick, ours has 6 and 1.0 mm (1.6 mm until 29 Dec).
Measured with `docs/fab/common-rows/measure.py`, which calls the gates' own functions. Preparation of the file: [ddr-limits](ddr-limits/REPORT.md). No other open H616 board counts: for the LPDDR4 board of the same author no boot report was found, the Nebula board is in development.

**What is in force, 1 Jan 2027:** the first table of [WAIVERS.md](../WAIVERS.md) and nothing else. Measured on the release board `h15f` (md5 1980e4c3) and in force there: rows 27 to 29, 31 to 37, 39 (B22), 40 (B28), 41 (B29), 42 to 47 (V1 to V4, planes, lands), 49 (B15), 50 (B32), 51 (B33) and 52 (B34).
Not in force: row 30 (B3) and B36 to B41: **accepted by the owner, not proven (1 Jan 2027, points B and A)**, within the figures of his letter, without a new limit, so their checks stay red; every refused or withdrawn draft. The sections below keep the figures and the words of their dates; "not in force" there means that day.

## A: the checker was wrong

The pipeline is pinned and stays as it is. `tools/rescope/answers.py` answers its finding with a measurement, and `RELEASE.md` or `LAYOUT.md` shows both.

| Rows | What the gate said | What is true | Now |
|---|---|---|---|
| 4: C4, C41, C43, CC1 | 7.5 to 35.6 mm "from U1.D7, the nearest ball of its rail" | +3V3 has five supply pins besides U1.D7 (flash, SD card, USB-C controller, two of the radio) and three pins of the header and ribbon. The gate only knows BGA balls | `decap_loads.py` takes the loads from the schematic netlist, no list of capacitors. All four pass `board.decoupling` (12 mm above 1 uF). C41, C43 and CC1 stay in class C for `board.critical` |
| 1: DQS1_N "1 hairpins" | A turn outside the ball field | The net has 0 mm of track outside the ball fields. The pipeline defines hairpins as outside only (`routing_metrics.py`, NetMetrics) but does not test it | Holds only while the net has no copper outside |
| 1: DQS1 pair "side by side for only 0 %" | Limit 50 % of the length outside the ball field | Only DQS1_P has copper there, 1.5 mm, and 94 % of it runs beside DQS1_N. A half without copper there was counted as 0 % | The half that can be measured must reach the same 50 % |
| 1: "4 pairs below JLCPCB recommended spacing" | LP3/U2 and others, 1.0 mm | The gate treats inductors as chips. JLCPCB's table has no row for inductors, see [assembly.py](../../tools/rescope/assembly.py): 0.64 mm to a QFN, from the reference board | Answered only when `assembly.py` passes completely |
| 1: "Spacing unverified for 28 unclassified footprints" | No body known | `assembly.py` has the maker's body for each, test points are bare copper | Same |

**The gate's judgement of C42, CC6 and CS15 also named the wrong pin.** They fail against their own load as well, so they are in class C.

**The new check is stricter in one place:** every supply pin of a chip, module or card socket on such a rail needs a capacitor up to 1 uF within 3 mm. Otherwise a capacitor could leave its load and pass at another one. It finds U61.8 on both layouts and UW1.22 on M (8.42 mm).

## B: drafts, not applied

None of these lines is in force. To accept one, move it into the first table of [WAIVERS.md](../WAIVERS.md) with a number, `ACCEPTED` and the name in backticks. The gates then follow by themselves. **Read "ours" again from the final board first.**

| # | Rows | Limit | Old | New | Source supporting the new value | Ours, D / M | Risk at bring-up |
|---|---|---|---|---|---|---|---|
| B1a | 19 | DDR data lines and reset, smallest gap to a foreign track in track widths (`h616.single_gap_widths`) | 2 | `1.025` | Allwinner guide s2.4 asks 2W. Reference: 1.026, on 90 of 260 mm | 1.026 / 1.026 on `base_d12` / `n6u` | More crosstalk on short stretches, most of them in the ball fields. Training on, 648 MHz, memory test |
| B1b | 23 | DDR command lines, the same (`h616.command_gap_widths`) | 2 | `1.016` | As B1a. Reference: 1.0163, A9 beside A13, two lines in use | **0.998** / **1.013**, see below | As B1a, but these lines are not trained. Memory test in [BRINGUP.md 11.14](../../firmware/BRINGUP.md#1114-noise-of-ddr_vref-and-memory-test) |
| B2 | 6 | DDR pairs, the same (`h616.pair_gap_widths`) | 4 | `2.0` | Guide s2.4 asks 4W. Reference: 1.202 (CK_P), 1.827 (DQS1_N) | 2.028 / 2.028 | As B1a |
| B3 | 1 | Farthest DDR signal via from a GND via, mm (`ddr.return_via_mm`) | 0.635 | `2.32` (review) | The old value is from the RK3588 guide 3.4.3.2 item 2, another SoC. The H616 guide has no number. Reference: 2.632 (A2), 53 vias over 0.635 | 2.312 / **3.282** | The return current changes planes farther away: more noise when many lines switch. Our barrels are longer than the reference's |
| B4 | 4 | A10, A11, A12, BA1: track length over the shortest way (`route_quality.DDR_CA.detour`) | 2.5 | `3.74` | The old value is the pipeline's, from LPDDR4 boards. The extra length matches these lines to the clock. Reference: 3.744 (BA1), 3.232 (A12) | 3.720 / 3.722 | None of its own, delay is held at 44 ps |
| B5 | 1 | Byte 0 length spread, mm (`groups.DDR_BYTE0.tolerance_mm`), 22 ps stays | 1.25 | `3.0` | No source for 1.25 ([TIMING.md](ddr-limits/TIMING.md)). Reference: 3.12 on the same byte | 2.96 / 2.96 | Low with training on |
| B6 | 1 | Byte 1 length spread, mm (`groups.DDR_BYTE1.tolerance_mm`), 22 ps stays | 1.25 | `3.0` | As B5. Reference: 6.22 | 2.74 / 2.74 | Low with training on |
| B7 | 1 | Difference of via counts in a data byte (`ddr.data_via_diff`). Byte 0 stays at 0 by `data_vias.py` | 0 | `2` | TI's rule for another SoC. Micron TN-41-13 has no count, 20 ps per via at most. Reference: 2, the same lines | 2 / 2 | See TIMING.md: up to 18 ps not counted |
| B8 | 1 | The same for the commands (`ddr.ca_via_diff`) | 1 | `2` | As B7. Reference: 2 | 2 / 2 | Commands are not trained |
| B9 | 2 | CD2, CD10: GND pad of a capacitor to its via, mm (`decoupling.gnd_via_mm`) | 0.7 | `1.5` | The old value is the pipeline's. Guide s2.4 asks one supply and one GND via per capacitor, no distance. Reference: up to 3.05 (C52) | 1.43 / 0.85 | Less effective above some 100 MHz |

- **B1a: the +3V3 track beside DDR_DQ13** (0.804 on D `base_d9`) is gone on `base_d12`. Both boards are inside.
- **B1 and B2 do not cover DDR_VREF.** The guide asks 4 W there, `vref_space.py` holds it, and only rows named `vref.*` can answer it (draft below, none accepted). A line that the gate flags beside DDR_VREF is not answered by B1 or B2 either (`answers.py`, tested).
- **B1 has two limits with a name each.** Until rea-hardware v411 the gate knew names like DDR_CA0, not our DDR_A0, BA0, RAS_N or ODT, and never screened the command lines. Since v412 it does (guide s2.4: every single-ended line 2 W). `command_space.py` names our command lines, adds gap and place, and stops at a DDR name that nobody listed. The row of one kind does not answer the other (tested). Nothing is applied, so each line is a finding.
- **The 2 W screen looks at tracks only, like the gate:** a DDR track against tracks of other nets on the same layer, GND left out. The distance to vias, pads and pours is not measured, neither for the data lines nor for the command lines. So B1a, B1b and B2 say nothing about them. KiCad's clearance rules hold there. Only `vref_space.py` measures all copper.

| B1a and B1b, measured with `common-rows/single_lines.py` | Reference, without its unused lines ODT1, CS1, CKE1 | D `base_d12` (md5 e6293010) | M `n6u` (md5 89f26ca2) |
|---|---|---|---|
| Command lines under 2 W | 24 of 25 | 23 of 25 | 23 of 25 |
| Smallest gap in widths (mm) | **1.016** (0.099), A9 beside A13 | **0.998** (0.110), ODT beside DDR_VREF. Then 1.013 (0.099): A2 beside A12, BA2 beside A13 | **1.013** (0.099), A2 beside A12. Then 1.026 |
| Track of them under 2 W | 239 of 509 mm | 85 of 414 mm | 92 of 403 mm |
| Lines under 1.02 | 2 | 6 | 2 |
| Data lines and reset: under 2 W, smallest gap | 19 of 19, 1.026 | 19 of 19, 1.026 | 19 of 19, 1.026 |
| Track of them under 2 W | 90 of 260 mm | 82 of 253 mm | 77 of 252 mm |

- **B1b: neither board is inside.** M: A2 and A12, 1.013. D: the same two, A13 and BA2, 1.013. They need about 0.0003 mm more each, in practice some um.
- ODT beside DDR_VREF on D is never answered by B1b. The track has to move, as on M.
- Command lines are not trained, unlike the data lines, so for them B1a's "Training on" is no help. They run at half the data rate.
- **B3: M is not inside.** BA1 at (146.9, 102.1) and BA2 at (144.8, 103.0) are 3.28 and 2.87 mm from a GND via. A GND via near them closes it.
- **B5 changes what TIMING.md decided on 28 Dec** ("no waiver", when the spread was 4.34 mm). The copper now is under 3.0 mm as asked there, but the gate still judges 1.25.
- **B9: a via is better.** It is one via per capacitor. The draft is for the case that none fits.
- The gate prints the number of neighbours for B1 and B2. The number is no measure of crosstalk, so the smallest gap is judged. The reference has 28 flagged lines with up to 6 neighbours, ours 25 with up to 5.
- B7 and B8 also cover the repeated rows "via counts differ by 2 inside the group" of `board.route_quality`, and all of them the repeats in `board.critical`, `ddr_limits.py` and `test_dram_clock_6l.py`.

### Drafts 27 to 37 on the DDR copper of D, 30 Dec

**Still nothing accepted.** Same drafts with their future row numbers in WAIVERS.md, plus two new ones. Ours is board D `h12b` (md5 1b384b66). Both boards were measured with the same functions of rea-hardware v417. **The numbers have to be read again from the final board.**
**Support for all of them:** the reference board boots Linux at 720 MHz with this copper, by its author's report, without a known memory stress test. In our timing calculation it has less time left at 720 MHz than ours at 480 MHz, in every line ([TABLES.md](electrical/TABLES.md) section 9). The needs of the H616 are not published, so none of this is proof.
**Test for all of them:** memory test with 0 errors, cold and warm, on two boards ([BRINGUP.md](../../firmware/BRINGUP.md) section 5).

| Row | Draft | Limit | Old | New | Source supporting the new value | Ours, h12b | Reference, same parameter | Inside the new value, inside the reference? | Risk at bring-up |
|---|---|---|---|---|---|---|---|---|---|
| 27 | B1a | Smallest gap of data lines and reset, track widths (`h616.single_gap_widths`) | 2 | `1.025` | Guide s2.4 asks 2 W, neither board has them. Reference, 1.0256 rounded down | **1.0256**, DQ11, DQ13 and DQ15, on `edce0245` (31 Dec), not on `h12b` | 1.0256, on 90 of 260 mm | Yes, yes, **with no margin: both have the same figure.** Accepted by the coordinator on 31 Dec. It holds only if the release board is no worse than 1.0256 | Crosstalk. Write and read are trained. No public memory test of the reference board is known; ours, cold and warm on two boards, stays required |
| 28 | B1b | The same for the commands (`h616.command_gap_widths`) | 2 | `1.016` | as 27 | 1.031 (A11, A14, A12). Under 2 W on 94 of 392 mm | 1.016 (A9, A13), on 248 of 509 mm | Yes, yes | Crosstalk, and commands are not trained |
| 29 | B2 | The same for the pairs (`h616.pair_gap_widths`) | 4 | `2.0` | Guide s2.4 asks 4 W. Reference | **1.59**, DQS0_P beside STATUS_LED on In2. Then 2.028 | 1.202 (CK_P). **DQS0_P 2.151, DQS1_N 1.827** | **No.** Over the least of the reference, but not on DQS0_P. The LED track has to move | The strobe picks up an edge of the LED line |
| 30 | B3 | Farthest signal via from a GND via, mm (`ddr.return_via_mm`) | 0.635 | `2.32` | The old value is from the guide of another SoC (RK3588). Reference | 2.272, 52 vias over 0.635 | 2.632, 53 vias | Yes, yes. **But our board is 1.0 mm thick, the reference 0.6: our vias have about twice the inductance**, so the same distance is worse on ours. That is why the value is 2.32 and not 2.63 | Noise when many lines switch. The timing table shows the effect between its two bounds |
| 31 | B4 | Longest detour in the command group, track length over the shortest way (`route_quality.DDR_CA.detour`) | 2.5 | `3.74` | The old value is the pipeline's. The extra length matches the lines to the clock. Reference | **3.266** (BA1). Then A11 2.975, A12 2.868, A10 2.562 | **3.744** (BA1). Then A12 3.232, CKE 2.698, every other line at most 2.431 | Yes, yes, as the figure of the group. **A10 and A11 alone are longer than on the reference** | None of its own, the delay limit of 44 ps stays |
| 32 | B5 | Length spread of byte 0, mm (`groups.DDR_BYTE0.tolerance_mm`) | 1.25 | `3.0` | No source for 1.25. Reference | 2.96 (DQ3 to DQ6) | 3.12 | Yes, yes | Low: 22 ps to the strobe stay, training is on |
| 33 | B6 | The same for byte 1 (`groups.DDR_BYTE1.tolerance_mm`) | 1.25 | `3.0` | as 32 | 2.74 (DQ12 to DQ13) | 6.22 | Yes, yes | as 32 |
| 34 | B7 | Difference of via counts in a data byte (`ddr.data_via_diff`) | 0 | `2` | The 0 is TI's rule for another SoC. Micron TN-41-13: no count, at most 20 ps per via. Reference | 2 (DM1 2, DQ10 0) | 2, the same lines | Yes, yes. Barrels 0.94 mm against 0.6 | Bits up to 18 ps off, trained |
| 35 | B8 | The same for the commands (`ddr.ca_via_diff`) | 1 | `2` | as 34 | 2 (A0 2, A1 0) | 2. A0 has none there | Yes, yes. **A0 itself is not:** 2 vias, 0 on the reference | Not trained |
| 36 | B19 | Share of DDR_CA on its main layer (`route_quality.DDR_CA.main_layer`) | 70 % | `65.9` % | The old value is the pipeline's, no standard asks for it. Reference | 66.3 % | 65.9 % | Yes, yes. It was 59 % on `base_d12`, therefore section C below refused it | None of its own, delay and planes are checked |
| 37 | B20 | Longest hole in a DDR reference plane made by three or more antipads, mm (`critical.ddr_plane_hole_mm`) | none allowed | `2.28` | The rule is the pipeline's, without a number from a source. Reference | 2.275 beside DQ13 at (158.53, 112.05), 1.61 beside A1 at (146.14, 105.29). No DDR line crosses them: the edge of DQ13 passes at 0.275 mm, that of A1 at 0.126 | 5 holes, the longest 2.36. One of 2.27 on In1 under A1, A6, BA1, CKE and CK | Yes, yes. On the reference DDR lines cross such holes | A little more crosstalk beside the holes. A1 is not trained |

- **27 and 29 fail today.** They can only be accepted when the two tracks have moved.
- **DDR_VREF gets no row here.** Its gaps to the GND pour (0.190 mm, target 0.254) and to ED16.1 (0.351 mm) go back to the layout.
- **What the timing calculation includes:** lengths, vias, coupling to the neighbours and the way of the return current, on h12. It does not include the holes of row 37.
- Rows 36 and 37 are read by `tools/rescope/answers.py` from branch `fab/two-rows` on. Row 37 answers nothing if there are more than 4 holes.

### Independent review of the drafts, 29 Dec

Still not applied. Each needs the measured values of the final board first.

| Draft | Verdict |
|---|---|
| B2, B4, B5, B6, B7, B8 | Acceptable if the final board is inside. B5: the reason for "no waiver" was a spread of 4.34 mm, it is 2.96 now, and the 22 ps limit stays |
| B1 | Only with **1.02**: the reference's 0.996 is ODT1, an unused line. Later split: **1.02** for data lines and reset (B1a), 1.025 since 30 Dec, **1.016** for the command lines (B1b, reference A9 and A13) |
| V1 to V4, below | Acceptable on the numbers of the final board, in the ball fields only, with the noise of DDR_VREF and a memory test at bring-up ([BRINGUP.md 11.14](../../firmware/BRINGUP.md#1114-noise-of-ddr_vref-and-memory-test)). The planes keep a target of their own |
| B3 | Only with **2.32**: the reference is 0.55 mm thick, ours 1.0 mm (1.6 mm when this was written), so its via distances support little. M needs GND vias at BA1 and BA2 |
| B9 | **Refused.** C52 is a +3.3 V capacitor, not a DRAM one; the farthest DRAM capacitor of the reference is C13, 2.07 mm. The name also covers every capacitor of the board. Add vias |

The reference's 4 layers and thinner board also weaken B7 and B8 (barrel delay) and B1 and B2 on the inner layers.
The rule of 3 mm to every supply pin is the pipeline's own number: the text of the W25Q128JV and AP6212 datasheets gives no distance. It stays as a target.

## Space round DDR_VREF: draft, not applied

**30 Dec, the coordinator:** V1 to V4 and the target for the planes are to be accepted if the release board is inside all of them in the ball fields. They stand ready in [WAIVERS.md](../WAIVERS.md) as 42 to 46 with the figures of `h14`, not in force. `h14` is inside all five.

Allwinner H616 Hardware Design Guide V1.0 s2.4, PDF p16 (printed 15): "Vref 走线与其他网络的间距大于 4W", spacing between the Vref trace and other nets greater than 4 W, W the trace width.
It has no exception for GND, supplies, layers or ball fields, and does not say whose width. `tools/rescope/vref_space.py` takes the VREF track's own width. It judges the tracks and vias of VREF against the tracks, vias, pads and refilled pours of every other net. The lands of VREF itself are only shown. The H616 has no VREF pin: the net joins balls H1 and M8 of the DRAM, the divider, two capacitors and our test pad.

Smallest gaps, mm and widths of the VREF track (a gap can be the smallest in widths and not in mm):

| In the ball fields | Reference | D `base_d12` (md5 e6293010) | M `n6u` (md5 89f26ca2) |
|---|---|---|---|
| Signal, track or via | 0.140 mm, 1.399 W: via of BA2 | **0.110 mm**, 0.845 W: ODT. **0.125 mm**, 0.960 W: via of BA2 | 0.154 mm, 1.541 W: via of CAS_N. 1.438 W at 0.216 mm |
| Signal, pad | 0.102 mm, 1.023 W: A15 (M7) beside the via at M8 | 0.141 mm, 0.939 W: the same | 0.140 mm, 0.936 W: the same |
| GND, track or via | 0.164 mm, 0.656 W | **0.104 mm**, 0.416 W | 0.164 mm, 0.656 W. 0.145 mm at 0.967 W |
| GND, pad | 0.140 mm, 0.560 W: the divider R2 | 0.244 mm, 0.978 W: RD3 | 0.245 mm, 0.980 W: RD3 |
| GND, pour | 0.255 mm, 1.018 W | **0.100 mm**, 0.402 W: planes round the vias | **0.100 mm**, 0.402 W: the same |
| DRAM supply, track or via | 0.253 mm, 1.013 W. 0.201 mm at 2.011 W | **0.143 mm**, 0.571 W. **0.104 mm** at 0.693 W | 0.253 mm, 1.013 W. 0.176 mm at 1.174 W |
| DRAM supply, pour | 0.254 mm, 1.017 W | **0.100 mm**, 0.402 W: In4 round the vias | **0.100 mm**, 0.402 W: In1 round the vias |

| Outside the ball fields | Reference | D `base_d12` | M `n6u` |
|---|---|---|---|
| ODT, via beside the 0.25 mm track | 0.414 mm, 1.657 W | 0.417 mm, 1.668 W | 0.442 mm, 1.768 W |
| GND | 0.100 mm, pad of the divider | 0.220 mm, pad of RD3 | 0.207 mm, a via |
| DRAM supply | 0.140 mm, pad of the divider | 0.322 mm, pad of RD2 | 0.400 mm, pad of RD2 |

The reference also has ODT1 at 0.115 mm and ZQ1 at 0.100 mm. They give no support: ODT1 is not used, and ZQ1 goes to a resistor.

**The draft.** Each line would be a row of its own in WAIVERS.md. `Answers.vref` in `tools/rescope/answers.py` applies such a row, tested with planted ones. **None is accepted, so 4 W holds everywhere today.**

| # | Limit | Old | New | Holds for |
|---|---|---|---|---|
| V1 | `vref.GND.gap_widths` | 4 W | `0.656` | GND: tracks, vias and pads, in the ball fields. Not its planes |
| V2 | `vref.+1V35_VCC_DRAM.gap_widths` | 4 W | `1.012` | This supply only: tracks, vias and pads, in the ball fields. Not its planes. 1.013 is the rounded value: the reference and M measure 1.0126 and would fail it |
| V3 | `vref.signal_copper.gap_mm` | 4 W | `0.14` | Tracks and vias of every other net, in the ball fields. The reference measures 0.1399 |
| V4 | `vref.signal_pad.gap_mm` | 4 W | `0.103` | Pads of every other net, in the ball fields. The reference measures 0.1023 |
| Target | `vref.plane.gap_mm` | 4 W | `0.254` | **What the layout has to reach, not a concession to it:** planes and other pours of any net round VREF, in the ball fields. The reference's value. **Draw 0.26 mm** at both vias, measured to the flat sides of a polygon and not to its corners, so that rounding does not fail 0.254. Under 0.254 mm nothing answers. From there on it also needs an accepted row, because the guide asks 4 W |
| - | `vref.outside.<net>.gap_mm` | 4 W | no value drafted | Outside the ball fields 4 W stays. An exception needs a row with the name of the net |

**Conditions of V1 to V4:** in the ball fields only, accepted on the numbers of the final board, and followed by [BRINGUP.md 11.14](../../firmware/BRINGUP.md#1114-noise-of-ddr_vref-and-memory-test): noise of DDR_VREF at most 1 % of +1V35 (data sheet of the DRAM) and a memory test with 0 errors.

**What the draft would leave** (measured on `base_d12` and `n6u`):
- **Both: the planes at 0.100 mm round the two VREF vias**, GND and +1V35. That is 0.402 W at the via of H1 and 0.670 W at the via of M8, where VREF is 0.15 mm wide. In an earlier version V1 answered GND at M8, because 0.670 is over 0.656. V1 and V2 leave the planes out now (tested). The planes have to go back at both vias: 0.26 mm drawn, 0.254 mm is the limit.
- **D only:** ODT and the via of BA2, below V3. The GND track (0.104 mm), a GND via (0.129 mm) at the via of H1, below V1. Two +1V35 vias (0.143 and 0.104 mm) and a +1V35 track (0.193 mm) near H1, below V2.
- **Outside the fields, both:** ODT, GND and +1V35 at the divider. Move them, or name each in a row. The pads of the divider are part of the circuit and cannot reach 4 W of a 0.25 mm track.
- **4 W cannot be reached between the vias of the DRAM field.** At 0.8 mm pitch with 0.35 mm vias, a 0.1 mm track in the middle has 0.175 mm on each side, 1.75 W. At 0.09 mm, our narrowest, it is 2.0 W.
- The reference supports little: 4 layers and 0.55 mm, and "runs at 720 MHz" is its author's report. It shows that such a board works, not how much noise its VREF has. Its own GND pad at the divider is below V1.

## C: to be fixed

| Rows | Fault, D / M | Fix |
|---|---|---|
| 1: CS15 | 100 nF, 4.4 / 4.1 mm from U61.8, the supply pin of the flash. No other small one is nearer than 4.0 | To 3 mm of U61.8. The reference has no support: its farthest 100 nF is at 3.55 mm |
| 1: C42 | 100 nF, 3.3 mm from UW1.22 / 4.2 from U61.8 | To 3 mm of either. On M to UW1.22, which has none |
| 1: CC6 | 100 nF, 4.4 / 3.1 mm from DP40.1 | To 3 mm of a +3V3 pin of the header |
| 3: C41, C43, CC1 | 22, 22 and 10 uF. 7.2, 7.8, 6.1 / 3.5, 8.4, 6.8 mm from the nearest load. `board.critical` allows no warning, so 3 mm | C41 to the output of L2, C43 and CC1 to a load. No waiver: the reference's 10 uF capacitors stand at most 2.9 mm from the part they serve. Its C51 is 18.7 mm from the SoC but feeds another circuit through R10 |
| 1: CS6, GND pad | No GND via that its copper reaches within 0.7 mm: nearest 1.98 / none | A GND via at the pad. Also outside B9 |
| 1: DDR_CA "only 59 % on its main layer" | 58.9 / 59.0 %, limit 70 % | **No waiver possible:** the reference has 65.9 %. 46 mm of 414 mm have to move to the main layer for 70 %, 29 mm for the reference's value. No standard asks for this. If the DDR block is not routed again, it is a question for the owner |
| 1: ED13.2 | D: GND via at 1.09 mm, 1.0 allowed. M: via at 0.74 mm, but the profile asks for GND on In1 and In3, which M has on In2 and In4 | D: via 0.1 mm nearer. M: planes in `rea/critical.json`, on `fab/back-soc` |
| 1: CU4 | 0.31 / 0.40 mm from the board edge, 1.0 asked. Own rule against cracked parts (STATE.md, 29 Dec), no waiver | Move it inwards |
| 1: silkscreen | A line of U6 lies on pad 1 of TYPEC2 | Shorten the line |
| 1: track ends beside the via centre | KiCad warnings on GND, +5V, +5V1, +1V35 and DDR_CK_P | Snap the ends to the centres. The release needs a DRC without warnings |
| 3: `[protection]` ILIM of U4, U5, U9 | Track 1.36 to 1.44 mm, `max_track_mm` was 1.1 | **1.40 mm since 29 Dec**, owner decision 2, rows 22 to 24 of WAIVERS.md. A track over 1.40 mm still has to be shortened: JLCPCB's 1.0 mm gap makes 1.33 mm the shortest |

## Local limits, 29 Dec 2026 (branch fab/local-limits)

Nothing here is accepted. Boards: D `base_d24` (472bb860, refused for another reason, its capacitors are current), reference as above. Both columns come from `tools/rescope/cap_vias.py`: the gate's own function. The reference declares no plane layer, so there a pour on any layer counts. Ours are measured on In1, In3 and In4, as in the gate (until 29 Dec evening on any layer: C12 then had 0.30 mm to a scrap of 0.1 mm2 on F.Cu; on the planes it has none).

**Corrected on 29 Dec after the review of 6041044:** the script took the nearest via of the net even when no copper leads to it. So 1.72 mm for CS18, 4.23 for CS19, 3.86 for CP10 and 5.03 for C51 of the reference were none. Test: `tools/test_cap_vias_6l.py`, on the copper around these pads.

| Kind | Reference, supply / GND via, mm | D over 0.7 mm | Draft |
|---|---|---|---|
| CPU, GPU and SYS capacitors | up to 1.69 (C45) / 2.80 (C48) | none on `base_d24` | **None. 0.7 mm stays** |
| DRAM capacitors | up to 2.48 (C5) / 5.36 (C4) | CP10: no supply via | **None.** D sets a via |
| 3.3 V and 1.8 V, up to 1 uF | 1.82 (C62), 1.47 (C61), C14 and C58 none / up to **2.35** (C62) | Supply: CC6 2.00, CS12, CS13, CS18, CS19 none. GND: CS17 1.04 | B11 for GND. Supply: none, D sets vias |
| 3.3 V and 1.8 V over 1 uF | 0.77 (C52), 0.89 (C53), C51 none / up to 3.05 (C52) | CC1 1.78, C43 0.82 | None, D sets vias |

| # | Limit | Old | New | Source supporting the new value | Ours, D | Risk at bring-up |
|---|---|---|---|---|---|---|
| B10 | Supply via of small capacitors | 0.7 | **refused** in review, stays 0.7 | CS18 was its only value of D, and false | - | - |
| DRAFT B11 | GND pad to via, capacitors up to 1 uF on +3V3, +3V3_VCC_IO and +1V8, mm (`decoupling.io.gnd_via_mm`) | 0.7 | `1.05` | The old value is the pipeline's, without a source. Guide s2.4 asks one via per pad and gives no distance. Reference: 2.35 (C62, 100 nF at a 3.3 V ball), joined by copper | 1.04 (CS17), joined by copper | Less effective above some 100 MHz. These rails feed slow inputs and outputs |
| B12 | Supply via of capacitors over 1 uF | 0.7 | **refused** in review, stays 0.7 | The reference has 0.77 and 0.89 mm, D 1.78 | - | - |
| B13 | Reserve of the radio at VBAT (`feedback.Radio VBAT.reserve_mV`) | 30 | **refused** and withdrawn, stays 30 | The sourced sum below is at least 22 mV, so 20 is too little | 27.9 (3.2279 V at least), 2.1 mV short: D takes it out of the copper | - |

**What the reserve has to cover** (B13). Only values read from the SY8089 sheet (Rev. 0.9A) or measured on our netlist, no assumed bandwidth or ESR:

| Part | mV | From |
|---|---|---|
| Dip when the radio starts to send, 0.32 A (CYW43438 p79) | 16 | Load transient plot, p6: 89 mV for 0.2 to 2.0 A, read from the picture to about 5 mV. 89 x 0.32 / 1.8. It includes the load regulation of this step |
| Load regulation for the other 0.42 A | 4 | Same plot: the output settles about 8 mV lower at 2.0 A than at 0.2 A, 0.47 % of 1.8 V. 0.47 % x 0.42 / 1.8 x 3.3 V = 3.6 |
| Ripple, low side | 2 | 0.84 A peak to peak (TABLES 1b) at 1 MHz (p4, typical) into 54 uF: 1.9 mV peak to peak, 1 mV below the middle, without ESR; rounded up |
| **Sum, at least** | **22** | A second reading of the plot in review gives a dip of 83 mV and 9 mV at 2.0 A: 21 mV |

- **It is a lower bound.** The plot is a typical curve at 1.8 V out. The sheet's circuit (figure 1) has 2 x 22 uF and 22 pF across the upper feedback resistor. **We have no such capacitor across R40**, and at 3.3 V the feedback pin sees 1.8 times less of an error. If the dip grows by that ratio it is 29 mV and the sum 35 mV.
- **Total tolerance of U3:** the table of the sheet gives no load or line regulation. The only tolerance is VREF 0.588 to 0.612 V, +/-2 %, at 25 C without a stated load (p4). The 3.236 V at which our drop calculation starts already has all of it, the resistors, their temperature and the current into FB, 82 mV below the nominal 3.318 V. Whether it includes the load is not said, so the 4 mV above are counted again.
- So the static voltage keeps 3.2 V and the short dip may not. 3.2 V is the chip's limit for its best radio figures (CYW43438), the module takes 3.0 V (AMPAK AP6212 v2.3 p6).
- **Ways to close it without a waiver**: 2.1 mV less drop in the +3V3 copper to UW1.9 meets the 30 mV. Or R40 from 45.3k to 46.4k (E96): 3.31 V at the low end, 3.46 V at the high end by the same calculation, against 3.6 V for the module, the flash and the card. That covers the 35 mV too. Not decided; the loads on +3V3, U3's heat and the LCSC code would have to be checked first.

### CEC, USB port 3 and the 100 nF at U1.E18, 29 Dec evening

**1. HDMI1.14 to D17.1, 5.5 mm: dropped, no row.** A layout figure of the old board (commit d4928db, "Local layout regression budgets"), without a source.
D17 (B5819WS) is the diode in series with the 27k pull-up RH7, so that a board without power does not load the line. It protects nothing, and its distance to the connector has no
function. What counts stays checked: joined after refill, anode and cathode the right way round, D17 to RH7 at most 1.6 mm, and at most 72 pF of copper on both sides of RH6.

**The clamp ED7 keeps its 22 mm, and it is not good.** On D its pads stand **12.1 to 14.2 mm** in a straight line from HDMI1, 17.2 mm by track (e80). The guide says only "close to the
HDMI connector", without a figure. The clamp ED8 of HDMI_5V stands 7.9 mm away. **There is nothing to compare with:** the reference board has no HDMI connector, the balls of its H616 are not connected.
**On g1 the track from HDMI1.14 to ED7.4 is 26.4 mm: over the 22 mm, a fault of the layout.** It showed only after the length of D17.1 was gone, which failed first.
So for the discharge at CEC the 22 mm prove nothing. The reviewer should judge whether ED7 may stay there.

**2. B15, accepted by the coordinator on 31 Dec, in force as row 49 of [WAIVERS.md](../WAIVERS.md) with the figure of the release board**

| | Row | Now | Draft | Why | D | Reference |
|---|---|---|---|---|---|---|
| DRAFT B15 | USB port 3 (J1), longest piece of a line without ground under it, mm (`usb.USB3.longest_gap_mm`, read by `tools/test_usb_6l.py`) | 0.1 | `0.35` | The 0.1 is from the old layout (commit d397e37), no source. USB 2.0 7.1.6.2 asks for 70 to 110 ohm, measured with a 400 ps edge: 0.35 mm shifts it by under 2 ohm, see below | DP 0.337, DM 0.334 | D+ **0.488**, D- **0.767** |

- **Why 0.35 mm is enough:** 0.35 mm are about 2.4 ps. If the pair had twice its 90 ohm there, a 400 ps edge would come back with 0.75 x 2 x 2.4 / 400 = 0.9 %. On the screen that is 1.6 ohm,
  against the 20 ohm of room to 70 and to 110 ohm (USB 2.0 7.1.6.2). Calculated, not measured.
- **What the row does not say:** that the pair has 90 ohm. That is the owner's question Q3, and only the first board proves it.
- **Not the reason, only for comparison:** `H616_devboard.kicad_pcb` (Kononenko), its USB pair with the same tool, F over In1 and B over In2. Its second pair, wired as UART, has 2.3 mm and does not count.
  We know that the board starts. **We have no proof that its USB port runs at high speed.** The guide gives no figure either.
- **On D** both lines run on In2 at (133.0 to 133.2, 101.6 to 102.1) over a slot of about 0.32 mm in In3. In it lies the sense track of VDD_CPU to U2.1, 0.12 mm wide.
  In3 is 0.092 mm away. In1 on the other side is whole there, 0.6 mm away. USB2_DP crosses the same slot, 0.335 mm, and passes, because port 2 is held at 0.5 mm.
- **No cheap cure in the copper,** by the layout agent of D. That is its judgement, not a trial. A crossing of a slot of 0.32 mm is short against the edge of a 480 Mbit/s signal: 0.5 ns is about 75 mm.
- The general limit of `usb.py`, 0.5 mm, stays as the second net.

**3. CS19 at U1.E18: no row.** The pad has no via of its own on the +3V3_VCC_IO plane, the copper way to the ball is 3.46 mm. The via 1.11 mm from the pad touches no pour. The reference has 1.47 and 1.82 mm to
the supply via of its 3.3 V capacitors and 1.8 to 8.9 mm of copper, so the 3.46 mm are inside its range, the missing via is not. D could reach 1.11 or 0.69 mm by taking width from the pour of
+1V35_VCC_DRAM (2.2 to about 0.9 mm, estimated). That needs the DC margins of the DRAM calculated first. **Until then the finding stands.**

**4. C43: its vias are solved in the copper,** moved by 0.17 mm. Supply via 0.66 mm, GND 0.17 mm, limit 0.7. C43 stands at L2.2 since h10 and has no route to U1.D7 to keep, see VCC_PG below.

### Length of the antenna feed: no draft

UW1.2 to R10.1 stays at most 20.51 mm (`tools/test_orientation_6l.py`), the length of the old layout, from no source. D has 20.80 mm on `d68_1_e71`.

- **Loss** (`tools/rescope/feed_loss.py`): 0.0205 dB/mm nominal, 0.0241 at worst, with Df 0.019 of 1080 prepreg (Nan Ya NP-155FTL/FR/FB sheet, July 2022, p6; JLCPCB names NP-155F). D's feed loses 0.43 to 0.50 dB, 0.007 dB more than 20.51 mm.
- **B14, 41 mm for 1.0 dB, was refused in review.** No source gives a loss that is allowed. The "0~2 dBi peak gain" of the AP6212 sheet says which antenna to choose, and the 1.0 dBi of ANT1 is typical on the maker's own board.
- Left: 0.29 mm less track, or a decision of the owner on the 0.007 dB.

**5. DRAFT B17, bulk capacitors of the SoC rails, not applied**

`board.critical` takes every capacitor over 3 mm from the nearest ball as an error, bulk capacitors too. `board.decoupling` warns there and fails over 12 mm. The 3 mm are the pipeline's, without a source.
Straight line from the pad to the ball, as the gate measures. The same five lines came with rea-hardware v411 on g1, and with the same figures.

| | Limit | Now | Draft | g1 = h8 | Serves | Source for the new value |
|---|---|---|---|---|---|---|
| DRAFT B17a | `decoupling.C53.ball_mm` (22 uF, VDD_CPU) | 3 | `5` | 3.4 | SoC | Guide p9: "close to the pins", no distance. 5 mm is our own limit of `bulk_place.py`, there through the copper |
| DRAFT B17b | `decoupling.C54.ball_mm` (47 uF, VDD_SYS) | 3 | `5` | 4.1 | SoC | as B17a |
| DRAFT B17c | `decoupling.CS6.ball_mm` (10 uF, VDD_SYS) | 3 | `5` | 3.0 (just over 3) | SoC | as B17a |
| DRAFT B17d | `decoupling.CP10.ball_mm` (10 uF, +1V35) | 3 | `12` | 9.0 | PMIC, output of LP3 | X p26: 10 uF at least at the output. X p28: near the inductor, not near the SoC. 12 mm is the bulk limit of `board.decoupling` |
| **no draft** | CP7 (10 uF, VDD_CPU) | 3 | - | 6.0 | neither, see below | **One of CP7 and C53 goes to LP2.2, see below** |

- **Reference** (Kononenko-K H616_DDR3, same function): every 10 uF capacitor of these rails stands at its inductor, 1.5 to 1.9 mm away and **26 to 37 mm from the nearest ball**. At the SoC it has only 2.2 uF parts, at 0.4 to 2.1 mm.
  So the reference supports B17d. For B17a to B17c it shows only that a board starts without any capacitor over 2.2 uF near the SoC.
- **What this does not show:** `pdn.py` on h8 says NOT PROVABLE for CPU, SYS and DRAM. At a load step of the whole maximum in 100 ns VDD_CPU holds 1.72 of 1.8 A even with a regulator of 300 kHz (h8's figure; h14 held 1.58 A, because C53 moved to the converter's coil LP2; `h15f` holds 1.63 A), VDD_SYS its 1.6 A only from 300 kHz on.
  Those steps are upper bounds, no published figures. These rows do not close checklist 03.07. The load steps are measured in BRINGUP.md.
- **Fault, not a row: VDD_CPU has no capacitor at the output of its converter.** X p28 wants the output capacitor near the inductor, X p26 at least 10 uF, guide p9 22 uF at the DCDC. The nearest one to LP2.2 is CP8, 18.0 mm away in a straight line.
  VDD_SYS has CP4 at 0.8 mm, +1V35 CP15 (1 uF) and CP10 (10 uF) at about 2.6 and 4.5 mm (all of h8; on `h15f` CP10 stands 2.0 mm from LP3.2, and CP15 at the SoC, 0.36 mm from its ball, no longer at the converter). `tools/rescope/converter_caps.py` finds it now (checklist R4.12), and table 2b of TABLES.md no longer passes on the total.
  **Ordered for h10: C53 (22 uF, the value of the guide) to LP2.2 and CP7 into its place at the SoC.** The SoC then keeps CP7, CP8 and CS4, 30 uF nominal; the guide asks 28.6 uF there. Second choice: CP7 alone to LP2.2, the SoC keeps 42 uF.
  With the first, B17a falls away: C53 is the converter's own part, and CP7 needs a row only if it ends over 3 mm from its ball. The final board decides which name the row gets.
- **CP10** is to move within 3 mm of LP3.2 on h10 (now 4.5 straight, 4.97 through the copper). Then the gate drops it as well. **B17d stands only if CP10 cannot move**, and then `converter_caps.py` fails too.
- **GND vias:** a capacitor counts only with a GND via within 1.0 mm. On h9 CW23, CW24, C48, CP6 and CP9 have none. CW23 or CW24 must get one.
- **Not covered by these rows:** guide p9 asks 10 uF for the DRAM rail at the SoC. The nearest 10 uF there is CP10 at 9.0 mm; nearer are CD5 (1 uF, 2.7 mm) and CD9 (100 nF, 2.0 mm). The reference has none there either.

### SMD parts beside plated holes ("tht to smd"): explanation for the JLCDFM record, no draft

`board.tht_smd` and JLCDFM ("tht to smd") call everything under 2.03 mm a danger. On `h9` 19 parts on the solder side are nearer to a pin land of DP40, the nearest CC1 (0.19 mm) and R6 (0.28 mm), and 6 on the component side. **The finding stays visible, nothing is switched off.**

**JLCPCB bills DP40 as manual assembly. That is a price, not a promise of the process.**

| Source | What it says |
|---|---|
| Our quote for M, 5 boards, 29 Dec 2026, 17:51 | "Hand-soldering labor fee $3.61", "Manual Assembly $3.30". At $0.0165 a joint that is 200 joints: 40 pins x 5 boards, so only DP40. The same quote has "PCB assembly fixture $16.54"; what it holds or covers is not said |
| JLCPCB's page of the part, C50980 | Assembly type "Wave Soldering" |
| JLCPCB, PCB Assembly FAQs, read 30 Dec | Parts marked "wave soldering" in the library "will be assembled manually" |
| JLCPCB, capabilities page of the assembly, read 30 Dec | Through-hole parts "are assembled using wave soldering" |

- **By hand no published distance is broken:** none was found on JLCPCB's pages. The 2.03 mm are the threshold of their automatic screen.
- **By wave or selective nozzle** their blog asks 2.5 and 5 mm. 27 and 47 parts on the solder side are nearer than that.
- **HDMI1, TYPEC1 and TYPEC2** are "SMT Assembly" and not among the 200 joints.
- **Still recommended: ask JLCPCB with the order (R8.06).** "Is DP40 (C50980) soldered by hand, by wave or by selective nozzle, and are SMD parts from 0.2 mm beside its pins on the solder side acceptable?"

**The same for each connector, release board `h15f` (md5 1980e4c3), distance from land to land, parts under 2.03 mm.** All four connectors stand on the front, so the back is the side where a wave or a nozzle would work.

| Holes of | Which joint, which process | Back: parts, under 1 mm, under 0.5 mm, nearest | Front: the same |
|---|---|---|---|
| DP40 | 40 pins of the header. Billed as manual assembly; JLCPCB's pages name hand and wave | 18, 10, 1, 0.38 mm (R6) | 6, 4, 1, 0.22 mm (UW1) |
| TYPEC2 | Four shell legs. The part is "SMT Assembly"; whether the legs are soldered in the oven or afterwards is not published | 21, 9, 5, 0.27 mm (CE1) | 7, 4, 1, 0.31 mm (U6) |
| TYPEC1 | As TYPEC2 | 18, 8, 3, 0.31 mm (ED2) | 3, 2, 0, 0.55 mm (U6) |
| HDMI1 | Shell legs, as TYPEC2 | 13, 6, 2, 0.10 mm (CC7) | 5, 4, 1, 0.30 mm (RP3) |

| Asked about | Joint | Side | mm |
|---|---|---|---|
| R6 | DP40.37 | back | 0.38 |
| R4 | DP40.27 | front | 0.68 |
| R19 | DP40.27 | back | 1.03 |
| RC3 | DP40.15 | back | 1.05 |
| RP7 | TYPEC2.1, a shell leg on GND | back | 0.79 |

**The record.** [rea/tht-smd-6l.json](../../rea/tht-smd-6l.json) names every part under 2.03 mm with its side, joint and distance, and each connector with its joint and process. `tools/rescope/tht_smd.py` and `test_control_paths_6l.py` fail when a part is not in it, or is nearer than recorded by 0.001 mm. That replaces the old test, which asked 2.03 mm of 13 chosen parts and looked at no other. Against `h12b` one part is new on `h13`: R55 beside TYPEC2.4, 1.71 mm, on the back. The distances belong to one placed board: after a new placement `tht_smd.py --write` lists what is new or nearer and writes them again, and the difference is read before the commit. It adds no connector: joint and process are written by hand.

**What is new or nearer in the record of `h15f`, and why the part stands there.** The record before it was of an older layout. By the layout agent none of these ten was moved for `h15f`; eight have stood there since `h15c` at the latest, RE1 and TP4 since `h10`. All stand on the back except R10. Nothing here is a permission: the question to JLCPCB above covers them too.

| Part | Beside, mm | Why there |
|---|---|---|
| C44, 10 uF, +5V | HDMI1.20, 0.722 | Bulk of +5V at the input of U3 |
| C58, 100 nF, TYPEC1_VBUS | TYPEC1.3 0.658, TYPEC1.4 0.833, TYPEC2.2 1.878, TYPEC2.1 1.969 | At U6.5: TI asks for at least 0.1 uF closest to IN ([CHANGES.md](electrical/CHANGES.md)) |
| C59, 10 uF, +5V | TYPEC2.1 0.385, TYPEC1.4 1.735 | At U6.6: TI asks for at least 1 uF close to OUT |
| CC6, 100 nF, +3V3 | DP40.1 0.725 (was 1.175), DP40.3 0.957 | Within 3 mm of the +3V3 pin of the header |
| CP3, 10 uF, +3V3_VCC_IO | TYPEC1.4 0.607 (was 0.727) | Supply capacitor between the two sockets |
| ED2, clamp on TYPEC1_VBUS | TYPEC1.4 0.305 (was 0.47) | A clamp belongs at its socket |
| R10, antenna match | TYPEC2.4 1.818 (was 1.906) | In the line from the radio to the antenna |
| R55, 1.5k, +1V8_AVCC | TYPEC2.4 1.709 | Load of the +1V8_AVCC regulator |
| RE1, 374k, enable of U6 | TYPEC1.3 0.45, TYPEC2.2 1.93 | Divider from TYPEC1_VBUS to the EF_EN input |
| TP4, test pad | HDMI1.20 1.985 | A bare pad, no part and no joint |

**Is there a hard figure of JLCPCB? None was found** (30 Dec 2026):
- The assembly terms name one distance only, 2.5 mm from a body to the board edge. The assembly capabilities page names none for SMD parts beside holes. It says that in the wave "solder is applied only to the designated through-hole components".
- The 2.03 and 3.05 mm are the steps of JLCDFM's display. No page explains them, and no run was a refusal.
- 2.5 mm (wave) and 5 mm (selective nozzle) stand in blog articles as advice. If one of these processes is used, the board is under them.

**What can go wrong:** by hand, an iron can touch or remelt the small part, or a bridge can form to it. With a wave the part gets solder it should not have. Both can be seen on the finished board: look at R6, R4, R19 and RC3 and at the parts under 0.5 mm in the table. The four shells and RP7 have the same question, since the soldering of the legs is not published.

**Not drafts, but corrections:**
- **Feedback inputs of U2** (`tools/rescope/sense.py`): the demand for a short track from pins 1, 16 and 4 to the inductors is gone. Guide s2.11 warns of that place. New errors: open, wrong net, two joints, a joint nearer to the inductor than to a capacitor. A joint that is not at the load is a note with the voltage budgets that hold it. **D: U2.4 fails**, it sits in the pour of LP3.2, 0.68 mm from the inductor and 2.85 mm from CP15. U2.1 and U2.16 pass as notes.
- **100 nF at VCC_PLL, U1.D12** (`control_paths.py`): CS13 within 3 mm. The guide (s1.4.1) says at the pin, the 3 mm are ours as for the others. `base_d24` 2.34 mm, passes.

## Width of the AVCC tracks: DRAFT B18, 30 Dec 2026, not applied

No check holds the width, so nothing fails without this row. It records why we are under a figure of the guide.

| # | Limit | Old | New | Source supporting the new value | Ours, D | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B18 | Width of the +1V8_AVCC tracks, mm (guide G p18, section 2.7, audio: at least 25 mil = 0.635) | none in our checks | no width. The drop decides: 2 mV at H17 and at D18 (`dc_drop` in `rea/critical.json`), which is in force | Reference board Kononenko-K H616_DDR3, runs: AC_AVCC from D18 to its 2.2 uF is 3.56 mm of 0.10 mm track, all of it; +1V8, which feeds H17 and H20, has 8.9 mm at 0.10 and 13.1 mm at 0.20 mm beside its wide parts | `h9`, `h11`: 21.4 mm, 8.0 mm of it 0.09, 2.5 at 0.13, 4.7 at 0.15, 0.8 at 0.20, 5.5 at 0.25 mm. None at 0.635. Drop 0.50 mV under the 2 mV (`h9`, review) | Noise on AVCC: the sensor and video converters in U1 use it. The guide writes for audio, which this board does not have |

- **0.635 mm cannot reach the balls:** their pitch is 0.65 mm.
- **What helps most is C57 near the balls**, not the width: it is 0.52 mm from H20 and 3.82 mm from the farthest ball on `h9`. TI's U10 senses there.
- **Request to D, no condition:** where there is room outside the ball field, 0.25 mm instead of 0.09 mm on B.Cu (6.7 mm of track).

## CW29 and the board edge: DRAFT B21, 30 Dec 2026, withdrawn

**Withdrawn on 30 Dec.** Our own rule became 0.5 mm for body and land at a routed edge (`tools/rescope/edge_rails.py`). JLCPCB's 2.5 mm stay open for every part in [edge-rails.md](edge-rails.md), owner question 16. No row can settle them. What follows is the record.

`board.edge_clearance` measures the courtyard and prints it as the part: "CW29 0.3 mm". For a row with the name of the part `answers.py` measures the body at the maker's largest size. Without such a row the finding stands, however far in the body is. On `h12b` (md5 1b384b66):

| CW29 to the board edge, mm | `h12b` | `h14`, md5 43e7134c, 0.1 mm further in |
|---|---|---|
| Courtyard | 0.275 | 0.375 |
| Land | 0.40 | 0.50 |
| Body, 0.63 x 0.33 mm at most (Murata JELF243C-0021H-01 p5) | 0.635 | 0.735 |

**The reviewer, 30 Dec: not to be applied on this evidence.** The source below does not support it, because the same page also counts copper, and the land of CW29 is 0.40 mm from the edge. First D is asked whether CW29 can move inwards. Otherwise the coordinator decides on JLCPCB's terms. **It has moved: on `h14` the land has 0.50 mm, just the 0.5 mm of that page. The draft is withdrawn all the same: a published limit of JLCPCB is no matter for WAIVERS.md (coordinator, 30 Dec). What JLCPCB's texts mean for a board with rails is being settled.**

| # | Limit | Old | New | Source | Measured | Risk |
|---|---|---|---|---|---|---|
| B21 | Body of CW29 to the routed board edge (`board_edge.CW29.body_mm`) | 1.0 mm, our own reliability rule | `0.5` | JLCPCB, https://jlcpcb.com/blog/pcb-panelization: "Maintain minimum clearances of 1.0mm from V-scores and 0.5mm from tab routes, increasing to 2.0mm for tall or sensitive components." The part is 0.4 mm high. **The same page: "maintain all components and copper at least 1.0mm away from V-scores and 0.5 mm away from tab routes". The land has 0.40, so this is not met where a tab is near** | 0.635 | A tab broken off beside it can crack the coil or its joints, and the land is only 0.40 mm from the edge. Then the antenna match is lost. So: edge routed, no V-cut, no tab near the antenna corner (order remark) |

**What speaks against it:**
- JLCPCB's assembly terms, Notes on DFM no. 3, ask for 2.5 mm from the body to the edge and name no exception. That stays an open point, as for the sockets below.
- Their articles disagree. https://jlcpcb.com/blog/pcb-board-outline: "at least 0.5 mm (ideally 1.0–3.0 mm)" from edge and tabs. https://jlcpcb.com/blog/pcb-mouse-bites: 1.5 mm from a tab to the nearest part or land. https://jlcpcb.com/blog/pcb-panelization-tools-techniques: 3 to 5 mm from the perforation.
- They are articles, not terms. All pages were read on 30 Dec 2026.

## Layer changes of the SD card clock: DRAFT B22, 30 Dec 2026, not applied

**Decided by the coordinator, 30 Dec: accepted for the release board once the calculated times on `h14` are inside the limits.** On `h14` (md5 43e7134c) the clock keeps the guide's 2 widths on its whole 31.9 mm. The row stands ready in [WAIVERS.md](../WAIVERS.md) as 39, not in force; `tools/test_sd_protection_6l.py` reads it and demands the 2 widths. **What was open after `h13`:**
- **The source condition was not met with the firmware before 30 Dec (50 MHz). With the 40 MHz image it is, by calculation, on a route planned for `h14`; to be read again on `h14` itself.** It says that the clock is high and low for at least 7 ns. With the drive level of the image before 30 Dec it was not, see "Crosstalk" below. The older figure of 7.06 ns holds only for a driver of up to 70 ohm.
- **The spacing is missed,** NVIDIA's and the H616 guide's.

**How `h14` is judged (coordinator):** if the clock keeps the guide's 2 widths and the crosstalk stays inside the limits, NVIDIA's spacing is only the comparison, and the row says that it is missed. If the guide is missed too, it has to be cured or it goes to the owner.
**How it is measured (reviewer):** edge to edge, at least 0.20 mm to every net but GND, with pads, vias and fills. Short pieces that cannot be avoided are listed with place and length. With all neighbours switching at once the clock at TF1.5 stays over 0.625 VDD when high and under 0.25 VDD when low, for at least 7 ns each, with the noise added to the ringing and RS4 = 33 ohm. The timing is calculated again on the route of `h14`.

| Measured on `h13` (md5 e8b84262) | Value | Wanted |
|---|---|---|
| Layer changes of the clock | 3, GND vias at 1.50, 1.56 and 2.91 mm | 2, our own; NVIDIA 4, GND via within 3.8 mm |
| Longest line | 43.9 mm | NVIDIA 150 mm |
| Difference of length to the clock, and between any two lines | 11.2 and 12.1 mm | NVIDIA 15.9 mm; guide 12.7 mm for D0 to D3 |
| SoC to series resistor | 0.9 mm | guide 7.6 mm |
| **Clock closer than 2 widths (0.20 mm), of 33 mm** | **17.4 mm** with pads, vias and fills; 15.7 without fills (repeated by the reviewer); 14.4 to tracks alone. Least 0.095 mm | guide 2.9: none |
| **Clock closer than NVIDIA's 3 or 4 dielectric heights (0.31 and 0.28 mm)** | **15.5 mm** | none |

The longest neighbours of the clock, all on B.Cu: SDC0_CMD 6.9 mm, UART5_RX_PH3 4.0, SPI1_MISO 4.0, I2C1_SDA_PI8 2.7.
**B22 does not cover CMD and D0 to D3.** Their spacing is an open row of its own in [FINDINGS.md](../rescope/FINDINGS.md), section 1a.

**Crosstalk on the clock, `h13`, calculated by a85:** RS4 33 ohm, 45 % duty, edges of 0.3 ns, all neighbours switching at once. The user manual (Rev 1.0) gives the drive levels of the clock pin PF2 in register PF_DRV0 (p. 704, 705): 180, 120, 100 and 50 ohm for levels 0 to 3. Its section 9.6.3.4 (p. 694, 695) can be read as 180 ohm divided by 1 to 4; that 180 holds for this pin too is a85's inference. The +/-30 % are his assumption.

| Case | Clock low, ns | Set-up, ns | Hold, ns | Levels at the card, of VDD | |
|---|---|---|---|---|---|
| Limit | at least 7 | at least 6 | at least 2 | high 0.625, low 0.25 | |
| **Level 2, 50 MHz, the image before 30 Dec,** 100 ohm by the register table | **4.90** (5.91 without noise) | - | - | **low 0.27** | **missed** |
| The same, 60 ohm by the other reading | **6.19** (6.88) | - | - | - | **missed** |
| Clock level 3, CMD and data level 2, 50 MHz | **6.51** | 6.02 | **1.90** | - | **missed** |
| Clock level 3, CMD and data level 2, 46.15 MHz | 7.26 | 6.85 | 2.31 | 0.82 and 0.18 | inside by calculation. **Hold is not provable:** the H616 sheet names no minimum delay |
| **Clock level 3, CMD and data level 0, 40 MHz: the image since 30 Dec.** Calculated by a85, 40 MHz recommended by the reviewer | 9.01 | 7.23 | 3.37 | 0.94 and 0.05 | on `h14`, inside by calculation. Hold stays not provable, for the same reason |

**Decided by the coordinator, 30 Dec, and built (`fab/sd-drive`, source 1e33c7a, [build record](../../firmware/logs/BUILD-RECORD.md)):** SD clock at level 3, CMD and data at level 0, 40 MHz, about 13 % slower than 46.15. The low level of the data lines is chosen because they have no series resistor and ring with a strong driver: up to 2.57 V over VDD at level 2 in the worst reading of the manual, 0.3 V allowed. At level 0 it is up to 1.29 V on `h14`, still not provable. There the clock is low for 9.01 ns and high for 10.21; all figures are in [TABLES.md](electrical/TABLES.md), section 9. The row has to be read again with the figures of `h15`.

**The reviewer, 30 Dec: enough support, under two conditions.** `h13` meets the rest of NVIDIA's table 11-3 too (length at most 150 mm, skew at most 15.9 mm, spacing 3 or 4 times the dielectric height), and this row says so with measured figures. **Measured on `h13`: length, skew and vias are met, the spacing is missed.** And the source has to be one that BRIEF names: a data sheet, an interface standard or a measured H616 board. **The coordinator, 30 Dec:** the guide of another SoC is not clearly one of them. The row is accepted if the SD Physical Layer limits at 50 MHz are met with the delay and reflection of three vias. Then the standard is the source and NVIDIA the comparison. **That condition is not met as worded, see the calculation below.**

**Decision of the coordinator, 30 Dec, after the calculation:** B22 covers the number of layer changes of the clock only, because the vias of the clock add almost nothing to it. **It does not cover the 4 layer changes of D0 and CMD:** with its vias D0 misses the set-up in the worst corner, 5.93 ns, and without any it has 6.28. He applies B22 with the figure of the release board. Peak voltage, hold and the set-up of D0 are not covered by B22. They stay open as a row of their own in [TABLES.md](electrical/TABLES.md), not provable, with a step in BRINGUP.md: scope at TF1.5, at most VDD + 0.3 V. That row has to be merged before B22 is applied, or the finding drops out of sight.

**Where the 2 comes from: it is ours.** Commit 59f7ac5 of 24 Dec wrote it into `tools/test_sd_protection_6l.py` as one of the "Project regression limits only", for the layout of that day. No standard and no page of Allwinner is behind it. The H616 Hardware Design Guide V1.0 has a chapter for the card, 2.9 (its page 17, PDF page 18): 50 ohm, spacing of 2 widths, D0 to D3 within 500 mil of CLK, at most 300 mil from the SoC to the series resistor, an unbroken reference plane. It names no number of vias there. It does for USB, in 2.6 on the same page: at most 2.

| # | Limit | Old | New | Source | Measured | Risk |
|---|---|---|---|---|---|---|
| B22 | Layer changes of the SD card clock, U1.K1 over RS4 to TF1.5 (`tools/test_sd_protection_6l.py`) | 2, our own | at most 3 | Clock high and low at least 7 ns, edges at most 3 ns, **to be met** with three vias by calculation; not met with the firmware before 30 Dec, see above: ATP SLC microSD specification 2.1, PDF p. 11, and Transcend microSDHC10 Ver 1.2, p. 7. For comparison: NVIDIA Jetson AGX Orin Design Guide DG-10653-001 v1.6, June 2023, p. 93, table 11-3, SD card and SDIO, up to SDR104: "Max Via Count PTH 4", and a GND via within 3.8 mm of each signal via | `h12b`: 3, GND vias at 1.50, 1.56 and 2.91 mm. The reference board has 2. Beside the clock, CMD and D0 have 4 each. `h13`: 3, at the same distances | More reflections and noise on the clock. If the card shows errors on the first board, a clock slower than today's 40 MHz (`max-frequency` of mmc0) is the first remedy. It does not lower a peak voltage; for that see RS4 below |

**Calculated for `h12b` at 50 MHz, before the drive levels were known, 30 Dec (a85): the vias of the clock are not what decides, but not every limit can be shown to be met.** The H616's data sheet names no driver resistance and no edge, so 15 to 70 ohm and 0.3 to 2 ns were assumed here. The user manual has steps for the drive levels, found later: see "Crosstalk" above.

**The SD standard cannot be cited for the limits.** The public Simplified Specification leaves the sections blank (2.00, 6.7 and 6.8, PDF p. 103; 3.01, 6.5 to 6.8, PDF p. 124). The limits below are those of card makers for high speed at 3.3 V: ATP SLC microSD specification 2.1 (PDF p. 9 and 11) and Transcend microSDHC10 Ver 1.2 (p. 3 and 7).

| At the card, worst of the assumed range | Limit | 3 vias | 2 vias | No via | |
|---|---|---|---|---|---|
| Clock high / low, ns | at least 7 | 9.25 / 8.38 | 9.25 / 8.39 | 9.26 / 8.41 | met up to a 70 ohm driver, without crosstalk, also at 45 % duty (8.25 / 7.38). **Not with the driver as it was set before 30 Dec, see "Crosstalk" above** |
| Rise / fall, ns | at most 3 | 1.18 / 1.21 | 1.17 / 1.19 | 1.16 / 1.17 | met |
| Edge without a step between the thresholds | yes | yes | yes | yes | met |
| **Peak over VDD, V** | at most 0.3 | **1.54** | **1.51** | **1.46** | **not provable.** Kept from a driver of 50 ohm up. 0.17 at 35 ohm and 1 ns |
| **Set-up of D0, ns** | at least 6 | **5.93** | | 6.28 | **misses by 0.07** with a 15 ohm driver, which makes D0 ring: it has no series resistor. At least 7.86 on every line from 25 ohm up |
| Set-up of CMD, D1, D2, D3, ns | at least 6 | 7.04, 7.84, 7.59, 6.06 | | 7.30, 7.89, 7.67, 6.32 | met, D3 by 0.06 only |
| **Hold, ns** | at least 2 | 3.09 | | 3.12 | **not provable.** From a typical output delay of the H616, which names no minimum |

- "No via" in the set-up and hold rows means none in the clock and none in the data line.
- If clock and data were at opposite ends of the assumed range, the least set-up would be 5.19 ns (D0) and the least hold 2.38 ns (D1). a85 does not expect that within one chip.
- The three vias together delay the clock by 30 to 77 ps. Against no via they add at most 0.08 V of peak.
- With twice the assumed return impedance the low level after the first trough is 0.27 of VDD, over the 0.25 that counts as low.
- **RS4 becomes 33 ohm for `h14`, value only** (coordinator, 30 Dec): C295794, the same part as R33. `h13` still has 10 ohm. All figures above are with 10 ohm. Calculated by a85 on the route of `h12b`:

| RS4, ohm | 10 (to `h13`) | 22 | 27 | 33 (`h14`) | 47 | Limit |
|---|---|---|---|---|---|---|
| Peak over VDD, V | 1.54 | 0.97 | 0.78 | 0.58 | 0.22 | 0.3 |
| Clock low at 50 / 45 % duty, ns | 8.38 / 7.38 | 8.22 / 7.22 | 8.15 / 7.15 | 8.06 / 7.06 | 7.87 / 6.87 | 7 |
| Set-up of D0 / D3, ns | 5.93 / 6.05 | 5.95 / 6.08 | 5.96 / 6.08 | 5.96 / 6.09 | 5.99 / 6.12 | 6 |
| Hold, worst line, ns, from a typical delay | 3.09 | 2.96 | 2.90 | 2.83 | 2.65 | 2 |

  With 33 ohm the peak is inside the limit from a 25 ohm driver up, with 10 ohm from about 45. It stays not provable. D0 gains only 0.03 ns: its miss comes from ringing on its own line, which has no series resistor.
- **Remedy, only after the scope at TF1.5 shows more than 0.3 V over VDD:** RS4 from 33 ohm (`h14`; on `h13` 10 ohm, C106226) to 47 ohm. By calculation that keeps the peak at 0.22 V in the whole range. The price: clock low 7.87 ns, and 6.87 at 45 % duty, under the 7.
- All figures: /media/NG/tau-fab/analysis-work/sdio/SD_TABLE.txt and RS4_TABLE.txt. Repeated on `h13`: the same figures within 0.01, D3 6.05 ns, hold of D0 3.18. To be repeated on `h14`.

**NVIDIA's guide:**
- **Speed:** our card port runs at 3.3 V and 40 MHz since 30 Dec, held by `firmware/tests/check_built_limits.py`. NVIDIA's 4 also covers 208 MHz.
- **It is another SoC,** and NVIDIA counts its carrier board only, not the module. Our 3 are the whole way.
- **Other guides, read the same day, name no number for the card:** Rockchip RK3588 V1.3 (table 3-30) and RK3566 V1.1 (the SDIO list under table 2-12), Toradex Layout Design Guide (table 15).

Layer changes from the SoC to the socket:

| Line | `h12b` | Reference board (reported to boot) |
|---|---|---|
| CLK | 3 | 2 |
| CMD | 4 | 0 |
| D0 | 4 | 0 |
| D1 | 2 | 0 |
| D2 | 2 | 2 |
| D3 | 3 | 2 |

**The reference does not support 3.** Its lines are 14 to 20 mm long, ours 35 to 45. CMD and D0 have 4, as many as NVIDIA allows. `tools/test_sd_protection_6l.py` counts all six lines now, CMD and data with that limit of 4.

## WL_SDIO_CLK over supply planes: B23, 30 Dec 2026, fell away: `h15f` passes the check without it

**Not applied, the finding stays red (reviewer and coordinator, 30 Dec).** `h13` still has it: 12.19 mm not over GND.
**`h14` is to get another route under UW1.** On a copy its longest piece without GND is 0.41 mm of 0.5, and `tools/test_reference.py` passes for this line. **When `h14` has the route and the check passes there, B23 falls away.** Without it, it is a question for the owner.

| Calculated by a85, R33 33 ohm | `h13` | The new route | Limit |
|---|---|---|---|
| Overshoot, V; the second with twice the return impedance | **0.56 / 0.82** | 0.24 / 0.30 | 0.5 |
| Clock low at 50 / 45 % duty, ns | 7.86 / 6.86 | 7.76 / 6.76 | 7 |

The miss at 45 % duty needs a 70 ohm driver and an edge of 2 ns. It does not come from the route. These figures are for 50 MHz. Since the image of 30 Dec the bus runs at 40 MHz with the clock at level 3 and CMD and data at level 0: clock low 9.39 and high 10.04 ns at 45 % duty on `h14`, with crosstalk, see [TABLES.md](electrical/TABLES.md), section 9. **The new route does not cure WL_SDIO_D0:** that is an open row of its own in [FINDINGS.md](../rescope/FINDINGS.md), section 1a, not provable.

**Why the row was not simply accepted:** the calculated values are not inside the limits, and the guides ask for capacitors at the changes of the plane that VDD_CPU does not have.

**Calculation only, `h12b`. Overshoot and hold are not provable:** two of the calculated cases are over the overshoot limit, and the H616 sheet gives neither a lowest driver resistance nor a minimum output delay. `h13` keeps the line over the supplies.

On `h12b` the clock runs 12.83 mm on B.Cu from R33 to UW1.17. Under it, on In4, lie VDD_SYS (3.20 mm), VDD_CPU (3.66) and +3V3 (5.27); 0.70 mm have no copper under them. The return current has to pass from one supply to the next through capacitors.

| # | Limit | Old | New | Source | Measured | Risk |
|---|---|---|---|---|---|---|
| B23 | Longest piece of WL_SDIO_CLK that is not over GND (`tools/test_reference.py`, this net alone) | 0.5 mm | supply planes allowed for this line | NVIDIA DG-10653-001 v1.6 p. 93 and Toradex Layout Design Guide p. 39, table 15, both for SDIO: reference plane "GND or PWR", with a 10 nF capacitor between supply and GND, Toradex at both ends. **`h12b` does not meet that at every change, see below** | Calculated (a85, `h12b`), below | The radio's clock input can see more than its maximum rating; errors on Wi-Fi; the clock also disturbs the three supplies |

**Calculated at UW1.17 for 50 MHz, the firmware before 30 Dec**, against CYW43438 002-14796 (table 21: overshoot at most VDDIO + 0.5 V, undershoot 0.5 V, for at most 25 % of the period; p. 82: timing). The H616's driver and edge are not published, so they are assumed:

| Overshoot, V, 0.5 allowed | As calculated | With twice the return impedance |
|---|---|---|
| Driver 35 ohm | 0.04 | 0.21 |
| Driver 25 ohm | 0.21 | 0.47 |
| Driver 15 ohm, edge 0.3 ns | **0.54** | **0.81** |

| Timing, ns | Calculated | Limit | |
|---|---|---|---|
| Set-up | 8.1 | 6 | inside |
| Hold | 2.8 to 3.5 | 2 | **not provable:** the H616 sheet (p. 42) gives a typical output delay of 5 ns and no minimum |
| Clock low | 6.8 to 7.8 | 7 | **the worst case misses by 0.2** (70 ohm, 2 ns, 10 pF, 45 % duty). Not caused by the planes: nearly the same over solid GND |
| Reading | 16.6 | 20 | inside |

The change of planes itself costs 0.07 ns. All figures are for R33 = 33 ohm and the route of `h12b`; another R33 or route needs a new calculation. It is the overshoot that depends on it.

**Capacitors to GND at the ends and at the changes of the plane, `h12b`, straight distances:**

| Place | Supply | Nearest | Next |
|---|---|---|---|
| Start, R33 (136.8, 108.7) | VDD_SYS | CS6 10 uF, 1.4 mm | CP5 10 uF, 2.4 mm |
| VDD_SYS to VDD_CPU, x 133.9 | VDD_SYS | CS6, 3.8 mm | CP5, 5.4 mm |
| | **VDD_CPU** | **CS4 10 uF, 8.9 mm** | CS5 100 nF, 9.3 mm |
| VDD_CPU to +3V3, x 130.0 | **VDD_CPU** | **C53 22 uF, 10.5 mm** | CS4, 12.6 mm |
| | +3V3 | C11 10 uF, 4.0 mm | C16 10 uF, 4.0 mm |
| End, UW1.17 (124.5, 107.6) | +3V3 | C11, 4.3 mm | C17 10 uF, 4.8 mm |

- **VDD_CPU has no capacitor near either change.** The guides give no distance, but 9 to 10 mm is as long as the run itself. Both ends have one.
- None of them is 10 nF; they are 100 nF to 22 uF. The distances are to be measured again on `h13`.

**Against it:** the H616 guide asks for an unbroken plane for the card (2.9), and Rockchip's RK3566 guide V1.1 for "a complete ground plane" under SDIO. The reference board has no SDIO radio.

**First board, BRINGUP.md 11.16, part 4** measures this line under traffic at UW1.17: at most VDDIO + 0.5 V, at least -0.5 V, clock low and high at least 7 ns each.

**Remedies if it shows more than 0.5 V. Until then R33 stays 33 ohm, by the coordinator's decision:**
1. **First: R33 from 33 to 47 ohm,** C273279 (YAGEO RC0201FR-0747RL), same 0201 land. Calculated overshoot at 15 ohm and 0.3 ns: 0.22 V instead of 0.54, and 0.47 instead of 0.81 with twice the return impedance. So 0.5 V holds from a 15 ohm driver up, instead of 25. At 10 ohm and twice the impedance it would still be 0.63 V. The slowest clock low goes from 6.84 to 6.68 ns of 7.
2. `drive-strength`: **since the firmware of 30 Dec (40 MHz) no remedy for CMD and D0 to D3,** they already have 10, the lowest. The clock pin PG0 has 40 and can go to 30, at 40 MHz only. [BRINGUP.md 11.16](../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups) has the steps. The figures above are for 50 MHz and the firmware before.
3. No remedy for the overshoot, only for the timing: `max-frequency = <25000000>` in `&mmc1` gives twice the time for every limit at half the speed of the bus.

## DP40 and UW1: B24 accepted by the owner as not proven, no row; B25 refused, 30 Dec 2026

**Answer of the owner, 30 Dec, second set, point B (Q8):** the 0.14 mm are accepted, not proven, and checked on every board (R9.29). Condition of the order: JLCPCB confirms that it holds the header away from the module while soldering; the owner asks, text in checklist R9.01. B24 does not become a waiver and the gate stays red.

**B25 (shorter lands on UW1) is refused by the coordinator: no support.** AMPAK's p13 draws the terminals wider at the body edge, which looks like castellation, and for that IPC-7351 table 3-9 wants more land, not less. UW1 keeps AMPAK's full lands. The branch fab/uw1-h14 is parked and not to be merged.

**The gap.** On `h12b` it is 0.14 mm as drawn. The pipeline's own design allowance is 0.2 mm, without a publisher; JLCPCB's article asks for 0.3 mm. UW1 cannot move (coordinator, 30 Dec), so it stays 0.14 mm on `h13` and `h14`.

**B24 has no source that says such a gap is enough.** So it is no row for the coordinator to accept, but a risk for the owner to take or not. The figures:

| Taken off the gap | mm | Source |
|---|---|---|
| Header body, 5.0 ± 0.1 mm wide | 0.05 | C50980 drawing p1 |
| UW1, 12 ± 0.1 mm | 0.05 | AMPAK AP6212 v2.3 p13 |
| Position of a drilled hole | 0.075 | JLCPCB, https://jlcpcb.com/capabilities/pcb-capabilities, read on 30 Dec 2026 |

The header also has play in its holes, calculated and not measured. The pins are 0.64 mm square (no tolerance given), 0.905 mm over the corners. JLCPCB's finished hole is 1.10 mm +0.13 / -0.08. How far a pin can go straight towards UW1 or away from it depends on how it sits: least with a corner ahead, (hole - 0.905) / 2, most with its sides parallel to the board edge, sqrt((hole / 2)² - 0.32²) - 0.32. The table takes the worse one each time: the least for "held away", the most for "leaning".

| Left between the bodies, mm. Negative: they touch | Gap 0.14 |
|---|---|
| Everything as drawn | 0.14 |
| As drawn, header leaning to UW1, hole 1.10 (play 0.13) | 0.01 |
| Worst corner, header in the middle of its holes | **-0.035** |
| Worst corner, header held away from UW1, hole 1.10 (play 0.10) | 0.06 |
| Worst corner, header held away, smallest hole 1.02 (play 0.06) | 0.02 |
| Worst corner, header leaning to UW1, hole 1.10 (play 0.13) | **-0.16** |
| Worst corner, header leaning, largest hole 1.23 (play 0.21) | **-0.24** |

- **Not in these figures:** the placement error of UW1. JLCPCB commits to none; its blog articles name 0.025 to 0.03 mm for placement machines in general, not for its own work. With 0.03 mm the 0.02 mm of the smallest hole are gone, and at the worst corner the header then does not go in without force. Errors between single holes and pins use up part of the play too.
- **Risk:** at the extreme the header has to be eased or does not sit flat. No electrical fault: both bodies insulate.
- **Condition, the "Assembly remark" of the order** (expected as a field of its own beside the PCB remark. Not seen yet: JLCPCB shows the assembly options only after an upload. Its length limit is open, the text has 127 characters): "DP40 (40-pin header): fit after reflow, by hand. Seat it flat and hold it towards the nearest board edge, away from module UW1." The direction is checked on `h12b`: UW1 ends at y 113.85, the header body lies from 113.99 to 118.99, the board edge is at 120.0. It is a request, not a promise of JLCPCB. The question of R8.06 stays recommended with the order.
- **What a decision changes in the gate:** `board.critical` fails for the bodies as drawn (0.14 of 0.2 mm), and `answers.py` reads no row for that yet. The owner accepted on 30 Dec and wants no check loosened, so none is added: the finding stays red.
- JLCPCB stocks no narrower header.

## USB-C sockets and the board edge: stays, decided by the coordinator on 30 Dec 2026

HRO's drawing of TYPE-C-31-M-12 has the board edge 5.79 mm in front of the positioning pegs. Ours is 4.89 mm for both sockets, so the shell stands 1.39 mm over the edge instead of 0.49 mm. **That is a deviation from a recommended layout and stays.**
It is not the 0.31 mm move the owner approved: that one was along the edge. The distance to the edge is the same in every version since the first commit.

Measured on `h10`, the same for both sockets:

| Question | Asked | Ours | Result |
|---|---|---|---|
| Front shell land to the edge, routed | 0.2 mm (JLCPCB capabilities) | 0.31 mm | met, 0.11 mm left |
| The same, V-cut | 0.4 mm (JLCPCB capabilities) | 0.31 mm; HDMI1 0.38 mm | **not met** |
| Front shell slot to the edge | **JLCPCB publishes no figure for a whole plated slot.** Its 1 mm is for castellated half-holes | 0.51 mm | open, not proven |
| Rear slots and locating holes to the edge | as above | 4.54 and 4.59 mm | far away |
| Four shell legs whole on the board, ring closed | all | all, narrowest ring 0.20 mm | met |
| Overmould of a seated plug to the board edge | no contact | 1.8 mm, calculated from USB's figures | met |
| Plug beside plug | 12.35 mm | 12.50 mm | met, 0.15 mm left |

- **Condition for the order: all four edges are routed, no V-cut.** The copper of `h12` comes to 0.30 mm from every edge (pours; lands of J1 0.30, USB-C and TF1 0.31, HDMI1 0.38 mm), and JLCPCB asks 0.4 mm at a V-cut. Rails are open in front of the USB-C sockets, HDMI1 and J1, which stand over the edge. The text for JLCPCB's PCB remark field and what to refuse in the production file are in README.md, "For the order".
- **Open: assembly terms no. 3** ask for 2.5 mm between the body of a part and the edge. No written exception for edge sockets was found.
- **Correction:** an earlier text gave the web in front of the slots as 0.46 mm. It is 0.51 mm.
- `tools/mechanical_check.py` holds the lands, the legs and the overmould; the slots are listed there.

## VCC_PG, U1.D7: one draft for C12, 29 Dec 2026, C43 corrected 30 Dec

Not applied. The limits stay as they are for every other capacitor.

| | Row | Now | Draft | h10 and h12b |
|---|---|---|---|---|
| DRAFT B16 | C12, +3V3: no via at its supply pad (0.7 mm asked by G board.decoupling). Held instead: highest impedance of U1.D7 from 1 to 20 MHz, mOhm (`vcc_pg.peak_mohm`) | no such limit | `5208` | `h10` 2149 at 8.0 MHz, `h12b` 2143 |

- **How it works once accepted:** `answers.py` calculates the impedance anew from the board and answers the finding on C12 alone. It does not when the peak is over the value, or when C12 is gone, too small, on another net or over 3 mm from the ball.
- **C43 needs no row any more (B16b is withdrawn).** Since h10 it stands at L2.2 as the output capacitor that Silergy asks for U3; `converter_caps.py` holds it there. `control_paths.py` asked for a local route of 10 mm from C43 to D7. It asks for C12 to D7 now, at most 3 mm: that is the 100 nF of the guide at this pin.
- **Moving C43 changed almost nothing at D7:** 2168 mOhm on h7 and h8, 2149 on h10.

**Why C12 fails:** D7 is the only ball of U1 on +3V3 (port PG: SDIO and Bluetooth of the radio). The nearest +3V3 pour is 7.3 mm away and In4 carries VDD_SYS there. So the ball and C12 hang on 4.6 mm of 0.15 mm track, then 0.25 to 0.30 mm track.

**What the guide asks and what holds:** H616 guide V1.0 s1.4.1 asks 100 nF at the pin. C12 stands 0.33 mm from the ball, joined by a 0.30 mm via and 0.4 mm of track, its GND via at 0.69 mm.

**Load:** 6 SDIO lines, 3.4 V. Per line 20 pF: at most 6.1 pF of copper on g1, 5 pF of U1, the rest for the pin of the AP6212 (not published, assumed). Every data line toggling at each bit (25 MHz) and the clock at 50 MHz take 12 mA: the largest mean of this bus at 20 pF, not a typical one. 10 mA were planned.
- **Drop:** 146 mOhm from L2.2 to D7, 1.8 mV at 12 mA. From 3.236 to 2.97 V there are 266 mV.
- **Heat:** 12 mA in 0.15 mm of track is under 0.1 mW a millimetre. It does not count.

**Support:** C12 meets the guide's 100 nF at the pin. The missing via and C43 matter only below about 20 MHz, above that C12 alone counts. There the worst value is **2675 mOhm at 6.7 MHz on g1, 3006 at 6.9 MHz on h4**:
C12 swings with the track to the pour. If all 12 mA swung at just that frequency, it would be **32 mV on g1 and 36 mV on h4 of the 62.5 mV** of ripple one way (guide p9, 125 mV peak to peak).
**Why 12 mA are enough:** bursts between 0 and 12 mA have an amplitude of at most 2/pi of that, 7.6 mA. On h4 62.5 mV allow 20.8 mA of amplitude, about 33 mA of mean in bursts, or 54 pF per line.
**The values of the release board go in here at the end.** An earlier text had 539 mOhm and 6.5 mV: that was the value at 10 MHz, beside the peak. The drop takes **1.8 of 266 mV** (H p35).

**Condition, `tools/test_vcc_pg_6l.py` and `pdn.py BOARD --balls`:** they fail when |Z| of D7 is over 5208 mOhm (62.5 mV at 12 mA) anywhere from 1 to 20 MHz, when C12 is not on the net with 100 nF, or when it stands
over 3 mm from the ball (the figure of board.decoupling). **What this does not show:** the current of the edges is not published, so the ripple itself is not calculated.

For comparison only, no support: the other 3.3 V balls of this board, which has never run. |Z| in mOhm, each ball loaded alone, capacitors at their worst, 1.6 mm board:

| MHz | 1 | 3 | 10 | 20 | 25 | 50 | 100 | 200 |
|---|---|---|---|---|---|---|---|---|
| **D7, VCC_PG** | 158 | 406 | **539** | 141 | **282** | **774** | **1527** | 3096 |
| F5 | 151 | 841 | 81 | 238 | 375 | 869 | 1727 | 3477 |
| D10 | 122 | 535 | 248 | 318 | 447 | 977 | 1945 | 3905 |
| J6 | 165 | 936 | 152 | 484 | 655 | 1398 | 2787 | 5591 |
| E18 | 97 | 290 | 691 | 194 | 343 | 854 | 1692 | 3413 |
| M18, best at high frequency | 212 | 1164 | 1367 | 83 | 217 | 655 | 1289 | 2622 |

- **Where D7 is worse:** from about 3 to 12 MHz, with the peak above between the columns of this table. The SDIO bus has no line there. Pauses between blocks can excite it.
- **Not shown:** the ripple at the ball in millivolts. The edge rate of the port and the capacitance in package and chip are not published. That holds for every ball above.
- **To repeat on the release board**, also because it may become 1.0 mm thick.

## RESET of the SoC while VCC_DRAM waits at the default of the PMIC: DRAFT B26, REFUSED by the coordinator, 30 Dec 2026

**Refused:** the rule asks for a board that was measured, and this is an inference. The owner answered on 30 Dec, second set, point A (Q7): accepted, not proven, R9.27. B26 stays refused as a waiver and the gate stays red. The facts below are the reason why it is likely harmless. Step for the first board: BRINGUP.md 11.26.

Step `reset-dram` of `rea/critical.json`. The owner moved "DDR3L start" to R9 on 30 Dec; the decision names supply, RESET, CKE and clock of the memory, **not this step**.

| # | Limit | Old | New | Source supporting the new value | Ours | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B26 | +1V35 inside 90 to 110 % of its nominal value 8 ms before the SoC's RESET rises (`startup.reset-dram`, T2 of H p55), this rail alone | 8 ms at 1.36 V +/-10 % | on at the default of the PMIC when RESET rises; at its set value before the DRAM controller starts | MangoPi MQ-Quad: H616, AXP313A, DDR3, DCDC3 = VCC_DRAM, PWROK = RESET (its schematic, R2 of TABLES). Its U-Boot settings have `CONFIG_AXP313_POWER=y` and `CONFIG_AXP_DCDC3_VOLT=1500`: the loader sets the rail over I2C, and it can run only after RESET. The owner of those settings reports a kernel built on that board in 712 minutes | The same circuit and the same order. Default expected about 0.9 V, not published for our lot | The SoC does not start, or leakage inside it, unseen |

- **Does the waiver rule cover it? Not to the letter.** BRIEF asks for a working H616 board *measured* on the same parameter. On the MQ-Quad nobody published the voltage at RESET. That it is the default follows from the order of the steps, unless its PMIC is set to 1.5 V at the factory. So it is an inference from a working board, not a measurement.
- **For it:** the boot ROM and SPL run from SRAM. The loader sets the rail before it starts the DRAM controller (U-Boot `board/sunxi/board.c`). RD6 holds RESET of the DRAM low all the time, and 0.9 V is under every absolute maximum.
- **Against it:** H p55 names VCC_DRAM among the rails of T2 and gives no exception. No statement of Allwinner was found.
- **Weaker support:** a cover letter of the U-Boot maintainer (Oct 2023) says that the DRAM rail of these boards is "typically at 900mV" at the start (DCDC3.md, row 1).
- **Sources:** https://github.com/hyx0329/archlinux-allwinner-h616 (branch dev, `u-boot/patches/defconfigs/mangopi_mq_quad_defconfig` and README), read 30 Dec. Its README says 1350 mV DDR3L while the setting is 1500 mV. That contradiction is not cleared up; both are over the default.
- The step stays open and the gate red.

## DRAM at 480 MHz: DRAFT B27, OPEN, 30 Dec 2026, not applied

**Not proven, and the waiver rule does not cover it. The coordinator keeps the normal limit and accepts no waiver (30 Dec); the question went to the owner, wording below.** **The owner's answer, 30 Dec, second set, point D (Q12):** accepted, not proven, if the calculated time left is still over 0 on the release board at the settings and assumed values fixed in [TABLES.md](electrical/TABLES.md) section 9. The proof is R9.33. Draft row 30 is not part of it. The rule asks for a working H616 board measured on the same parameter. The reference board was never memory-tested in public, so nobody knows its margin. The calculation below supports the row, it does not close it.

| # | Limit | Old | New | Source supporting the new value | Ours, `h12` (MD5 c6dbb561), **to be replaced on the release board** | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B27 | DDR timing at 480 MHz (row R-DDR of [TABLES.md](electrical/TABLES.md) section 9) | Proven to hold: setup and hold of the memory, plus what the SoC needs | Calculated time left is over 0 with our settings, and the memory test decides | Memory: Samsung K4B4G1646E Rev 1.1. SoC: **nothing published**. Comparison: H616_DDR3 of Kononenko-K boots Linux at 720 MHz [by its author's report](https://github.com/Kononenko-K/Allwinner_H616_Devboard/issues/2); in the same thread he says that he ran no memory test | Least time left for the SoC: write 115, read 91, commands 113 ps, **only if data and commands are driven with 29 to 40 ohm**, which our codes are assumed to mean. Termination in the SoC 48 to 75 ohm for `DX_ODT` 0x08, assumed. With edges of 114 ps, write set-up is 230 ps short at 45 ohm, commands have 3 ps at 20 ohm and no eye at 17 or 15 | The memory does not train, or has rare bit errors that no start shows. Remedy without new copper: another image. If no image passes, the DDR copper has to change |

**Pass on the first boards:** [BRINGUP.md 11.14](../../firmware/BRINGUP.md): `mtest`, then `memtester 400M 20` under all loads, cold and warm, on at least two boards, **0 errors**. One error stops the order of more boards.

**Not published, so assumed:** ohms of the drive and termination codes, output edge (114 or 400 ps), skew between the outputs (100 ps), package, jitter, setup and hold of the SoC's receiver, what the training can correct. Noise of many lines switching at once is left out.

**Turned round: what must hold if the reference works at 720 MHz?** Every combination of drive, edge and termination that leaves the reference no eye at 720 MHz was removed. For the rest: time left on our worst DRAM corner less time left on the reference's best corner, in ps. For data the strobe stands in the middle, as after training. Above 0 means that ours has more.

| Return path assumed | Write | Read | Commands |
|---|---|---|---|
| Planes joined, both boards, 480 MHz | 104 | 71 | 290 |
| Capacitors only, both boards, 480 MHz | 142 | 120 | 338 |
| Ours capacitors only, reference joined, data drive up to 42 ohm, 480 MHz | 34 | 48 | **-210** (31 ohm, edge 114 ps) |
| The same, data drive 45 / 50 ohm, edge 114 ps | **-129 / -142** | | |
| The same, 55 or 60 ohm, edge 114 ps | **ours has no eye, the reference has one** | | |
| Planes joined, both boards, 504 MHz | 79 | 52 | 241 |
| Ours capacitors only, reference joined, data drive up to 36 ohm, 504 MHz | 7 | 28 | **-259** (31 ohm, edge 114 ps) |
| The same, 38 ohm and more, edge 114 ps | **ours has no eye, the reference has one** | | |

**Why it does not carry as a proof:**
- **The removal is weaker than it looks.** "No eye" is judged with the needs of the memory's data sheet. A board that only boots may have missed them, so a removed setting is not ruled out. It matters most with capacitors only on both boards: there the reference has no eye on any write with an edge of 114 ps, so all of those are out of the table, and ours fails some of them too (45 ohm and up).
- **Both boards must behave alike.** With the strict return path for ours and the good one for the reference, the commands fall behind, and so do the data from 45 ohm on.
- **A start without a memory test can hide a lot.** The reference could miss the needs of the memory's data sheet and still boot: up to about 165 ps on write and 186 ps on read, per side at 720 MHz. Write: (tDS 113 + tDH 120) / 2 + (half period 694 - shortest half clock 597) / 2. Read: (tDQSQ 125 + half period 694 - tQH 528 + jitter 80) / 2, values of `tools/rescope/ddr_timing.py`. That is more than the 104 and 71 ps that our copper gains. One sample, room temperature and another memory chip come on top.
- **The settings are not the same.** Ours: 480 MHz, CL8/CWL6. Reference: 720 MHz, CL13/CWL9. Drive, termination and training codes are the same since `DX_ODT` 0x08080808. At 500 MHz and below the driver sets bit 7 of PHY 0x4800144 and writes the value 1 into bits 7 to 5 of 0x480014c (0x20, so only bit 5 is set). In a Rockchip chip whose PHY has a similar register map (`sdram_rv1126.c` in U-Boot) these belong to a divider behind the PLL. Allwinner publishes nothing on it, and no H616 board in U-Boot runs this slowly.
- **No published memory test of an H616 board with DDR3 was found.** Searched on 30 Dec 2026: the web, U-Boot's commits and what search engines show of its mailing list, Armbian. linux-sunxi.org and the list archives refuse automated reading, so something there may have been missed.

**Two choices of the firmware, calculated on our copper. Decided by the coordinator, 30 Dec: `DX_ODT` 0x08080808, and 480 MHz stays; 504 MHz is trial 3 of BRINGUP.md section 5:**

| Least time left, ps, capacitors only | 480 MHz | 504 MHz |
|---|---|---|
| Write, data drive up to 36 ohm, training puts the strobe in the middle | 165 or more | 137 |
| Write, 38 to 40 ohm, edge 114 ps, the same | 165 | **no eye** |
| Commands, 29 ohm, edge 114 ps | 113 | 64 |
| Read, termination 100 to 200 ohm (assumed for 0x03), without training | 96 | 85 |
| Read, termination 48 to 75 ohm (assumed for 0x08), without training | 91 | 79 |

- **`DX_ODT` 0x08080808** costs about 5 ps on read here (up to about 30 if the code means 36 ohm). `DX_ODT`, `DX_DRI`, `CA_DRI`, `TPR6` and `TPR10` are then those of the Orange Pi Zero 2 and the reference.
- **504 MHz** leaves the unknown PHY setting out, but has no eye from 38 ohm on in the strict case. The code is taken for about 32 ohm.

**Wording for the owner:**

> The memory runs at 480 MHz by calculation only. Allwinner does not publish what its chip needs, so nobody can prove the timing before a board exists. The calculation leaves time if the chip's outputs are as strong as we assume. If they are clearly weaker or clearly stronger, it does not. A similar board starts at 720 MHz with the same strength and termination settings, but its maker ran no memory test, and we found no published test of such a board.
>
> **If it goes wrong:** the board does not start, or it makes rare memory errors. Other settings can be tried without new hardware. If none works, the boards are lost and the memory lines must be laid out again.
>
> **How we would find out:** a memory test on the first two boards, cold and warm. One error means no more boards are ordered.
>
> **Your choice:** order the first boards with this risk, or do not order.

Scripts: `tools/rescope/ddr_eye.py`. The comparison of the two boards is not in the repository.

## C54 to its ball: B32, 30 Dec 2026, in force as row 50 of WAIVERS.md

**Decided by the coordinator, 30 Dec, after the layouts of two working boards were measured: accepted, at most 4.1 mm. Supported by working boards, not proven on ours.** It stands in WAIVERS.md with the figure of the release board. **It does not close question 5b** (supply steps): no ripple is known from any of those boards.

**The reviewer had not supported it before that, 30 Dec:** the parameter was changed after the figure was known; the old reference has seven parts of about 2.2 uF near the balls, we have two; our VDD_SYS is above it from 1.6 to 4.1 MHz, where this part should help. He has withdrawn that verdict for the new sources. **The exchange with CP5 does not fit** (layout D, 30 Dec; measured again on `h15b`, md5 88a2452e): 0.788 mm short beside R33, 0.342 mm below it.

For the board that carries CS7 and CS22 with 2.2 uF (`fab/serr`, h15). Without the two the draft has no ground. It takes the place of B17b, which was refused: 5 mm was our own number.

| # | Limit | Old | New | Source supporting the new value | Ours, `h15a` (MD5 fb736464) | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B32 | C54 (47 uF, VDD_SYS) to the nearest ball of its rail, straight, mm (`decoupling.C54.ball_mm`). CS7 and CS22, 2.2 uF each, stay at the balls: 0.17 and 0.29 mm | 3 | `4.1` | 47 uF, the same parameter: 29.0 mm on H616Mini and 22.1 mm on wfxengineer, both stated as working by their authors. **For wfxengineer the page does not say which version was tested; measured is the export "MyH616_Board_DDR3_V1.3".** **koakd has 22 uF at 0.33 mm.** No ripple known from any of them. Guide p9: "close to the pins", no distance | 4.08 straight, the same on `h15c`; 4.98 through the copper (limit of `bulk_place.py` 5.0) | Larger dip at a load step below some 1 MHz. BRINGUP 11.12 measures VDD_SYS |

**Six public boards with an H616 or H618**, the largest parts of the rail, centre of the pad to centre of the nearest ball, mm (links and licences: draft B34):

| Board | 22 uF or more | 2.2 to 10 uF near the balls | Working by its author's word |
|---|---|---|---|
| H616Mini | 47 uF 29.0 | none | yes |
| wfxengineer | 47 uF 22.1 | none | yes, HDMI flickers at 3440x2160 |
| Yuzuki Chameleon | 22 uF 25.3 and 26.4 | none | yes |
| koakd | 22 uF 0.33; 47 uF 24.2 and 25.1 | 2.2 uF 0.42 | "verified" |
| fengxiang | 22 uF 24.4 | 10 uF 0.25 | "tested" |
| jorntan | 22 uF 63.5 and 65.0 | none | not confirmed |
| **Ours** | 47 uF 4.08 | 2.2 uF 0.17 and 0.29, 10 uF 2.31 and 2.99 | not built |

**The history of this row, for whoever judges it:**
1. The first condition for a row was a reference capacitor of 22 uF or more at a like distance. **It was not met:** the reference has none on this rail.
2. The coordinator then changed the parameter to "how far the largest capacitors of the rail stand from the balls". The reason: that is what the limit is about, and the board that runs has them seven times farther away than ours. **The change was made after the first figure was known.**
3. A second condition came with it: small capacitors at the balls as near and as many as on the reference. **It was not met either:** the reference has seven of 2.2 uF within 2.10 mm straight and 2.55 mm through the copper, `h15a` had one of 1 uF.
4. **What the row rested on then:** the two 2.2 uF that the guide draws, CS7 and CS22, both within the reference's 2.55 mm (`bulk_place.py` checks it), and the bulk nearer than the reference's. Seven parts as on the reference are still not there.
5. **Since the evening of 30 Dec it rests on the working boards above.** The new sources were looked for after our figure was known, too.

- **For information, calculated:** C54 at 3.0 instead of 4.08 mm gives 25.7 instead of 25.8 mV per ampere for a step in 100 ns. VDD_SYS against the reference: TABLES.md 2g; it is above it from 1.6 to 4.1 MHz.
- **By value** the rail has 61.5 uF at 0.94 V, the guide draws 44.4. Without C54 it would be 21.4.
- **Why C54 is not nearer, searched on `h15b`** on the back, every 0.04 mm and every 45 degrees, up to 3 mm from land to ball, tracks left out: **no place is free, with CP5 where it is or taken away.** Rules: 0.2 mm between parts and between their lands, 0.09 mm from land to via, 0.2 mm to its hole.
  - Around CP5 the best is 0.16 mm short, turned by 90 degrees 0.12.
  - **The best of all is 0.05 mm short:** (137.80, 105.83), turned by 90 degrees, 2.98 mm from the ball. It needs three vias moved (BT_UART_RX, SPI1_MOSI, DXOUT) and lies on the track of the 24 MHz crystal, where the guide (2.3) forbids other tracks. So it is not free, but it is not shown to be impossible either.
- The name is read by `answers.py` already; without a row in WAIVERS.md it answers nothing.

## CS8 to its ball: B33, 30 Dec 2026, in force as row 51 of WAIVERS.md

| # | Limit | Old | New | Source supporting the new value | Ours, `h15b` (unfinished, as on `h15a`) | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B33 | CS8 (220 nF, DXLDO_OUT) to ball U1.D13, length of all its track, mm (`rf.CS8.track_mm`, today written in `tools/test_rf_6l.py`), **and its one via may lie beside the land** | under 0.51, via inside the land | `2.7` | Reference (Kononenko-K H616_DDR3), same ball, same value: C63, 3.83 mm of track, one via beside the land. H616 guide 1.3 (PDF p. 7): "external 220 nF", no distance | 2.60 mm, one via beside the land | Noise on the supply of the 24 MHz oscillator. The boot and the 24 MHz clock show it |

| | Ours | Reference |
|---|---|---|
| Ball to the pad of the capacitor, straight | 1.88 mm | 2.74 mm |
| Through the copper, all track of the net | 2.60 mm, 0.10 mm wide | 3.83 mm, 0.10 mm wide |
| Vias between ball and capacitor | 1 (0.30 / 0.15 mm) | 1 (0.35 / 0.15 mm) |
| GND pad to the next GND via, centre to centre | 0.05 mm, in the land | 1.03 mm |
| Value | 220 nF | 220 nF |

- **Where 0.51 mm comes from:** commit 0a5e9da of 23 Dec, "five short H616 escapes", for the layout of that time. It names no maker and no calculation. Row 5 of WAIVERS.md replaced the same number for CS9 and CS10.
- **What stays:** 220 nF, one via, 0.10 mm to foreign tracks, the GND via in the land.
- **Against it, found later on 30 Dec: six newer public boards all place this capacitor nearer.** Straight from ball to pad: jorntan 0.38, Chameleon 0.45, H616Mini 0.50, koakd 0.84, wfxengineer 1.05, fengxiang 1.15 mm; ours 1.88. Track of the net 0.46 to 1.87 mm; ours 2.60. So the row rests on C63 of the old reference alone (3.83 mm of track). The coordinator keeps it on that ground.
- **The reviewer supports it, 30 Dec**, with his own measurement of both boards. It is entered with the figures of `h15`. `tools/test_rf_6l.py` reads the name; without an accepted row it asks what it asked before.

## Supply vias of four small capacitors: DRAFTS B28 to B31, 30 Dec 2026, not applied

**Decided by the coordinator, 30 Dec, with the figures of `h14` (md5 43e7134c):** B28 (1.418 mm) and B29 (1.271 mm) accepted, to be entered with those of the release board, see [WAIVERS.md](../WAIVERS.md) 40 and 41. B30 (0.973 mm) is not accepted, `h15` is to cure it. B31 fell away: CC6 has a via at 0.45 mm.

`board.decoupling` asks for a via within 0.7 mm of each pad of a capacitor, and that this via meets a pour on a power layer. A rail without such a pour, as +1V8 (CS13) on our board, is asked for something else: the via has to lead on, on another layer, to a further via or pad of the rail. Four supply pads miss it and stay red on `h14` unless D finds room. **Measured on a copy of an unfinished `h14`: D's file of 30 Dec 13:29, md5 f9ad57b5, with its zones filled again, md5 60e565c2. To be read again on the released one.**

**Where the 0.7 mm comes from: the pipeline, without a source.** `rea_hardware/decap.py`, `PAD_VIA_MM`, since v184 (16 Dec): "pad centre to the via that takes it to its plane (0402: the via just off the pad's end)". It is a figure for the drawing of a 0402, not for its effect.

**What the makers ask:**
- **H616 guide V1.0, 1.4.1 (PDF p. 9):** 100 nF each at VCC-IO, VCC-PC, VCC-PE, VCC-PG, VCC-PLL and VCC-EFUSE, "placed at the pin". VCC-DRAM: 10 uF or more near the SoC. VCC_EPHY (U1.E18, CS19) is not named.
- **The same, 2.4 (PDF p. 16), for the memory:** as near as possible to the supply pins, best on the back under them; at least one supply via and one GND via for each capacitor. **No distance.**
- **Samsung K4B4G1646E Rev 1.1:** says nothing about decoupling capacitors or their vias.

**Two ways of measuring.** The first is the gate's. The second is the way the current takes: from the pad through tracks, vias and pours to the ball. `tools/rescope/cap_vias.py` measures both; [ball_way.py](common-rows/ball_way.py) prints the second for any board. It searches on a grid of 0.025 mm; half of that changes the three figures of ours by at most 0.005 mm. The reference is H616_DDR3 of Kononenko-K; it has four layers and names no power layer, so any pour counts there, which is the milder rule. **CS13 is compared by the rule of our +1V8 on both boards:** the pad's own copper leads to a via of its net, and that leads on; no pour asked. **The way through the copper counts a via's height as nothing**, on both boards.

| Capacitor | Pad to its via, gate, mm | The same on the reference | Pad to its ball, straight / through the copper, mm | The same ball on the reference, nearest capacitor up to 4.7 uF |
|---|---|---|---|---|
| **CS19**, 1 uF, +3V3_VCC_IO, U1.E18 | its via at 0.68 leads to the ball, but meets no pour. The next one that does is 4.65 away | 3.3 V, 100 nF: 1.47 (C61), 1.82 (C62) | **0.43 / 1.42** | **8.06 / no way within 6** |
| **CS13**, 100 nF, +1V8, U1.D12 | **1.27** | 1.8 V, no pour asked: **2.16 (C58, 100 nF)**, 1.11 (C14, 1 uF), 0.89 (C53, 2.2 uF) | **1.46 / 1.63** | **4.66 / 6.23** (C53) |
| **CD11**, 100 nF, +1V35, UD1.N9 | **0.97** | at the memory, 1 uF: 0.70 to 2.48, five of seven over 1.0 | **0.44 / 1.92** | **6.38 / 10.1** (C12, which serves the SoC) |
| **CC6**, 100 nF, +3V3, pin 1 of the header | **1.05** | 3.3 V, 100 nF: 1.47, 1.82, both at the SoC. It has none at a header | no ball | none |

| # | Limit | Old | New | Source supporting the new value | Ours, unfinished `h14` | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B28 | CS19, **another parameter in place of a via to a pour:** CS19.1 to the ball's own via at most 0.7 mm, **and** to ball U1.E18 through the copper, mm | via to a pour within 0.7 | `1.5` | Guide 1.4.1: at the pin; 2.4: a via of its own. Reference: nothing within 8 mm of this ball | 0.68 to the via, 1.42 to the ball, the via's height not counted | CS19 does not help the other balls of the rail. They have CS16 to CS18 and CS14 |
| DRAFT B29 | CS13, supply pad to its via, mm | 0.7 | `1.3` | Guide 1.4.1: at the pin of VCC-PLL. Reference, by the same rule: C58, also 100 nF on 1.8 V, has its via at 2.16; at this ball its nearest capacitor is 4.7 mm away. **Its two larger ones do not support 1.3: C14, 1 uF, has 1.11 and C53, 2.2 uF, 0.89** | 1.27 | More ripple on the PLL supply above some 10 MHz |
| DRAFT B30 | CD11, supply pad to its via, mm | 0.7 | `1.0` | Guide 2.4 names no distance. Reference: up to 2.48 at the memory, with this supply | 0.97 | Less effective above some 100 MHz. Memory test with 0 errors, cold and warm |
| DRAFT B31 | CC6, supply pad to its via, mm | 0.7 | `1.1` | **Weak.** No maker says anything about it, and the reference has only capacitors at the SoC to compare | 1.05 | Small: CC1, 10 uF, stands 0.83 mm beside it with its via at 0.23 |

**Against them:**
- **B10, the same limit for all small capacitors of the slow rails, was refused in review on 29 Dec,** because CS18, its only value of D, was false. The reference's 1.82 mm is real (reviewer). B12 is about capacitors over 1 uF and does not touch these four.
- **By the gate's own measure CS19 is outside the reference:** 4.65 mm against 1.82. Its row rests on another parameter, the way to the same ball.
- **The reference is a board that starts, by its author's report.** It does not show how much ripple it has.

**Before one of them is applied (reviewer, 30 Dec):**
1. D says for each capacitor what blocks a via within 0.7 mm on `h14`. If one fits, the row falls away.
2. The figures are read on the released `h14`.
3. The reader and its tests come first, with planted faults, for exactly one capacitor per row. **Written on 30 Dec, for review:** `OWN` in `tools/rescope/cap_vias.py`, read by `answers.py`, tests in `tools/test_cap_rows_6l.py`. Without a row in WAIVERS.md it answers nothing. All other capacitors keep 0.7 mm.
4. The reviewer sees that commit, the coordinator accepts.

The names a row in WAIVERS.md needs, and what else has to be true on the board. If any of it is missing, the finding stays red:

| Draft | Name | Also needed |
|---|---|---|
| B28 | `decoupling.CS19.ball_way_mm` | CS19 at least 1 uF, a via of its net within 0.7 mm that its own copper leads to, U1.E18 on the same net and within 3 mm |
| B29 | `decoupling.CS13.supply_via_mm` | CS13 at least 100 nF, U1.D12 on the same net and within 3 mm |
| B30 | `decoupling.CD11.supply_via_mm` | CD11 at least 100 nF, UD1.N9 on the same net and within 3 mm |
| B31 | `decoupling.CC6.supply_via_mm` | CC6 at least 100 nF, DP40.1 on the same net and within 3 mm |

**Supply figures with the capacitors as they lie** (`tools/rescope/pdn.py`, capacitors at their worst, the whole maximum of the rail as one step in 100 ns, regulator loop assumed at 300 kHz). CD11 and CC6 lie as on `h13`; their rails were calculated there, because the unfinished `h14` has unfilled zones on them.

| Rail | Its capacitor here | Held of needed | |
|---|---|---|---|
| +1V8 | CS13 | 0.10 of 0.1 A, with a loop of 300 kHz or faster | **not provable** |
| VCC_IO | CS19 | 0.20 of 0.2 A, with 300 kHz or faster | **not provable** |
| DRAM, at the memory | CD11 | 0.2 of 0.2 A, with 100 kHz or faster; in 10 ns 0.17 A | **not provable** |
| DRAM, at the SoC | CD11 | 0.17 of 0.17 A, with 50 kHz or faster | **not provable** |
| +3V3, radio and SD card | CC6 | 0.47 of 0.32 A and 0.89 of 0.2 A | inside, on typical curves of the makers |
| AVCC | none of the four | **0.074 of 0.1 A** | **missed**, as before. It hangs on C56, C57 and U10 |

- "Not provable" stands for the loop of the regulators, which their makers do not publish. What the four vias cost was not calculated.
- The 0.1 A and 0.2 A of the SoC are its whole maximum, not a published step.
- |Z| at ball E18 alone on `h13`: 95 mOhm at 1 MHz, 37 at 10, 542 at 50. Only M18 is better at 50 MHz among the five balls of VCC_IO.

## HDMI clock at its own vias: B34, 30 Dec 2026, in force as row 52 of WAIVERS.md

**Decided by the coordinator, 30 Dec, after the layout of a working board was found: accepted in the wording below.** It stands in WAIVERS.md with the figures of the release board. Before that find it was refused, for want of a source.

**Supported by a working board, not proven on ours.**

| # | Limit | Old | New | Source supporting the new value | Ours, `h15c` (MD5 2fe26ad1), **to be replaced by the release board** | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B34 | HTXC_N and HTXC_P, each: length without GND on the nearest plane, in all, mm (`reference.HTXC.uncovered_mm`), **with at most two vias and five exits, and every such part within 0.30 mm of the centre of an own via** | 0.60 | `1.50` | H616Mini, core board and carrier: about 29.7 and 29.9 mm without GND and three vias in each line of the clock. Its author states that HDMI was tested and works, with a photo of a screen. **Picture mode not stated, no margin shown.** Against it: H616 guide 2.8 (PDF p. 18) asks for a complete reference layer and does not recommend vias on HDMI, and five of the seven boards looked at have no via on HDMI | HTXC_N 1.414, HTXC_P 1.437. Two vias and five exits each, nothing farther than 0.30 mm from a via | Reflections and radiation of the HDMI clock. BRINGUP measures HDMI |

**The seven boards** (H616 or H618, public layouts, measured by two readers written separately; the files are not in this repository). Clock N / P, mm without GND on the nearer neighbour layer:

| Board, licence | Vias per line | Clock N / P | What its author says of HDMI |
|---|---|---|---|
| [H616Mini](https://oshwhub.com/eda_qtujpbgst/h616mini), GPL 3.0 | 1 on the core board, 2 on the carrier | 9.8 / 9.7 and 20.2 / 20.0 | "USB, HDMI and other interfaces tested, work normally", photo of a login screen |
| [Yuzuki Chameleon](https://hackaday.io/project/187166-yuzuki-chameleon), CERN-OHL-S 2.0 | 0 | 7.60 / 8.16 | "HDMI display: tested", photo; mode not stated. Supports the length only |
| [wfxengineer](https://oshwhub.com/wfxengineer/quan-zhi-h616-zui-xiao-xi-tong-ban), GPL 3.0 | 0 | 0 / 0 | picture works, flickers at 3440x2160. The page does not say which version was tested; measured is the export "MyH616_Board_DDR3_V1.3" |
| [koakd](https://oshwhub.com/koakd/h618_-gai-jin), GPL 3.0 | 0 | 29.5 / 29.7, all over a supply plane | "verified", no picture. No support |
| [Mini-LinuxPC-Pro](https://oshwhub.com/jasonyang17/mini-linuxpc-pro), CC BY-NC-SA 4.0 | 2 on the carrier, core module unknown | 2.13 / 2.13 | photos only, no statement. No support |
| [jorntan](https://oshwhub.com/jorntan/project_gjipbjyz), CC BY-NC 4.0 | 0 | 2.88 / 2.88 | not confirmed. No support |
| [fengxiang](https://oshwhub.com/feng.xiang/project_ifimfyoa), CERN-OHL-S 2.0 | 0 | 0 / 0 | "tested", HDMI not named |

- **Where 0.60 comes from:** commit 2dbc786, 19 Dec, for the board with more layers. Its records have 0.579 and 0.557 mm (`docs/compact-radio/checks/v239/E1-ref.json`), so it was fitted to that copper.
- **Why 0.60 cannot be met with two vias:** at each exit the plane is open for at least 0.075 mm of bore and 0.20 mm of hole clearance. Five exits make 1.375 mm.
- **1.50 mm is our own figure**, far below the 29.7 of the source. It leaves about 0.06 mm over what the layout has.
- **A path without vias:** the layout sees none without moving DDR tracks or the radio's RF line. That is a look at the geometry, no trial routing.
- **One exit of HTXC_P on In2 is 0.310 mm long** because the track bends, at (145.97, 97.50), but it ends 0.28 mm from the centre of the via. So the rule is the distance from the centre, not a length per exit.
- **Not covered by this test:** the six data lines have 1.41 to 1.56 mm each.
- **The check:** `tools/test_reference.py` reads the name. Without an accepted row it asks for 0.60 mm as before; no row can take it over 1.50 mm, two vias or five exits, and "0 beyond 0.30 mm of a via" holds with or without it.

## SD D0, D1 and SDIO D2 beside the GND plane: DRAFTS B36 to B41, 31 Dec 2026, not in force. Accepted by the owner, not proven, 1 Jan 2027

**Accepted by the owner, not proven (1 Jan 2027, point A, Q4 and Q5).** The rows stay drafts and are not in force: the evidence is too thin for the waiver rule. The owner took the risk, with the tests BRINGUP.md 11.16, 11.32 and 11.33 before more boards are ordered. His bounds are the figures below at the rounding of the letter; `tools/rescope/owner_bounds.py` is red if the final board is worse.
- **SD D0, D1:** the source is a radio bus. That is not the same parameter as an SD card line. The reference board has no gap beside D0 and D1, and those of its other lines are via holes, not slots.
- **SDIO D2:** only one board has gaps over supply planes, and it rests on one sentence of its author.

`tools/rescope/sd_plane.py` stays red for these three lines, and `tools/test_header_6l.py` for the two I2C2 lines on In3. That is no pass.

| # | Limit | Old | New | Source supporting the new value | Ours, `h15f` (md5 1980e4c3) | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT B36 | SD card D0, longest gap in the GND plane beside it, mm (`sd_plane.SD_D0.gap_mm`) | 0, at an own via 0.43 | `0.43` | Yuzuki Chameleon, radio bus SDC1, its D0: 4.16 mm, a slot under a slow track, as ours. 4 bits, station mode with transfer tested. Limits: **the port of the radio, not of the card.** Its own SD card is only "Configured", not tested; its device tree names the H618; the real clock is not stated | 0.43, read to 0.01 as every figure of this check | Errors on the SD card. BRINGUP 11.32 |
| DRAFT B37 | SD card D0, sum of its gaps, mm (`sd_plane.SD_D0.sum_mm`) | none, shown only | `4.94` | Larger than any on the reference board (2.67 mm, D3), smaller than Chameleon's radio line D0, 7.06 mm. Limits as in B36 | 4.94 | the same |
| DRAFT B38 | SD card D1, longest gap, mm (`sd_plane.SD_D1.gap_mm`) | 0, at an own via 0.43 | `0.43` | The same bus, its D1: 4.33 mm. Limits as in B36 | 0.43 | the same |
| DRAFT B39 | SD card D1, sum of its gaps, mm (`sd_plane.SD_D1.sum_mm`) | none, shown only | `5.17` | Larger than any on the reference board (2.67 mm), smaller than Chameleon's radio line D1, 7.08 mm. Limits as in B36 | 5.17 | the same |
| DRAFT B40 | SDIO D2 of the radio, longest gap, mm (`sd_plane.SDIO_D2.gap_mm`) | 0.52, our own choice | `1.9` (3.0 until 1 Jan, set for a gap of 2.92 mm; the coordinator's decision for the release board) | Yuzuki Chameleon, its D2: 3.82 mm, a slot under a slow track, **not over a supply.** For a gap over a supply only wfxengineer, its D2: 4.34 mm, **weak** | 1.87 | Wi-Fi errors or lower speed. BRINGUP 11.33 |
| DRAFT B41 | SDIO D2, sum of its gaps, mm (`sd_plane.SDIO_D2.sum_mm`) | none, shown only | `6.37` | Chameleon's D2 has 6.49 mm, just over ours; its D3 has 10.63 mm. None of it lies over a supply | 6.37 | the same |

**SD card, D0 and D1**
- **The sums** are almost twice the largest one on the reference board, and under those of Chameleon's radio lines. The rows B37 and B39 keep them from growing.
- **The source is another bus.** Chameleon's SDC1 runs on the bottom over its layer Inner4, with slots under IRQ, USB_ID, PH10, PH9 and PH5. Longest gap and sum, mm: D0 4.16 / 7.06, D1 4.33 / 7.08, D2 3.82 / 6.49, D3 4.59 / 10.63. No working SD card with such slots was found.
- **What the gaps are.** On the trial D0 has 16 and D1 has 18. The exits of their own vias are 6 and 8 of them, at most 0.30 mm each. **The other ten on each line are places where a slow line crosses on In3,** 0.09 mm away: PWM1, PWM2, PWM4, I2C0, I2C1, I2C2, SPI1_CLK, UART5_RX, LRADC and FEL. The track with its clearance cuts a slot into the GND of In3. In1 is whole behind each of these ten, 0.3 mm away.
- **A slot is not a round hole:** the return current cannot pass beside it at once, it changes to In1 or goes round the end of the slot. This check has no figure for that. **The gaps of the reference board are via holes, not slots** (D2 0.52 mm at its own via, D3 0.79 mm at its own via and that of D2), so it does not support ours.
- None of the gaps lies over a supply plane.

**SDIO D2**
- **Chameleon** (Yuzuki): its software page says "Tested (station mode connect and transfer; AP mode only starts)". Its device tree in mainline Linux has `bus-width` 4, so D2 carries data. **It has another radio, XR829, and neither speed nor clock is stated.** Its gaps are slots under slow tracks, none over a supply.
- **wfxengineer** is the only source for a gap over a supply, and weak: one sentence of the author, without version, bus width or speed. Of its 4.34 mm, 3.7 lie over VDD_CPU, like ours.
- Ours runs on In3. On `h15f` 5.1 mm of it have no GND on In2 or In4: VDD_CPU 4.2 mm, VDD_SYS 0.6 mm, +3V3 0.3 mm. The longest gap, 1.87 mm, lies over VDD_CPU at (133.17, 109.11).
- **What the calculation says, on the release board `h15f`, md5 1980e4c3, resistors 3 %, planes and capacitors at their worst:** set-up at least 7.06 ns and hold at least 3.83 ns, crosstalk included (6 and 2 are needed). **The peak voltage is not proven,** limit 0.5 V over the supply: 0 to 0.13 V with a 35 ohm driver, 0.19 to 0.44 V with 25 ohm, without crosstalk (`tools/rescope/serial_timing/run.sh`). The low figure shares the return current between GND on In1 and the supply planes, the high one sends all of it through the supply planes. Crosstalk adds up to 0.17 V: then 0.17 to 0.30 V with 35 ohm, 0.36 to 0.61 V with 25 ohm. **Only 25 ohm with crosstalk and the return wholly in the supply planes is over the limit.** At U1, when the radio sends with 15 ohm, 0.26 V with crosstalk, limit 0.3 V. We assume 35 to 234 ohm; no ohms are published for this pin, so 25 is not excluded. BRINGUP 11.16, part 4, measures the peak of D2 at UW1.14; the transfer test of 11.33 does not see it.
- The old limit of 0.52 mm is our own choice. The H616 guide names none for SDIO.

**The check, if rows are ever accepted.** One line needs both of its rows, and no row answers for another line. No row takes the longest gap over 0.43 or 1.9 mm. A gap of D0 or D1 over a supply, or on In2 without GND on In1 behind it (exits of its own vias apart), stays red with the rows; so does a gap of SDIO D2 over any other net than the three supplies. All other lines keep their limits. Run it only with the board's own `.kicad_pro` and `.kicad_dru` beside the file: without them the zones are filled with other clearances and the gaps differ.

## Accepted waivers reach the gates

- **One reader:** `limits.waived()` in `tools/rescope/limits.py` reads the first table of WAIVERS.md, as before. Two places ask it: `limits.py` for values in the profile, `answers.py` for findings of the gates. `answers.py` serves `board.critical` (`check_design.py`, `split_critical.py`), `board.high_speed`, `board.ddr`, `board.decoupling`, `board.route_quality` (`release.py`, `--base`) and `ddr_limits.py`.
- **The limits stay strict in `rea/spec.yaml` and in the pipeline.** `rea-hw gates` alone still says FAIL with 2.5 mm. The waived value stands only in WAIVERS.md, so without the row the finding is back.
- **Tested with planted files:** row missing, not accepted, refused, draft, under Drafts, in a comment, name missing, another group, wildcard, tighter value, no value. In each the finding stands. A measured 10.00 stands too, because it can be 10.004.
- **Waiver 1** got the name of its limit in backticks, its value did not change. D and M have 9.93 mm.
- **Hole closed:** `rea/critical-baseline.json` had 44 and 21 mm for the DDR spreads and 0.2 mm for the strobes, from the ten-layer board. So 44 mm in `rea/spec.yaml` would have passed `limits.py`. It holds 2.5, 1.25 and 0.1 now, the values in force.

## Same on both, but not a matter of layout

| Rows | Waits for |
|---|---|
| 24 power sequence steps, channel evidence, about 60 checklist reviews | Reviews and measurements |
| Spec positions of ANT1, UD1, U2, U3, UW1, XS1 and TYPEC1, pin-1 mark of ED17, `jlc-pads.json` and `legend.json`, footprint of DP40 against the library | The final placement, then the sync scripts |
| ID bus, SD lengths, sleep clock (3 tests) | Open tracks |
