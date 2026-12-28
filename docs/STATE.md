# Tau Zero state (resume here; read docs/BRIEF.md first)
Orchestrator workspace: `/media/NG/tau-fab/` (AGENT.md = sub-agent context, one directory per experiment, `rea/` = pinned pipeline worktree).
Fallback tag: `fallback-84fc3205` (board A).

## Current best (updated 28 Dec 07:45, opens and DRC only; scored by the orchestrator on copies)
| Board | Open | DRC errors | Notes |
|---|---|---|---|
| D `d1/best` 23:11 | **14** (other 13, HDMI 1) | 0 | old schematic, 3313 stackup; about 9 are dropped-feature balls (agent's count); board.ddr 57 at 18 open (agent) |
| D synced `d1/best_sync` 28 Dec 07:06 (md5 4e69eee9) | **30** (power 3, DDR 1, other 26; HDMI, USB, SD 0) | 0 | new schematic + 1080A. Was 47 at 01:06. By the agent's notes: all USB lines 2 vias; M's DDR redraw copied on a working board, not in this file yet. Part-gap moves and gates still to do |
| M `m1/best2` 23:15 | 35 (power 5, SD 3, HDMI 1 = SCL, other 26) | 0 | rebuilt base, 1080A widths; antenna window clear, CPU neck fixed; board.ddr 10 (agent); 640e13b schematic not synced yet. The earlier 48-open save, with all critical nets closed, is in `m1/best2/prev_48open` |
| A 84fc3205 | 22 | 0 | table below |

M work in progress `m1/work/n6` (g3, agent's notes, not scored by the orchestrator): re-routed base, 380 open, DRC 0, antenna rebuilt with the right hand and window clear on 6 layers, CPU rail neck opened, **board.ddr 7 errors, 0 plane findings** (57 before).

Neither D nor M passes DDR + HDMI + SD + USB gates yet, so both stay alive.

### Board A, 84fc3205 (on branch fab/tau-6l)
| Metric | A 84fc3205 | B-lite usb-58 | C P6 |
|---|---|---|---|
| Unconnected DDR / HDMI / USB / SD / power / other | 0 / 8 / 2 / 0 / 0 / 12 = 22 | 58 total, DDR 0, HDMI signals 0 | DDR 8 of 49 open; rest not routed |
| DRC errors, ERC, parity | 0, 0, 0 | 0 err | 0 err |
| DDR gate findings | 76 (45 impedance) | not measured | n/a |
| HDMI / USB gate | open / USB2 skew 8.9 mm, impedance | not measured | n/a |
| Waivers | 0 | 0 | 0 |

## Resume notes
- 27 Dec 13:32: out-of-memory crash killed all runs; no files lost. Everything heavy now runs through `/media/NG/tau-fab/cap.sh` (12 GB each, 24 GB in total); at most 2 layout experiments at once; nothing in /dev/shm.
- Score any board with `python3 /media/NG/tau-fab/count.py BOARD.kicad_pcb`.
- 27 Dec ~17:06: power outage killed all runs; no corrupt files found. After any reboot, first run `systemctl --user set-property --runtime taufab.slice MemoryMax=24G` (the cap resets to infinity).
- Running since 21:30: M2 (m1/, continues from best2), D1 (d1/, continues from best), T2 (chk/ branch fab/checks: layout checks for the new schematic).
- 28 Dec ~01:20 to 07:05: all agents paused by the account usage limit; nothing lost. Resumed 07:05: M (DDR meander plan, then critical nets), D (critical and power nets, USB, pin swaps), reviewer (fab/checks2 d798f77), TOOL2 (fab/checks3 in `chk3/`: same-net check, early JLCDFM, 5 V floors).
- 28 Dec ~07:54: second power outage (back 09:58). Git clean and pushed, board files parse, best boards unchanged (D 30 open, M 35). Slice cap set again. All four agents were cancelled and re-sent at ~10:05: M, D (part gaps, then critical nets), reviewer (fab/checks3 f75150e), TOOL2 (gap sources, 5 V study).
- `rea/` is pinned to rea-hardware v409 (1b13803).

## Lines
- **D (cluster shift)**: move U1+UD1 and their DDR copper rigidly south 1.0-1.5 mm so the four TMDS pairs fit between TYPEC2 and the H616 (F+In2), keep the DDR transplant and the SD channels.
- **M (mirrored cluster on the back)**: U1+UD1 mirrored to B.Cu puts the HDMI balls beside HDMI1 and the DDR transplant stays valid; radio then belongs on the east side.
- **Stackup**: a JLC standard 6L with thinner outer prepreg (1080) may bring 0.098 mm DDR tracks from ~61 to ~50 ohm without new copper.
- **Scope cuts allowed**: Ethernet, line audio, composite video.

## Ledger
| # | Line | Hypothesis | Change | Limit / kill | Result |
|---|---|---|---|---|---|
| D1 | D | see above | shift + HDMI on In2/F | kill if DDR loses >4 nets that cannot be restored, or <3 pairs fit | running; 64 -> 50 -> 42 -> **32 open** (power 5, other 24, HDMI 2, USB 1; DDR 0, SD 0), DRC 0 errors, `d1/best`. Later 18 -> **14** (23:11), then no gain in run Q4: shoving parked, now syncing the new schematic and 1080A in `d1/best_sync`. By its notes 9 of the 32 are balls of dropped features. Gates not measured; still on the old schematic and has pin swaps to check |
| M1 | M | capacity study then placement | mirror cluster to B.Cu, radio on B under TF1, PMIC between TYPEC2 and HDMI1 ([notes](fab/mirror-m1/NOTES.md)) | kill if a cut needs >90 % of its lanes | **pass**: DDR 49/49, HDMI 8/8 (1 via per line, skew <=0.08 mm), DRC 0, ball escape 87/87 (board A 67/85); board.ddr 73 (same as A); 505 opens because nothing else is routed. Board: m1/best |
| M2 | M | critical nets + power fit together | decouplers over the ball field, power, RF, USB, SD, radio | a critical group that cannot be closed | running, see the table at the top; `m1/best2` (new schematic, 1080A widths): 483 open, DRC 0 errors, HDMI and USB0-3 pairs drawn. Later at 21:32: **48 open, all low-speed, 0 DRC errors**. Gate run on a copy (T2 agent): antenna keep-out/feed reported mirror-imaged with copper in the window; DDR length spread CA 9.72 (limit 2.5), BYTE0 6.50, BYTE1 3.34 mm (1.25); CPU rail -91 mV, SYS -5, radio VBAT -6.5; USB0_DP/USB1_DM vias touch pads only by their rings; WL_LPO 14.7 mm without GND; copper in TF1 exclusion. Sent back to be fixed |
| S1 | stackup | 1080 outer prepreg gives ~50 ohm | research + field solve ([report](fab/stackup/REPORT.md)) | no JLC standard 6L listing | **works on paper**: 0.098 mm outer 61.8 -> 55.0 ohm, 0.11 -> 52.3, 0.122 -> 50; JLC06161H-1080A/B are listed for 6L 1.6 mm. Outer 100 ohm pairs need ~0.093/0.15, RF line 0.122. Solver +-3 ohm. OPEN: JLC page lists 0.2 mm min via for impedance-controlled boards against our 0.15 option; extra cost unknown: check both on the quote page |
| S2 | limits | Kononenko board (boots) supports DDR limits | measure the same parameters ([report](fab/ddr-limits/REPORT.md)) | - | **Impedance is a real problem, no waiver** (we 56-62 ohm, reference 52-54). 1080A + widening on A: board.ddr 73 -> 30 on v405 (re-measure on v408; the draft patch that gave 8 was rejected), DRC 0. Reference evidence is thin: author says it boots at 720 MHz, no memory stress; use it sparingly |
| T1 | tooling | false plane findings; jlc_6l accepts only 3313 | independent review, then PRs | - | **merged**: rea-hardware v406 (#271, planes measured on refilled copper: board.ddr 73 -> 57 on A and M; the draft patch was rejected because it hid real gaps), v407 (#272, 19 published stackups by name), v408 (#273, SoC/DRAM on the back). Pinned `rea/` moved to c575ffd. v409 (#274) adds bottom-side parts to the package, antenna, land and ball-gap checks and lets board.critical continue past a stale profile |
| F1 | firmware | boot image builds from source | U-Boot v2026.10 + TF-A v2.14 + DT, `firmware/` | - | **builds, repeatable; pin check passes against the netlist, 19/19 mutations rejected**; never run on hardware; needs re-run after the schematic changes below |
| W1 | electrical | tables per brief | netlist + datasheets ([tables](fab/electrical/TABLES.md)) | - | 5 blockers: 1.8 V pins pulled to 3.3 V (RESET, PMIC I2C), U7 stock 4, 26 MHz crystal +-30 ppm, AXP313A power-on defaults, bring-up access |
| SCH1 | schematic | apply all of it at once | branch fab/schematic in `/media/NG/tau-fab/sch` | - | **applied**: ERC 0; firmware rebuilt with full DRAM training, pin check and 21/21 mutations pass; `sync_board.py` tested on a copy (parity 0). Board not synced |

| T2 | checks | layout checks still describe the old schematic and front-side parts | branch fab/checks (17df474, 0e35e18), tests follow pins and faces | - | written; **merged (5f2d3a3) after an independent re-review with planted faults on both faces; ERC 0 on the merge**. Follow-ups on fab/checks2: limits.py must fail on removed limits and duplicate names; limits frozen from the old layout (8 of them, listed in the reviewer's point 16: DQ14 spans, SD span 136.0 ps, sleep-clock vias, DQ7 0.5 ps, bypass 0.51 mm, ID-bus via size, assembly pairs, USB vias) need sources; evidence on DDR over the +1V35 plane. First review found, since fixed: e26b8f3 loosened DDR_CTRL tolerance 15 -> 50 mm, CK pair 0.75 -> 2.0 ps, DQS pair 1.5 -> 2.0 ps, group spacing 5w -> 3w with no waiver (being restored); the generator read limits from the file it verifies, took expected supply balls from the schematic and re-approved edited checklists; slot-ring, drill-edge and BGA land-to-track checks were lost; antenna check accepts ANT1 turned 180 degrees and a 6 mm CW29 stub. Error counts for critical.json below are therefore provisional. Synced unrouted scratch board: 13 failed / 35 passed. Findings for the layout: CS9.2 0.047 mm from a track (needs 0.10), five control routes 0.004-0.05 mm over budget and SD spread 136.05 of 136 ps on 1080A, In2 USB pair ~100 ohm (needs ~0.12 mm tracks). rea/critical.json rebuilt for this board by `tools/rescope/make_critical.py` (e26b8f3, since reviewed; 517 -> 426 errors on the scratch board, 287 on a copy of m1/best2: 167 real, 94 missing evidence, 26 the gate cannot judge). 13 older ten-layer tests still need rewriting or retiring |

## Decisions
- 27 Dec: RE2 back to 1.33k (C166360). 1.21k allowed 3.127 A worst case against the 3 A ceiling; 1.33k tops out at 2.845 A in power_screen (2.76 A in TABLES.md counts only the +/-10 % limit accuracy). The ceiling is unchanged. Done in 01c2258 on fab/checks; ERC 0 there.

## Schematic change set
Applied on branch fab/schematic. List and reasons: [electrical/CHANGES.md](fab/electrical/CHANGES.md); DRAM rail decision: [electrical/DCDC3.md](fab/electrical/DCDC3.md).
- Next: run `tools/rescope/sync_board.py` on the winning layout, then place the new parts. Layout checks that still name EPHY, LINEOUT, TV_OUT, ED16, ED18, RS2 or J1.13/.20/.22/.23 need those entries removed (`tools/rescope/control_paths.py`, `tools/test_*_6l.py`, `tools/check_pinmaps.py`, `tools/power_screen.py`).
- USB0 on TYPEC1 stays device + power input; USB1 on TYPEC2 is the host port.
- Firmware should cap the CPU (OPP/thermal trips): unthrottled full load models at ~130 C.

- 27 Dec: DDR spacing to other groups stays 5 track widths; the 3w source (Allwinner H616 guide v1.0 s2.4) could not be opened. A7 (13.3 mm) and A13 (12.8 mm against 12.7) get fixed in copper.
- 27 Dec: silkscreen clearance back to 0.10 mm; the project's 0.05 (9286ee6) had no waiver. To do on the winning board.

- 27 Dec: **waiver 1 accepted**: DDR CA length spread 2.5 -> 10.0 mm, ps limit kept (docs/WAIVERS.md). BYTE0 (6.50 mm; reference 3.12 on that byte, 6.22 on its worst) and BYTE1 (1.72 of 1.25) are **not** waived: one time-limited copper attempt first.

- 28 Dec 00:07: firmware built from merged commit 5f2d3a3 in a scratch copy (cached sources and toolchain): exit 0, check_pins.py passed, 0 errors, 1 warning (DCDC1 / +0V9_VDD_SYS runs at the PMIC default; measure before first boot).

- 28 Dec: **waiver 2 accepted**: DDR may be referenced to an unbroken +1V35 plane (Allwinner guide s2.4 p16). The guide is at `/media/NG/hs-routing-2026-12-04/r11/guide.pdf`; copyrighted, do not commit it.
- 28 Dec: limits frozen from the old layout: sourced replacements agreed in principle; each looser one needs its own line in WAIVERS.md before use. First settle JLC's "same-net track spacing 0.25 mm" entry: a JLC limit is never waived, and it could affect meanders.
- 28 Dec: firmware CPU cap 1008 MHz, 105 C shutdown and GPU off by default agreed (fab/checks2, not reviewed or merged). With every load at its peak +5V is still 4.690 V at 150 mOhm, so the supply is to be specified as 5.1 V / 3 A; needs a source and a waiver line. RE2 1.27k under study for more headroom at the input limit within the 3 A ceiling.

- 28 Dec: **JLC same-net track spacing 0.25 mm is binding** (capability page, "Traces", no condition; read by two agents). DDR meanders inherited from the reference break it: M 179 parallel runs / 44.6 mm / 19 nets, D 181 / 45.5 mm / 22 nets. Plan: drop meanders where the working reference's looser matching allows (its worst DQ-DQS 43.1 ps, CA-CK 80.1 ps, 720 MHz), redraw the rest at 0.25 mm. Planning ceilings 35 ps and 70 ps; waiver lines only from the final measured values. M plans it, D copies it. Until then "board.ddr 2 errors" on M does not count this fault.
- 28 Dec: RE2 1.27k 0.5 % (C851667), 2.30-2.96 A, on fab/checks2 (under review, not merged). 5 V floor OPEN: 4.52 V at the low end (-5 %) of a Raspberry Pi 15 W supply against 4.75 V; path model and per-user floors being recomputed.

- 28 Dec: **M DDR redraw for the 0.25 mm same-net rule** (agent's figures on the unrouted base `m1/work/n6`; not in best2, not checked by the orchestrator): 0 same-net runs under 0.25 mm; worst DQ-DQS 24.0 ps, CA-CK 33.4 ps; spreads BYTE0 4.35, BYTE1 3.08 (was 1.72), CA 9.91 mm (waiver 1 allows 10.0). DQ12 clearance to a 1V35 via still being fixed. Working ceilings tightened to 25 ps, 44 ps, 4.5 mm bytes, 10.0 mm CA. Byte-spread waiver NOT granted; decide on the final board. D is copying the geometry.

- 28 Dec 10:55: **JLC access UNBLOCKED** (owner approved JLCDFM, quote and preview; not cart, order or payment). Skill installed by the CopperPilot agent in worktree `/media/NG/tau-fab/jlc`. Always `source /media/NG/tau-fab/tmp/jl.sh` first: it uses our own Chrome (port 9334, profile `/media/NG/tau-fab/jlc-chrome`, signed in). Never use port 9333: another session works there. Always check "Detected 6 layer board of 30x65mm" before running DFM. Set impedance control with `click --text`, not `quote-set`.
- 28 Dec 10:55: first run on the unfinished M board ([report](fab/jlc-check-2026-12-28/README.md)): JLC06161H-1080A + 0.15 mm hole + impedance control + filled/capped vias can be ordered together, $236.42 for 5 bare boards with ENIG. JLCDFM 857/865; real layout faults sent to M and D. TODO: impedance table inside the Gerber zip; assembly preview needs a finished board.
- 28 Dec: same-net 0.25 mm check written on fab/checks3 (90b8c03, 25 tests pass by its author, not reviewed). It covers non-parallel tracks and all nets, so it finds more than the earlier count: m1/best2 ~283 places, d1 ~327.
- 28 Dec: **5 V floor still open** (TOOL2's model, copper of m1/best2, about 2.1 A, cable no longer counted twice, starts at the plug): 5.0 V at the plug gives USB 4.776 (floor 4.75) and HDMI 4.792 (floor 4.80, fails by 8 mV); 5.1 V passes both; 5.1 V -5 % gives 4.616 / 4.632, both fail; 5.1 V +5 % exceeds HDMI's 5.3 V at light load. FPC and header loads not included. Options under study: whole-rail buck-boost TPS63802, HDMI-only 5 V converter, lower-resistance eFuse.

- 28 Dec: **fab/checks2 (d798f77) reviewed: DO NOT MERGE**. Blockers: 0.25 mm assembly-pair floor is a chip-to-1206 value used for QFN/BGA (CS4, CP8, CW21 must move; CU4, CP27, CC8, LP1 must move unless a JLC source is found; LP2, LP3, LW1, CW22, CW25, CW20, RW20 accepted; U1-UD1 floor 1.98 mm); `limits.py` accepts waivers from the drafts table. Also `check_pins.py` passes with the GPU enabled and `limits.py` does not see some limit types. Sound: waiver 2, sources for rows 3-6, 8 and 9, the removed list (148 names), RE2 1.27k (2.30-2.96 A), firmware cap present in both built device trees. TOOL2 fixes these on fab/checks3, which merges as one branch after re-review; moves sent to M and D.

- 28 Dec: checks2 review fixes pushed on fab/checks3 (9ab63f1), re-review running, NOT merged. Close-pair exceptions cut to 8; author's count of failing pairs: 42 of 50 on m1, 30 of 32 on d1. Limits baseline 662 -> 1162. Question put to the reviewer: is `limit_A` 2.507 -> 2.625 A (RE2 1.27k) a loosened limit?

- 28 Dec: **part gaps** (replaces the eight close-pair exceptions and the 0.25 mm floor, which has no source). Orchestrator's measurement on the working H616 reference with our own check: chip-BGA 0.45, chip-QFN 0.49, SoC-DRAM 1.21 mm ([report](fab/assembly-gaps/README.md)). Layout target: chip (inductors included) at least 0.50 mm from BGA and QFN bodies, SoC-DRAM 1.985 as is; every other package pair keeps JLCPCB's table. Waiver line only after review and with final measured values. Pairs under JLCPCB's table now: m1/best2 47, d1/best_sync 32 (rea v409 screen).

- 28 Dec 07:45: M's agent notes (not checked by the orchestrator): DDR geometry final on the unrouted base `m1/work/n6`, 0 same-net runs under 0.25 mm on all nets, USB0-3 redrawn with 2 vias per line, skew under 2 ps and 90 ohm sections in band; best2 itself unchanged (35 open). D's notes: header pin-swap patch in `d1/pinswap/` passes ERC and `check_pins.py`; the H616 manual shows PC1/PC10/PC14 are not driven or read in our boot strap mode. The patch is not reviewed or merged.

- 28 Dec: part-gap rule coded on fab/checks3 (f75150e, `tools/rescope/assembly.py`, under review): chip-BGA 0.45, chip-QFN 0.49, BGA-BGA 1.985, JLC table otherwise, no exceptions. Waiver is draft D2, so `limits.py` fails on purpose until it is accepted. Author's count of failing pairs: m1/best2 with new parts 66, d1/best_sync 45. Of these 23 and 19 involve a connector or switch, for which JLC has no row: the limit used is an assumption, sources being looked for.

- 28 Dec 10:45: **part-gap rule corrected** (replaces the two entries above). My SoC-DRAM figure of 1.21 mm was wrong (wrong DRAM body size); it is 2.01, so SoC-DRAM must be at least 2.0 mm, no waiver. JLCPCB's table (1.0 mm chip to BGA/QFN) is the target for both layouts. Hard floor 0.50 mm for chips and 0.64 for inductors beside a QFN. Anything between the floor and the table stays an open FAIL: "recommended minimum" may count as a published JLC limit, which the brief never waives, so JLCDFM or the owner has to settle it. Pairs without a JLC row (connector, switch, crystal, inductor, tantalum): 0.3 mm between bodies, from a JLC blog recommendation, the only JLC figure found; pairs under the reference board's gaps are listed.
- 28 Dec 10:45: **fab/checks3 f75150e reviewed: DO NOT MERGE**. Blockers: the SoC-DRAM value above, and `same_net.py` allows 0.09 mm from a track to a pad or via where JLC says 0.1 (0.09 only locally at BGA pads). Confirmed sound: `limit_A` 2.625 A is a rating, not a loosened limit; UD1 export tests; no hidden failures found. Fixed in a2a071d (pushed), re-review running.
- 28 Dec 10:45: **5 V: option A2 chosen for a layout trial**: one TPS63802DLAR buck-boost (C2845237) feeding only the USB port switch and the HDMI 5 V switch. Calculated, not measured: every floor passes from 4.845 to 5.355 V at the plug; input 2.25 A against the eFuse's lowest limit 2.30 A (48 mA margin). Needs 26.5 mm2. Neither the Orange Pi Zero 2W nor Zero2 regulates this rail (schematics), so a waiver could rest only on practice. Study: `/media/NG/tau-fab/tool2-work/5v_study.txt`.
- 28 Dec 10:45: the header and FPC 5 V pins share only about 0.05 A (weak supply) to 0.17 A (5.1 V) at full board load with A2. The 1 A FPC allowance does not fit any option; it must be replaced by a stated budget in the README. Told to the owner.

- 28 Dec 11:10: **5 V converter drawn** on `fab/sch-5v` 9cb6387 (author's figures, not reviewed, not merged; no layout has it yet): U8 TPS63802 + L3 feed only U4 and U5 on new net +5V1, 10 parts, ERC 0. Calculated +5V1 4.943 to 5.204 V. eFuse margin at 90 % efficiency: 0.004 A at 4.75 V on the plug, 0.053 at 4.845, 0.176 at 5.1; the supply must hold 4.845 V. TYPEC2, FPC and header share 0.55 A at 5 V, not enforced by hardware. Draft D3 rejected: the 4.75 V floor follows the USB port, every other +5V load gets its own datasheet minimum.
- 28 Dec 11:10: TOOL2 next: those per-load floors, review of D's pin-swap patch, impedance table for the Gerber zip (`fab/impedance-table`). D reports room for the converter on the back at x 170-180, y 91-98.

- 28 Dec 11:15: **M's new base meets JLCPCB's part-gap table with 0 fails** (`m1/best_base/n6` 41d72fa3, checked by the orchestrator with checks3 a2a071d; 376 open, 1 same-net run left). So no gap waiver is needed. D `work/r2`: 17 gap fails, 223 same-net runs.
- 28 Dec 11:15: `fab/sch-5v` 1c99559 has per-load voltage floors (TYPEC2 166 mV and HDMI 140 mV left for copper at 4.845 V on the plug, calculated); D3 deleted; not reviewed. `fab/impedance-table` 5e538d8 writes JLC's impedance table; its drafts show DDR_CK at 80 of 100 ohm on both boards, D's USB on In2 78 of 90, M's short USB1/2 run on B.Cu 99 of 90. Sent to M and D to check with the solver and fix.
- 28 Dec 11:15: D's header pin swap independently confirmed as sound on paper; patch rejected for leftover old pin names, being corrected on `fab/pinswap`. It merges only if D wins.

- 28 Dec 11:35: **fab/checks3 a2a071d merged into fab/tau-6l** after independent re-review (includes checks2: RE2 1.27k, firmware CPU cap). On the merge: ERC 0, `limits.py` exit 0; in the limits, assembly and same-net tests 172 pass, 7 fail, the same 7 as before the merge: the board file in the repo is still old board A. Follow-ups: `dc_drop` pitch must be watched by `limits.py` (1.0 mm understates CPU drop by 10 %); sharp own-net joints are only listed and need a look on the final board; places, not runs, is the unit to report for same-net spacing. Reviewer next: fab/sch-5v and fab/impedance-table.

- 28 Dec (after checks3 merge): `fab/pinswap` 85b4975 corrected, ERC 0, pin check passes (author; review pending; merges only if D wins). `fab/impedance-table` 202fcfb refuses boards with an unrouted controlled net. rea-hardware `engineering/protection-converter-410` (be9e474): v409's protection gate wrongly rejects ports fed through a converter; fixed with planted faults, not reviewed, no PR yet. With it U6's headroom is 0.125 A and U4's 0.039 A (calculated).
- 28 Dec: part, footprint and pin audit against datasheets started with a fresh agent on 85b4975: worktree `/media/NG/tau-fab/audit`, results in `/media/NG/tau-fab/audit-work/PARTS_AUDIT.md`.

- 28 Dec: first pass of the parts audit: all 41 passive codes match, 26 of 34 other part groups pass, 6 are partly unverified. **Q4/Q5 (HDMI DDC level shifters) DO have gate and source swapped.** An earlier version of this entry called it a false alarm; that was the orchestrator's mistake: it checked KiCad's stock SOT-323, but the board uses `lcsc:SOT-323_...-TR`, which is its mirror image. Confirmed on both layouts by pad position. Fixed on `fab/q4-pins` with a position test that failed first; ERC 0, only Q4/Q5 pins 1 and 2 change nets. Verified by the auditor, test tightened, **merged**. Still needs a small reroute at Q4/Q5 on both boards. `check_pinmaps.py` had the same error. Second pass: ED20-ED27 are in the order BOM after all (216 placements, no blank code); AC_VRA1 on C17 is right. Open: D1/D2, D17 and CP26 polarity by position, HDMI1/J1/DP40 pin order has no primary source, 6.3 V capacitors on 5 V nets (10 V part C315248 in stock), L3 lands 2.0 mm against Murata's 2.4, 6.3 V capacitors on 5 V nets, 2SK3018 is marked not recommended for new designs.

- 28 Dec 12:20: **fab/impedance-table 202fcfb merged** (reviewed; formula within 0.6 % of the reviewer's solver). Before ordering: DQS0 on D gets no row, and out-of-tolerance rows must fail with a non-zero exit code. Both layouts report DDR_CK narrowed into 90-110 ohm (M 93, D 95) and D's In2 USB at 88 (agents' figures).
- 28 Dec 12:20: **fab/sch-5v 1c99559 reviewed: circuit sound, DO NOT MERGE yet**. Decisions: (A) one accessory power budget for TYPEC2, J1 and DP40 together, 5 V and 3.3 V pins included, since 3.3 V drawn from the connectors was left out and 0.1 A of it already uses up the eFuse margin at 4.845 V; (B) load_floors.py must follow the netlist through U4/U5; (C) the lower limit for the header and FPC 5 V pins is a loosened limit, so it goes to WAIVERS.md as a draft, decided on the final board; (D) more output capacitance so TI's 7 uF does not depend on capacitors behind the switches.
- 28 Dec 12:20: agents' notes, not checked by the orchestrator: M base 9fe72edb has DRC, part gaps and same-net runs at 0, router on 336 critical connections. D `work/v1` has part gaps at 0.

- 28 Dec: **fab/checks4 464ed77 merged** (reviewed). Follow-up: `limits.py` does not watch `dc_drop.rails.*.equipotential`. rea-hardware `engineering/protection-converter-410` reviewed at 63fb89b: DO NOT MERGE yet: a missing `feedback` section lets any output voltage through (protection.py:296), and `sense` may be any pad on the output net (:292). Boards without a converter give identical results to v409. U8's output limit stays at 1.0 A (TI's highest curve; no guaranteed figure).

- 28 Dec 12:35: parts audit, third pass: no other part has the number-against-position fault (30 parts compared pin by pin). LEDs D1/D2 are right by position. For the assembly preview: D17's bar must sit over the HDMI_CEC pad, CP26's stripe over the +5V pad, D1/D2 terminal 1 over the GND pad, HDMI1 mouth facing outward. To do on the winning board: silkscreen polarity marks for D17 and CP26, and both in the pad map. OPEN: J1 names no cable type (same-side or opposite-side contacts); a reversed cable puts +5V on GND.
- 28 Dec 12:20: M's agent notes: critical and power nets routed on the rule-compliant base, 336 connections to 20 open, 0 DRC errors (`m1/work/k8`), not scored by the orchestrator.

## Schematic findings
- Applied and merged: Y3 supply slowed with RW22 10k + CW27 1 uF on net WL_LPO_VCC (Epson fastest rise 1 ms/V, +3V3 gives 0.36); CW23 -> 22 uF 10 V C86295; Y3 and RE2 maker lands. Boards must re-sync these.
- OPEN: 5 W load case fails at 150 mOhm (4.716 V against 4.75 V). A 1008 MHz / 0.95 V CPU cap passes by about 4 mV, but not with every load at peak. Needs a firmware cap (not implemented) and a decision on simultaneous loads.

## Open facts
- H616 HDMI: not in mainline Linux 7.4 or U-Boot; Armbian and LibreELEC carry patches for current kernels (read, not built).
- AP6212 stock 698, ANT1 43, U7 replaced by C2836598. Re-check on the order date.
- Stackup decision: JLC06161H-1080A. Price ($99.73 fee) and the 0.15 mm via question settled on the quote page, 28 Dec.
- Firmware must train (TPR10 0xf83438) instead of using Chameleon's fixed delays; design clock 648 MHz (DDR3-1296).
- Prefer copper fixes over the 7 draft DDR waivers (spacing 5, via count 2).
