# Tau Zero pre-fab checklist: standard 6L re-scope · 19 December 2026
Updated 28 December 2026 for [BRIEF.md](../BRIEF.md): every item now says how it is proven, by whom, and its state today. Best board and live status: [STATE.md](../STATE.md). Limit changes: [WAIVERS.md](../WAIVERS.md). The board file in this repository (84fc3205) is an older layout. Evidence below that names an older board must be re-run on the release commit. Fabrication hold.


Replaces the HDI-specific items of [the v253 register](../compact-radio/CHECKLIST.md).
"Carry" means the earlier evidence is reusable but must be re-run on the new board.
Fabrication hold stays until every item in R1–R8 passes and you authorize R9.

Legend: [x] done · [~] partial or carried evidence · [ ] open · (H) needs a human or supplier

Under each item: **proven** = the named proof exists and holds for the present schematic; **waiting for the layout** = it can only be closed on the final board; **missing** = work that is not done and does not need the final board to start.
Run the commands from the repository root with the Python of rea-hardware and `PYTHONPATH=<rea-hardware>/src:tools`, KiCad 10 and `kicad-cli`. BOARD is `hardware/tau-zero-rpi-clone.kicad_pcb`. Commands without a board argument use that file. Nothing has been measured on hardware.

## R0 Decision and scope
- [x] R0.01 Study open H616 designs (Kononenko 4L, Bogdan 8L, tatakimon 6L, Yuzuki 6L) — [PLAN](PLAN.md)
  - Proof: [PLAN.md](PLAN.md) | Who: any agent | Today: **proven**
- [x] R0.02 (H) Direction approved 19 Dec 2026: **option B, H616 + DDR3L x16**, standard JLC 6L (no A/B spike)
  - Proof: [PLAN.md](PLAN.md) | Who: owner | Today: **proven**
- [x] R0.03 (H) 512 MB–1 GB accepted
  - Proof: [BRIEF.md](../BRIEF.md), hard constraint 4 | Who: owner | Today: **proven**
- [x] R0.04 (H) Bottom-side decoupling allowed if needed; thickness left to us → **1.0 mm** (JLC's published stack JLC06101H-1080B, since 29 Dec for the short barrels of DRAM byte 0; it was 1.6 mm). Accepted by the owner on 30 Dec, bending included
  - Proof: [BRIEF.md](../BRIEF.md), hard constraint 2 | Who: owner | Today: **waiting for the layout** (0.9754 mm by JLC's page, tolerance ±10 % of 1.0 mm. The owner's three conditions: README done, spacer R6.16, every file at 1.0 mm R8.17)
- [x] R0.05 v254 AD5 banked: commit ee81f5e on `engineering/ports254`, tag `hdi-final` (not for release)
  - Proof: `git show hdi-final` | Who: any agent | Today: **proven**

## R1 Process and rules (REA pipeline)
- [~] R1.01 Stackup JLC06101H-1080B, 1.0 mm, accepted by the owner on 30 Dec. [JLC06161H-3313](process-v332/process_after.json) was the first one. Order-specific acceptance remains at R8.
  - Proof: `grep material hardware/tau-zero-rpi-clone.kicad_pcb`; [quote page](../fab/jlc-check-2026-12-28/README.md) | Who: any agent | Today: **waiting for the layout** (the stackup is now **JLC06101H-1080B**, published at https://jlcpcb.com/impedance with thickness 1.0 mm, read 29 Dec. The quote page of 28 Dec was for 1.6 mm. The script set_stackup.py writes it into a 1080A board)
- [x] R1.02 [REA jlc-6l-std](https://github.com/CopperPilot/rea-hardware/pull/195) active, POFV through-only, no array bores on lands.
  - Proof: `rea/spec.yaml`, profile jlc-6l-std | Who: any agent | Today: **proven**
- [~] R1.03 [Minimum track, drill and annular ring checked](process-v332/process_after.json). [Zero nominal drill-to-track gaps below 0.200 mm](pwm1-v384/drill-gap.json). [159 gaps below 0.201 mm](pwm1-v384/sensitivity-drill.json). Reconcile registration, spacing and mask rules with live findings.
  - Proof: `tools/rescope/process_checks.py`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout**
- [ ] R1.04 Net classes: DDR 50 Ω SE / 100 Ω diff (or the stack's achievable values), USB 90 Ω, HDMI 100 Ω
  - Proof: net classes in `hardware/*.kicad_pro`, then `tools/rescope/impedance_table.py BOARD OUT` | Who: any agent | Today: **waiting for the layout** (widths for 1080A are in [stackup](../fab/stackup/REPORT.md))
- [~] R1.05 (H) 0.15 mm drill / 0.30 mm via (0.075 mm ring): JLC's quote page on board 84fc3205 offers "Min via hole size/diameter 0.15mm/(0.25/0.3mm)" for this 6L 1.6 mm board (+$33.57, forced Kelvin test $16.67 and TG155; 5 bare PCBs $85.70, 7–8 days). [Evidence](jlc-drill/README.md#26-dec-jlcs-quote-page-on-board-84fc3205-quote-only-nothing-saved-or-ordered). Outer-layer via-in-pad edge margins still open (172 vias, 90 under 0.10 mm).
  - Proof: [quote page](../fab/jlc-check-2026-12-28/README.md); margins: `tools/rescope/process_checks.py` | Who: any agent | Today: **waiting for the layout** (the option itself is proven, the pad margins are not)
- [x] R1.06 [Process profile](https://github.com/CopperPilot/rea-hardware/pull/195), [bore reserve](https://github.com/CopperPilot/rea-hardware/pull/196), [saved DDR fill](https://github.com/CopperPilot/rea-hardware/pull/197). Each has version, experiment and regression tests.
  - Proof: the three linked PRs and their tests | Who: any agent | Today: **proven**
- [ ] R1.07 Impedance table for JLC in the Gerber zip, one row per controlled line, every row inside its tolerance.
  - Proof: `tools/rescope/impedance_table.py BOARD OUT --zip ZIP` | Who: any agent | Today: **waiting for the layout** (JLC has not confirmed the format)
- [ ] R1.08 JLC same-net spacing: at least 0.25 mm between two runs of one net.
  - Proof: `tools/rescope/same_net.py BOARD`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout**

## R2 Feasibility spike (A and B)
- [x] R2.01 Spike dropped: B chosen directly
  - Proof: [PLAN.md](PLAN.md) | Who: any agent | Today: **proven**
- [x] R2.02 Option A not pursued
  - Proof: [PLAN.md](PLAN.md) | Who: any agent | Today: **proven**
- [x] R2.03 Fitted: Samsung K4B4G1646E-BYMA 512 MB (C2940213, 1,877 in stock, $13.53). Unqualified 1 GB candidate: Micron MT41K512M16VRP-107 IT:P (C2831669, 243, $57.42). M7 is NC on Samsung. The external address trace is reserved.
  - Proof: LCSC code of UD1 in the netlist; Samsung K4B4G1646E Rev 1.1 table 1: 256M x 16 = 512 MB | Who: any agent | Today: **proven** (stock is R3.04)
- [ ] R2.04 Record the metrics: opens, DRC, DDR match, vias per DDR net, impedance, decoupling distance, bottom count, JLC online price
  - Proof: scorecard in [STATE.md](../STATE.md), repeated on the final board | Who: any agent | Today: **waiting for the layout**
- [x] R2.05 Decision recorded in PLAN.md
  - Proof: [PLAN.md](PLAN.md) | Who: any agent | Today: **proven**

## R3 Schematic and parts (carry 02.x)
- [x] R3.00 Radio: the CYW43438 WLBGA-63 (0.4 mm pitch) cannot be fanned out without HDI (`rea-hw escape`: no 0.3/0.15 via fits; JLC POFV needs ≥0.35 mm pads). Replaced by AMPAK AP6212 (BCM43438, same Broadcom family and brcmfmac driver; C2798300, 744 in stock, $4.95), as on Banana Pi M2 Zero / Orange Pi Zero Plus2. `wifi_ap6212.kicad_sch` from the AMPAK spec rev 1.1 + AP6XXX reference: 26 MHz 16 pF ±10 ppm crystal (C70573), 2× 22 pF, 22R, 4.7 µH buck (C2849424), 22 µF + 100 nF on VBAT/VDDIO, BT_RST_N pull-down. 26 CYW parts removed. Antenna, LPO oscillator and pull-ups kept
  - Proof: `hardware/wifi_ap6212.kicad_sch`; [pin audit](parts-v310/README.md) | Who: any agent | Today: **proven**
- [~] R3.01 Freeze the interface list (USB-C ×2, mini-HDMI, FPC-24, 40-pin, microSD, Wi-Fi, antenna)
  - Proof: J1 and DP40 in the netlist against [README](../../README.md) and `firmware/BRINGUP.md` | Who: any agent | Today: **waiting for the layout** (Ethernet, audio and composite video are dropped. The header and J1 swap of fab/pinswap is in the schematic, layout D uses it)
- [x] R3.02 `ddr3_memory.kicad_sch` generated by `tools/rescope/gen_ddr3_sheet.py`. H616 DDR3 command/address remap from two working boards (Kononenko H616_DDR3 and the commercial YuzukiChameleon agree ball for ball), `tools/rescope/ddr3_map.py`. VREF 1k/1k, ZQ 240R, CK 100R, RESET 10k pull-down, 13 decoupling caps
  - Proof: `firmware/check_pins.py`, DDR3 section | Who: any agent | Today: **proven** (run on 28 Dec on this schematic: no DDR error)
- [~] R3.03 [427 shared pins and 124 of 198 registered land checks including 98 on the rear](hdmi-v308/README.md).
  - [Independent Samsung and AMPAK audit](parts-v310/README.md) matched another 143 functions. [ST protection audit](usb-v315/parts.json) checks another twelve pins and lands. [Five Nexperia diodes](cc-v317/parts.json) bring land coverage to 133/198. [CC signal and ground paths](cc-v317/contact.json) pass the engineering budget. [U7 adds 12 checked pins and a TI land pattern](power-v320/parts.json). [U3, L2, U4 and U5 add 19 checks](switches-v321/parts.json). [CP26 adds two polarity checks and a corrected land pattern](bulk-v326/README.md). [HRO ports add 32 pins and four locating holes](typec-v327/README.md). [D17 adds two pins and a corrected footprint](cec-v334/README.md). [Three Murata inductors add six pins and corrected pads](pmic-v335/README.md). [DM3AT, red and green LEDs add 18 pins and a no-copper check](socket-v336/README.md). [Six TECH PUBLIC protection arrays](arrays-v338/README.md) add 60 pin and land checks. Registered land coverage reaches 151/199. Full assembly review open.
  - Proof: parts audit, see R3.06 | Who: any agent | Today: **missing** (needs R3.06, then a repeat of `tools/check_pinmaps.py` on the final board)
- [ ] R3.04 Every BOM line is an LCSC part with JLC assembly stock for 5 + attrition. [JLC 69/69 with catalog allowance, LCSC retail 66/69](catalog-v349/README.md).
  - Proof: `tools/rescope/availability.py BOM.csv`, saved with its date | Who: agent with the approved JLC login | Today: **missing** (the last full table is from 23 Dec and an older BOM. The BOM can be exported from the schematic now, repeat on the order date)
- [ ] R3.06 Every symbol, footprint and pin checked against its datasheet, all parts (extends R3.03 to 100 %)
  - Proof: audit table, one row per part, with source and page; `tools/check_pinmaps.py` | Who: any agent | Today: **missing** (an audit of 28 Dec exists outside the repository. Still without a primary source: pin tables of HDMI1 and DP40, contact side of J1, lands of ANT1, LW1 and the passives)
- [x] R3.07 Dropped optional features (Ethernet, line audio, composite video if dropped) removed from the schematic, not left open
  - Proof: netlist export: no net or part of the three features; `kicad-cli sch erc` | Who: any agent | Today: **proven** (repeated on 28 Dec: ED16, ED18, RS2 and their nets are gone, ERC 0)
- [~] R3.05 [ERC and parity clean on db985286](pwm1-v384/checks.json). Repeat on the release board.
  - Proof: `tools/check_kicad.py` | Who: any agent | Today: **waiting for the layout** (ERC is 0 on this schematic (28 Dec). Parity needs the final board)

## R4 Power (carry 03.x)
- [~] R4.01 [29 power contacts, 24 routes and three switch placement screens pass](pmic-v335/local_screen_after.json). Check loaded behavior and effective capacitance.
  - Proof: `tools/rescope/local_power.py` and the section local_power of `rea/critical.json`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout**
- [~] R4.02 Rail renamed `+1V35_VCC_DRAM`. [AXP313A datasheet: DCDC3 0.5–1.84 V, power-on default is customer OTP and not published](boot-v385/README.md). SPL sets DCDC3 before DRAM init; AXP313 Kconfig default is 1100 mV, so the defconfig sets 1500 (first boot, the DRAM is also 1.5 V rated) then 1360. Measure the rail before loading SPL at bring-up.
  - Proof: voltage set by SPL: `firmware/check_pins.py`; power-on default: X-Powers data or a measured part; [DCDC3.md](../fab/electrical/DCDC3.md) | Who: any agent; supplier contact or measurement: owner | Today: **proven, measurement moved to R9.03** (the setting is checked in the built firmware. X-Powers does not publish the power-on default. The owner accepts that finding out could cost one board)
- [ ] R4.03 [Lower 3.3 V path restored](plane-v324/README.md). [Antenna window increases 500 mA loss from 21.160 to 36.791 mV](antenna-v325/rail_after.json). [VCC_PG now supplied, 30 decoupling findings](enable-v312/README.md). Earlier [19 of 19 +5V pads reachable and 37 decoupling findings](feeds-v288/README.md). [CPU and SYS drop reduced under 1 A sensitivity loads](pmic-v335/README.md). [Socket bypass reduces decoupling findings from 33 to 32](socket-v336/README.md). [Forward drop on six rails](vias-v337/README.md). Verify decoupling within one via of each U1/UD1 rail ball and DC drop per rail. [1.8 V reaches 11 of 11, SYS loss increased at 1 A](rail-v294/README.md).
  - Proof: sections decoupling and dc_drop of `board.critical`, in `tools/check_design.py`; `tools/rescope/supply_crossing.py` | Who: any agent | Today: **waiting for the layout**
  - By eye on the final layout, no tool checks it: the sense track of U10 (U10.2) runs alone and joins +1V8_AVCC at C57, not at U10.1. dc_drop then measures H17, D18 and H20 from that joint, 2 mV each. `control_paths.py` holds C57 to 3 mm from H17 and from D18.
- [ ] R4.04 Startup and fault simulation. [DC sensitivities](pwm1-v384/rails_after.json) exclude startup and fault behavior.
  - Proof: [STARTUP.md](../fab/electrical/STARTUP.md), `tools/rescope/startup_sim.py` | Who: any agent | Today: **missing: second reading** (suspended 2 Jan, recalculation with U6's real behaviour, WAIVERS.md row 38. Before that calculated on `h15f`, md5 1980e4c3, with its copper: the start passes in 3840 corners of the assumed efficiencies, times and U8 current, lowest +5V 4.00 V against 3.94 V; the model is not exact to 0.1 V, BRINGUP 11.18 measures it. Full load needs 77 % efficiency of PMIC and U3, and how the PMIC restarts after an undervoltage is not published: the owner moved both to R9.12 and R9.17 on 29 Dec. [What is missing](../fab/electrical/STARTUP.md#what-is-missing-for-r404-before-the-order))
- [ ] R4.05 Pass/fail table: rail current against regulator rating, with sources
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 1; `tools/power_screen.py` | Who: any agent | Today: **waiting for the layout** (SYS current, heat of U2 and U8, input current and +5V moved to R9.04 and R9.12, LW1 to R9.09. The owner accepted on 29 Dec that J1 cannot supply two USB devices at 0.5 A, README says so. Left: the rows of section 1d that hold only on the final copper: AVCC, VCC_TV and +5V)
- [ ] R4.06 Pass/fail table: USB-C CC, input current limit, ESD, back-feed between the two ports and the header 5 V
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 3; `tools/rescope/load_floors.py` | Who: owner | Today: **nothing left before the order; one row accepted by the owner, not proven (30 Dec, second set, point A, Q11)**: how fast the input of U6 falls when a live cable is plugged in, R9.31. Calculated on 30 Dec: inside the limit from about 0.09 Ohm in the loop of charger and cable, over it below. README tells the user how to plug in. Every other row of section 3 is PASS, accepted by the owner, in R9, or a stated ban. The two bans: 5 V fed into J1 or the header, and a short of the USB-C plug or cable at TYPEC1 under power. Both are in README. (29 Dec: the resistance of TYPEC2 VBUS moved to R9.05, the surge row is closed. The owner accepted rows 6 and 18: the hot-plug dip at most 2.8 V and 30 us, and no over-current report to Linux. Both are stated in README)
- [ ] R4.07 Decoupling per rail against the H616/DDR3L/AP6212/AXP313A guidance
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 2b; section mlcc of `rea/critical.json`; `tools/rescope/bulk_place.py` (bulk capacitance at the SoC) | Who: any agent | Today: **waiting for the layout** (distances. VDD_SYS has 67.1 uF nominal at the SoC since C54 is 47 uF, 29 Dec, [TABLES.md](../fab/electrical/TABLES.md) section 2d)
- [ ] R4.08 Pass/fail table for power sequencing of H616, DDR3L and AP6212, with sources (brief: "power sequencing and decoupling").
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 2a | Who: any agent | Today: **nothing left before the order; several rows moved to R9 or accepted by the owner, not proven** (order, reset delay and AVCC moved to R9.03 and R9.11, VCC_IO with VCC_PLL to R9.03 and automatic power-on to R9.19 by the owner on 29 Dec. The LPO wait is 3 s in the firmware. "AVCC off while the PMIC is off" moved to R9.20 and "DDR3L start" to R9.25 by the owner on 30 Dec. Every open row names its R9 step. "RESET of the SoC against +1V35" (R9.27) and the start of the 24 MHz clock (README) are accepted by the owner, not proven (30 Dec, second set, points A, Q7 and C, Q9a). The gate stays red for every step that waits for a board)
- [ ] R4.09 5 V copper: +5V at every plug voltage (waiver 10), and 0.52 A at J1 and the header.
  - Proof: `tools/rescope/rail_case.py BOARD`, `tools/rescope/j1_case.py BOARD`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout**
- [ ] R4.10 No open blocker, FAIL or UNKNOWN without a decision in any electrical table (brief: "no open blocker").
  - Proof: [TABLES.md](../fab/electrical/TABLES.md), every row | Who: any agent; accepting a remaining UNKNOWN: owner | Today: **missing** (section 8 of the tables: 16 rows moved to R9 by the owner, the last two on 30 Dec, rows 7 and 14 closed, rows 6, 13 and 18 accepted by the owner on 29 Dec. Left: the layout rows 1, 5 and 12, the temperature table and the narrow power copper (5d, 5e) on the final copper, the final copper in the start-up model, the dip of row 6 (up to 0.15 ms, accepted were 30 us), the other rows that are with the owner, in section 9 VCC_IO and the memory margins on the release board, and the conditions of 1 Jan 2027: no figure worse than in the letter, USB0 and USB1 inside 800 ps. "RESET of the SoC against +1V35", the keep-out of the AP6212, memory timing, USB, HDMI and AVCC are accepted by the owner, not proven, 30 Dec, second set; the supply steps, hold of SD card and radio, SD D0, D1, SDIO D2, the GND vias of the memory, 720p60 and TYPEC2, 1 Jan. The old numbers were question 5b and 13)
- [ ] R4.11 U8 capacitors C45 and C46: copper at least 0.8 mm wide to U8, ground vias at U8 pin 8 and at both capacitors (condition of waivers 19 and 20).
  - Proof: `tools/rescope/u8_capacitors.py`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout** (passes on the unrouted boards M `n6q` and D `base_d10`)
- [ ] R4.12 Every switching converter (found in the netlist) has the maker's least output capacitance at its inductor and input capacitance at its chip: within 3 mm through copper (our own choice), each with a GND via.
  - Proof: `tools/rescope/converter_caps.py`, in `tools/check_design.py`; [TABLES.md](../fab/electrical/TABLES.md) section 2b | Who: any agent | Today: **waiting for the layout** (D `h9` fails at LP2, LP3, L2 and at the radio's supply pin UW1.9)
- [ ] R4.13 Every supply ball of the DRAM and every VCC-DRAM ball of the SoC has a capacitor of 0.1 uF or more within 4 mm, with a GND via (our own choice; Micron TN-41-13 p8 and 9: one in each quarter of the ball grid).
  - Proof: `tools/rescope/dram_caps.py`, in `tools/check_design.py`; [TABLES.md](../fab/electrical/TABLES.md) section 2b | Who: any agent | Today: **waiting for the layout** (D `h9` and `h10`: five balls at 4.9 to 6.4 mm)

## R5 Boot and sequencing (carry 04.x)
- [~] R5.01 [152 contacts including PWM1, audio, video, the status LED, PI0, PI16, PI1, HSCL, PI3, PWM4, Bluetooth RX, CTS and all six SDIO lines](pwm1-v384/controls_after.json) pass. [SD clock at 34.772 mm](pwm1-v384/group_after.json), worst clock offset 113.103 ps. Reset timing, oscillator and startup verification open.
  - Proof: `tools/rescope/control_paths.py`, in `tools/check_design.py` | Who: any agent | Today: **waiting for the layout** (every branch has a requirement in [BRANCHES.md](../fab/electrical/BRANCHES.md) since 29 Dec instead of a length of the old layout. The changed limits are drafts until reviewed)
- [~] R5.02 [Mainline `SUNXI_DRAM_H616_DDR3_1333`, Chameleon (H618 + AXP313A + DDR3) reference, draft defconfig](boot-v385/README.md). Device tree and DRAM tuning at bring-up.
  - Proof: `firmware/u-boot/configs/tau-zero_defconfig`, checked by `firmware/check_pins.py` | Who: any agent | Today: **proven** (as source and in the built SPL: 480 MHz with CL8/CWL6, full training. On hardware: R9.02)
- [ ] R5.03 Wi-Fi LPO before enable, FEL and recovery. [Fitted Y3 totals ±43 ppm against AP6212 ±30 ppm; Epson TG-3541CE (C1987384) ≈ ±10.4 ppm chosen, WL_REG_ON/BT_REG_ON held low ≥ 1 s (3 s worst case) for its start-up](boot-v385/README.md). [Fitted on board c16de468 with CW27 100 nF; pin audit, DRC/ERC/parity 0](lpo-tcxo/README.md). [23 control connections including WL_REG_ON pass](enable-v312/cap2-radio.json).
  - Proof: `tools/test_startup.py`; `firmware/boot/boot.cmd` waits 3 s; `firmware/BRINGUP.md` section 3 | Who: any agent | Today: **waiting for the layout** (the calculation and the firmware wait exist, the clock copper does not)
- [ ] R5.04 Clocks, reset and boot straps table with sources
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 4 | Who: any agent | Today: **proven, measurements moved to R9.06 and R9.07** (every row passes except the load capacitors of both crystals and the ageing of the 26 MHz crystal. The owner accepts that shortfall. `tools/test_first_board_6l.py` holds the table to this)
- [ ] R5.05 Boot image builds from committed source (DRAM, PMIC, pin map, device tree, Wi-Fi/BT); pin check script passes against the netlist
  - Proof: `firmware/build.sh`, exit 0, then `firmware/tests/test_check_pins.sh` | Who: any agent | Today: **proven for the present sources, to repeat on the release commit** ([build record](../../firmware/logs/BUILD-RECORD.md): commit 6de7364 built twice from fresh clones on 28 Dec, exit 0, all files identical. No source of the image has changed since. Pin check: 127 passed, 0 failed)
- [ ] R5.06 Bring-up access: UART console, FEL over USB, reset, rail test points; written bring-up procedure
  - Proof: `firmware/BRINGUP.md`; `tools/rescope/test_pads.py BOARD`; TP1-TP16, SW1, SW2 in the netlist | Who: any agent | Today: **waiting for the layout** (access and procedure exist. Pad positions wait for the layout)
- [ ] R5.07 Working HDMI, both USB ports, SD, FPC and radio need an operating system (brief, hard constraint 4). A kernel with H616 display patches builds with this device tree, and the radio firmware files are named with their source.
  - Proof: `firmware/build.sh`, `firmware/linux/patches/series`, `firmware/radio/files.txt` | Who: any agent | Today: **kernel and files proven, function not** ([build record](../../firmware/logs/BUILD-RECORD.md): Linux v7.4 with 17 H616 display patches is in the image with this device tree. The radio files are listed with source and hash in `firmware/radio/files.txt`. Nothing has run on this board: R9.02)

## R6 Layout and signal integrity
- [ ] R6.01 Placement matches the Pi Zero / Orange Pi Zero connector positions. [I²C2 reaches DP40.27/28](gpio-v322/header.json).
  - Proof: connector positions of the final board against the Pi Zero drawing, see R6.13 | Who: any agent | Today: **waiting for the layout**
- [ ] R6.02 [Saved and refilled](flex-v387/checks.json) 26 opens, zero warnings and zero other rule errors. Require zero of each.
  - Proof: `tools/check_kicad.py` | Who: any agent | Today: **waiting for the layout**
- [~] R6.03 [DDR](pwm1-v384/ddr_after.json) longest projected gap 0.551 mm, zero runs above one DRAM pitch. Clock skew 0.192 ps. All 25 CA reservations inside the board flight screen. 74 errors remain including impedance, spacing and return-path screens.
  - Proof: `tools/rescope/ddr_limits.py`; `tools/rescope/data_vias.py` (byte 0 at a via difference of 0, count of every line); `tools/rescope/vref_space.py` (4 widths round DDR_VREF); `tools/rescope/command_space.py` (2 widths beside the command lines); gate `board.ddr` | Who: any agent | Today: **waiting for the layout**
- [~] R6.04 [USB0 and USB1 pass both orientations](pwm1-v384/compare_after.json). USB2 fails skew and branch limits. [USB3 reaches ED15](pwm1-v384/usb_after.json). Both controller pins are open.
  - Proof: `tools/rescope/usb.py`, `tools/test_usb_6l.py`; gate `board.high_speed` | Who: any agent | Today: **waiting for the layout**
- [~] R6.05 [Eight HDMI connector-to-clamp legs joined](hdmi-v308/hdmi.svg). U1 to clamp routing and full channel checks open. [Routing alone cannot close it](hdmi-v384/README.md): the U1 corner (TYPEC2, RF_LINE) and the clamp GND via row seal both ends; option A tested the same day: the fan-out and clamp vias work and each pair routes alone, but HDMI lane order reverses over the only channel, so the pairs need an S path through DDR CA/SD copper. That makes it about as big as B (re-place U1/DDR): owner decision. [Placement study](hdmi-v384/README.md#placement-study-smallest-change-that-makes-hdmi-planar-24-dec-2026): moving UD1 2.4 mm south (B-lite) opens a corridor where the lane order is kept. [B-lite trial](b-lite-v385/README.md): DRAM 2 mm south reroutes DDR 49/49 at 0 errors; HDMI reaches 3 of 4 pairs in lane order without DDR; the U1 ball escape is the limit.
  - Proof: `tools/check_hdmi_lands.py hardware`; gate `board.high_speed` | Who: any agent | Today: **waiting for the layout**
- [ ] R6.06 Impedance check of every controlled section against the saved JLC stack. [First feed sensitivity study](rf-v328/README.md).
  - Proof: `tools/rescope/impedance_table.py BOARD OUT`, exit 0 | Who: any agent | Today: **waiting for the layout**
- [~] R6.07 [Six-layer window clear, UW1.2 to R10.1 routed on front copper](rf-v328/aperture.json). Measure return loss and interference.
  - Proof: `tools/rescope/antenna.py` | Who: any agent; return loss: owner | Today: **waiting for the layout**
- [ ] R6.08 REA board.prototype and board.critical pass (automatic checks)
  - Proof: `tools/check_design.py --prototype` and `tools/check_design.py` | Who: any agent | Today: **waiting for the layout**
- [x] R6.09 [Separate left audio and composite video](audio-v377/README.md). Verify the custom ED18.1 video path and loading.
  - Proof: netlist export | Who: any agent | Today: **proven** (closed by removal: audio, composite video and ED18 are no longer in the schematic (R3.07))
- [ ] R6.10 0 unconnected, DRC 0 errors and no unexplained warnings after save and refill, parity 0, from a clean checkout with committed copper
  - Proof: `git clone`, then `tools/check_kicad.py` | Who: any agent | Today: **waiting for the layout**
- [ ] R6.11 DDR, HDMI, USB and reference-plane gates pass on one board; design DRAM clock stated, timing including package delays holds at it
  - Proof: `tools/rescope/ddr_limits.py`, `tools/check_design.py`; timing budget in [ddr-limits](../fab/ddr-limits/REPORT.md) | Who: any agent | Today: **waiting for the layout** (design clock 480 MHz. The budget uses a sibling Samsung part and has no H616 package delays: both can be worked on now)
- [ ] R6.12 3D check: heights both sides, connector overhang and plug clearance, SD insertion, FPC latch, Pi Zero positions, case fit statement
  - Proof: `tools/mechanical_check.py`, table in [mechanical.md](../fab/mechanical.md) | Who: any agent | Today: **waiting for the layout** (on the unrouted boards of 28 Dec: USB ports 12.19 mm apart, parts under screw heads at H2 on layout M and at H3 and H4 on layout D, some parts without a model on the board)
- [ ] R6.13 Hard constraints: outline 65 x 30 mm, 6 layers, through vias only, header and holes not moved, other connectors moved by at most 3 mm along their edge. List every move against the Pi Zero drawing.
  - Proof: `tools/hard_constraints.py`, table in [hard-constraints.md](../fab/hard-constraints.md) | Who: any agent | Today: **waiting for the layout** (on the unrouted boards of 28 Dec only the hole diameter fails, 3.0 mm)
- [ ] R6.14 Part gaps meet JLCPCB's table on both faces.
  - Proof: `tools/rescope/assembly.py BOARD` | Who: any agent | Today: **waiting for the layout**
- [ ] R6.15 Marks on the silkscreen: polarity of D17 and CP26, and "1 +5V", "24 GND", "NOT ORANGE PI" at J1.
  - Proof: `tools/test_orientation_6l.py`, `tools/rescope/j1_marks.py BOARD`; picture of the final board | Who: any agent | Today: **waiting for the layout**
- [ ] R6.16 (H) Spacer under the header, position and size on the release board: 16 x 6 mm, the middle of the header row, from the board edge inwards. No part inside. README gives the same size.
  - Proof: distances of the neighbours on the back, [TABLES.md](../fab/electrical/TABLES.md#10-bending-of-the-10-mm-board) section 10; `tools/rescope/spacer.py BOARD` | Who: any agent | Today: **measured on the release board `h15f`** (md5 1980e4c3, 1 Jan), x 24.50 to 40.50, y 24.00 to 30.00 mm, `spacer.py` PASS, owner's condition of 30 Dec: nothing inside. Nearest on the back RC3 0.70, R19 0.81, RS4 1.12, RC5 1.19, CD1 1.24 and CD10 2.03 mm. To be read by a second person

## R7 Thermal and RF (carry 06.x)
- [~] R7.01 [Still-air estimate](thermal-v385/README.md): θBA ≈ 19 °C/W. At 25 °C ambient, SoC Tj is 43 °C idle, 68 °C typical and 112 °C at 3.5 W full load, so sustained full load relies on mainline throttling (60/70 °C trips) or a heatsink on U1. Power and θJB are assumptions; measure at bring-up.
  - Proof: [estimate](thermal-v385/README.md); `rea/`, see R7.04 | Who: any agent | Today: **calculated on the release board, to be read by a second person** (**calculated, not measured.** Closes only under the owner's decision of 28 Dec, point 3, when three things hold; conditions above the limit are named there, not solved. Firmware limits in the built image: done, `firmware/tests/check_built_limits.py`. Heatsink advice and the conditions over a limit in [README](../../README.md#heat): done, with the table of `h15f`. Table for the final copper: **calculated on the release board `h15f`** (md5 1980e4c3, 1 Jan), to be repeated only if that board changes, [TABLES.md](../fab/electrical/TABLES.md) section 5d. The estimate named here is outdated. The measurement is R9.08)
- [~] R7.02 [Uniform feed sweep](rf-v328/sensitivity.json) spans 44.21–58.79 Ω. Check the launch, matching and sensitivity under load.
  - Proof: `tools/rescope/rf_sensitivity.py` | Who: any agent; measurement: owner | Today: **waiting for the layout** (return loss is measured in R9.10)
- [ ] R7.03 Antenna keep-out per the antenna and AP6212 datasheets
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 6; `tools/rescope/antenna.py` | Who: any agent | Today: **waiting for the layout** (the requirements are listed. AMPAK publishes no keep-out for the module itself: accepted by the owner, not proven (30 Dec, second set, point A, Q6), R9.28)
- [ ] R7.04 Pass/fail table: SoC and DRAM temperature at full load, at the 1008 MHz cap, with sources.
  - Proof: [TABLES.md](../fab/electrical/TABLES.md) section 5 | Who: any agent | Today: **calculated on the release board, to be read by a second person** (**calculated, not measured.** Closes only under the owner's decision of 28 Dec, point 3, as R7.01. The table on our copper is section 5d, calculated on the release board `h15f`: with everything in use the SoC, the memory, the PMIC, U3, the radio and the X5R capacitors are above the limit without a heatsink; with four busy cores, radio and HDMI, held at 1008 MHz, in 40 C air the SoC is at 104 C (98 to 113) of 105, the hot end above the limit. The measurement is R9.08)

## R8 Factory DFM, assembly and package (carry 07.x/08.x)
- [~] R8.01 [JLCDFM](flex-v387/factory.json) cbfc9b15, 593 dangers and 950 warnings across 33 completed rows (db985286: 585/919; the difference is trace width on the new LRADC copper, partly widened by REA v383). Earlier site detail: [pwm1-v384](pwm1-v384/factory.json).
  - Proof: JLCDFM report, `rea-hw check-jlcdfm REPORT` | Who: agent with the approved JLC login | Today: **waiting for the layout**
- [~] R8.02 [696 through vias on one span](pwm1-v384/local.json). No array bore intersections. [Zero partial bore contacts, 142 distinct contained land contacts](pwm1-v384/bore335_after.json). Four additional pin labels share those same bores. Check tolerances. [55 matched viewer sites and 87 local-only faces](pwm1-v384/via-after.json). Confirm fill, plating and order eligibility.
  - Proof: `tools/rescope/process_checks.py`; order options on the quote page | Who: any agent | Today: **waiting for the layout**
- [~] R8.03 [64 supplier angle matches including 43 rear](pwm1-v384/package.json). Check all 199 in the JLC assembly preview.
  - Proof: `tools/test_fitted_parts_6l.py`; JLC assembly preview | Who: agent with the approved JLC login | Today: **waiting for the layout**
- [~] R8.04 [db985286 engineering package](pwm1-v384/package.json) matched all 15 machine files, BOM and CPL on clean regeneration. Repeat at release.
  - Proof: `tools/review_package.py NEW_DIR` | Who: any agent | Today: **waiting for the layout** (rewritten for this board. Two exports of the unrouted layout M were identical)
- [~] R8.05 [Five-board parts estimate $216.84 fitted, $229.29 with allowance](catalog-v349/README.md). Board and assembly estimates remain open.
  - Proof: `tools/rescope/availability.py`; quote R8.10 | Who: agent with the approved JLC login | Today: **waiting for the layout**
- [ ] R8.06 (H) JLC quote and engineering confirmation
  - Proof: quote and engineering answer from JLC | Who: owner | Today: **waiting for the layout** (DP40 on M's quote of 29 Dec: billed as manual assembly, see [COMMON_ROWS.md](../fab/COMMON_ROWS.md) "SMD parts beside the holes of DP40". Billed is not guaranteed: ask JLCPCB with the order)
- [ ] R8.07 Checklist reviews recorded against the new board fingerprint
  - Proof: `tools/rescope/make_critical.py --approve-checklist NOTE`; `rea/reviews/` | Who: any agent | Today: **waiting for the layout**
- [ ] R8.08 JLCDFM on the release board: nothing outside JLC's published 6-layer capability, every remaining finding explained
  - Proof: JLCDFM report with one explanation per finding | Who: agent with the approved JLC login | Today: **waiting for the layout** ("tht to smd" at DP40 is explained in [COMMON_ROWS.md](../fab/COMMON_ROWS.md), the finding stays)
- [ ] R8.09 Rotation and polarity checked in JLC's assembly preview, screenshots saved
  - Proof: screenshots of the assembly preview in `docs/fab/` | Who: agent with the approved JLC login | Today: **waiting for the layout** (watch HDMI1, J1, D17, CP26, D1 and D2. TF1 as C49260564 has no body in the preview: its row stays red, "accepted by the owner, not seen", [inferred only](../fab/jlc-orientation.md#tf1-with-c49260564-inferred-not-shown-by-jlcpcb), until the picture of R9.01)
- [ ] R8.10 5-board PCB + assembly quote saved in the repo (no cart, no order)
  - Proof: saved quote page in `docs/fab/` | Who: agent with the approved JLC login | Today: **waiting for the layout** (a trial for bare boards only is in [jlc-check](../fab/jlc-check-2026-12-28/README.md))
- [ ] R8.11 fab/ and README describe this board; gerbers, drill, BOM, CPL regenerate identically
  - Proof: two exports with identical checksums, see R8.04; read README against the board | Who: any agent | Today: **waiting for the layout** (README is rewritten, with its layout values marked TBF. Every file in `fab/` is of the old board: list at the end)
- [ ] R8.12 WAIVERS.md complete: every changed limit has source, measured value and bring-up risk
  - Proof: [WAIVERS.md](../WAIVERS.md); `tools/rescope/limits.py` | Who: any agent | Today: **waiting for the layout** (`limits.py` passes. The measured values must be taken again on the final board)
- [ ] R8.13 Fresh sub-agent reruns everything on the release commit and passes every item
  - Proof: report of a fresh agent with only the commit and the brief | Who: agent that did none of the work | Today: **waiting for the layout**
- [ ] R8.14 All of it on one commit: from a clean checkout keep the copper, refill zones, rerun every check, export every fab file again.
  - Proof: `tools/release.py --rea CHECKOUT --out NEW_DIR --firmware-build DIR --firmware --online`, table in NEW_DIR/RELEASE.md. It runs all rows and does not stop at the first failure | Who: any agent | Today: **waiting for the layout**
- [ ] R8.15 The whole test suite passes.
  - Proof: `python -m pytest tools`, 0 failed | Who: any agent | Today: **waiting for the layout** (46 failed, 421 passed on 28 Dec on fab/sch-5v-followup. The failures come from the old board file)
- [ ] R8.16 One pinned rea-hardware version, and check profiles that match it.
  - Proof: version in `tools/check_design.py`; `tools/rescope/make_critical.py --check` | Who: any agent | Today: **pinned to v411, profile matches it** (`make_critical.py --check` exits 0). The pipeline does not enforce the version yet: it is only stated in the file
- [ ] R8.17 (H) Board file, fab files, impedance table, JLC preview and quote all say 1.0 mm and JLC06101H-1080B.
  - Proof: `tools/rescope/board_mm.py --quote PREVIEW.json --quote QUOTE.json`, exit 0. `release.py` runs it with `--files`, before JLCPCB has the files | Who: agent with the approved JLC login | Today: **waiting for the layout** (owner's condition of 30 Dec. Still at 1.6 mm: `hardware/tau-zero-rpi-clone.kicad_pcb`, `fab/` with its Gerbers and QUOTE.md, the quote page of 28 Dec. All are of older boards and are replaced with the release)

## R9 Order and bring-up (carry 09.x)
- [ ] R9.01 (H) Prototype authorization and order. **Condition (owner, 30 Dec, second set, point B):** JLCPCB has confirmed that it holds the 40-pin header away from the radio module while soldering. If JLCPCB says no, the owner decides. **Conditions (owner, 1 Jan, points C, D and F):** JLCPCB accepts in writing the 26 parts nearer than 2.5 mm to the edge; the owner has looked at the microSD socket TF1 in JLCPCB's picture, and at LP1, LP2, LP3, L2 and RE2: their two end caps lie on their two pads; USB0 and USB1 are inside 800 ps on the final board; the owner has read [FOR-OWNER-BEFORE-ORDER.md](../fab/FOR-OWNER-BEFORE-ORDER.md). **On the day of the order, first read the stock of ANT1, C50311081:** it was 0 and 30 within one hour on 1 Jan 2027. Without stock, do not order this package: the fallback C43716014 fits, but its angle has not been seen. Using it is no edit on the order page: it means a new BOM and CPL, a new package with all its checks, and a new review
  - Proof: written decision, and JLCPCB's answer saved in the repository | Who: the owner, who asks JLCPCB directly | Today: **waiting for the layout** (after R1 to R8. The owner sends JLCPCB texts A and B himself and passes on the answers. Part of the order: "Confirm Parts Placement: Yes" and "Do not confirm automatically", the layer files L1 to L6 chosen by hand, and the owner checks JLCPCB's placement file, above all TF1 and ANT1, before he confirms it. Only if the second choice is missing does JLCPCB confirm by itself after 72 hours: [README](../../README.md#for-the-order-four-routed-edges-10-mm-jlc06101h-1080b-enig), steps 3 and 5)

    Text A, parts near the edge, and text B, as the owner has them, stand in [OWNER-LETTER-3.md](../fab/OWNER-LETTER-3.md). If a figure in them changes on the final board, the owner is told (`tools/rescope/owner_bounds.py`).

    Text B for JLCPCB, ready to send (gap read on the release board h15f: 0.14 mm with both bodies at their drawn size, 0.04 mm with both at their largest):

    > We plan to order an assembled board. A 2x20-pin through-hole header, 2.54 mm pitch, stands on the top side next to a radio module that is soldered flat on the same side. The gap between the two bodies is only 0.14 mm in our design. Will you solder the header after reflow, seated flat, and hold it away from the module, towards the nearest board edge, until the solder is solid, so that the two do not touch? Please answer yes or no.

- [ ] R9.02 (H) Bring-up: rails, FEL, DRAM training, boot, HDMI, USB, Wi-Fi, stress test
  - Proof: `firmware/BRINGUP.md`, results written down | Who: owner | Today: **waiting for the layout** (needs boards)

Moved here by owner decision 4 of 28 Dec. These do not block R1 to R8. Each links to its step with method, instrument and limit.

- [ ] R9.03 (H) PMIC factory voltages and start order: +1V35 0.80 to 1.45 V, VDD_SYS 0.81 to 0.99 V, VDD_CPU 0.81 to 1.10 V, VDD_SYS at least 8 ms after +1V8. VCC_IO and +1V8 (VCC_PLL): starts at most 64 ms apart, neither over 0.40 V before its own start, 20 of 20 starts boot. These three are our own limits.
  - Proof: [BRINGUP.md 11.2](../../firmware/BRINGUP.md#112-pmic-factory-voltages-and-start-order), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 2, and section 8 row 19, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.04 (H) SYS current with the GPU off: at most 1.35 A.
  - Proof: [BRINGUP.md 11.3](../../firmware/BRINGUP.md#113-sys-current-with-the-gpu-off), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 3, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.05 (H) TYPEC2 VBUS to GND while off: at least 72.4 kOhm.
  - Proof: [BRINGUP.md 11.4](../../firmware/BRINGUP.md#114-resistance-of-typec2-vbus-to-gnd), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 6a, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.06 (H) 26 MHz crystal: within +/-7 ppm at 25 C.
  - Proof: [BRINGUP.md 11.5](../../firmware/BRINGUP.md#115-26-mhz-crystal-of-the-radio), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 8, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.07 (H) Load capacitors of both crystals: 24 MHz within +/-16 ppm, 26 MHz within +/-7 ppm.
  - Proof: [BRINGUP.md 11.6](../../firmware/BRINGUP.md#116-load-capacitors-of-both-crystals), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 8a, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.08 (H) Temperature at full load, corrected to 40 C air: SoC under 105 C, DRAM case at most 95 C, no shutdown. Slowing down is fine.
  - Proof: [BRINGUP.md 11.7](../../firmware/BRINGUP.md#117-soc-and-dram-temperature), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 9, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.09 (H) Wi-Fi buck with LW1: 1.30 to 1.404 V, ripple at most 20 mV.
  - Proof: [BRINGUP.md 11.8](../../firmware/BRINGUP.md#118-output-of-the-wi-fi-buck-lw1), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 11, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.10 (H) Antenna matching: return loss at least 6.0 dB from 2400 to 2480 MHz. Channel 13 is an accepted shortfall.
  - Proof: [BRINGUP.md 11.9](../../firmware/BRINGUP.md#119-antenna-matching-and-channel-13), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 12, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.11 (H) RESET at least 8 ms after the last rail, AVCC before VDD_SYS.
  - Proof: [BRINGUP.md 11.10](../../firmware/BRINGUP.md#1110-reset-delay-and-avcc-order), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 15, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.12 (H) Input current under 2.29 A, +5V at least 4.64, 4.77 and 4.90 V at 4.845, 5.0 and 5.1 V at the plug, U2 case at most 105 C, U8 case at most 120 C. Efficiency: PMIC and U3 together at least 77 % at full load, U3 alone at least 86 % at 0.74 A.
  - Proof: [BRINGUP.md 11.11](../../firmware/BRINGUP.md#1111-input-current-5v-heat-of-u2-and-u8), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 16, and section 8 row 20, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.13 (H) Voltage spikes at U8 pins 10 and 6: -0.3 to 6.0 V (waivers 19 and 20).
  - Proof: [BRINGUP.md 11.1](../../firmware/BRINGUP.md#111-voltage-spikes-at-u8), from owner decision 1, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.14 (H) 3.3 V at DP40.17 and DP40.1 with 0.17 A drawn there: at least 3.135 V.
  - Proof: [BRINGUP.md 11.15](../../firmware/BRINGUP.md#1115-33-v-at-the-header-under-its-whole-budget), reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.15 (H) DDR_VREF under all loads: average 0.490 to 0.510 of +1V35, noise at most 13.5 mV from the average at 1.35 V. Memory test with 0 errors.
  - Proof: [BRINGUP.md 11.14](../../firmware/BRINGUP.md#1114-noise-of-ddr_vref-and-memory-test), for the drafts B1 and V1 to V4 in [COMMON_ROWS.md](../fab/COMMON_ROWS.md), reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.16 (H) SDIO without external pull-ups: 12 to 18 kOhm on CMD and D0 to D3, D2 at least 2.31 V when WL_REG_ON rises, 10 min of Wi-Fi traffic each way at 40 MHz with 0 errors, CLK, CMD and D0 to D3 at the radio at most 0.5 V over +3V3 and at least -0.5 V.
  - Proof: [BRINGUP.md 11.16](../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups), from [TABLES.md](../fab/electrical/TABLES.md) section 6a, reading written down | Who: owner | Today: **needs the first board**. The peak of D2: accepted by the owner, not proven (1 Jan, point A, Q5), larger series resistors first, Wi-Fi off only if that does not help. No more boards are ordered before this step is good
- [ ] R9.17 (H) PMIC restart: 60 of 60 breaks of the supply and 10 of 10 slow rises, rails and RESET good within 1 s, RESET at least 8 ms after the last rail, +1V35 never over 1.45 V, U-Boot answers within 10 s.
  - Proof: [BRINGUP.md 11.13](../../firmware/BRINGUP.md#1113-restart-after-a-short-loss-of-power), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 21, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.18 (H) After `poweroff` all rails under 0.1 V within 10 s and for 1 minute.
  - Proof: [BRINGUP.md 11.17](../../firmware/BRINGUP.md#1117-rails-after-poweroff), from [TABLES.md](../fab/electrical/TABLES.md) section 2a, reading written down | Who: owner | Today: **needs the first board**
- [ ] R9.19 (H) Automatic power-on: 20 of 20 plug-ins start the board, without touching TP13.
  - Proof: [BRINGUP.md 11.18](../../firmware/BRINGUP.md#1118-start-at-plug-in), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 22, reading written down | Who: owner | Today: **needs the first board**

- [ ] R9.20 (H) AVCC while the PMIC is off, with and without a running display: AVCC at most 100 mV, +1V8 at most 400 mV.
  - Proof: [BRINGUP.md 11.19](../../firmware/BRINGUP.md#1119-avcc-while-the-pmic-is-off), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 23, reading written down. The 100 mV are our own choice | Who: owner | Today: **needs the first board** (moved here by the owner on 30 Dec)
- [ ] R9.25 (H) DDR3L start: +1V35 rises in at most 200 ms, 10 of 10 plug-ins, RESET low for at least 200 us after. Then the memory test with 0 errors.
  - Proof: [BRINGUP.md 11.24](../../firmware/BRINGUP.md#1124-ddr3l-start), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 24, reading written down. The step says what to do if the rise is over the limit and the memory test passes | Who: owner | Today: **needs the first board** (moved here by the owner on 30 Dec)

Accepted by the owner on 30 Dec, second set, points A, B and D: **not proven**, measured here, and they do not block R1 to R8. The table with question, step, limit and source is in [TABLES.md](../fab/electrical/TABLES.md#second-set-of-30-dec-accepted-by-the-owner-not-proven).

- [ ] R9.21 (H) +3V3 rises in at least 0.040 ms, 20 of 20 plug-ins.
  - Proof: [BRINGUP.md 11.20](../../firmware/BRINGUP.md#1120-rise-of-3v3-at-the-radio), from [TABLES.md](../fab/electrical/TABLES.md) section 8, second set of 30 Dec, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q1)
- [ ] R9.22 (H) Jitter of the sleep clock at the radio: under 1 % of the period.
  - Proof: [BRINGUP.md 11.21](../../firmware/BRINGUP.md#1121-jitter-of-the-32768-khz-clock), from [TABLES.md](../fab/electrical/TABLES.md) section 8, second set of 30 Dec, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q2)
- [ ] R9.23 (H) USB at 480 Mbit/s on all four ports: 10 GB each way with 0 errors. **Condition before the order (owner, 1 Jan, point F):** USB0 and USB1 calculated at most 800 ps outside 70 to 110 Ohm on the final board as drawn, with 10 pF in the SoC, 0.5 pF at an open contact and the worst of three pulse shapes, and the signal margin positive.
  - Proof: [BRINGUP.md 11.22](../../firmware/BRINGUP.md#1122-usb-at-high-speed), from [TABLES.md](../fab/electrical/TABLES.md) section 9, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q3), for USB2 and USB3. USB0 and USB1: accepted by the owner, not proven (1 Jan, point F), only if the condition holds. No more boards are ordered before this step is good
- [ ] R9.26 (H) HDMI: 1920x1080@60 and 1280x720@60 on two displays, 1 hour each, with 0 errors in the picture.
  - Proof: [BRINGUP.md 11.25](../../firmware/BRINGUP.md#1125-hdmi-picture), from [TABLES.md](../fab/electrical/TABLES.md) section 9, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q4)
- [ ] R9.27 (H) RESET rises while +1V35 is steady at 0.80 to 1.45 V, 20 of 20 plug-ins start. 10 minutes in FEL: input current rises by at most 20 mA.
  - Proof: [BRINGUP.md 11.26](../../firmware/BRINGUP.md#1126-reset-of-the-soc-while-1v35-is-at-its-default), from [TABLES.md](../fab/electrical/TABLES.md) section 8 row 25, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q7)
- [ ] R9.28 (H) Wi-Fi at 3 m, four positions: at least 20 Mbit/s each way, at least -65 dBm in the best one.
  - Proof: [BRINGUP.md 11.27](../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper), for the unpublished keep-out of the AP6212, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q6). The Wi-Fi loss with a display at 720p60: accepted by the owner as a stated limit, not proven (1 Jan, point E, Q8)
- [ ] R9.29 (H) Header DP40 does not touch the radio module and stands at most 0.3 mm off the board, every board.
  - Proof: [BRINGUP.md 11.28](../../firmware/BRINGUP.md#1128-header-beside-the-radio), for draft B24 in [COMMON_ROWS.md](../fab/COMMON_ROWS.md), reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point B, Q8)
- [ ] R9.31 (H) Input of U6 when a live cable is plugged in: falls by at most 10 V/us, peaks at most 28 V, 10 of 10 plug-ins.
  - Proof: [BRINGUP.md 11.30](../../firmware/BRINGUP.md#1130-input-voltage-when-a-live-cable-is-plugged-in), from [TABLES.md](../fab/electrical/TABLES.md) section 3, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q11)
- [ ] R9.32 (H) AVCC under load steps: at most 30 mV peak to peak, 1.764 to 1.836 V all the time.
  - Proof: [BRINGUP.md 11.31](../../firmware/BRINGUP.md#1131-load-step-of-avcc), from [TABLES.md](../fab/electrical/TABLES.md) section 9, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (30 Dec, second set, point A, Q5)
- [ ] R9.33 (H) Memory timing at 480 MHz: the memory test on two boards, cold and warm, 0 errors in all four runs.
  - Proof: [BRINGUP.md section 5](../../firmware/BRINGUP.md#5-dram-test), "Memory test that decides", from [TABLES.md](../fab/electrical/TABLES.md) section 9, result written down | Who: owner | Today: **needs the first boards**, accepted by the owner, not proven (30 Dec, second set, point D, Q12); 50 and 55 Ohm and the GND vias beside the lines: accepted by the owner, not proven (1 Jan, points A, Q9 and B, Q2). No more boards are ordered before this step is good. The owner accepts that it could cost the whole first batch. **Before the order** the calculated time left must still be over 0 on the release board, at the settings fixed in TABLES.md section 9: h14 has 116, 91 and 113 ps, h15 to be calculated. The GND vias at the DDR layer changes (draft row 30) are not part of it and stay open
- [ ] R9.34 (H) Ball lands of the memory UD1, 0.350 mm: tested by the memory test of R9.33, two boards, cold and warm, 0 errors.
  - Proof: the same run as R9.33, [BRINGUP.md section 5](../../firmware/BRINGUP.md#5-dram-test), "Memory test that decides", result written down | Who: owner | Today: **needs the first boards**, accepted by the owner, not proven (30 Dec, second set, point A, Q14). No maker's figure supports 0.350 mm ([risk register](../../rea/evidence/risk-register.md))

Accepted by the owner on 1 Jan 2027, point A: **not proven**, measured here, and they do not block R1 to R8. No more boards are ordered before these steps are good. A bad result could cost the whole first batch.

- [ ] R9.24 (H) Ripple under load: at most 90 mV on VDD_CPU, 30 mV on +1V8, 125 mV on VCC_IO, +1V35 and +3V3.
  - Proof: [BRINGUP.md 11.23](../../firmware/BRINGUP.md#1123-ripple-of-the-soc-supplies), from [TABLES.md](../fab/electrical/TABLES.md) section 9, reading written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (1 Jan, point A, Q1): VDD_CPU, VDD_SYS, +1V35 and +1V8. VDD_SYS is measured in BRINGUP.md 11.12, AVCC is R9.32. VCC_IO and +3V3 were not in the question
- [ ] R9.30 (H) SD card at TF1: clock, CMD and D0 to D3 at most 0.3 V over VDD and at least -0.3 V, clock high and low at least 7 ns, 0 errors with three cards.
  - Proof: [BRINGUP.md 11.29](../../firmware/BRINGUP.md#1129-sd-card-clock-at-the-card), from [TABLES.md](../fab/electrical/TABLES.md) section 9, reading written down | Who: owner | Today: **needs the first board**. The hold time, which no instrument here shows: accepted by the owner, not proven (1 Jan, point A, Q3), by the transfer of R9.35
- [ ] R9.35 (H) SD card at 40 MHz: 4 GB written and read back three times, the same checksum each time, 0 errors in the kernel log.
  - Proof: [BRINGUP.md 11.32](../../firmware/BRINGUP.md#1132-sd-card-a-large-file), result written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (1 Jan, point A, Q3 and Q4): hold time, and B36 to B39 in [COMMON_ROWS.md](../fab/COMMON_ROWS.md)
- [ ] R9.36 (H) Wi-Fi with 4 bits at 40 MHz: 10 minutes each way at 20 Mbit/s or more, 1 GB with the same checksum, 0 errors in the kernel log.
  - Proof: [BRINGUP.md 11.33](../../firmware/BRINGUP.md#1133-wi-fi-transfer-over-10-minutes), result written down | Who: owner | Today: **needs the first board**, accepted by the owner, not proven (1 Jan, point A, Q3 and Q5): hold time, and B40 and B41 in [COMMON_ROWS.md](../fab/COMMON_ROWS.md)

**With the owner or still to be asked, not accepted:**

- [ ] R9.37 (H) Noise of U2 at the Wi-Fi antenna line: at 1 and at 54 Mbit/s, Wi-Fi needs at most 3 dB more signal with CPU and memory loaded than idle.
  - Proof: [BRINGUP.md 11.34](../../firmware/BRINGUP.md#1134-noise-of-u2-at-the-wi-fi-antenna-line), from [TABLES.md](../fab/electrical/TABLES.md) section 8, "With the owner since 1 Jan 2027", reading written down | Who: owner | Today: **needs the first board**. The owner has been asked whether it may wait for it
- [ ] R9.38 (H) +5V1 after a device was plugged into a powered adapter on TYPEC2: at most 5.3 V, 20 plug-ins with a load and 20 with a stick. Over 5.5 V once stops the test.
  - Proof: [BRINGUP.md 11.35](../../firmware/BRINGUP.md#1135-overshoot-of-5v1-when-a-device-is-plugged-in), from [TABLES.md](../fab/electrical/TABLES.md) section 2c, reading written down | Who: owner | Today: **needs the first board**. Calculated 5.9 to 6.1 V in the worst case, the limit is 6.0 V: not provable, and expected to stop. The question about row 6 is still to be asked

## Red, accepted by the owner
For the final checker. These findings stay red **only** because of the points A to D of the owner's second set of 30 Dec and the points A to G of 1 Jan 2027 ([BRIEF.md](../BRIEF.md)). Report them as "accepted by the owner, not proven", never as passed. No check and no limit was changed for them.
Names from the run of `tools/release.py` on h14 (commit 01bd302, board MD5 43e7134c). **To be compared with the run on h15.** `board.critical` stands for `board.prototype` too, except in the row on margins.

| Check | Finding, as the check prints it | Point | Checklist |
|---|---|---|---|
| `board.critical` | `[sequence] unproven UW1.9@rise to UW1.9@full`, step `ramp-vbat` | A, Q1 | R9.21 |
| `board.critical` | `[sequence] unproven UW1.22@rise to UW1.22@full`, step `ramp-io` | A, Q1 | R9.21 |
| `board.critical` | `[evidence] Missing bounded period jitter`, `WL_LPO` | A, Q2 | R9.22 |
| `board.critical` | `[sequence] unproven U1.L10@valid to U1.A16@release`, step `reset-dram` | A, Q7 | R9.27 |
| `board.critical` | `[heuristic] Body gap 0.140000 mm below design allowance 0.2 mm`, `DP40/UW1` | B, Q8 | R9.29, and the condition in R9.01 |
| `board.critical` | `[sequence] unproven U1.A16@release to U1.B11@stable`, step `oscillator` | C, Q9a | known limit in README |
| `board.critical` | `[sequence] unproven UW1.12@both_low to UW1.12@either_reasserted`, step `radio-restart` | C, Q9b | known limit in README |
| `board.critical` | `Missing or stale channel evidence`, `rea/margins.json`: `usb2-eye`, `usb3-eye` | A, Q3 | R9.23 |
| | the same line: `usb0-eye`, `usb1-eye`. Holds only with the condition of R9.23 | 1 Jan, F | R9.23 |
| `board.critical` | `DDR signal vias have no GND via within 25 mil`, at most 50 of them. Holds only while `owner_bounds.py` passes | 1 Jan, B, Q2 | R9.33 |
| `sd_plane.py` and `test_sd_plane_6l.py` | `FAIL SD D0`, `FAIL SD D1`, `FAIL SDIO D2`, and no other line. Holds only while `owner_bounds.py` passes | 1 Jan, A, Q4, Q5 | R9.35, R9.36 |
| `test_header_6l.py` | `lies on In3`, `I2C2_SDA_PI10` and `I2C2_SCL_PI9` | 1 Jan, A, Q4 | R9.35 |
| `edge_rails.py` | `OPEN, 2.5 mm`, 26 parts, and ANT1: body 0.300 and land 0.400 mm | 1 Jan, D, Q7 | condition in R9.01 |
| | the line of `rea/margins.json`: `ddr3l-read-setup`, `-read-hold`, `-write-setup`, `-write-hold`, `-ca-setup`, `-ca-hold` | D, Q12. Holds only while the calculated margins of the chosen settings are over 0 on the release board (TABLES.md section 9) | R9.33 |
| `[checklist] 08.07` Authorize the prototype | open until somebody has approved the archive for the order | none | **owner's approval**, red |
| `[checklist] 09.01` Inspect first articles | open until somebody has a finished board | none | **only after the order**, red |
| `[checklist] 09.02` Measure startup and faults | open until somebody has a finished board | none | **only after the order**, red |
| `[checklist] 09.03` Exercise boot and DRAM | open until somebody has a finished board | none | **only after the order**, red |
| `[checklist] 09.04` Validate interfaces and power | open until somebody has a finished board | none | **only after the order**, red |
| `[checklist] 09.05` Correlate thermal and RF | open until somebody has a finished board | none | **only after the order**, red |
| `[checklist] 09.06` Authorize production separately | open until somebody has a finished board | none | **only after the order**, red |

### `review.design`, red
The check stays red. Its findings come from a language model that reads the schematic: two runs on `h15g_d5` on 1 Jan 2027 gave no P0, and 4 and 3 P1. Every P1 makes the check red, also a wrong one, and no check was changed for it. The release run has its own list, which is judged again.

| P1, as the check prints it | Run | Judgement | State |
|---|---|---|---|
| `32.768 kHz sleep clock (Y3) suffers supply droop via RW22 and excessive attenuation via RW9/RW10` | 1 | **Wrong.** AP6212 sheet, PDF p17, "External LPO signal characteristics": 400 to 3300 mV peak to peak. Ours is 2.04 to 2.13 V, and the finding's own worst figure, 1.66 V, is inside too. Its cure, the full 3.3 V, would reach 3.40 V and break the limit | nothing to do |
| `DP40 GPIO header is completely unprotected and J1 exposes unswitched +3V3 and unclamped GPIOs`; `DP40 40-pin GPIO header lacks ESD protection and exposes unswitched +3V3 shared with boot/radio rails` | 1; 2 | The facts are right. No limit is broken | **to be asked of the owner**, TABLES.md section 8 |
| `U6 (TPS259470A) OVLO threshold sits close to 5.5 V USB-C max with recovery below 5.2 V PSU` | 1 | Partly right: U6 can stay off after a spike. Its cure is wrong, the cut-off would lie over the 6.0 V of U3 and U8 | **to be asked of the owner**, TABLES.md section 8 |
| `U6 2.63 A input cap and U8 5 V buck-boost cannot support all downstream port limits simultaneously`; `Tight +5V/+5V1 current budget: U4+U5+U9 limits sum to 1.75 A typ vs. U8 (2 A) and U6 (2.63 A)` | 1; 2 | The facts are right | decided by the owner on 29 Dec, no. 4: the present power budget stays. README, "Accessory budget" |
| `USB1_VBUS on TYPEC2 has only 100 nF bulk capacitance (1,200x below USB 2.0 120 uF minimum)` | 2 | The facts are right | decided by the owner on 29 Dec, no. 3, at the size calculated then. The larger figures of row 6 are still to be asked |

- **The seven `[checklist]` rows are accepted by nobody.** They stand here because no work before the order can close them.
- **One more name of that line, `pdn-impedance`, is not covered:** it stands for all supplies of the SoC. Q1 of 1 Jan covers VDD_CPU, VDD_SYS, +1V35 and +1V8, Q5 of 30 Dec AVCC. VCC_IO was in no question to the owner; it is calculated to hold at the assumed speed of the regulators only.
- **No check is red because of Q4, Q5 alone, Q6, Q11 and Q14.** They are rows of TABLES.md.
- **Every other finding of these gates is not covered by this table,** among them the spacing, via counts and lengths of the DDR lines, decoupling, and the missing checklist reviews. The acceptance of Q12 is about timing that cannot be proven, not about the DDR geometry.
- **Red by earlier owner decisions,** moved to R9 on 28 to 30 Dec, first set, not by A to D: the steps `io-pll`, `dram-stable`, `reset-pll`, `reset-io`, `reset-sys`, `reset-cpu` (R9.03, R9.11) and the six `ddr3-*` steps (R9.25).

## Files of old boards in `fab/`
All six files are from 16 and 17 December 2026 and describe the ten-layer LPDDR4 board. Nothing has been deleted. None may be sent to a factory.

| File | What it describes | To do |
|---|---|---|
| `tau-zero-rpi-clone-gerbers.zip` | 10 copper layers, 8 drill spans with blind and buried vias | Regenerate from the final board, with the impedance table (R1.07) |
| `tau-zero-rpi-clone-bom.csv` | 59 lines with H9HCNNN8KUMLHR (LPDDR4), AP6256, SY6280 | Regenerate |
| `tau-zero-rpi-clone-cpl.csv` | 176 placements of the old layout | Regenerate |
| `tau-zero-rpi-clone.step` | 3D model of the old board, 32 MB | Regenerate, or publish it outside git |
| `tau-zero-rpi-clone-schematic.pdf` | Old schematic with LPDDR4 and AP6256 | Regenerate. Possible now, since the schematic is current, and again if pins swap |
| `QUOTE.md` | Estimate for a 10-layer HDI board, $704.07 for five | Remove, and replace it by the quote of R8.10 |

Outside `fab/`: the pictures in `docs/images/` and `REVIEW.md` are of the old board too. README says so.
