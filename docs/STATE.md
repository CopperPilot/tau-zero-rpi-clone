# Tau Zero state (resume here; read docs/BRIEF.md first)
Orchestrator workspace: `/media/NG/tau-fab/` (AGENT.md = sub-agent context, one directory per experiment, `rea/` = pinned pipeline worktree).
Fallback tag: `fallback-84fc3205` (board A).

## Current best: A, board 84fc3205 (branch fab/tau-6l)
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
- Running after the crash: M2 (m1/), D1 (d1/), T1 (tool1/, v406 zone fix and v407 stackup table committed there, PRs pending).

## Lines
- **D (cluster shift)**: move U1+UD1 and their DDR copper rigidly south 1.0-1.5 mm so the four TMDS pairs fit between TYPEC2 and the H616 (F+In2), keep the DDR transplant and the SD channels.
- **M (mirrored cluster on the back)**: U1+UD1 mirrored to B.Cu puts the HDMI balls beside HDMI1 and the DDR transplant stays valid; radio then belongs on the east side.
- **Stackup**: a JLC standard 6L with thinner outer prepreg (1080) may bring 0.098 mm DDR tracks from ~61 to ~50 ohm without new copper.
- **Scope cuts allowed**: Ethernet, line audio, composite video.

## Ledger
| # | Line | Hypothesis | Change | Limit / kill | Result |
|---|---|---|---|---|---|
| D1 | D | see above | shift + HDMI on In2/F | kill if DDR loses >4 nets that cannot be restored, or <3 pairs fit | running; survivor of the 27 Dec crash `d1/work/B-cur`: 64 open (DDR 0, SD 0, USB 2, HDMI 9, power 13, other 40), DRC 0 errors |
| M1 | M | capacity study then placement | mirror cluster to B.Cu, radio on B under TF1, PMIC between TYPEC2 and HDMI1 ([notes](fab/mirror-m1/NOTES.md)) | kill if a cut needs >90 % of its lanes | **pass**: DDR 49/49, HDMI 8/8 (1 via per line, skew <=0.08 mm), DRC 0, ball escape 87/87 (board A 67/85); board.ddr 73 (same as A); 505 opens because nothing else is routed. Board: m1/best |
| M2 | M | critical nets + power fit together | decouplers over the ball field, power, RF, USB, SD, radio | a critical group that cannot be closed | running |
| S1 | stackup | 1080 outer prepreg gives ~50 ohm | research + field solve ([report](fab/stackup/REPORT.md)) | no JLC standard 6L listing | **works on paper**: 0.098 mm outer 61.8 -> 55.0 ohm, 0.11 -> 52.3, 0.122 -> 50; JLC06161H-1080A/B are listed for 6L 1.6 mm. Outer 100 ohm pairs need ~0.093/0.15, RF line 0.122. Solver +-3 ohm. OPEN: JLC page lists 0.2 mm min via for impedance-controlled boards against our 0.15 option; extra cost unknown: check both on the quote page |
| S2 | limits | Kononenko board (boots) supports DDR limits | measure the same parameters ([report](fab/ddr-limits/REPORT.md)) | - | **Impedance is a real problem, no waiver** (we 56-62 ohm, reference 52-54). 1080A + widening on A: board.ddr 73 -> 30 on v405 (re-measure on v408; the draft patch that gave 8 was rejected), DRC 0. Reference evidence is thin: author says it boots at 720 MHz, no memory stress; use it sparingly |
| T1 | tooling | false plane findings; jlc_6l accepts only 3313 | independent review, then PRs | - | **merged**: rea-hardware v406 (#271, planes measured on refilled copper: board.ddr 73 -> 57 on A and M; the draft patch was rejected because it hid real gaps), v407 (#272, 19 published stackups by name), v408 (#273, SoC/DRAM on the back). Pinned `rea/` moved to c575ffd. Known gap: package_keepout, rf_path, lands, escape_fit refuse bottom-side parts and surface_stubs skips them silently; stale CD2 profile stops board.critical early |
| F1 | firmware | boot image builds from source | U-Boot v2026.10 + TF-A v2.14 + DT, `firmware/` | - | **builds, repeatable; pin check passes against the netlist, 19/19 mutations rejected**; never run on hardware; needs re-run after the schematic changes below |
| W1 | electrical | tables per brief | netlist + datasheets ([tables](fab/electrical/TABLES.md)) | - | 5 blockers: 1.8 V pins pulled to 3.3 V (RESET, PMIC I2C), U7 stock 4, 26 MHz crystal +-30 ppm, AXP313A power-on defaults, bring-up access |
| SCH1 | schematic | apply all of it at once | branch fab/schematic in `/media/NG/tau-fab/sch` | - | **applied**: ERC 0; firmware rebuilt with full DRAM training, pin check and 21/21 mutations pass; `sync_board.py` tested on a copy (parity 0). Board not synced |

## Schematic change set
Applied on branch fab/schematic. List and reasons: [electrical/CHANGES.md](fab/electrical/CHANGES.md); DRAM rail decision: [electrical/DCDC3.md](fab/electrical/DCDC3.md).
- Next: run `tools/rescope/sync_board.py` on the winning layout, then place the new parts. Layout checks that still name EPHY, LINEOUT, TV_OUT, ED16, ED18, RS2 or J1.13/.20/.22/.23 need those entries removed (`tools/rescope/control_paths.py`, `tools/test_*_6l.py`, `tools/check_pinmaps.py`, `tools/power_screen.py`).
- USB0 on TYPEC1 stays device + power input; USB1 on TYPEC2 is the host port.
- Firmware should cap the CPU (OPP/thermal trips): unthrottled full load models at ~130 C.

## Open facts
- H616 HDMI: not in mainline Linux 7.4 or U-Boot; Armbian and LibreELEC carry patches for current kernels (read, not built).
- AP6212 stock 698, ANT1 43, U7 replaced by C2836598. Re-check on the order date.
- Stackup decision: JLC06161H-1080A, subject to price and the min-via question on the quote page.
- Firmware must train (TPR10 0xf83438) instead of using Chameleon's fixed delays; design clock 648 MHz (DDR3-1296).
- Prefer copper fixes over the 7 draft DDR waivers (spacing 5, via count 2).
