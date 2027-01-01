# Tau Zero bring-up

Image sources, versions and checksums: `build.sh`, `versions.env`, `SHA256SUMS`, `out/VERSIONS.txt`. How it was built and what was checked: `logs/BUILD-RECORD.md`.
**This firmware has never run on a Tau Zero board, and no board exists yet.** It builds, and its pins are checked against the schematic. That is all that is proven. "Expected" values come from the schematic netlist,
the AXP313A/AP6212/K4B4G1646E datasheet figures quoted in `docs/rescope/boot-v385/README.md`, and the
pinned U-Boot/TF-A sources. Where a value is a guess it says so.

The schematic now has 1.0 mm test pads for every rail, UART0, PWRON and GND, and RESET and FEL buttons (SW1, SW2):

| Pad | Net | Pad | Net |
|---|---|---|---|
| TP1 | FEL (U1.B17) | TP9 VREF | DDR_VREF |
| TP2 +5V | +5V | TP10, TP11, TP12 GND | GND |
| TP3 +3V3 | +3V3 | TP13 PWRON | PWRON |
| TP4 +3V3_VCC_IO | +3V3_VCC_IO | TP14 UART0_TX | DP40.8 side of R8 |
| TP5 +1V8 | +1V8 | TP15 UART0_RX | DP40.10 side of R9 |
| TP6 +1V35 | +1V35_VCC_DRAM | TP16 UART_GND | GND |
| TP7 0V9_CPU | +0V9_VDD_CPU | SW1 RESET | U1.A16 to GND |
| TP8 0V9_SYS | +0V9_VDD_SYS | SW2 FEL | U1.B17 to GND |

Coordinates below (KiCad board mm, B = bottom side) are pads of existing parts on layout 84fc3205. They change with the new
layout. **The names TP1 to TP16 are not printed on the board:** positions, pictures of both faces and the nearest GND pad are in
[test pads](../docs/fab/test-pads.md), made from the board.

## 0. What you need

- Bench supply, 5.0 V, current limit 300 mA for the first power-up (typical idle should be well below
  that); a USB-C source works as well (TYPEC1 has 5.1 k CC pull-downs, so it needs a source that
  presents Rp, or an A-to-C cable).
- Multimeter, oscilloscope, 3.3 V USB-UART adapter, microSD card, a PC with `out/sunxi-fel`
  (built by `build.sh`; USB access to device `1f3a:efe8` needs a udev rule or root once).
- Do **not** insert the SD card for step 1.

**Do not short VBUS to GND at TYPEC1 while it has power**, with a probe or a breakout either. The input of U6 may fall by at most 10 V/us (TI, TPS25947 Rev. C p7), and by our estimate a dead short there makes about 25 V/us. If it happened, check U6 before you go on.

**Connect the cable at TYPEC1 first, then switch the supply on**, or use a USB-C charger with a C-to-C cable. A cable from a live USB-A charger rings when it is plugged in, and the input may fall too fast. Only step 11.30 does it on purpose.

**Never connect a charger, a cable that already has power, or a PC to TYPEC2.** Power goes only into TYPEC1, the outer socket next to J1. TYPEC2, the one towards HDMI, is a host port and gives 5 V itself. A live USB-A to C cable rings there to an estimated 11.5 to 12.1 V, and U4 takes 6 V at most (`docs/fab/electrical/TABLES.md`, section 3). U4 can break, and TYPEC2 then has no power for devices. If it fails shorted, the charger feeds +5V1 through it, and with that HDMI, J1 and the header; U8 keeps it off +5V. By reading and estimate nothing else was found. No step does it on purpose, and ED30 does not prevent it. If it happened: take the power off, then check U4 by the VBUS reading of USB1 (0 V with nothing attached, 5 V with a device) before you go on. Put a label on both sockets on the bench.

Do not use a surge generator or a supply that can overshoot: the clamp ED2 at TYPEC1 is rated for ESD and for a surge of 1 A (8/20 us), no more.

**The board is 1.0 mm thick and bends easily.** Bending can crack the joints under U1 and UD1, and a cracked joint looks like a firmware or DRAM fault.

- HAT: only with an insulating, firm spacer under the middle of the header, against the legs of DP40 on the back (at most 16 x 6 mm, centred on the header, from the board edge inwards, touching no part), or before the board is screwed down. Pull it off straight, with the board held at the header.
- Do not press on U1, also not with a probe or a heatsink, unless the board is supported from behind.
- Fix the cables of TYPEC1, TYPEC2 and HDMI1 to the bench before you start, so that nothing levers the plugs.

Figures: `docs/fab/electrical/TABLES.md`, section 10. Our plate model, not measured.

### 0.1 Before the first power: look and measure

No cable, no card, no supply. Do this with every board, before step 1 of section 1.

**Look, with a magnifier, both faces:**

| Where | Stop if |
|---|---|
| U1, UD1 (from the side), U2, U3, U6, U8, U10, UW1 | a part is missing, tilted or turned (dot or corner mark against the board), balls or pads are bridged |
| TYPEC1, TYPEC2, HDMI1, TF1, J1 | bridges between contacts, bent contacts, a shell leg without solder |
| J1 | the springs are not at the bottom of the slot: note it, plug in no cable |
| Diodes, transistors, CP26 | a mark on the wrong side. The stripe of CP26 is plus, on the +5V side |
| Whole board | cracks, solder balls, scratches through the mask at the four mounting holes |

**Measure the resistance to GND (TP10)**, ohmmeter, red lead at the rail. Short the two leads first and note their own value. Wait until the reading stands still: the capacitors charge.

| Rail | Probe pad |
|---|---|
| TYPEC1_VBUS | C5.1 |
| +5V | TP2 |
| +5V1 | C46.1 |
| +3V3 | TP3 |
| +3V3_VCC_IO | TP4 |
| +1V8 | TP5 |
| +1V35 | TP6 |
| VDD_CPU | TP7 |
| VDD_SYS | TP8 |

- **Stop:** a rail reads the same as the leads held together. That is a dead short: do not power the board.
- **There are no other limits.** No data sheet gives them. VDD_CPU and VDD_SYS may read low on a good board. Write all values down: the first board that works is the reference for the next ones. A value far from that of the other boards is a finding: do not power that board before it is understood.

### 0.2 Log sheet

One sheet per board. Copy it, and add a line for each step of sections 0.1, 1 and 11.

| Board number | Date | Room temperature | Who |
|---|---|---|---|
| | | | |

| Step | Reading, with unit | Pass, finding or stop | Instrument (type, range, probe) | Plug voltage at TYPEC1, load | Room temperature, if changed | Remark, file of the capture |
|---|---|---|---|---|---|---|
| 0.1 look, front / back | | | | - | | |
| 0.1 leads held together | | - | | - | | |
| 0.1 TYPEC1_VBUS, C5.1 | | | | - | | |
| 0.1 +5V, TP2 | | | | - | | |
| 0.1 +5V1, C46.1 | | | | - | | |
| 0.1 +3V3, TP3 | | | | - | | |
| 0.1 +3V3_VCC_IO, TP4 | | | | - | | |
| 0.1 +1V8, TP5 | | | | - | | |
| 0.1 +1V35, TP6 | | | | - | | |
| 0.1 VDD_CPU, TP7 | | | | - | | |
| 0.1 VDD_SYS, TP8 | | | | - | | |
| 1.1 | | | | | | |

### 0.3 No full load before the PMIC (U2) has been measured at a lower load

By calculation U2 reaches its 125 C with everything in use in 25 C air, and nothing on the board watches it (TABLES.md 5d). This rule stands before **every** step with "all loads", also the memory test of section 5 and steps 2 and 5 of the GPU table.

- **Instrument:** thin type K thermocouple glued to the case of U2, a second one for the air 10 cm beside the board. U2 is 3 x 3 mm: use wire of at most 0.1 mm, a thicker one cools it.
- **Method:** open board, still air, no heatsink, GPU off. Part 1: four CPU loads alone, 20 min. Part 2: the same with `iperf3` sending and HDMI on, 20 min. Read the case of U2 every minute.
- **Expected** in 25 C air: junction 68 C (64 to 76) in part 1, 79 C (73 to 88) in part 2; the case about 3 K less.
- **Full load without a heatsink is allowed only if** the case of U2 in part 2 is at most **32 K** over the air (27 K in air of 40 C). **By our calculation it will not be:** expect to need the heatsink and the fan.
- **Else:** heatsink of README and a fan for all steps with all loads. Do not run 11.7 without a heatsink then; that is a finding for the owner, not a pass.
- **At every full load,** with or without a heatsink, the thermocouple stays on U2. **Stop: case of U2 at 105 C.** Take the loads off at once.
- **Source:** 125 C (X p16). By the model U2 gets 2.63 times as warm over the air with everything in use at 480 MHz and SYS 1.5 W as in part 2, 2.83 times at the hot end of the assumptions (178 / 63 K). 2.83 is taken: (125 - 25) / 2.83 = 35 K at the junction, less 3 K to the case. 105 C as in 11.11.

## 1. Rail checks before SPL runs

The AXP313A comes up with its factory (OTP) defaults; they are not in the public datasheet
(R4.02). The DRAM rail is the risk: U-Boot SPL sets DCDC3 to 1.36 V before touching DRAM, but until
SPL runs the rail sits at whatever the OTP says, and it feeds the DDR3L chip and U1 VCC_DRAM.

Power up through TYPEC1 (USB0 port, power input), no SD card, no UART needed. Measure in this order;
stop (remove power) at the first "stop" condition.

| Step | Net | Probe pad | Expected before SPL | Stop if |
|---|---|---|---|---|
| 1 | TYPEC1_VBUS | TYPEC1 A4B9, or C5.1 | 4.75 to 5.25 V | outside, or supply current limit trips |
| 2 | +5V (after eFuse U6) | **TP2**; CP1.1 (B, 133.5, 99.3) | within 0.1 V of VBUS | 0 V (eFuse U6 TPS259470A: EN divider RE1 374k to VBUS, OVLO R47/R48) |
| 2a | +5V1 (buck-boost U8, feeds the switches U4 for USB1, U5 for HDMI and U9 for the 5 V pins of J1 and the header). ACC_5V behind U9 follows it (C52.1, C3.1) | C46.1, C47.1 or CC7.1, no test point | 4.95 to 5.20 V with no load, comes up by itself with +5V | above 5.25 V: do not connect a USB device or a display. 0 V: check U8.1 (EN), 1.35 V at 5.0 V in |
| 3 | +1V35_VCC_DRAM | **TP6**; LP3.2 (F, 135.6, 97.9) | PMIC factory value, about 0.9 V expected before U-Boot's SPL runs; 0.8 to 1.45 V is safe (sources: `docs/fab/electrical/DCDC3.md`) | **above 1.45 V**, or above 1.575 V in any case |
| 4 | +3V3_VCC_IO (DLDO1) | **TP4**; CP3.1 (B, 131.4, 98.4) | 3.3 V +/-3 % | 0 V (this rail also enables the +3V3 buck) or above 3.45 V |
| 5 | +3V3 (SY8089 buck U3) | **TP3**; L2.2 (B, 164.8, 95.2) | 3.32 V nominal, 3.24 to 3.40 V (R40 45.3k, R41 10k, 0.6 V +/-2 % reference, 60 K, bias current) | above 3.45 V |
| 6 | +1V8 (ALDO1) | **TP5**; CP2.1 (B, 130.4, 100.5) | 1.8 V +/-3 % | above 1.9 V |
| 6a | +1V8_AVCC (LDO U10, from +5V, enabled by +1V8) | C57.1 or C56.1, no test point | 1.782 to 1.818 V, about 1 ms after +1V8. Scope it with +1V8, +0V9_VDD_SYS (TP8) and AP_RESET_N (step 10): it must be up before VDD_SYS starts and at least 8 ms before reset ends | above 1.836 V, or under 1.764 V with +5V and +1V8 present |
| 6b | +1V8 and +1V8_AVCC with +5V on and the PMIC off (before it starts, or after a power-off if +3V3_VCC_IO is then at 0 V). First without, then with a running HDMI display | TP5; C57.1 or C56.1 | Without a display +1V8 under 100 mV (R56 10k against the pull-up in U10). In every case the limits of 11.19: +1V8 at most 400 mV, AVCC at most 100 mV | Over a limit of 11.19. With a display note both values, it feeds +1V8 through U1 |
| 7 | +0V9_VDD_SYS (DCDC1) | **TP8**; CP4.1 (B, 129.4, 98.2) | about 0.9 V (OTP; SPL does not set DCDC1 on AXP313, a build warning says so) | above 1.0 V |
| 8 | +0V9_VDD_CPU (DCDC2) | **TP7**; LP2.2 (F, 126.9, 98.2) | OTP default, about 0.9 V | above 1.1 V |
| 9 | DDR_VREF | **TP9**; CD14.1 (B, 158.0, 106.4) | half of +1V35 (RD2/RD3 1k/1k divider): 0.5 x step-3 value | not equal to half of step 3 within 3 % |
| 10 | AP_RESET_N (PMIC PWROK) | RS1.2 (B, 135.6, 97.7) | goes to **1.8 V** (RS7 to +1V8) only after the rails are up | above 2.0 V; stays low: SoC is held in reset |
| 11 | PMU_IRQ_N | R42.1 (B, 141.8, 108.2) | high, 3.3 V (4.7 k to +3V3_VCC_IO; PC9 is a 3.3 V pin) | |
| 12 | PMU_SCK, PMU_SDA | RP5.2, RP7.2 | high at **1.8 V** (pull-ups to +1V8; U1 PL0/PL1 are 1.8 V pins) | above 2.0 V |

The board should start by itself at plug-in, as other boards with this PMIC do (TABLES.md 2a), but that is not proven for our PMIC lot. If +5V is there but no +3V3_VCC_IO, the AXP313A may need a PWRON event:
the PWRON net (U2.14, FPC J1.18) has only 1 nF + 100 nF and an ESD diode, no pull and no button.
With a wire, touch **TP13** (back, KiCad 125.92, 108.97) to the GND pad **TP10** (back, KiCad 122.91, 101.35, 8.2 mm away) for about **1 s and let go**. The names are not printed: find both pads in the picture of the back, [test pads](../docs/fab/test-pads.md). A wrong pad on GND can damage the board. No start: once more for 3 s. The time it needs (ONLEVEL) is not published.
**Never tie PWRON to GND for good, here or at J1.18.** Held low for over 6 s, the PMIC switches off and does not start again by itself (REG1BH default 06H, REG1EH default 80H, X p16, p23-24).
A board that needs this touch does not pass 11.18. It can still be used: the owner accepts one touch at each plug-in.

**+5V (TP2) at 0 V with a good voltage at TYPEC1_VBUS, on a board that ran before:** U6 has probably cut off after a voltage spike over 5.52 to 5.89 V. It comes back only when the supply falls under 5.02 to 5.37 V, by its thresholds. Measure R48 (EF_OVLO, 1.076 to 1.223 V is the range in which it stays as it is), write down the supply voltage, pull the plug, wait 10 s, plug in again. If TP2 is still at 0 V, it is another fault: stop. Calculated, TABLES.md section 3.

Idle current with SPL not running should be a few tens of mA. A hot AXP313A, U6 or U3 is a stop.

**Scope VDD_CPU and VDD_SYS**, because X-Powers publishes no largest output capacitance and VDD_CPU has 52 uF and VDD_SYS 78 uF nominal (C53 and C54 included). AC coupling off, 20 MHz bandwidth, ground spring, at the largest capacitor of each rail next to the SoC (C54 for VDD_SYS; C53 or CP7 for VDD_CPU, see the placement):

| When | Look for | Stop |
|---|---|---|
| Plug-in, at the factory voltage | One smooth rise. No restart, no steps back, no ringing that stays | The rail starts again and again: the PMIC sees an overload. Take the largest capacitor next to the SoC off and repeat, never the one at LP1 or LP2. With limits for VDD_SYS: 11.12 |
| First SPL run | Overshoot when the voltage changes | VDD_CPU over 1.1 V or VDD_SYS over 0.99 V (H616 data sheet p35) |
| Load step: under Linux start and stop four busy loops together (`for i in 1 2 3 4; do while :; do :; done & done`, then `kill $(jobs -p)`) | Dip, overshoot, and that it settles | VDD_CPU or VDD_SYS under 0.81 V, or an oscillation that does not die out |

After the first SPL run (section 5) repeat steps 3, 6, 7, 8: DCDC3 must read 1.36 V (1.32 to 1.40 V),
DCDC2 1.00 V. For the very first power-up with SD card in, set `CONFIG_AXP_DCDC3_VOLT=1500` in
`u-boot/configs/tau-zero_defconfig` if you want the conservative JEDEC 1.5 V DDR3 setting (the K4B4G1646E is
dual-voltage, 1.425 to 1.575 V); the checker then prints a warning, because the rail is named +1V35.

## 2. UART console

UART0 is H616 PH0 (TX, ball D16) and PH1 (RX, ball D15). Each has a 470 ohm series resistor (R8, R9) to the
40-pin header DP40, the Raspberry Pi layout:

| Header pin | Board position (mm) | Signal | Adapter |
|---|---|---|---|
| 6 | 167.55, 117.76 | GND (pins 9 and 14 are GND too) | GND |
| 8 | 165.01, 117.76 | UART0_TX (SoC out) | RX |
| 10 | 162.47, 117.76 | UART0_RX (SoC in) | TX |

115200 8N1, 3.3 V logic (PH bank is on +3V3_VCC_IO). Without the
header use TP14 (TX), TP15 (RX) and TP16 (GND); they are on the header side of R8/R9, so the 470 ohm still protects the SoC.

## 3. FEL recovery over USB0

USB0 (U1 J19/J20) goes to TYPEC1, the same connector that powers the board, so a single USB-C cable
to a PC gives power and FEL. USB0 is device-only on this board (fixed CC pull-downs, no ID or VBUS-detect line to
the SoC), which is what FEL needs.

1. Enter FEL. With no SD card and a blank SPI NOR the boot ROM falls through to FEL by itself. To force it
   with media present, hold **SW2 (FEL)**, press and release **SW1 (RESET)**, then release SW2. Holding SW2 while
   plugging in works too. SW2 grounds `Net-(U1C-FEL)` (U1 B17, RS9 10 k to +3V3_VCC_IO), also on TP1.
2. Check: `out/sunxi-fel ver` should print `AWUSBFEX soc=00001823(H616)`.
3. Run the image from RAM without writing anything: `out/sunxi-fel -v uboot out/u-boot-sunxi-with-spl.bin`
   (UART shows SPL, then U-Boot).
4. Write the SPI NOR (W25Q128, 16 MiB): `out/sunxi-fel -p spiflash-write 0 out/u-boot-sunxi-with-spl.bin`.
   The boot ROM reads SPL from offset 0 and SPL loads U-Boot from 0x8000 (`SYS_SPI_U_BOOT_OFFS`).
5. Write an SD card: `dd if=out/tau-zero-sd.img of=/dev/sdX bs=1M conv=fsync` (as a user who owns the device),
   or build your own with `scripts/make-sd-image.sh OUT.img out/u-boot-sunxi-with-spl.bin out/boot.scr out/sun50i-h616-tau-zero.linux.dtb out/Image out/initramfs.cpio.gz`.
6. Or expose the card over USB0 from U-Boot: `ums 0 mmc 0` and write it from the PC.

Boot order of the H616 ROM: SD card (SDC0), eMMC/SDC2 (PC5 CLK has R19 pull-down, PC6 CMD has R20 pull-up, so
no eMMC is seen), SPI NOR, then FEL. An SD card with a valid image always wins over the NOR.

## 4. Expected boot log (115200 8N1)

Derived from the pinned sources (TF-A `sunxi_bl31_setup.c`, U-Boot `spl.c` and `board.c`), not captured:

```
U-Boot SPL 2026.10 (...)
DRAM: 512 MiB
Trying to boot from MMC1                   # "SPI" when booting from NOR
NOTICE:  BL31: v2.14.0(release):v2.14.0
NOTICE:  BL31: Built : ...
NOTICE:  BL31: Detected Allwinner H616 SoC (1823)
NOTICE:  BL31: Found U-Boot DTB at 0x..., model: Tau Zero

U-Boot 2026.10 (...) Allwinner Technology
CPU:   Allwinner H616 (SUN50I)
Model: Tau Zero
DRAM:  512 MiB
MMC:   mmc@4020000: 0, mmc@4021000: 1
In:    serial@5000000
Out:   serial@5000000
Err:   serial@5000000
Net:   No ethernet found.
starting USB...
Bus usb@5200000: USB EHCI 1.00 ... (and the other EHCI/OHCI hubs)
Hit any key to stop autoboot
```

Reading it: `DRAM: 512 MiB` proves rank/width/size auto-detection found the 4 Gb x16 chip. 256 MiB or 1024 MiB means
a data or address line problem. "Found U-Boot DTB ... model: Tau Zero" proves SPL passed our device tree to BL31.
Then `boot.scr` drives WL_REG_ON/BT_REG_ON low, waits 3 s for the 32.768 kHz oscillator and starts Linux: `/Image`, `/initramfs.cpio.gz` and
`/dtb/allwinner/sun50i-h616-tau-zero.dtb` from the first partition (ext4). Without `/Image` it says so and stays at the prompt.

The image has no Linux distribution. It has a small bring-up system that runs from memory: a busybox shell, the radio files and
`tau-check`, which prints what the kernel found (clock cap, trips, regulators, display, SD, USB, radio, flash). It runs once at start-up. The shell is
open on UART0 and on HDMI **as root without a password: do not connect such a card to a network**. To use a distribution, make a second partition on
the card and unpack an arm64 root file system into it: if it has `/sbin/init`, the bring-up system starts that instead. The kernel has no modules, and the
distribution must not replace it with its own kernel, which would lack the HDMI patches.

## 5. DRAM test

**Order of trial.** All DRAM settings are calculated. **None of them has ever run on hardware**, the 480 MHz patch included. Start with the first line. Go on to the next one only as the
last column says.

| Trial | Build | Setting | When |
|---|---|---|---|
| 1 | `./build.sh` (`DRAM=480-cl8`, the recorded image) | 480 MHz, CL8/CWL6, patch 0002, command drive `CA_DRI` 0x0e0e, termination `DX_ODT` 0x08080808 | First board, first start. This is the setting the board is designed for |
| 2 | `DRAM=480-ca1c12 ./build.sh` | As trial 1, but command drive `CA_DRI` 0x1c12, stronger | If trial 1 does not train (SPL prints "This DRAM setup is currently not supported", resets or hangs) or has errors. Only this one value changes |
| 3 | `DRAM=504-cl8 ./build.sh` | 504 MHz, CL8/CWL6, patch 0002 | To find a fault: if trials 1 and 2 do not start or have errors. It is inside the DRAM data sheet and uses the PHY setting of the other H616 boards, see "Not known" below |
| 4 | `DRAM=648-cl9 ./build.sh` | 648 MHz, CL9/CWL7 (`TPR2=0x100`, a boot0 setting) | (a) To see the margin: only after trial 1 has **passed the memory test below**. (b) To find a fault: if trials 1 to 3 do not start |
| 5 | `DRAM=648-cl13 SKIP_PIN_CHECK=1 ./build.sh` | 648 MHz, CL13/CWL9 (the U-Boot default, image of 28 December) | Only if 1 to 4 all fail to start, to find the fault. **The DRAM data sheet does not allow this pair at 648 MHz**, so both checks refuse the image. Never ship it |

- Why 480 MHz: designed for 480 MHz; calculated, assuming slow output edges of the H616, which are unpublished.
- CL9/CWL7 is allowed only above 533 and up to 667 MHz (Samsung K4B4G1646E Rev 1.1 p47), so 600, 624 and 648 MHz are the clocks for trial 4. At 648 MHz tAA is 13.89 ns: under 13.91 ns, so it uses the
  down binning to 13.125 ns, which the sheet names for DDR3L-1333 (p4 note 3). With 600 MHz (15.0 ns) it does not.
- Not known at 480 MHz: at 500 MHz and below the driver sets the H616 PHY differently (0x4800144 bit 7 on, 0x480014c = 0x20). No H616 board in U-Boot runs that slowly. 504 MHz is the
  lowest step without it. If trials 1 and 2 fail and trial 3 passes, this is the first suspect. 504 MHz costs about 50 ps of each bit, 25 ps on either side.
- **Memory test that decides** (section 0.3 first, it runs under all loads): `mtest` of step 1, then `memtester 400M 20` under all loads with **0 errors**, twice: once **cold** (board off for 1 h at room temperature, started within 1 min) and once **warm** (after
  30 min under all loads; write down `/sys/class/thermal/thermal_zone*/temp` and the case of UD1, which must stay under 95 C). Room at 20 to 30 C. On at least two boards. Our choice, no document gives a length.
- **Pass, checklist R9.33 and R9.34:** **0 errors** in all four runs, two boards, each cold and warm. This one test stands for two points that the owner accepted without proof (30 Dec, second set): the memory timing (point D, Q12) and the ball lands of UD1 of 0.350 mm (point A, Q14). It cannot tell the two apart. Since 1 Jan it stands for two more, accepted by the owner, not proven (1 Jan, points A, Q9 and B, Q2): a memory output of 50 or 55 Ohm, and the GND vias beside the memory lines.
- **Stop:** one error in any run, or a board that does not train. No order of more boards. **Way out:** Try the table above for the cause; a pass with another setting or a lower clock is a finding for the owner, not a pass of this test.
- **Only after that pass may the clock go up**: 600 MHz (`DRAM=648-cl9` with `CONFIG_DRAM_CLK=600`), the same test, then 648 MHz, the same test. One failed bit ends it (any value over 0): back to the last clock that passed. A pass at room temperature says nothing
  about 40 C air: the released setting stays 480 MHz until the owner decides.
- Each start prints `DRAM: 512 MiB`; `tests/check_built_limits.py` shows clock, CL and CWL of an image. `md.l 0x47fb0dc 2` and `md.l 0x4800014 1` in U-Boot show them on the board: 19400004 00080000 and 00000008.

1. Smoke test from U-Boot: BL31 sits at the start of DRAM (0x40000000, 256 KiB, `SUNXI_BL31_IN_DRAM`), U-Boot is
   loaded at 0x4a000000 and relocates near the top, so keep both out of the test window:
   `mtest 0x41000000 0x5c000000 0 5` (start, end, pattern, iterations; see `help mtest`; ~448 MiB).
   Quick checks: `mw.l 0x41000000 0xdeadbeef 0x100000; cmp.l 0x41000000 0x41400000 0x100000` after copying with `cp.l`.
   Linux `memtester` below covers the rest.
2. Stress from FEL, no OS needed (DRAM is initialised by the SPL only): 
   `sunxi-fel spl out/u-boot-sunxi-with-spl.bin`, then loop: `head -c 67108864 /dev/urandom > p; sunxi-fel write 0x40000000 p;
   sunxi-fel read 0x40000000 67108864 q; cmp p q` for offsets 0x40000000 + n x 64 MiB up to 0x5fffffff.
3. In Linux, a short look first: `memtester 400M 5`, plus a CPU+USB load while watching the +1V35 rail with the scope. It does not replace the test above that decides.
4. Training. `CONFIG_DRAM_SUNXI_TPR10=0xf83438` makes SPL run all four steps at every boot. Bits, from
   `arch/arm/include/asm/arch-sunxi/dram_sun50i_h616.h`:

   | Bit | Step | 0xf83438 | Old 0x002f0006 |
   |---|---|---|---|
   | 16 | fixed CA delays (TPR10 low nibbles) | off | on |
   | 17, 18 | fixed per-bit DX delays (TPR12, TPR11) | off | on |
   | 20 | write levelling | **on** | off |
   | 21 | read calibration | on | on |
   | 22 | read training | **on** | off |
   | 23 | write training | **on** | off |

   With bits 17 and 18 off the driver never reads TPR11/TPR12, so they are left at the Kconfig default 0. The old values were the
   Yuzuki Chameleon's delays for its own copper. 0xf83438 is what mainline uses for the Orange Pi Zero 2 (DDR3, 720 MHz), the
   configuration the Kononenko reference board runs. Each step retries five times. If a step still fails in every rank/width
   combination, SPL prints `DRAM:This DRAM setup is currently not supported.` and resets or hangs. Address and command delays are not trained by any setting.
   Tuning knobs, in this order (source `arch/arm/mach-sunxi/dram_sun50i_h616.c`):
   - `CONFIG_DRAM_CLK` between 408 and 528 (multiples of 24 MHz) with CL8/CWL6 separates timing from signal integrity. Under 401 and over 533 MHz the option is not available: other latencies are needed there.
   - Command drive `CA_DRI`: **0x0e0e since 30 December**, 0x1c12 before (trial 2). In U-Boot v2026.10 the H616 and H618 boards with DDR3 have:
     0x0e0e `orangepi_zero2` (H616, 720 MHz), also what the Kononenko board runs, from whose DDR copper ours started; 0x1c12 `x96_mate` (H616, 720 MHz) and `yuzukihd-chameleon`
     (H618, 648 MHz); 0x1f12 `transpeed-8k618-t` (H618, 648 MHz) and `x96q` (H313, 600 MHz). So both are in use.
     `mctl_phy_configure_odt()` writes the low byte to PHY 0x340 and 0x344 and the high byte to 0x348 and 0x34c. Allwinner publishes neither the ohms nor which lines each byte drives.
     A higher code is assumed to be a stronger driver: 0x0e about 34 Ohm, 0x12 about 27 and 0x1c about 17 if each step is 480 Ohm, 34, 48 and 24 with the table of a Rockchip PHY. If one byte drives commands and the other the clock, as in the similar
     Rockchip PHY (`sdram_rv1126.c`), 0x1c12 drives only one group that hard. In our calculation 17 Ohm with edges of 114 ps leaves no eye on the commands, 31 Ohm does
     ([TABLES.md](../docs/fab/electrical/TABLES.md) section 9). Commands are not trained, so the weaker setting comes first.
   - ODT and data drive: `DX_ODT` **0x08080808 since the second image of 30 December**, 0x03030303 before, and `DX_DRI` 0x0e0e0e0e. With `CA_DRI`, `TPR6` and `TPR10` they are now
     the settings of `orangepi_zero2`, which the Kononenko board also runs. Both run at 720 MHz with CL13/CWL9, so clock and latencies still differ and the set is not proven at 480 MHz.
     0x03 is the Chameleon's, assumed to be a higher resistance. By calculation it leaves about 5 ps more on read, with assumed ohms. Next to try after the table above if reads fail.
   - `TPR6` 0x33808080 (same value in both references).
   - Rail: 1360 mV or 1500 mV (DCDC3).
5. Settings in this build: DDR3 mode (`SUNXI_DRAM_H616_DDR3_1333`), 480 MHz = DDR3-960 with CL8/CWL6 (`SUNXI_DRAM_H616_DDR3_CL8`, our patch), PHY address map 0 (H616/H618), single rank, x16, A15 not connected on the DRAM (M7 is NC on the
   4 Gb die; the trace to U1 U18 is a reserved option for an 8 Gb part).
   The H616 to DRAM wiring is checked ball by ball against a working reference design by `check_pins.py`.

Refresh: U-Boot is patched (`u-boot/patches`) to refresh every 3.9 us instead of 7.8 us, because DDR3L needs that from 85 to 95 C case temperature
and nothing holds the case under 85 C. Refresh then takes 9.1 % of the time instead of 4.5 % (calculated), so a bandwidth test reads up to about 5 % lower.
Refresh is also on while the DRAM is trained, so it runs twice as often there: no effect expected, untested.

CKE wait: a third patch (`u-boot/patches/0003`) makes the controller keep CKE low for 500 us after RESET, as JEDEC asks. U-Boot leaves this count at a value that is not published for the H616. Calculated, never run.

## 6. Wi-Fi and Bluetooth (AP6212)

The kernel in the image has `brcmfmac` and `hci_uart` built in. The files for the module come from linux-firmware 20261224 and are listed with hash and licence in
`radio/files.txt`. The build downloads them; they are not in this repository.

| Part | In the image | Remark |
|---|---|---|
| Wi-Fi firmware | `brcmfmac43430-sdio.bin` + `.clm_blob` (silicon A1), `brcmfmac43430a0-sdio.bin` (silicon A0) | `dmesg` shows which one is asked for. AMPAK's names pair the AP6212 with A0 |
| Calibration (NVRAM) | the AP6212 file of linux-firmware, for both | It is for AMPAK's module, not measured on this board. Its fixed MAC address is replaced: U-Boot makes one from the chip ID (alias `ethernet0`) |
| Bluetooth patch file | **none** | No file with a clear licence fits. The free one (Raspberry Pi) is for a 37.4 MHz crystal, this module has 26 MHz: **do not use it**. AMPAK's own file has no licence text, see `radio/files.txt`. Bluetooth should start from ROM without it, with the faults that the patch would mend |

Electrical first:
- 32.768 kHz LPO at UW1 pin 24 (net `/Wi-Fi BT AP6212/WL_LPO`, behind the RW9/RW10 divider from TCXO Y3): present within
  1 s of +3V3 (3 s worst case), within +/-30 ppm. Y3 output is at RW9.1 (B).
- WL_REG_ON (PG18, test pad R15.1 B, 123.5, 103.0) and BT_REG_ON (PG19) low from power-up (100 k pull-downs), still
  low >= 3 s after +3V3 rises (`boot.cmd` waits that long before it starts Linux), then raised by the kernel.

Software checks:
- `dmesg | grep -i -E 'mmc1|brcmfmac'`: SDIO card found on mmc1, firmware version printed, no timeout.
- `ip link` shows wlan0, with a MAC address that starts with 02. Two boards must show different ones. A scan needs a distribution: `iw dev wlan0 scan | head`.
- Bluetooth: `dmesg | grep -i bluetooth` shows a `BCM43430..` name and that the patch file was not found, which is expected. `ls /sys/class/bluetooth` shows hci0. With a distribution `btmgmt info` or `bluetoothctl show`: controller present, `hciconfig -a` shows
  the BCM43438/AP6212. If the HCI never appears, check the UART lines (uart1 on PG6..PG9) with the scope and the
  `shutdown-gpios` level on BT_REG_ON.
- Wake lines: WL_WAKE_AP (PG15), BT_WAKE_AP (PG16), AP_WAKE_BT (PG17) are in the device tree; `cat /proc/interrupts` lists the host-wake IRQ.

## 7. HDMI

- **U-Boot shows nothing on HDMI.** U-Boot v2026.10 has no H616 display driver (its display driver knows A64, H3 and H5). A dark screen until Linux starts is
  normal, so use the UART to follow SPL and U-Boot.
- **Linux v7.4 alone has no H616 HDMI either.** The image carries 18 patches, 17 by the author of the Allwinner display driver: 7 are in mainline Linux for v7.5, 10 come from his
  branch for submission and are not merged yet. The last one is ours (highest pixel clock, next lines). Commits and licence: `linux/patches/series`.
- What to expect, if the drivers work on this board: soon after U-Boot starts Linux, four penguins and the kernel text, then the `tau-check` report and a shell (USB keyboard on TYPEC2).
- Not in the image: sound over HDMI (no driver for the H616 audio hub in v7.4 or in these patches), 3D (GPU off, section 9), hardware video scaling of odd sizes.
- `boot.cmd` sets 1080p60 (148.5 MHz) with `video=HDMI-A-1:1920x1080@60`. This is only the first mode of the console.
- **Highest pixel clock: 148.5 MHz** (patch 0018). A faster mode is not in `.../modes`, and a program that asks for one gets an error. To try 2160p30, add
  `sun8i_drm_hdmi.max_clock=297000` to `bootargs` in `boot.cmd` and make `boot.scr` again (`build.sh` does), or type it at the U-Boot prompt. `cat /sys/module/sun8i_drm_hdmi/parameters/max_clock` shows
  the limit. The board is designed for 1080p60: 2160p30 may work and is not promised, 2160p60 is not supported.
  If the picture flickers or stays dark, try `1280x720@60` (74.25 MHz) there.
- **A small picture (1024x768 or less) means: check DDC.** If Linux cannot read the display's data (EDID), it makes 1920x1080@60 by a formula with 172.8 MHz. That is over the limit, so it takes
  a small standard mode instead.
- `tau-check` or `cat /sys/class/drm/card*-HDMI-A-1/status`: `connected` proves HPD, a file `.../edid` that is not empty (`wc -c`) proves DDC (Q4/Q5; a list in `.../modes` alone does not), a picture proves the TMDS lanes. No card at all:
  `dmesg | grep -iE 'sun4i|hdmi|mixer|tcon'`, `cat /sys/kernel/debug/devices_deferred`.

Electrical checks need no driver:
- HDMI_5V at HDMI1.18 = 4.8 to 5.25 V (U5 TPS22950 is enabled by +3V3_VCC_IO and fed by U8, net +5V1).
- With a display attached the sink drives HPD: HHPD (U1 G18) is divided 10k/18k from the connector, 5 V in gives about 3.2 V.
  CEC and DDC idle high (RH13/RH14 10 k to +3V3_VCC_IO on the SoC side of the Q4/Q5 level shifters, RH2/RH4 1.8 k to HDMI_5V on the connector side).

## 8. USB

- USB0 (TYPEC1, device): from U-Boot `ums 0 mmc 0`, the PC sees the SD card; from Linux, `g_serial`/configfs gadget.
- USB1 (TYPEC2, host, DFP forced by TUSB320 PORT strapped high): VBUS (net USB1_VBUS, probe CP27.1 or R49.1) must be 0 V with
  nothing attached and 5 V within about 0.2 s of attaching a device (TUSB320 ID goes low, Q2 turns on, U4 TPS22950 switches).
  U-Boot: `usb start; usb tree`. Linux: `lsusb`, `dmesg`. Both plug orientations (CC1/CC2) must work.
- USB3 (FPC J1 pins 3/4) and USB2 (pins 5/6): the 5 V on pins 1, 12 and 23 is regulated, comes through one current limiter (U9), which J1 shares with the 5 V pins of the header, and has a small shared budget:
  see "FPC connector J1". Test with a self-powered hub, or with a low-power device behind a breakout with a current-limited switch per port.
- Current limits: U6 (input) 2.30 to 2.96 A with RE2 1.27 k, U4 ILIM R45 1.5 k, U9 (J1 and the 5 V pins of the header together) ILIM R54 1.5 k, U5 ILIM; verify that a 0.5 A load on USB1
  leaves TYPEC2 VBUS at 4.75 V or more, with the source at 4.85 V as well as at 5.1 V. U8 regulates it, so it should not follow the source.
- Measure once at power-on: the current into U8 while +5V1 rises. The estimate is a peak of about 2 A for about 0.1 ms, most of it from the capacitors on +5V.

## 9. Power limits in the device tree

| Limit | Value | Why | Read it on the board |
|---|---|---|---|
| CPU clock cap | **1008 MHz** | The highest clock that every speed grade has. At the planned full load it draws up to 2.17 A from 5.0 V at the plug (calculated). 1416 MHz and more pass 2.30 A, the lowest limit of the input eFuse U6, which then drops +5V. Numbers: `docs/fab/electrical/CHANGES.md` | `cat /sys/devices/system/cpu/cpufreq/policy0/cpuinfo_max_freq` gives 1008000 |
| Shutdown temperature | **105 C** for CPU, GPU, VE and DDR | The H616 allows 110 C and its sensor is +/-5 C above 100 C. Linux powers off at this trip. The CPU slows down from 70 C on, in steps down to 480 MHz (`cooling-maps`). Whether that is enough to stay under 105 C is not known: measure it, section 11.7 | `grep . /sys/class/thermal/thermal_zone*/trip_point_*_temp` shows 105000 four times and no 110000 |
| GPU | **off** | SYS and GPU can pass the 1.5 A of DCDC1, next section | `cat /proc/device-tree/soc/gpu@1800000/status` gives `disabled` |

They are in `u-boot/dts/sun50i-h616-tau-zero.dts`. `check_pins.py` fails the build if the cap, the cooling map of a CPU, a shutdown trip or the GPU disable is
missing or looser, or if a thermal zone or its sensor is disabled. They hold only while Linux runs with this device tree. Do not raise the clock to make a benchmark pass: read the
input current first.

### GPU: measure, then enable

The device tree keeps the GPU off. Allwinner's guide gives 1.6 A at 0.94 V for SYS and GPU together, and DCDC1 of the AXP313A is
rated 1.5 A. SYS alone is not published, so it is measured here. The pass limits below are 10 % under the rating because the method
is only that good. Do sections 1 to 8 first.

Setup:
- Bench supply at TYPEC1 with a current reading, set so that **TP2 (+5V) reads 5.0 V**. Meters on TP2 and TP8 (VDD_SYS).
- DCDC1 current from the voltage across its inductor LP1: 10 k from LP1 pad 1 (the switching side) to a 1 uF capacitor whose other
  end is on TP8. The millivoltmeter across the capacitor then reads the mean drop, current times the resistance of LP1 (25 mOhm typical, 30 at most).
- Calibrate: note the reading, hang 1.8 ohm 1 W from TP8 to GND (0.5 A at 0.9 V), note it again. Resistance of LP1 = change in V / load current.
  Repeat with LP1 warm. Copper gains 0.4 % per kelvin.

| Step | Do | Pass | If not |
|---|---|---|---|
| 1 | GPU off, CPU idle: DCDC1 current, input current, TP8 | TP8 0.81 to 0.99 V | stop |
| 2 | **After section 0.3.** GPU off, all at once for 30 min: `memtester`, four CPU loads, Wi-Fi `iperf3`, SD read, USB copy. Note the highest DCDC1 current, **I_SYS** | I_SYS under 1.0 A, so that 0.35 A is left for the GPU | leave the GPU off |
| 3 | Switch the GPU on for one boot, at the U-Boot prompt: `load mmc 0:1 ${fdt_addr_r} /dtb/allwinner/sun50i-h616-tau-zero.dtb; fdt addr ${fdt_addr_r}; fdt set /soc/gpu@1800000 status okay`, then load `/Image` and `booti` as in `boot.scr` | `dmesg` shows panfrost and no fault | leave it off |
| 4 | GPU load only, off screen: `glmark2-es2-drm --off-screen` in a loop, 10 min | DCDC1 under **1.35 A**, TP8 at least 0.81 V | leave it off |
| 5 | Steps 2 and 4 together, 30 min, at the warmest air the product is meant for | DCDC1 under 1.35 A, TP8 at least 0.81 V, input under **2.29 A** (lowest eFuse limit), +5V on TP2 with the real supply and cable at least 4.64 V with 4.845 V at the TYPEC1 plug, 4.77 V with 5.0 V, 4.90 V with 5.1 V (the floors of waiver 10 in `docs/WAIVERS.md`, rounded up. TYPEC2, HDMI, J1 and the header keep their 4.75 V behind U8), every zone in `/sys/class/thermal/thermal_zone*/temp` under 95000 | leave it off |

Then enable it for good. That is a decision with the five readings in `docs/fab/electrical/TABLES.md`: set `status = "okay"` in the `&gpu`
node of `u-boot/dts/sun50i-h616-tau-zero.dts`, change the GPU rule in `check_power()` of `check_pins.py`, which rejects it until then, and run `build.sh`. One board shows only itself: repeat step 5 on a second one before a batch.
There is no lower GPU clock to fall back on: mainline v7.4 has no GPU operating points for this chip.

## 10. Automatic checks

- `build.sh` runs `check_pins.py` against the schematic netlist (kicad-cli export) and fails the build on any mismatch.
- `tests/test_drivers.py` looks for a built-in driver for every enabled device of the Linux device tree. `tests/test_qemu.sh` starts the kernel and the root file system on a machine of QEMU, which is not an H616.
- `tests/test_image.sh` reads the finished card image back: SPL, U-Boot, kernel, device tree, root file system, radio files, and every file that `boot.cmd` loads.
- `tests/test_check_pins.sh` mutates the device trees, defconfig and netlist (126 cases) and requires each to be rejected; 2 more runs take the unmodified inputs and must pass.

## 11. First-board measurements (checklist R9)

Owner decisions 4 of 28 Dec, 6 of 29 Dec, those of 30 Dec and those of 1 Jan: these values can only be found on a real board. "Accepted by the owner, not proven" at a step means that the owner took the risk of ordering without a proof. The step still decides. **No more boards are ordered until the steps of the points accepted on 1 Jan have passed: section 5, 11.12, 11.16, 11.22, 11.23, 11.32 and 11.33.** A bad result there can cost the whole first batch. Each step has a limit. **Write down the reading, the board number, the room temperature and the instrument** (log sheet in 0.2).
Order: step 11.2 is done at the very first power-up, together with section 1. The rest follows sections 1 to 8. A reading outside "Pass" is a finding for the owner, also when the board seems to work. At "Stop" remove the power.
Source letters (H, X, D, C, K ...) and page numbers are those of `docs/fab/electrical/TABLES.md`. **Before the first step with "all loads": section 0.3.** "All loads" is step 2 of section 9: memtester, four CPU loads, Wi-Fi `iperf3`, SD read, USB copy.

### 11.1 Voltage spikes at U8

For waivers 19 and 20 in `docs/WAIVERS.md`: C45 and C46 sit further from U8 than in TI's drawing.
- **Instrument:** oscilloscope with at least 500 MHz and a 10x probe of the same bandwidth, tip and ground spring only, no ground lead, full bandwidth.
- **Method:** tip on U8 pin 10 (input, +5V), ground spring on U8 pin 8. Then tip on pin 6 (output, +5V1). At each pin: 100 captures at power-on, and one minute with peak hold under all loads with 0.5 A on TYPEC2. Source 5.1 V.
- **Pass:** highest peak plus the error of scope and probe at most **6.0 V**, lowest not under **-0.3 V**, at both pins.
- **Load step of U8:** 20 MHz bandwidth, 10x probe, ground spring, DC coupled, at C46. Switch 0.5 A on TYPEC2 on and off 20 times, 1 s each. Pass: always **4.75 to 5.25 V**, and each step settles without an oscillation that stays.
  Reason: C46 and C47 keep 8.4 uF of TI's 7 uF by the typical bias curve, and 5.4 to 6.4 uF at a small signal (TABLES section 2b). The 20 steps are our own choice.
- **Stop:** any peak over 6.0 V or under -0.3 V, or +5V1 that goes on oscillating. Do not run U8 under load again before the cause is mended.
- **Source:** TI TPS63802 data sheet SLVSEU9D, section 8.1 p5, absolute maximum of VIN and VOUT.

### 11.2 PMIC factory voltages and start order

TABLES section 8 row 2. TABLES section 8 row 19. The first power-up can cost this board: the owner accepts that. Test one board only.
- **Instrument:** 4-channel oscilloscope, 10x probes, single shot. SD card out, SPI flash blank, bench supply at 300 mA.
- **Method:** capture 1 at plug-in: TP6 (+1V35), TP5 (+1V8), TP4 (VCC_IO), TP8 (VDD_SYS). Capture 2: TP7 (VDD_CPU) in place of TP4. Start is where a rail passes 10 % of its end value.
  - VCC_IO against +1V8 (VCC_PLL), after section 5 has passed, supply of 5.0 V and 3 A, SD card in, serial console connected: 20 plug-ins with 10 s without power between them, TP4 and TP5 captured each time. For these two, start is the foot of the steep rise to the end value, so that a rail which the other one lifts does not count as started. After each plug-in type `version` at the U-Boot prompt.
- **Pass, voltages:** TP6 **0.80 to 1.45 V**, TP8 **0.81 to 0.99 V**, TP7 **0.81 to 1.10 V**, TP5 and TP4 as in section 1.
- **Pass, order:** VDD_SYS starts at least **8 ms** after +1V8 has reached 1.62 V. +1V35 does not reach 90 % before +1V8 has reached 1.62 V (at least **0 ms**).
- **Stop:** TP6 over **1.45 V**, TP7 over 1.10 V, TP8 over 1.0 V. TP6 over 1.575 V: do not power the other boards.
- **DDR3L supply and RESET:** the capture of step 11.24, part 1, fits here, with the same probes. Its limits and what follows from them stand there.
- **Pass, VCC_IO and +1V8 (VCC_PLL):** in **20 of 20** plug-ins U-Boot answers `version`; the starts are at most **64 ms** apart, either one first; and neither rail is over **0.40 V** before its own start.
- **Stop, VCC_IO and +1V8:** rails that come up without a boot (no rails at all: 11.18), or a rail over 0.40 V before its start: current flows through U1 from the rail that is up. Over 64 ms: the PMIC does not do what its sheet says. In each case write the captures down, no order of more boards, the owner decides.
- **Source:** H p35 (operating ranges), H p55 figure 5-42 (T1 at least 8 ms is "recommended", T4 at least 0), D p10, `docs/fab/electrical/DCDC3.md`.
- **Our own choice, not Allwinner's:** H p55 wants VCC_IO and VCC_PLL to start "at the same time to avoid the electric leakage" and gives no tolerance. 64 ms is only what the PMIC can do by its sheet, two steps of 32 ms (X p18): it shows that the PMIC works as described, not that 64 ms are harmless. 0.40 V is the level under which U10 is surely off (V p6), taken for both rails. The 20 starts are chosen as in 11.12. A leakage that does no visible harm is not found by this.

### 11.3 SYS current with the GPU off

TABLES section 8 row 3.
- **Instrument:** millivoltmeter with the RC filter across LP1, calibrated, as in section 9.
- **Method:** section 9, steps 1 and 2: all loads for 30 min, GPU off. Note the highest DCDC1 current and the lowest TP8.
- **Pass:** DCDC1 at most **1.35 A**, TP8 0.81 to 0.99 V. The GPU needs more room: section 9.
- **Stop:** over 1.35 A, or TP8 under 0.81 V.
- **Source:** X p10, 1.5 A for DCDC1, less 10 % for the error of the method. H p35 for the voltage.

### 11.4 Resistance of TYPEC2 VBUS to GND

TABLES section 8 row 6a. TI's sheet contradicts itself on whether U4 discharges its output when it is off.
- **Instrument:** second bench supply set to 5.0 V, 1.00 kOhm 1 % resistor, voltmeter with 10 MOhm.
- **Method:** board running, nothing in TYPEC2, USB1_VBUS at 0 V. Feed 5.0 V through the 1 kOhm into R49.1 (or CP27.1), GND to TP10. Read the voltage across the 1 kOhm after 10 s.
- **Pass:** at most **68 mV**, which is at least 72.4 kOhm.
- **Stop:** over 68 mV. Take the supply off. State in README that a cable or hub which brings its own 5 V must not be used on TYPEC2.
- **Source:** USB Type-C R2.5, table 4-2, PDF p152: at least 72.4 kOhm while no device is attached.

### 11.5 26 MHz crystal of the radio

TABLES section 8 row 8. The sum with ageing is 23 ppm against 20 ppm: an accepted shortfall, so the starting error has to be small.
- **Instrument:** spectrum analyser with a 10 MHz reference of at most 0.5 ppm error, antenna or probe near ANT1. A distribution with BlueZ on the card.
- **Method:** board at 25 +/-3 C, 10 min after start. `hciconfig hci0 up; hcitool cmd 0x08 0x001e 0x00 0x25 0x02` sends the Bluetooth LE test signal on 2402 MHz. Measure the centre of the signal. `hcitool cmd 0x08 0x001f` ends it.
- **Pass:** within **+/-7 ppm**, 2402 MHz +/-16.8 kHz.
- **If not:** 7 to 20 ppm: change CW20 and CW21 together (frequency too high: larger) and repeat. **Stop** over 20 ppm: do not use the radio.
- **Source:** C p15, +/-20 ppm in total, less 10 ppm over temperature and 3 ppm ageing of the crystal (C136078 p1).

### 11.6 Load capacitors of both crystals

TABLES section 8 row 8a. A probe on a crystal shifts it, so both clocks are measured through what they drive.
- **Instrument:** for 26 MHz as in 11.5. For 24 MHz a PC with its clock held by NTP, on the UART console.
- **Method:** 24 MHz: board at 25 +/-3 C with no network. Let the PC store `cat /proc/uptime` with its own time stamp every 10 s for at least 3 h. Error = slope of uptime against PC time, less 1.
- **Pass:** 24 MHz within **+/-16 ppm** (0.17 s in 3 h). 26 MHz within +/-7 ppm (11.5).
- **If not:** change CS1 and CS2 together, or CW20 and CW21, and repeat. **Stop** over 20 ppm: no USB or HDMI judgement on this board before it is trimmed.
- **Source:** H p38 and G p7, +/-20 ppm at 25 C, less 4 ppm for the method (40 ms of time stamp error in 3 h). C p15 for 26 MHz.

### 11.7 SoC and DRAM temperature

TABLES section 8 row 9. Slowing down is fine (owner decision 3). A shutdown is not.
- **Instrument:** the sensors in the SoC, a thin type K thermocouple glued to UD1, thermometer for the air 10 cm beside the board, power reading at TYPEC1.
- **Method:** only if section 0.3 allows full load without a heatsink: open board, still air, no heatsink, HDMI on, all loads for 60 min. Every minute store `/sys/class/thermal/thermal_zone*/temp`, `scaling_cur_freq`, UD1, air and input power. Corrected value = reading + (40 C - air).
- **Pass:** no shutdown, every zone corrected under **105 C**, UD1 corrected at most **95 C**.
- **Stop:** a zone at 105 C (Linux switches off by itself) or UD1 at 95 C. Repeat with the heatsink of README. If that fails too, README needs a lower limit for the air.
- **Source:** H p35, 110 C, less 5 C of its sensor. D p44, 95 C with refresh every 3.9 us. The readings then replace section 5a of TABLES.

### 11.8 Output of the Wi-Fi buck, LW1

TABLES section 8 row 11. AMPAK gives no value for LW1.
- **Instrument:** voltmeter, oscilloscope with ground spring at 20 MHz bandwidth.
- **Method:** at CW22.1 (WL_BUCK_OUT) against its ground pad. First with Wi-Fi idle, then while `iperf3` sends for 5 min.
- **Pass:** **1.30 to 1.404 V**, ripple at most **20 mV** peak to peak.
- **Stop:** under 1.30 V or over 1.50 V while sending. Between 1.404 and 1.50 V, or with more ripple: repeat with 2.2 uH, the value of the bare chip (C p10).
- **Source:** C tables 35, 37 and 38 (p74 on): 1.35 V +/-4 % and the inputs that it feeds.

### 11.9 Antenna matching and channel 13

TABLES section 8 row 12. Fitted is ANT1 Abracon AANI-CH-0070 with R10 5.1 pF and CW29 2.2 nH; CW28 stays empty. The antenna layout is checked before the order.
- **Instrument:** vector network analyser for 2.4 GHz, calibrated at the end of a thin 50 Ohm coaxial cable.
- **Expect to tune.** Calculated before tuning, at R10.1: Abracon 4.3 dB at worst and 7.4 dB median, Johanson 8.1 dB, less if our ground shifts the antenna (TABLES section 6b). No fixed set of parts is sure to reach 6.0 dB.
- **Parts:** Abracon AANI-CH-0070: R10 5.1 pF, CW29 2.2 nH, CW28 empty. Johanson: R10 0 Ohm, CW28 and CW29 empty.
- **Method:** board off, in its final position, nothing within 30 cm. Remove R10 and CW29. Cable centre to R10.2, shield to the nearest ground. Measure S11 of the bare antenna, size and phase, from 2400 to 2483.5 MHz. Choose the parts from this curve (Smith chart, or `worst` in `tools/rescope/antenna_match.py`). Fit CW29. Lift R10 at R10.1, cable to its free end, and measure again. Then refit R10, and CW28 if chosen.
- **Tuning range:** R10 a capacitor of 2.7 to 33 pF, CW29 a coil of 1.0 to 4.7 nH, CW28 empty or 0.5 to 2.2 pF. **No coil at CW28**: it would join the RF pin of the radio to GND for DC, and AMPAK does not say whether that is allowed.
- **Pass:** return loss at least **6.0 dB** at every point from 2400 to 2480 MHz.
- **Stop:** under 6.0 dB after tuning: no radio test and no range statement for this board.
- **Channel 13:** note the return loss up to 2483.5 MHz, no limit. If it is under 6.0 dB, set a country without channel 13 (`iw reg set US`). `iw phy` must then show 2472 MHz as disabled.
- **Source:** Johanson 2450AT07A0100001T p1, 2400 to 2480 MHz, p3 and p4. Abracon AANI-CH-0070 p2, p5, p6 and p10.

### 11.10 Reset delay and AVCC order

TABLES section 8 row 15.
- **Instrument:** 4-channel oscilloscope, 10x probes. Channel 1 always on RESET at the SoC side of RS1 (U1.A16), rising.
- **Method:** plug-in, three captures: +3V3 (TP3), VCC_IO (TP4), +1V8 (TP5). Then +1V8_AVCC (C57.1), +1V35 (TP6), VDD_SYS (TP8). Then VDD_CPU (TP7), +1V8_AVCC, VDD_SYS. Repeat each ten times and take the worst.
- **Pass:** RESET passes 0.54 V at least **8 ms** after the last rail has reached 90 %. +1V8_AVCC is at 1.62 V before VDD_SYS starts (at least **0 ms**).
- **Stop:** under 8 ms, or AVCC later than VDD_SYS. Do not judge boot faults on this board before it is mended. CS3 may not simply be made larger: the PMIC watches this line.
- **Source:** H p55 figure 5-42 (T2 at least 8 ms, next group only at 90 to 110 %), H p36 (low is up to 0.3 x 1.8 V = 0.54 V).

### 11.11 Input current, +5V, heat of U2 and U8

TABLES section 8 row 16. TABLES section 8 row 20. Waiver 17 is checked here too (voltage at J1). The input current alone does not show the efficiency, because nobody knows how much the loads really take. So the output power is measured too.
- **Instrument:** ammeter at TYPEC1, voltmeter, two thin type K thermocouples glued to U2 and U8 and a third to move between the inductors, electronic load. For the efficiency four RC filters and a millivoltmeter as in section 9.
- **Method:** three parts. Current, voltage and heat: all loads and HDMI for 30 min. **All at the same time:** `memtester` (DRAM), four CPU loads, `iperf3` **sending** (radio) and SD read, or the current of the board is not seen. **The current counts only while `scaling_cur_freq` shows 1008000:** from 70 C on the CPU slows down and takes less. Read it in the first minutes from cold, or with a fan on U1. Read the heat without a fan if section 0.3 allows it, else with heatsink and fan, and say so. Nothing on TYPEC2, so that the load may take the whole accessory budget: 0.52 A on the 5 V pins of J1, and on its 3.3 V pin 0 A with 4.845 V at the TYPEC1 plug, 0.07 A with 5.0 V, 0.14 A with 5.1 V. Measure at all three plug voltages.
  - Efficiency of PMIC and U3 together: 4.845 V at the TYPEC1 plug. HDMI, TYPEC2, J1 and DP40 empty, so that U8 delivers nothing. All loads without the USB copy, 10 min. The filter of section 9 across LP1, LP2, LP3 and L2: 10 k at pad 1, capacitor to TP8, TP7, TP6 and TP3. Current = reading / resistance of the inductor. Calibrate each inductor as in section 9 with a known load of about 0.5 A at the U-Boot prompt, and correct for its temperature, 0.4 % per kelvin. Efficiency = sum of the four (current x voltage at TP8, TP7, TP6, TP3) / (input current x voltage at TP2), all averaged over the same minute.
  - Efficiency of U3 alone: 4.845 V at the plug, HDMI, TYPEC2, J1 and DP40 empty, board idle at the U-Boot prompt, so that nothing changes by itself. Read the input current and TP2 without a load, then with **0.74 A** drawn from L2.2 to the GND of U3 for 1 min. Efficiency = 0.74 A x voltage at L2.2 / rise of (input current x voltage at TP2).
- **Pass, current:** under **2.29 A** at each of the three.
- **Pass, voltage:** TP2 at least **4.64 V** (4.845 V at the plug), **4.77 V** (5.0 V), **4.90 V** (5.1 V). J1 pin 1 (or C51.1) at least **4.75 V**.
- **Pass, heat:** U2 case plus (40 C - air) at most **105 C**. U8 case plus (50 C - air) at most **120 C**.
- **Pass, efficiency:** PMIC and U3 together at least **77 %**, U3 alone at least **86 %**.
- **Stop:** 2.29 A, 105 C at U2, 120 C at U8, or a voltage under its limit. Lower the accessory budget in README and below before anybody uses the board.
- **Stop, efficiency:** under 77 % together: at the full load that we planned the input would pass the lowest limit of U6. Lower the budget or the CPU clock cap, also if the current above has passed. Under 86 % for U3: lower the 0.17 A of the 3.3 V pins in README and below. No order of more boards before.
- **Source:** current: lowest limit of U6, 2.299 A (E p9, p30). +5V: waiver 10. J1: USB 2.0 7.2.1. U2: 125 C (X p16) less 12.32 C/W (X p10) x 1.6 W. U8: 125 C (K p5) less 5 C for the junction and the thermocouple. 77 %: `docs/fab/electrical/STARTUP.md`, 5.77 W of load at 4.845 V; at 76 % U6 limits. 86 % at 0.74 A and 3.40 V: heat of U3, TABLES section 1a. The outputs of the two PMIC regulators for 3.3 and 1.8 V are not measured, so the true efficiency is higher than the reading, by about 4 points at the planned 0.3 W. That is meant to cover the error of the method, about 3 points (estimate). The method is our choice.

### 11.12 Start and load step of VDD_SYS with C54

Accepted by the owner, not proven (1 Jan, point A, Q1): the load step of VDD_SYS. TABLES section 2d. X-Powers gives no largest capacitance and no soft-start time. C54 is 47 uF.
- **Instrument:** oscilloscope at 20 MHz bandwidth, 10x probe, ground spring, at C54. Channel 2 on +5V (TP2).
- **Method:** start: 20 plug-ins, single shot, 100 ms. Load step: under Linux, GPU off, start and stop `memtester 200M` and four busy loops together (section 1) 100 times, 1 s on and 1 s off, DC coupled, lowest and highest value held. Ripple: AC coupled, all loads.
- **Pass, start:** 20 of 20 starts rise once, without a step back, highest value under **0.99 V**.
- **Finding, not a failure:** a clean rise that takes more than 2 ms from 10 to 90 %. Write the time down and compare it with the start order of 11.2.
- **Pass, load:** always **0.81 to 0.99 V**, ripple at most **90 mV** peak to peak.
- **Stop:** the rail falls and starts again, or leaves 0.81 to 0.99 V. Fit the 22 uF part (C59461) at C54 and repeat. The GPU stays off with it. Still outside: a lower memory clock, as in section 5. That is no pass, the owner decides. No order of more boards before.
- **Source:** H p35 for the voltage, G p9 for the ripple. The 20 starts are our own choice, and so are the 100 load steps and the 2 ms: that is the shortest start step of the PMIC (X p18), so a faster rail is up before the next one starts. X p26 names only the lowest capacitance, 10 uF.

### 11.13 Restart after a short loss of power

TABLES section 8 row 21. X-Powers does not publish how the AXP313A starts again after an undervoltage or a bad plug contact.
- **Instrument:** bench supply, 5.0 V and 3 A, with a MOSFET switch in the positive lead driven by a pulse generator. 4-channel oscilloscope.
- **Method:** SD card out, serial console connected (section 2), board idle at the U-Boot prompt. After every break press Enter and type `version`. Channels: +5V (TP2), VDD_SYS (TP8), +3V3 (TP3), RESET (RS1.2); once more with +1V35 (TP6) and +1V8 (TP5). Break the supply for **1, 10, 30, 100, 300 and 1000 ms**, 10 times each. Then let it rise from 0 to 5 V in 1 s, 10 times.
- **Pass:** 60 of 60 breaks and 10 of 10 slow rises: within **1 s** after the supply is back every rail is inside section 1 and RESET is high, or the board never stopped. **And after each of the 70 the U-Boot console answers `version`** within 10 s of the supply coming back. If it stopped, RESET rises at least **8 ms** after the last rail. TP6 never over **1.45 V**.
- **If not:** pull the plug for 10 s and start again, 10 of 10. If that works, README must say so: "after a loss of power wait 10 s". The step is still not passed, the owner decides.
- **Rails and RESET good, but no answer on the console:** not passed. Note what the console printed last and whether SW1 brings it back.
- **Stop:** TP6 over 1.45 V, or no start after 10 s without power. No order of more boards before the cause is known.
- **Source:** H p55 (8 ms), DCDC3.md (1.45 V). 1 s, 10 s, the lengths and the number of the breaks are our choice: U6 tries again after 110 ms (E p11), its ramp takes up to 26 ms (STARTUP.md), the PMIC at most 3 x 32 + 32 ms (X p15, p18).

### 11.14 Noise of DDR_VREF and memory test

For the drafts B1a, B1b and V1 to V4 in `docs/fab/COMMON_ROWS.md`, if they are accepted: DDR_VREF and the DDR lines have less space than Allwinner's guide asks (4 and 2 track widths).
- **Instrument:** two multimeters with 0.1 mV resolution and at least 10 MOhm input. Oscilloscope with at least 500 MHz and a **solder-in probe or a power-rail probe** of the same bandwidth, its tip and ground wires soldered and at most 5 mm long. CD14 and CD15 are 0201 parts with pads of 0.3 x 0.35 mm: a hand-held tip slips and shorts them.
- **Method:** four parts.
  - DC: under all loads, the average over 1 s. Read DDR_VREF and +1V35 (TP6) **at the same time** with the two meters, first at CD14 (ball H1), then at CD15 (ball M8). Divide the pairs, because +1V35 moves with the load. Before that both meters on TP6 must agree within 1 mV.
  - Noise floor: tip and ground both on the GND pad of the capacitor, AC coupled, full bandwidth, all loads, highest and lowest value held for 10 minutes. It must stay under 4 mV on either side, otherwise use a better probe.
  - Noise: the same settings, the same load and again 10 minutes, tip on the DDR_VREF pad. Floor and noise at CD14, then both at CD15, with `memtester 400M` running all the time. Do not use TP9, it hangs on a thin track of its own.
  - Memory: at 480 MHz, the clock of the recorded image, once cold and once after 30 minutes under all loads: `mtest` of section 5 step 1, then `memtester 400M 20` under all loads.
- **Pass, DC:** VREF is **0.490 to 0.510** of +1V35 at both capacitors, 0.662 to 0.688 V at 1.35 V. This is tighter than the 3 % of section 1 step 9.
- **Pass, noise:** highest and lowest value each at most **1.0 %** of +1V35 from the average, **13.5 mV** at 1.35 V, floor included.
- **Pass, memory:** **0 errors** in both runs.
- **Stop:** any memory error, noise over the limit, or a VREF average outside 0.490 to 0.510 of +1V35. For the average check RD2, RD3 and leakage at CD14 and CD15 first. Do not order more boards. Repeat at 408 MHz (section 5 step 4) to see whether it depends on the clock. A lower clock is no pass: the drafts then go back to the owner.
- **Source:** Samsung K4B4G1646E Rev 1.1, Table 7 p11 (commands) and Table 9 p12 (data), note 3 of each (0.49 to 0.51 VDD, peak noise at most +/-1 % VDD) and section 8.2 p13 (average over about 1 s). The floor of 4 mV, 1 mV between the meters, the 10 minutes and the 20 rounds are our choice. The balls themselves cannot be reached, so the noise at the ball can be higher.

### 11.15 3.3 V at the header under its whole budget

`tools/rescope/supply_crossing.py` calculates 71.1 mV for the copper to DP40. That sum holds 30 mV of our own for the load and line regulation of U3: the SY8089 data sheet gives none, so nothing proves them before this step.
- **Instrument:** electronic load, multimeter with 1 mV resolution at each contact itself, not at the clips of the load.
- **Method:** 5.0 V at the TYPEC1 plug, all loads, nothing else on J1, DP40 and TYPEC2. Draw **0.17 A**, the whole budget of the 3.3 V pins, from DP40.17 to DP40.20 for 5 min and measure there. Then from DP40.1 to DP40.6 and measure there. In both cases also measure L2.2 to the GND of U3, with the 0.17 A and without. Repeat with 4.845 and 5.1 V at the plug, 1 min each.
- **Pass:** at least **3.135 V** at DP40.17 and at DP40.1, at each of the three plug voltages.
- **Finding, not a failure:** U3 itself falls by more than 30 mV between without and with the load, or between the plug voltages. Then the reserve is too small for a part with the lowest reference: put the reading into the calculation and run it again.
- **Stop:** under 3.135 V. Lower the 3.3 V budget in README and below before anybody uses the header.
- **Source:** 3.135 V is 3.3 V - 5 %, Raspberry Pi Compute Module 5 data sheet, pin table p 19. That it holds for the header is our choice, no document found gives a value. 0.17 A: README.

### 11.16 SDIO levels at the radio without external pull-ups

Accepted by the owner, not proven (1 Jan, point A, Q5): D2 has no GND beside it on 6.37 mm, calculated peak 0.30 V, up to 0.61 V with a stronger output. **His order if it is over: larger series resistors first, Wi-Fi off only if that does not help.** TABLES section 6a. RW1 to RW5 are gone, the pull-ups inside U1 hold CMD (PG1) and D0 to D3 (PG2 to PG5). Lines at UW1: 16 CMD, 18 D0, 19 D1, 14 D2, 15 D3, 17 CLK.
- **Instrument:** oscilloscope with at least 500 MHz and an active probe of at most 1 pF, ground spring, on the lands of UW1. Multimeter, 10.0 kOhm 1 % resistor. For part 3 a distribution with `iperf3` and a second computer on the same network.
- **Method:** four parts.
  1. Pull-ups, at the U-Boot prompt, radio off: `md.l 0x300b0f4 1`. Then `mw.l 0x300b0d8 0` makes PG0 to PG7 inputs. On each of the five lines hold the 10.0k from the line to GND and read V; the pull-up is 10.0 kOhm x (+3V3 / V - 1). Then for each line n = 1 to 5: `gpio clear PGn`, then `mw.l 0x300b0d8 0`, and catch the rise. Do not use `gpio input`: it switches the pull-up off. Reset the board afterwards.
  2. Start: trigger on the rise of WL_REG_ON (R15.1), watch D2 from 10 ms before to 200 ms after.
  3. Traffic, under Linux: `cat /sys/kernel/debug/mmc1/ios` must show `actual clock:` at most 40000000 Hz, 4 bits and high speed. The line `clock:` is only what was asked for. The firmware sets it: 40 MHz, clock at `drive-strength` 40, CMD and D0 to D3 at 10, the lowest. `iperf3` for 10 min in each direction, then `dmesg`. Meanwhile look at CLK, CMD and D0 to D3, at the radio for data that U1 sends.
  4. Overshoot, during part 3. First the clock: oscilloscope **and** probe of at least 1 GHz, probe at most 1 pF, ground wire at most 5 mm to the nearest GND land of UW1. CLK at UW1.17 and +3V3 at UW1.9 at the same time, highest and lowest value held for 10 min.
     Then the same for WL_SDIO_D0, and after it CMD, D1, D2 and D3, with the same probe and ground wire, 10 min each, while U1 sends (`iperf3` from the board to the second computer). D0 at UW1.18, CMD at UW1.16, D1 at UW1.19, D2 at UW1.14, D3 at UW1.15. Only this direction counts at UW1: at the sending end the wave looks different.
     **Not measured: the wave at U1 when the radio sends.** By calculation 0.13 V over the supply at most, with RW11 to RW15. D2 with crosstalk: 0.26 V on `h15f`, md5 1980e4c3, limit 0.3 V. On the route planned for h14 D1 and D3 have no via, and those of CMD, D0 and D2 lie under solder mask. Only the error count of part 3 stands for this direction.
- **Pass 1:** the register ends in 0x554 or 0x555. Each pull-up **12 to 18 kOhm**. Idle level at least **2.31 V**. Rise from 10 to 90 % at most **1.6 us**.
- **Pass 2:** D2 at least **2.31 V** when WL_REG_ON rises, and never low until the first command.
- **Pass 3:** high at least **2.31 V**, low at most **0.66 V**, clock edges at most **3 ns**, data stable **6 ns** before and **2 ns** after the rising clock edge. `dmesg` has **0 errors** on mmc1: no `data error, sending stop command`, no `sdio error`, no `CMD53 ... failed`, no timeout.
- **Pass 4:** UW1.17 at most **0.50 V** above +3V3 and at least **-0.50 V**; clock high (over 0.7 of +3V3) and low (under 0.2) at least **7 ns** each. Each data line and CMD at UW1 at most **0.50 V** above +3V3 and at least **-0.50 V**.
- **Stop, part 4:** CLK, CMD or a data line at UW1 over 0.50 V or under -0.50 V. That is outside the absolute maximum rating of the radio: end the transfer and take the board off the power. **First the larger resistor below, Wi-Fi stays off only if that does not help.** A lower `max-frequency` does not lower an overshoot. No order of more boards before the owner has decided.
  - **The clock is over.** By calculation it has no overshoot at all. First remedy: R33 from 33 to 47 Ohm, C273279 (Yageo RC0201FR-0747RL), same 0201 land, then parts 3 and 4 again. Clock low stays at 9.46 ns by calculation. Second remedy: `drive-strength` of the clock pin alone (`mmc1-clk-pin`, PG0) from 40 to 30, calculated clock low 8.88 ns. Not at 50 MHz: there the same level gives 6.62 ns, under the 7. Still over: Wi-Fi stays off, a finding for the owner.
  - **CMD or a data line is over.** By calculation at most 0.15 V on CMD, D0, D1 and D3 with the 100 Ohm in each line (RW11 D0, RW12 D1, RW13 D2, RW14 D3, RW15 CMD), if the driver of U1 has 35 Ohm. **D2 is higher and not proven:** on `h15f`, md5 1980e4c3, up to 0.13 V, with crosstalk up to 0.30 V; with a driver of 25 Ohm up to 0.44 and 0.61 V. First check that the resistor is fitted and has its value, board off. **Remedy: a larger resistor in all five lines**, same 0201 land. The value is calculated first: the set-up has about 1.0 ns to spare (D2, at least 7.0 of 6 ns). Then parts 3 and 4 again. The firmware has no remedy, these pins already have the lowest level. Still over: Wi-Fi stays off, a finding for the owner.
- **Finding, not a bad part:** a pull-up that reads 18 to 20 kOhm. 10 uA of leakage, which H p36 allows, makes a good 18 kOhm read 19.6 kOhm. Write it down.
- **Finding, not a failure:** idle under 3.0 V, or a rise over 1.0 us: more leakage or more capacitance than calculated.
- **Stop:** a pull-up outside 10 to 100 kOhm, D2 low at the start, or any error in `dmesg`. Errors with every peak of part 4 inside: the data lines may be too weak. Take the steps "Errors, but clean peaks" of 11.29, with the names of the radio. Clean only at 25 MHz: the finding for the owner is a slower Wi-Fi, no pass. No order of more boards before.
- **Source:** C p54 (10 to 100 kOhm), C p57 (D2), C p82 (edges, setup, hold; 0.7 and 0.2 of VDDIO at 3.3 V; at most 40 pF per line, which with 18 kOhm gives the 1.6 us), H p36 (12 to 18 kOhm, 0.7 of VCC_IO). Part 4: C p60 (VDDIO + 0.5 V, -0.5 V, at most 25 % of the time; we take no time at all), C p82 (7 ns). Calculated figures: TABLES section 9, without crosstalk. Its 1 GHz and 5 mm are our choice. The driver reports a CRC error only as `data error` or as error -110, so all errors count. The 10 minutes are our choice.

### 11.17 Rails after `poweroff`

`poweroff` tells the PMIC to switch off (X p16). VCC_IO then falls, and with it PMU_IRQ_N through R42. "IRQ low for 16 ms" is a start source in some factory settings (X p15), so the board may start again by itself. Needs a Linux system on the SD card.
- **Instrument:** oscilloscope or logger on TP4 (VCC_IO), TP8 (VDD_SYS) and TP3 (+3V3), 2 minutes long. Serial console.
- **Method:** nothing on HDMI, TYPEC2, J1 and DP40. Run `poweroff`, leave the plug in. Three times. Then once with a running HDMI display, and measure step 6b of section 1 as well.
- **Pass:** each time all three rails are under **0.1 V** within 10 s and stay there for **1 minute**.
- **They come back:** at the next U-Boot prompt read REG00H as in 11.18. Bit 3: IRQ started it. Then `poweroff` is only a restart on this board: README keeps "pull the plug", and the next board needs R42 on a supply that stays on, or no link from IRQ to a rail that falls. That is a change of the schematic and needs its own check.
- **They stay between 0.1 V and their value:** something feeds them. Take the display and the serial adapter off and repeat.
- **Stop:** do not plug anything into J1 or DP40 after `poweroff` before this step has passed, and also then pull the plug first.
- **Source:** X p15, p16, p20. 0.1 V, 10 s, 1 minute and the three runs are our choice.

### 11.18 Start at plug-in

TABLES section 8 row 22. Boards with the same circuit start by themselves, but the start source is a factory option (X p15) and nobody publishes that of our lot. The owner accepts this risk (29 Dec).
- **Instrument:** supply of 5.0 V and 3 A, multimeter or oscilloscope on TP4 (VCC_IO), serial console.
- **Method:** after section 5 has passed, SD card in, nothing on J1 and DP40. Plug in at TYPEC1, wait for the U-Boot prompt, pull the plug, wait 10 s. 20 times. **Never touch TP13, SW1 or J1.18.** The 20 plug-ins of 11.2 count if they were done this way.
- **Record, the start source:** once, at the U-Boot prompt: `i2c bus`, `i2c dev N` with N of the PMIC's bus, `i2c md 0x36 0 1`. REG00H bit 0: VIN, bit 2: PWRON, bit 3: IRQ low (X p20).
- **Record, +5V and +5V1 at each of the 20 plug-ins:** oscilloscope at TP2 and C46.1, trigger on TP2 rising through 3 V, 2 ms per division, at least 1 Msample/s, so that the start of +5V1 can be enlarged. Write down three things: how often +5V1 starts to rise, the lowest +5V after it has passed 4.5 V, and the end value of +5V1. Once more with a source of 4.845 V at the plug, 5 plug-ins. Calculated worst case: 4.00 V, and up to six starts of U8 (`docs/fab/electrical/TABLES.md` 2f). The count is a record, no pass limit.
- **Pass, +5V and +5V1:** lowest +5V after it has passed 4.5 V at least **3.94 V**. **20 of 20** starts end at 5.04 V nominal on +5V1, 4.95 to 5.20 V. More than six starts of +5V1, or a +5V1 that does not settle, is a finding too. Else: nothing on TYPEC2, HDMI, J1 or the header; a finding for the owner, and no order of more boards before the cause is known.
- **Pass:** **20 of 20** plug-ins start the board: TP4 at 3.2 to 3.4 V and a U-Boot prompt.
- **No start (+5V at TP2, TP4 stays at 0 V):** with a wire, touch **TP13** (back, KiCad 125.92, 108.97) to the GND pad **TP10** (back, KiCad 122.91, 101.35, 8.2 mm away) for about **1 s and let go**, once more for 3 s if nothing happens. **Never hold it for 6 s or more, and never fit a permanent strap** from PWRON to GND: the PMIC then switches off and stays off. Write down how many of the 20 plug-ins started and how long a touch it took.
- **After a fail:** R9.19 stays open. If the touch works, the board is usable: README then says "touch TP13 to GND for about 1 s at each plug-in" in place of "expected". Try a second board, as the setting belongs to the lot. The owner decides before more boards are ordered.
- **Stop:** the touch does not start it either. Then this is not the start source: pull the plug and check +5V at U2, the solder of U2 and a short on each rail (section 1).
- **Source:** X p15, p16, p20, TABLES.md 2a. 20 plug-ins and the 10 s are our choice, as in 11.2.

### 11.19 AVCC while the PMIC is off

TABLES section 2a, row "AVCC off while the PMIC is off". TABLES section 8 row 23. The owner accepts that a bad result could cost this board (30 Dec). A running display can push current through U1 into +1V8. Above 0.4 V there, U10 may switch AVCC on while the other rails of U1 are off.
- **Instrument:** two multimeters or an oscilloscope, on TP5 (+1V8) and C57.1 (+1V8_AVCC). HDMI cable and a display that shows a picture from another source, better two of different makers.
- **Method:** after 11.17. `poweroff`, plug stays in, VCC_IO (TP4) at 0 V. Read both 10 s later: first with nothing on HDMI, then with each display plugged in and running, 1 minute each.
- **Pass:** AVCC (C57.1) at most **100 mV** and +1V8 (TP5) at most **400 mV** in every case.
- **Stop:** over either limit. Pull the HDMI cable at once. README then says "pull the HDMI cable before `poweroff`, and the plug after it", and no more boards are ordered before the owner has decided: the cure is a change of the schematic.
- **Source:** 400 mV: V p6, up to there U10 is surely off (EN at most 0.4 V). H p55 has AVCC in the first group. **100 mV on AVCC is our own choice, no source gives a number:** far above the error of a multimeter, far under the 1.764 V at which AVCC counts as on. 10 s and 1 minute are our choice too.

### 11.20 Rise of +3V3 at the radio

Accepted by the owner, not proven (30 Dec, second set, point A, Q1). Also covers the steps `ramp-io` and `ramp-vbat`. The radio wants VBAT and VDDIO to rise in 40 us or more. The sheet of U3 gives 1.2 ms, but only as a typical value.
- **Instrument:** oscilloscope, 10x probe with ground spring on TP3 (+3V3), 200 us and 5 ms windows.
- **Method:** plug-in, 10 s without power between two. 20 times. Measure from 10 to 90 % of the end value.
- **Pass:** at least **0.040 ms** in 20 of 20, one smooth rise.
- **Finding, not a failure:** outside 0.3 to 3 ms, which `rea/critical.json` assumes for the supply of Y3. Then calculate `tcxo-rc` again.
- **Stop:** faster than 0.040 ms. No order of more boards, the owner decides: U3 has no pin that sets the soft start, so the cure is a change of the schematic.
- **Source:** C p83 ("should not rise faster than 40 us"), B p4 (1.2 ms typical). 20 plug-ins are our choice.

### 11.21 Jitter of the 32.768 kHz clock

Accepted by the owner, not proven (30 Dec, second set, point A, Q2). The sheet of Y3 gives no jitter. The two sheets of the radio ask for different things, so both are checked.
- **Instrument:** oscilloscope with at least 1 GHz sampling of 1 s in one record or a time interval analyser, trigger noise under 0.2 ns. Probe of at most 1 pF at UW1.24, ground spring.
- **Method:** Wi-Fi traffic on. Take the time of each rising edge over 1 s, five times. (a) Largest deviation of one period from the mean. (b) Frequency of each period, less the mean, filtered to 300 Hz to 15 kHz, rms.
- **Pass:** (a) under **1 %** of the period (10 000 ppm, 305 ns). (b) under 1 Hz, which is 30 ppm or 0.9 ns of one period.
- **Finding, not a failure:** (a) passes and (b) does not, or the instrument is not good enough for (b). Write both down with the result of section 6.
- **Stop:** (a) fails. Look at the edge at UW1.24 and at the supply of Y3 first. The cure is another oscillator on the same land.
- **Source:** C table 4 (under 10 000 ppm), A p15 (under 1 Hz, 300 Hz to 15 kHz). How AMPAK measures it is not published, so (b) is our reading.

### 11.22 USB at high speed

Accepted by the owner, not proven (30 Dec, second set, point A, Q3), for USB2 and USB3, the impedance with assumed chip values included. USB0 and USB1: accepted by the owner, not proven (1 Jan, point F), on the condition of R9.23 before the order: calculated at most 800 ps outside 70 to 110 Ohm, with 10 pF in the SoC and 0.5 pF at an open contact. TABLES section 9 calculates 136 to 139 mV at the SoC in the worst case, the USB standard recommends 150 mV. Under 150 mV a receiver may take the signal for silence: the squelch lies between 100 and 150 mV (USB 2.0 table 7-7). The eye at a ball of U1 cannot be measured. So the test is the error count.
- **Instrument:** a USB 3 stick or SSD that runs at 480 Mbit/s, a 2 m cable and a 0.5 m cable, a breakout for J1, a PC. A file of 10 GB with random content and its SHA-256.
- **Method:** Linux, all loads. USB1 (TYPEC2) in both plug directions, USB3 (J1 pins 3, 4), USB2 (J1 pins 5, 6): write the file, drop the cache, read it back, compare. USB0 (TYPEC1): the SD card through `ums 0 mmc 0`, the same from the PC. Each with both cables. `lsusb -t` must show 480M, then `dmesg`.
- **Pass:** 480M on all four ports, equal SHA-256, and **0 errors**: no `reset high-speed`, no `device descriptor read`, no `error -71` and no fall to 12M.
- **Finding, not a failure:** errors with the 2 m cable alone. Then README names the longest cable that works.
- **Stop:** errors with the 0.5 m cable. The port is not promised at 480 Mbit/s, no order of more boards, the owner decides. **Way out for the first boards:** only devices that run at 12 Mbit/s on that port, such as a keyboard; README then says which port.
- **Source:** USB 2.0 section 7.1.2.2 (template 6, 150 mV, a recommendation). File size, cables and count are our choice; 10 GB show an error rate down to about 1 in 10^11 bits.

### 11.23 Ripple of the SoC supplies

Accepted by the owner, not proven (1 Jan, point A, Q1): VDD_CPU, VDD_SYS, +1V35 and +1V8. VCC_IO was not in the question. TABLES section 9: the capacitors do not cover the whole maximum of VDD_CPU as one step, and that of VCC_IO and +1V8 only with an assumed speed of the regulators. AVCC has its own step, 11.31.
- **Instrument:** oscilloscope at 20 MHz bandwidth, 10x probe with ground spring or a power-rail probe, at the capacitor of each rail next to U1. DC coupled for the lowest value, AC coupled for the ripple.
- **Method:** all loads for 10 minutes, then the load step of 11.12 (100 times), highest and lowest value held. Rails: VDD_CPU (C53), VCC_IO, +1V8, +1V35 (CS21), +3V3 at UW1 with radio and SD card starting. VDD_SYS is 11.12.
- **Pass:** peak to peak at most **90 mV** on VDD_CPU, **30 mV** on +1V8, **125 mV** on VCC_IO, +1V35 and +3V3, and every rail inside its row of section 1 all the time. VDD_CPU 0.81 to 1.10 V, +1V35 1.283 to 1.45 V.
- **Stop:** over a limit. **Way out:** lower the CPU clock in the device tree and repeat; for +1V35 the memory clock, as in section 5. A lower clock is no pass, the owner decides. No order of more boards before.
- **Source:** G p9 (ripple), H p35 and D p10 (ranges). 10 minutes and 100 steps are our choice.

### 11.24 DDR3L start

TABLES section 2a, row "DDR3L start". TABLES section 8 row 24. The owner accepts that a bad result could cost this board (30 Dec). Part 1 goes with 11.2, part 2 follows section 5, part 3 is step 11.14.
- **Instrument:** oscilloscope, two channels, 10x probes, 500 ms or more in one record. Serial console.
- **Method:** three parts.
  1. Rise. SD card with the image in, not FEL: without a loader the supply waits without end. Trigger on +5V, TP6 (+1V35) and RD6.1 (DDR_RST_N). Take the time from 0.3 V to 1.283 V on TP6, the wait at about 0.9 V included, and the time from there until RD6.1 rises. 10 plug-ins, 10 s without power between them.
  2. What the controller was told. At the U-Boot prompt `md.l 0x47fb0d0 1`. Bits 0 to 11 are the wait with CKE low after RESET, bits 16 to 25 the wait after CKE, both in units of 1024 clocks. CKE and the clock themselves cannot be probed.
  3. Memory test as in 11.14.
- **Pass 1:** the rise takes at most **200 ms** in 10 of 10, and RD6.1 stays low for at least **200 us** after 1.283 V.
- **Pass 2:** the word is **000200eb**: 0x0eb = 235 units, 0.5 ms counted in DRAM clocks (480 MHz) or 1.0 ms counted in half of them. Which of the two applies is not published, and both meet 0.5 ms. U-Boot patch `0003-sunxi-h616-ddr3-cke-wait.patch` writes it. An image without it leaves a value that nobody publishes: use the image with the patch.
- **Pass 3:** the memory test has **0 errors**.
- **Rise over 200 ms, memory test with 0 errors:** the step is not passed, but this board may be used.
  1. Write down all ten times and keep the captures.
  2. Make 20 cold starts, 10 s without power between them, each followed by `mtest 0x41000000 0x5c000000 0 1` with 0 errors. Do parts 1 and 3 on a second board.
  3. Order no more boards until the cure in the firmware was tried: SPL switches DCDC3 off (REG10H bit 2), waits until TP6 is under 0.3 V, sets 1.36 V and switches it on, so that the rise no longer contains the boot ROM. **Nobody has tried it**, and how fast TP6 falls is not published.
  4. The owner decides with these results.
- **Stop:** any memory error, whatever the rise is. Or RD6.1 high before TP6 is at 1.283 V. Or a word other than 000200eb with the patched image. No order of more boards.
- **Source:** JESD79-3 as printed in Winbond W634GU6MB A01 8.2.1 (200 ms, 200 us, 0.5 ms), D p10 (1.283 V), X REG10H. Allwinner documents no register of the controller. The meaning of the word is that of `dram_sun9i.h` in U-Boot. 10 plug-ins, 20 cold starts and the second board are our choice.

### 11.25 HDMI picture

Accepted by the owner, not proven (30 Dec, second set, point A, Q4). TABLES section 9: 720p60 and 1080p60 are over the eye mask in every case we assumed, but drive, edge and pad capacitance of U1 are not published. No bench instrument of ours sees the eye at 1.485 Gbit/s, so the picture is the test.
- **Instrument:** two displays of different makers, a passive HDMI cable of 2 m with a mini plug. A camera for the hours without a watcher.
- **Method:** Linux, a still test picture with grey areas and fine lines, and all loads running. On each display 1920x1080@60 for 1 hour, then 1280x720@60 for 1 hour. Watch the first and last 5 minutes of each hour, film the rest and look through it. `cat /sys/class/drm/card*-HDMI-A-1/modes` must list both modes.
- **Pass:** both modes on both displays, 4 runs of 1 hour, with **0 errors**: no dark or frozen picture, no "no signal", no loose dots, lines or wrong colours.
- **Finding, not a failure:** a fault that goes away with another cable of the same length. Repeat the hour with both cables.
- **Stop:** a fault in either mode on either display. 1080p60 is then not promised. Try 1280x720@60 as the first mode. No order of more boards, the owner decides.
- **Source:** the modes are those README names. HDMI 1.3a allows one wrong character in 10^9 on each lane, which at 1080p60 may be a dot every few seconds. We ask for none. Displays, cable, 1 hour and 0 errors are our own choice. The test shows that it works with these displays, not the eye.

### 11.26 RESET of the SoC while +1V35 is at its default

Accepted by the owner, not proven (30 Dec, second set, point A, Q7). TABLES section 8 row 25. TABLES section 2a, row "RESET of the SoC against +1V35". The loader raises +1V35 only after RESET, so this order is by design. H p55 asks for 90 % of the final voltage 8 ms before RESET.
- **Instrument:** oscilloscope, two channels, 10x probes. Serial console. Multimeter with 1 mA resolution in the 5 V supply.
- **Method:** the captures of 11.24, part 1: read TP6 (+1V35) at the moment AP_RESET_N (RS1) passes 1.26 V, 20 plug-ins with 10 s without power between them. Then hold the board there for 10 minutes: no SD card, SPI flash blank, so that the boot ROM waits in FEL. Read the input current at the start and at the end.
- **Pass:** in 20 of 20 plug-ins TP6 is steady at **0.80 to 1.45 V** when RESET rises, and the console shows `DRAM: 512 MiB`. In FEL the input current rises by at most **20 mA** in the 10 minutes.
- **Stop:** a start that fails, TP6 still climbing when RESET rises, or a current that keeps rising. No order of more boards, the owner decides.
- **Source:** H p55 (T2), 0.80 to 1.45 V as in 11.2. 1.26 V is 0.7 x 1.8 V. 20 plug-ins, 10 minutes and 20 mA are our own choice. This finds a board that does not start or heats up. It does not prove that the order is harmless in the long run.

### 11.27 Wi-Fi near the board's own copper

Accepted by the owner, not proven (30 Dec, second set, point A, Q6). The loss at 720p60 below: accepted by the owner as a stated limit, not proven (1 Jan, point E, Q8). AMPAK publishes no keep-out for the AP6212 that we found. Copper or parts too near would show as a weak radio.
- **Instrument:** an access point for 2.4 GHz, 20 MHz wide, a free channel, `iperf3` on a computer wired to it. A tape measure.
- **Method:** after 11.9. Board 3 m from the access point with a free view, nothing within 30 cm of the board. `iperf3` for 5 minutes each way, in four positions, a quarter turn apart. First with HDMI off, then with 1920x1080@60 on. Note `iw dev wlan0 link` each time: signal and `freq`.
- **Once more at 720p60, on a channel that the HDMI clock hits:** access point on **channel 9** (2452 MHz; hit are 7 to 10), in the best of the four positions, 5 minutes each way with HDMI off, with 1920x1080@60 and with 1280x720@60. Then the same position on channel 1, with HDMI off and with 1280x720@60. For 720p60 change `video=HDMI-A-1:1920x1080@60` to `video=HDMI-A-1:1280x720@60` in `boot.cmd` and make `boot.scr` new, as in 11.29. Check the mode on the display.
- **Pass:** at least **20 Mbit/s** each way in all four positions, with HDMI off, and at least **-65 dBm** in the best of the four.
- **Finding, not a failure:** with HDMI on it falls by more than 30 %. README then says so.
- **Record at 720p60:** Mbit/s and signal of the five runs, and for each channel how much 720p60 loses against its own run with HDMI off. Calculated on a candidate for h14: 10.6 dB lost on channel 9, about 2 dB on channel 1 (TABLES section 9). At 3 m the signal is strong, so a small drop here does not show that the range is kept. If channel 1 loses as much as channel 9, README's advice to change the channel is wrong and has to go.
- **Stop:** under a limit with HDMI off, after 11.9 has passed. No range statement and no order of more boards, the owner decides.
- **Source:** all figures are our own choice. The radio reaches 72.2 Mbit/s on the air at best (one stream, 20 MHz). A pass shows a usable radio, not that AMPAK's unpublished rule is met.

### 11.28 Header beside the radio

Accepted by the owner, not proven (30 Dec, second set, point B, Q8). Condition of the order: JLCPCB confirms that it holds the header away from the module while soldering (checklist R9.01). DP40 and UW1 are 0.14 mm apart as drawn. With every tolerance at its worst the two bodies could touch (draft B24 in `docs/fab/COMMON_ROWS.md`).
- **Instrument:** feeler gauges, a magnifier.
- **Method:** before the first power-up, every board. Look along the gap between the header's plastic and the can of UW1. Measure under the plastic at both ends and in the middle.
- **Pass:** the plastic does not touch UW1, and it stands at most **0.3 mm** off the board everywhere.
- **Stop:** contact, or more than 0.3 mm. Do not press the header down. Look at the joints of UW1 with the magnifier. The board may be used if Wi-Fi passes 11.27; for more boards the owner decides.
- **Source:** both figures are our own choice.

### 11.29 SD card clock at the card

TABLES section 9: by calculation on `h15f` (md5 1980e4c3) the clock does not overshoot by itself, its neighbours can add 0.11 V. CMD and the data lines stay at 0.05 V over the supply at the card, crosstalk included, with the 120 Ohm in each of them (RS10 D0, RS11 D1, RS12 D2, RS13 D3, RS14 CMD), for drivers of U1 from 25 Ohm up. When the card sends, 0.11 V at U1 (D2) with a card driver of 15 Ohm; that direction is not measured here, only the error count stands for it. The user manual prints ohms for the clock pin only, and for CMD and data nothing but levels, so only a measurement tells.
- **Instrument:** oscilloscope with at least 1 GHz bandwidth, active or solder-in probe of at most 1 pF, ground spring at the shell of TF1. Peak hold.
- **Method:** Linux, card in high speed mode: `cat /sys/kernel/debug/mmc0/ios` must show `actual clock:` at most 40000000 Hz and high speed. The line `clock:` is only what was asked for. The firmware sets it: 40 MHz, clock at `drive-strength` 40, CMD and D0 to D3 at 10, the lowest. Read the whole card (`dd if=/dev/mmcblk0 of=/dev/null bs=1M`), then write and read back a file of 1 GB. Probe on the pad of TF1.5, 1 minute each. Then CMD (TF1.3) and D0 to D3 (TF1.7, 8, 1, 2) in the same way, 1 minute each **while the board writes**: only what U1 sends counts at the card. VDD is the average at TF1.4. Repeat with two more cards of other makers.
- **Pass:** on all six lines highest value at most VDD + **0.3 V**, lowest at least **-0.3 V**. Clock high and clock low at least **7 ns** each (calculated 10.21 and 9.00 ns in the worst case, all neighbours switching), and 0 errors in the file and in `dmesg`.
- **Stop:** over a limit. No order of more boards, the owner decides. A slower clock gives time, it does not lower a peak.
  - **The clock is over. Remedy: RS4 from 33 to 47 Ohm**, C273279 (Yageo RC0201FR-0747RL), same 0201 land, then the whole step again. Clock low stays at 8.79 ns by calculation.
  - **CMD or a data line is over.** First check that the resistor of the line is fitted and has its value, board off. **Remedy: a larger resistor in all five lines**, same 0201 land, then the whole step again. The value is calculated first: the set-up at the card has only 0.25 ns to spare (D2, 6.25 of 6 ns). The firmware has no remedy, these pins already have the lowest level. Still over: a finding for the owner.
- **Errors, but clean peaks (also for 11.16):** the data lines may be too weak. The commands were checked in the source and against the built device tree, never run on a board.
  1. CMD and data one level up, for one start. At the U-Boot prompt: `load mmc 0:1 ${fdt_addr_r} /dtb/allwinner/sun50i-h616-tau-zero.dtb`, `fdt addr ${fdt_addr_r}`, `fdt set /soc/pinctrl@300b000/mmc0-data-pins drive-strength <20>` (radio: `mmc1-data-pins`). Then the other lines of `firmware/boot/boot.cmd`, without its load of the device tree. **Measure all peaks again:** this level raises them.
  2. Still errors: also `fdt set /soc/mmc@4020000 max-frequency <25000000>` (radio: `/soc/mmc@4021000`). Quick trial under Linux: `echo 25000000 > /sys/kernel/debug/mmc0/clock` (radio: mmc1).
  3. To keep it: the same `fdt` lines in `boot.cmd` after its load of the device tree, and `boot.scr` made new with mkimage as in `build.sh`.
  4. Errors before Linux starts: SPL and U-Boot have their own values. That needs a new image: device tree, patch 0004 and the levels in `firmware/tests/check_built_limits.py` together.
- **Source:** ATP SLC microSD specification 2.1, PDF p9 and p11; Transcend microSDHC10 Ver 1.2, p3 and p7. Three cards, 1 GB and 1 minute are our choice. Set-up and hold are not measured here: the error count stands for them.

### 11.30 Input voltage when a live cable is plugged in

Accepted by the owner, not proven (30 Dec, second set, point A, Q11). TABLES section 3: the input of U6 may fall by at most 10 V/us. A cable from a source that is live before contact rings, and with little resistance in the loop it falls faster: 13.2 V/us at 0.07 Ohm by calculation.
- **Instrument:** oscilloscope with at least 100 MHz bandwidth, probe at U6.5, short ground spring beside it. Single trigger on the rising edge, 1 us per division or faster.
- **Method:** a USB-A charger that is switched on, the shortest A-to-C cable at hand. Nothing on J1, DP40, HDMI and TYPEC2. Plug in at TYPEC1 ten times, and save each trace. Read the steepest fall between two points 0.5 V apart.
- **Pass:** falls by at most **10 V/us** and peaks at most **28 V**, 10 of 10.
- **Stop:** over a limit. No part on an existing land cures it. Keep to the README: plug in first and then switch on, or a USB-C charger with a C-to-C cable. The owner decides about more boards.
- **Source:** TI, TPS25947 Rev. C p7, absolute maximum ratings. Ten times, 100 MHz and the 0.5 V are our choice.

### 11.31 Load step of AVCC

Accepted by the owner, not proven (30 Dec, second set, point A, Q5). TABLES section 9: as one step in 100 ns the capacitors hold 0.074 of 0.1 A (h14, calculated with an assumed regulator speed). The 0.1 A are Allwinner's total for all 1.8 V pins; the share of AVCC is not published.
- **Instrument:** as in 11.23, probe at C57, ground spring to its GND pad.
- **Method:** all loads for 10 minutes, then the load step of 11.12 (100 times), then HDMI on and off 20 times. DC coupled for the lowest and highest value, AC coupled for the ripple, both held.
- **Pass:** at most **30 mV** peak to peak, and always **1.764 to 1.836 V**.
- **Stop:** over a limit. No order of more boards, the owner decides. A larger C56 or C57 on the same land is the first thing to try.
- **Source:** G p9 (ripple of the 1.8 V pins), H p35 (range of AVCC). 10 minutes, 100 steps and 20 changes of HDMI are our own choice. No software is known that takes the whole 0.1 A from AVCC alone, so this shows what our loads do, not the worst case.

### 11.32 SD card, a large file

Accepted by the owner, not proven (1 Jan, point A, Q3 and Q4): the hold time, which nobody publishes, and the GND plane. Drafts B36 to B39 in `docs/fab/COMMON_ROWS.md`: the GND plane beside D0 and D1 of the card has more gaps than on the reference board. Only the radio bus of another working board has such gaps, no SD card that we know of. Not proven on ours, the drafts are not in force. A board is not good before this step has passed.
- **Instrument:** a microSD card with at least 6 GB free, a distribution on it (`sha256sum`). No probe on the lines.
- **Method:** at the shipped 40 MHz: `cat /sys/kernel/debug/mmc0/ios` must show `actual clock:` at most 40000000 Hz, 4 bits and high speed. Then as root:
  1. `dmesg -C`, then `dd if=/dev/urandom of=/root/big bs=1M count=4096 conv=fsync`. It is larger than the memory, so it cannot be read back from there alone.
  2. `echo 3 > /proc/sys/vm/drop_caches; sha256sum /root/big`, three times, the caches dropped before each.
  3. `cp /root/big /root/big2; sync; echo 3 > /proc/sys/vm/drop_caches; cmp /root/big /root/big2`. Then `dmesg`.
- **Pass:** the three sums are the same, `cmp` prints nothing, and `dmesg` has **0 errors** on mmc0: no `data error, sending stop command`, no `I/O error`, no timeout.
- **The counters do not count here:** `/sys/kernel/debug/mmc0/err_stats` stays at 0 on this kernel (v7.4) whatever happens, because the driver `sunxi-mmc` never writes to it. **0 there is no pass.** Only `dmesg` and the sums tell.
- **Stop:** one error or one different sum. Repeat with a second card of another maker, to tell the card from the board. Then the steps "Errors, but clean peaks" of 11.29, where step 2 lowers the clock to 25 MHz and step 3 says how to keep it in `firmware/boot/boot.cmd`. For good it is `max-frequency` in `&mmc0` of `firmware/u-boot/dts/sun50i-h616-tau-zero.dts`. Clean only at 25 MHz: a finding for the owner, no pass. No order of more boards before.
- **Source:** 4 GB and three readings are our own choice. The messages: `drivers/mmc/host/sunxi-mmc.c` of Linux v7.4.

### 11.33 Wi-Fi transfer over 10 minutes

Accepted by the owner, not proven (1 Jan, point A, Q3 and Q5): the hold time, which nobody publishes, and the GND plane. Drafts B40 and B41 in `docs/fab/COMMON_ROWS.md`: D2 of the radio's bus runs over supply planes instead of GND. The evidence for that is weak, one sentence of the author of another board. Not proven on ours, the drafts are not in force. A board is not good before this step has passed.
- **Instrument:** as in 11.27: access point, a computer wired to it, `iperf3`. No probe on the lines.
- **Method:** in the best position of 11.27, HDMI off. `cat /sys/kernel/debug/mmc1/ios` must show **4 bits**, high speed and `actual clock:` at most 40000000 Hz: with 1 bit D2 carries no data and the test says nothing. Then `dmesg -C`, `iperf3 -c <computer> -t 600`, `iperf3 -c <computer> -t 600 -R`, `dmesg`, and `ip -s link show wlan0`. Last a file of 1 GB copied to the board and back, `sha256sum` at both ends.
- **Pass:** at least **20 Mbit/s** each way over the 10 minutes, no second at 0. `dmesg` has **0 errors** on mmc1 and from `brcmfmac`: no `data error, sending stop command`, no `sdio error`, no `CMD53 ... failed`, no timeout. The sums are the same.
- **The counters do not count here:** `/sys/kernel/debug/mmc1/err_stats` stays at 0 as in 11.32, and the counters of `brcmfmac` are not in this kernel (`CONFIG_BRCMDBG` is off). The errors of `ip -s link` are those of the network, write them down; they are no limit.
- **Stop:** an error in `dmesg` or a different sum. Take the steps "Errors, but clean peaks" of 11.29 with the names of the radio: step 2 lowers the clock to 25 MHz, step 3 keeps it in `firmware/boot/boot.cmd`. For good it is `max-frequency` in `&mmc1` of `firmware/u-boot/dts/sun50i-h616-tau-zero.dts`. Clean only at 25 MHz: a finding for the owner, a slower Wi-Fi, no pass. Too slow without any error: 11.9 and 11.27 first, it is then the radio path. No order of more boards before.
- **Source:** 20 Mbit/s as in 11.27, 10 minutes and 1 GB are our own choice. A wrong bit on the bus shows as a CRC error in `dmesg`.

### 11.34 Noise of U2 at the Wi-Fi antenna line

TABLES section 8, "With the owner since 1 Jan 2027". The power chip U2 and the other converters switch at 1 to 3 MHz. The switch nodes of U2 run beside the Wi-Fi feed, LX3 at 0.53 mm. By our own calculation that costs 0 to 17 dB of sensitivity, depending on how fast the edges are, which nobody publishes. It would show as a radio that needs a stronger signal as soon as the board works hard.
- **Instrument:** a Linux computer with a Wi-Fi card as access point (`hostapd`, 2.4 GHz, 20 MHz wide, channel 1), whose sending power can be lowered, or attenuators in its antenna cable. Nothing else on the channel.
- **Method:** after 11.9 and 11.27, HDMI off, board and access point in fixed places. Broadcast frames are not repeated, so lost ones can be counted.
  1. Fix the rate: in `hostapd.conf` `supported_rates=10` and `basic_rates=10` for 1 Mbit/s, `540` in both for 54 Mbit/s, without 802.11n. Not tried yet: check with a second receiver that the frames really have this rate.
  2. Send 1000 numbered broadcast frames of 1000 bytes from the computer, and count on the board how many arrive.
  3. Lower the sending power in steps of 1 dB until more than 10 % are lost. Write down the last step that held, and the signal of `iw dev wlan0 link`. Do it three times and take the middle value.
  4. Once with the board idle, once with four CPU loads and `memtester 200M` (section 1). Keep the SoC under 70 C, or it slows down and the load is less. Both rates, so four values.
- **Pass:** at each rate the board needs at most **3 dB** more signal loaded than idle.
- **Stop:** over 3 dB at one rate. No statement on range and no order of more boards, the owner decides. **Way out:** find the source first, CPU load alone, then memory alone, then a lower CPU clock. No remedy on the finished board is known: the noise couples from copper to copper, so a cure needs a new layout. Until then Wi-Fi works at shorter range.
- **Source:** all figures are our own choice. The 3 dB are our target for the loss from HDMI too (TABLES section 9). 1 and 54 Mbit/s are the most and the least sensitive of the old rates. The step compares the board with itself, so the absolute power need not be known.

### 11.35 Overshoot of +5V1 when a device is plugged in

TABLES section 2c, and the dip before it: section 8 row 6. Calculated, not provable. **By the calculation this step is expected to stop:** even typical capacitors give 5.67 V or more when plugged in directly. Do it last, on a board that no other test needs. Until then, on every board: the device into the adapter first, then the adapter into TYPEC2.
- **Instrument:** oscilloscope, at least 100 MHz, two 10x probes with ground springs: C46.1 (output of U8) and the input of U4 at CU4. Compare each probe with the multimeter at rest and write down the difference. 50 us per division, full bandwidth.
- **Method:** board on TYPEC1, a USB adapter on TYPEC2 that already has power, nothing on HDMI, J1 and DP40. Set the oscilloscope to trigger once, rising through 5.3 V. Plug a load of 10 uF parallel to 44 Ohm into the adapter, 20 times. Then a USB stick, 20 times. Then both again with the trigger falling through 4.7 V.
- **Record:** the highest +5V1 and the time over 5.3 V, the lowest +5V1 and the time under 4.7 V. Calculated: a dip of up to 2.5 V, over 330 mV for up to 0.15 ms, then 5.9 to 6.1 V in the worst case.
- **Pass, overshoot:** at most **5.3 V** in every plug-in.
- **Finding, 5.3 to 5.5 V:** the 5 V of HDMI is over its range for that time. Go on, without a display. The owner decides.
- **Stop:** over **5.5 V** once. Pull the plug. Nothing more on HDMI, J1 or DP40. No order of more boards before the owner has decided. If a trace passed 6.0 V, count U4, U5, U8 and U9 as stressed, and do not use this board as proof in other steps. **Way out:** put the device into the adapter first, then the adapter into the board.
- **Source:** 6.0 V absolute: TI, TPS22950 and TPS63802. 5.5 V recommended: TPS22950. 5.3 V: HDMI. We stop at 5.5 V because damage may begin at 6.0 V; the 0.5 V cover the error of the probe, the spread between boards and cases not tried. 20 times and the load are our choice.

## FPC connector J1 (24 contacts, 0.5 mm, 0.4 A per contact)

| Pin | Net | Pin | Net | Pin | Net |
|---|---|---|---|---|---|
| 1 | **ACC_5V** | 9 | **+3V3** | 17 | IR_RX (PH10) |
| 2 | GND | 10 | GND | 18 | PWRON |
| 3 | USB3_DM | 11 | NC | 19 | GND |
| 4 | USB3_DP | 12 | **ACC_5V** | 20 | NC |
| 5 | USB2_DM | 13 | GND | 21 | GND |
| 6 | USB2_DP | 14 | LRADC | 22 | GND |
| 7 | GND | 15 | PC15 | 23 | **ACC_5V** |
| 8 | GND | 16 | PC1 | 24 | GND |

Tabs 25 and 26 are GND.
- **J1 has its own pin order. It is not compatible with the Orange Pi Zero 2W**, although the connector looks alike. An Orange Pi expansion board would connect our 5 V to its ground.
- **What the 5 V pins are for**: a small supply for the USB2/USB3 breakout board. It covers low-power devices (100 mA class) or the logic of
  a self-powered hub. They are **not** a supply for two USB 2.0 ports at 500 mA. The earlier 1.0 A allowance is withdrawn: with TYPEC2 loaded the
  input eFuse cannot carry it. Two full ports need a hub with its own supply.
- **Accessory power budget: 2.9 W.** TYPEC2, J1 and DP40 share one budget, 5 V and 3.3 V pins together, counted at the +5V rail behind the
  input eFuse U6. It assumes the planned full load of the board (TABLES section 1c), HDMI connected, and at least 4.845 V at the TYPEC1 plug under load. More is
  allowed only if the plug voltage was measured under load:

  | At the TYPEC1 plug, under load | Budget | Of it at most on the 5 V pins of J1 and DP40 together (limiter U9) | Beside 0.5 A on TYPEC2 |
  |---|---|---|---|
  | 4.845 V | **2.9 W** | 0.52 A, **2.9 W** | nothing |
  | 5.0 V | 3.2 W | 0.52 A, **2.9 W**. The other 0.3 W only on TYPEC2 or 3.3 V pins | 0.35 W: 0.06 A at 5 V or 0.08 A at 3.3 V |
  | 5.1 V | 3.5 W | 0.52 A, **2.9 W**. The other 0.6 W only on TYPEC2 or 3.3 V pins | 0.65 W: 0.11 A at 5 V or 0.15 A at 3.3 V |

  | Load | Counts as | Why |
  |---|---|---|
  | 1 A on TYPEC2, at most 0.5 A | 5.7 W | 5.045 V through U8 at 90 % |
  | 1 A on the 5 V pins of J1 and DP40 (pins 2 and 4), at most 0.52 A for both together at any plug voltage | 5.7 W | the same |
  | 1 A on a 3.3 V pin of J1 or DP40 | 4.3 W | up to 3.40 V through U3 at 80 % |

  Examples: 0.5 A on TYPEC2 is 2.85 W, so nothing else at 4.845 V. 0.1 A on TYPEC2, 0.28 A from the 5 V pins of J1 or DP40 and 0.17 A from 3.3 V pins are 2.9 W: allowed.
  0.5 A on TYPEC2 and 0.1 A from a 3.3 V pin are 3.3 W: only with 5.1 V at the plug.
- **Nothing on the board enforces this budget.** Above it U6 may reach its limit (2.30 to 2.96 A, by part). It then holds the current, +5V falls, U6 heats up,
  switches off and tries again after about 0.1 s (TI SLVSFC9C). The whole board loses power and resets, and a write to the SD card may be lost.
- **3.3 V pins of J1 and DP40 together: at most 0.17 A (0.73 W).** The heat of U3 sets this: 170 C/W and 125 C (Silergy p2) in 50 C air allow 0.441 W of loss, at 86 % efficiency 2.71 W out or 0.79 A, at 85 % just under 0.74 A, and the board itself
  takes 0.57 A. The typical efficiency is 94 %. Nothing enforces the limit, these pins have no switch. **A short on one of them turns U3 off for good** (SY8089, latch-off under 40 % of the output, Silergy p7): Wi-Fi, SD card, flash and the TYPEC2 control lose their supply, a write to the SD card may be lost.
  Remove the short and pull the plug at TYPEC1; SW1 does not bring U3 back. An overload that is no short is not stopped either: U3 can give over 3.5 A (p4), the contact J1.9 carries 0.4 A. The earlier limit of 0.67 A held only up to 47 C. Numbers: `docs/fab/electrical/TABLES.md` section 1a.
  Calculated with `tools/rescope/five_volt.py` not measured. The margin to the lowest eFuse limit is 0.024 A at the worst row, 5.1 V, and 0.012 A there if U8 regulates 1.6 % high, 0.007 A at 2.0 %.
  Between two rows use the lower one.
- **Voltage at pins 1, 12 and 23, and at DP40 pins 2 and 4: at least 4.75 V** (USB 2.0 7.2.1, host port. For the header no source sets a minimum, it keeps the same). They run from +5V1, the output of U8, through the switch U9: 4.91 to 5.20 V before the copper.
- **Current limiter U9** (TPS22950, R54 1.5 k), for the 5 V pins of J1 and DP40 together: 0.76 A nominal, 0.54 to 0.99 A over parts and temperature. That is over the 0.52 A that they may take and under the
  1.2 A of its three contacts. It is on whenever +5V1 is present and has no control from software. On a short it limits, heats up, switches off at about 170 C and tries again by itself.
  A hard short can still pull +5V1 down, and with it TYPEC2 and HDMI, for the 5 us or so that U9 needs. With the rest of the board at full load it can trip U6. The whole board then loses power, and U6 tries again
  about every 110 ms until the short is removed. **This is accepted: the parts are protected, the board does not keep running** (from about 0.9 A of board current in the worst case, `docs/fab/electrical/STARTUP.md`). Do not test a short on purpose.
- **Press a HAT on only with the spacer of section 0 under the header.** The board is thin.
- **Never plug the ribbon, a HAT, or anything on them, with power on.** U9 needs about 5 us to react, and a 10 uF capacitor on the other side is full before that. It pulls +5V1 to about 3.8 V, and TYPEC2 and HDMI with it.
  Shut Linux down, then pull the plug at TYPEC1. After `poweroff` alone the PMIC may start again by itself (11.17). Accessories that are fitted before power-on may have up to 100 uF on the 5 V pins, J1 and DP40 added up. The 120 uF that
  USB 2.0 section 7.2.4.1 asks of a hub at its downstream ports belong behind the port switches of the breakout, not directly on J1. USB devices may be plugged behind the breakout if it has a current-limited switch with a soft start per port.
- **Never feed 5 V into J1 or DP40.** U9 blocks reverse current only from about 44 mV, or 0.9 A. Below that a voltage pushed in reaches +5V1, and with it TYPEC2 and HDMI. It does not reach +5V:
  U8 passes nothing back with MODE low. If the board loses power while it is fed, U9 can stay on, because its enable is tied to its input, and hold +5V1 up. Up to 5.25 V breaks no limit of a part.
  Above that TYPEC2 is out of its specification, and above 6 V parts can be damaged.
- **The board can NOT be powered through the 40-pin header.** This differs from a Raspberry Pi. Pins 2 and 4 are outputs behind U9 and U8, and U8 passes nothing back to +5V. Power goes in at TYPEC1 only.
  HATs that feed 5 V back into the header (UPS, battery and PoE HATs, powered USB hubs) are **not supported**. What a 5 V source on these pins does, from the data sheets, not measured:
  - *Board off, nothing in TYPEC1*: the board does not start. U9 lets at most 38 uA in (TI SLVSFJ2B p7, switch off). TI does not say where that current goes. If it goes to +5V1 it is enough to turn U9 on, because its enable is tied to its input,
    and then +5V1 carries the foreign 5 V. TYPEC2 and HDMI stay dark (their enables come from 3.3 V), and +5V stays off (TI gives at most 0.6 uA back through U8 with EN low, for 3.6 V in and not for 0 V).
  - *Board running from TYPEC1, foreign supply higher than +5V1*: up to about 0.9 A flows back through U9 before it blocks (p14). U8 stops and the foreign supply feeds TYPEC2 and HDMI, past every limit of this board. Over 5.25 V a USB device is out of its specification, over 6 V parts can be damaged.
  - *Board running, foreign supply lower*: U9 feeds it with up to its limit, 0.54 to 0.99 A. That can push U6 over its limit, and the whole board resets.
- The three J1 contacts are rated 1.2 A, so the contacts do not set the budget. Nine GND contacts return it.
- No signal contact touches a supply contact. The neighbours of 1, 9, 12 and 23 are only GND or NC, so a solder bridge,
  a bent contact or a cable seated one pitch off cannot put 5 V or 3.3 V on a signal. LRADC is the
  sensitive one (1.8 V analog domain); +3V3 used to sit next to it on pin 13 and moved to pin 9 for that reason.
- A cable of the wrong type reverses the order (n to 25-n). ACC_5V then meets GND only (1-24, 12-13, 23-2). That is the short above.
  +3V3 meets PC1, a 3.3 V pin.
- U9 limits J1 and the header as a whole, not each USB port. The adapter must have a limited switch per port.

## Pin swap on the header and J1

Seven signals of DP40 and J1 use other balls of the H616 to make them easier to route. Everything a pin can do comes from
the H616 datasheet 1.0, section "GPIO Multiplex Function" (p25 to p28). No pin of the Raspberry Pi set loses its Pi function: I2C, SPI, UART0, the I2S clock,
frame and data pins, and PWM on pins 32 and 33 stay where they were.

| Pin | Before | Now | Gone from this pin | New on this pin |
|---|---|---|---|---|
| DP40.7 | PI13 | PI11 | PWM3, UART4_TX, TS0_D4, RGMII_CLKIN | PWM1, UART3_RTS, TS0_D2, RGMII_TXCK / RMII_TXCK |
| DP40.32 | PI11 | PI13 | PWM1, UART3_RTS, TS0_D2, RGMII_TXCK / RMII_TXCK | PWM3, UART4_TX, TS0_D4, RGMII_CLKIN |
| DP40.18 | PH4 | PC14 | OWA_OUT (S/PDIF), TWI3_SCK | GPIO only (NAND_DQ2, SDC2_D6) |
| DP40.37 | PI16 | PH4 | UART4_CTS, CLK_FANOUT1, EPHY_25M, TS0_D7 | OWA_OUT (S/PDIF), TWI3_SCK |
| DP40.29 | PI0 | PI16 | H_I2S0_MCLK, DMIC_CLK, HDMI_SCL, RGMII_RXD3 | UART4_CTS, CLK_FANOUT1, EPHY_25M, TS0_D7 |
| DP40.31 | PI15 | PC10 | UART4_RTS, CLK_FANOUT0, MDIO, TS0_D6 | GPIO only (NAND_DQ5, SDC2_D0) |
| J1.16 | PC16 | PC1 | SPI0_HOLD, SDC2_D7, NAND_DQ0 | GPIO only (SDC2_RST, NAND_ALE) |

**Lost on the whole board**, because PI0, PI15 and PC16 no longer reach a connector:
- I2S master clock (H_I2S0_MCLK). An audio HAT that needs MCLK from the header does not work. HATs that use only BCLK, LRCK and data still do.
- Digital microphone clock (DMIC_CLK), so no DMIC on the header. The data pins alone are of no use.
- UART4_RTS and CLK_FANOUT0. UART4 has TX, RX and CTS left, without RTS.
- MDIO and RGMII_RXD3: no Ethernet PHY management from the header. TS0_D6: no parallel transport stream input.
- HDMI_SCL as a second copy on pin 29. The HDMI connector does not use it.

**Moved, not lost**: S/PDIF and TWI3_SCK 18 to 37, UART4_CTS and CLK_FANOUT1 37 to 29, PWM3 and UART4_TX 7 to 32, PWM1 and UART3_RTS 32 to 7.
Software that names a line must use the new one: pin 18 is PC14, 29 is PI16, 31 is PC10, 37 is PH4, 7 is PI11, 32 is PI13, J1.16 is PC1.

**Boot**: PC1, PC10 and PC14 belong to the NAND and eMMC (SDC2) port. They are not strap pins (those are PC3 to PC6), start as high impedance without a pull, and the
straps R19/R20 select SD card, then SPI flash. A HAT that drives them during reset should therefore not change the boot. This holds while the
BOOT_MODE eFuse is not burnt. **Not measured**: on the first board, boot from SD and from SPI flash with pins 18 and 31 and J1.16 tied to GND, then to 3.3 V, through 1 k.

## Hardware change requests

| ID | Request | Status |
|---|---|---|
| CR-1 | UART0 pads | Done: TP14, TP15, TP16 |
| CR-2 | FEL button | Done: SW2 (B3U-1000P), TP1 kept |
| CR-3 | Reset and power buttons | Done: SW1 on the SoC side of RS1; PWRON pad TP13 |
| CR-4 | Rail test points | Done: TP2 to TP12. Not added: AP_RESET_N, PMU_SCK/SDA, WL_REG_ON, WL_LPO, TYPEC1_VBUS, USB1_VBUS, HDMI_5V (probe their resistors or capacitors) |
| CR-5 | Way to isolate the DRAM rail before SPL | Not added, see `docs/fab/electrical/DCDC3.md`. Measure TP6 first |
| CR-6 | Start without a hand, if the PMIC does not start at plug-in | Not added. **No strap to GND:** over 6 s low switches the PMIC off, and it stays off. By hand: touch TP13 to GND for about 1 s. The owner accepts that at each plug-in (29 Dec), so no circuit is planned. Test: 11.18 |
| CR-7 | Dropped features still wired | Done: Ethernet, line audio and composite video removed |
| CR-8 | USB0 is device-only | Unchanged. TYPEC1 is the power input and cannot source VBUS |
| CR-9 | +3V3 was 3.42 V | Done: R40 45.3 k, 3.32 V |

Not requested: JTAG (U1 JTAG_SEL unconnected; H616 JTAG shares SDC0 pins), TUSB320 I2C (not connected; PORT strap and ID output
are enough for host-only).
