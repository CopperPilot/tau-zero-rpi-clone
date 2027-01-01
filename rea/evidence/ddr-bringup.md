# DDR3L: memory map, start sequence, first memory test

**DRAFT, NOT SIGNED.** Author: a85. Lines marked **h15f** are from the release board, MD5 1980e4c3. Everything here is read from files or calculated. Nothing has run on hardware.

Sources: D = Samsung K4B4G1646E Rev 1.1. H = H616 datasheet V1.0. W = Winbond W634GU6MB A01, section 8.2.1, which prints the JESD79-3 start sequence. Firmware = `firmware/` with `CA_DRI` 0x0e0e and `DX_ODT` 0x08080808, built from 76e70cb.

## Memory map, settled

One rank, one x16 part, UD1 K4B4G1646E: 4 Gbit = 512 MiB. Read from the pads of h12b (MD5 1b384b66), not from the schematic text.

| Group | Net: U1 ball to UD1 ball |
|---|---|
| Byte 0 (UD1 DQL) | DQ0 V3-E3, DQ1 P6-F7, DQ2 R4-F2, DQ3 R6-F8, DQ4 N4-H3, DQ5 P5-H8, DQ6 P4-G2, DQ7 N5-H7, DQS0_P U2-F3, DQS0_N V2-G3, DM0 R3-E7 |
| Byte 1 (UD1 DQU) | DQ8 T4-D7, DQ9 P1-C3, DQ10 U4-C8, DQ11 P2-C2, DQ12 T2-A7, DQ13 N3-A2, DQ14 U3-B8, DQ15 N2-A3, DQS1_P R2-C7, DQS1_N R1-B7, DM1 U1-D3 |
| Address | A0 P18-N3, A1 R15-P7, A2 T18-P3, A3 R19-N2, A4 U16-P8, A5 R20-P2, A6 N13-R8, A7 T21-R2, A8 V17-T8, A9 T20-R3, A10 U19-L7, A11 U17-R7, A12 P16-N7, A13 R18-T3, A14 P15-T7, BA0 P20-M2, BA1 U15-N8, BA2 U20-M3 |
| Command | RAS_N T16-J3, CAS_N N16-K3, WE_N V20-L3, CS_N P21-L2, ODT N20-K1, CKE V15-K9, RST_N U21-T2 |
| Clock | CK_P T14-J7, CK_N U14-K7, with RD4 and CD16 across the pair |
| Local | ZQ L8 to RD1; VREF H1 and M8 from RD2/RD3, half of +1V35; RD6 pulls RST_N to GND |
| Not connected | UD1 J1, J9, L1, L9 (NC). A15 U18-M7 is routed, but M7 is NC on the 4 Gbit die |

- The byte order is crossed on the SoC side: UD1's lower byte is on the SoC's byte 1. This, and the order of the address balls, is that of two other boards (`tools/rescope/ddr3_map.py`). `firmware/check_pins.py` holds our nets to it.
- PHY address map of the firmware: 0 (H616/H618). Rank and bus width are found by U-Boot at the start.
- **h15f** Map read from the pads of the release board: the 49 lines of the table and A15 are the same as above.

## Settings of the firmware, settled

| Setting | Value | Why |
|---|---|---|
| Clock, latencies | 480 MHz (DDR3-960), CL8, CWL6 | Inside D: at tCK 1.875 to below 2.5 ns it allows CL7 or CL8 with CWL6 |
| Supply | DCDC3 1.36 V, set by SPL | DDR3L 1.283 to 1.45 V (D p10) |
| Data drive, termination | `DX_DRI` 0x0e0e0e0e, `DX_ODT` 0x08080808 | As Orange Pi Zero 2 and the reference board. They run at 720 MHz with CL13/CWL9, ours at 480 MHz with CL8/CWL6 |
| Command drive | `CA_DRI` 0x0e0e | As Orange Pi Zero 2 and the reference board |
| Training | `TPR10` 0xf83438 | Write levelling, read calibration, read and write training at every start. Commands are not trained |
| Refresh | 3.9 us | D asks for it from 85 to 95 C |
| CKE wait | Patch 0003: INIT0 = 0x000200eb | 0.5 ms if the count is in DRAM clocks, 1.0 ms if in clocks of 240 MHz. Both meet 500 us |

What the drive codes mean in Ohm is inferred, not published. Allwinner documents none of the registers above; the meaning of INIT0 is that of a similar controller of another maker.

- Image record (two clean builds, equal checksums, SPL read back): `firmware/logs/BUILD-RECORD.md`

## Start sequence

| Step | Limit (source) | Ours | State |
|---|---|---|---|
| +1V35 from 0.3 V to 1.283 V | at most 200 ms (W) | Waits at about 0.9 V until SPL sets 1.36 V. Calculated 120 to 210 ms from the SD card, no upper bound can be given | **OPEN. Moved to the first board by the owner, 30 Dec.** Gate stays red |
| RESET low after the supply is valid | 200 us (W) | RST_N is high impedance at reset (H p22), RD6 holds it low. U-Boot then writes 0.28 ms | **OPEN**, measured in BRINGUP 11.2 |
| CKE low before RESET rises | 10 ns (W) | Made by the controller | **OPEN**, no probe point |
| CKE low after RESET | 500 us (W) | 0.5 or 1.0 ms with patch 0003 | Calculated. Register read on the board |
| Clock stable before CKE | 10 ns or 5 tCK (W) | Made by the controller | **OPEN**, no probe point |
| CKE to the first mode register write (tXPR) | 270 ns (D) | INIT0 bits 16 to 25 = 2, at least 4.2 us | Calculated. Register read on the board |

## DDR channel on the final copper

- **h15f** Least time left at 480 MHz, write / read / commands: **133 / 92 / 603 ps** in the strict bound, 206 / 103 / 604 ps with joined planes (h12: 115 / 91 / 113 in the strict bound; TABLES section 9)
- **h15f** Drive at which it fails, strict bound, edges of 114 ps: data from 50 Ohm on (45 Ohm has 131 ps left), commands at 17 Ohm and below (20 Ohm has 45 ps left). At 15 Ohm commands have no eye with 114 ps edges; with 200 ps 7 ps are left
- **h15f** Open DDR distance findings: 50 of 55 vias have no GND via within 0.635 mm (row 30: accepted by the owner, not proven, 1 Jan, point B, Q2; the limit stays); via counts in byte 1 differ by 2 (rows 34 and 35); one joined hole of 1.61 mm in the plane under DDR_A1 (row 37); gaps to foreign tracks (row 27). Which rows are in force stands in docs/WAIVERS.md

The result can be no better than "open, not provable": drive, edge, package and what the SoC itself needs are not published. The support is a reference board that boots Linux at 720 MHz by its author's report and has less time left than ours by the same calculation.

## First memory test, with its stop limits

One board only, `firmware/BRINGUP.md` in this order.

1. **Section 1, before SPL, no SD card.** TP6 is 0.8 to 1.45 V. **Stop** above 1.45 V: the memory and the SoC can be damaged. DDR_VREF is half of TP6 within 3 %.
2. **11.2, first start with SPL.** One capture of TP6 and RD6.1: 0.3 V to 1.283 V in at most 200 ms; RST_N low for at least 200 us after that. Outside: write it down, order no more boards, the owner decides with the result of step 5.
3. **SPL prints `DRAM: 512 MiB`.** TP6 then reads 1.32 to 1.40 V. If it does not train: the order of trial in section 5, one change at a time.
4. **Read back:** `md.l 0x47fb0d0 1` gives 000200eb.
5. **Memory test:** `mtest 0x41000000 0x5c000000 0 5`, then `memtester 400M 20` under all loads. Once cold (off for 1 h) and once warm (after 30 min of load, case of UD1 under 95 C). At least two boards in the end. **Pass: 0 errors in every run.**

**Stop:** one memory error, VREF outside 0.490 to 0.510 of +1V35, or UD1 at 95 C. A run at 408 MHz only helps to find the fault. It is no pass.

**If the rise takes longer than 200 ms and the memory test has 0 errors:** that is not a pass of the limit. The board stays usable, no more are ordered, the owner decides.

## Recovery path (04.07)

Read from the schematic, `firmware/BRINGUP.md` and the sources of the build. Not tried on a board.

| Asked | Ours | State |
|---|---|---|
| Own SPL, bootloader, device tree | `firmware/build.sh`, all versions pinned | Built. Record: see "Image record" above |
| UART | UART0 on header pins 6, 8, 10 and on pads TP14, TP15, TP16, through 470 Ohm. BRINGUP section 2 | Settled on the schematic |
| FEL over USB0 | TYPEC1, the same cable as the supply. SW2 (FEL) with SW1 (RESET), also pad TP1. Without SD card and with an empty flash the boot ROM should go there by itself | Settled on the schematic |
| Repair the flash without working DRAM | `sunxi-fel -p spiflash-write 0 u-boot-sunxi-with-spl.bin`, sent **without** the SPL before it. The tool uses only the SRAM of the SoC for this (`fel-spiflash.c`, H616 in `soc_info.c`, commit 2549daa) | Read in the source, **not tried** |
| The same from the SD card | A card with a valid image wins over the flash | BRINGUP section 3 |
| Conservative starting rate | 480 MHz, CL8/CWL6, inside the memory's sheet. No H616 board in U-Boot runs that slowly | Calculated, never run |
| Fallback | Order of trial in BRINGUP section 5: other command drive, then 504 MHz, then 648 MHz. Down to 408 MHz only to find a fault | Written. **The builds of the fallbacks are not recorded** |

- **Not repairable without DRAM:** U-Boot and Linux. `sunxi-fel uboot` needs the memory. Then only FEL, UART output of the SPL and the flash remain.
- **What proves it:** on the first board, empty the flash, write it over FEL, read it back and compare, then start from it.

## What this does not show

Rising margins with temperature or age, more than the tested boards, and the noise of many lines switching together. A pass at room temperature says nothing about 40 C air.
