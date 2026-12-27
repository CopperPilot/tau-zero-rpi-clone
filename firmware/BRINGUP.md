# Tau Zero bring-up

Image sources, versions and checksums: `build.sh`, `versions.env`, `out/SHA256SUMS`, `out/VERSIONS.txt`.
Nothing in this file has been run on hardware yet. "Expected" values come from the schematic netlist,
the AXP313A/AP6212/K4B4G1646E datasheet figures quoted in `docs/rescope/boot-v385/README.md`, and the
pinned U-Boot/TF-A sources. Where a value is a guess it says so.

Probe locations below are pads of existing parts, because the board has **no rail test points**
(see "Hardware access that is missing"). Coordinates are KiCad board mm; B = bottom side.

## 0. What you need

- Bench supply, 5.0 V, current limit 300 mA for the first power-up (typical idle should be well below
  that); a USB-C source works as well (TYPEC1 has 5.1 k CC pull-downs, so it needs a source that
  presents Rp, or an A-to-C cable).
- Multimeter, oscilloscope, 3.3 V USB-UART adapter, microSD card, a PC with `out/sunxi-fel`
  (built by `build.sh`; USB access to device `1f3a:efe8` needs a udev rule or root once).
- Do **not** insert the SD card for step 1.

## 1. Rail checks before SPL runs

The AXP313A comes up with its factory (OTP) defaults; they are not in the public datasheet
(R4.02). The DRAM rail is the risk: U-Boot SPL sets DCDC3 to 1.36 V before touching DRAM, but until
SPL runs the rail sits at whatever the OTP says, and it feeds the DDR3L chip and U1 VCC_DRAM.

Power up through TYPEC1 (USB0 port, power input), no SD card, no UART needed. Measure in this order;
stop (remove power) at the first "stop" condition.

| Step | Net | Probe pad | Expected before SPL | Stop if |
|---|---|---|---|---|
| 1 | TYPEC1_VBUS | TYPEC1 A4B9, or C5.1 | 4.75 to 5.25 V | outside, or supply current limit trips |
| 2 | +5V (after eFuse U6) | CP1.1 (B, 133.5, 99.3) | within 0.1 V of VBUS | 0 V (eFuse U6 TPS259470A: EN divider RE1 374k to VBUS, OVLO R47/R48) |
| 3 | +1V35_VCC_DRAM | CP15.1 (B, 136.2, 100.5); LP3.2 (F, 135.6, 97.9) | OTP default, unknown. Expect 1.0 to 1.5 V | **above 1.45 V**, or above 1.575 V in any case |
| 4 | +3V3_VCC_IO (DLDO1) | CP3.1 (B, 131.4, 98.4) | 3.3 V +/-3 % | 0 V (this rail also enables the +3V3 buck) or above 3.45 V |
| 5 | +3V3 (SY8089 buck U3) | L2.2 (B, 164.8, 95.2) | 3.3 V nominal. The FB divider is 47k/10k: with a 0.6 V reference that is 3.42 V, so accept 3.25 to 3.45 V (see CR-9) | above 3.6 V |
| 6 | +1V8 (ALDO1) | CP2.1 (B, 130.4, 100.5) | 1.8 V +/-3 % | above 1.9 V |
| 7 | +0V9_VDD_SYS (DCDC1) | CP4.1 (B, 129.4, 98.2) | about 0.9 V (OTP; SPL does not set DCDC1 on AXP313, a build warning says so) | above 1.0 V |
| 8 | +0V9_VDD_CPU (DCDC2) | LP2.2 (F, 126.9, 98.2) | OTP default, about 0.9 V | above 1.1 V |
| 9 | DDR_VREF | CD14.1 (B, 158.0, 106.4) | half of +1V35 (RD2/RD3 1k/1k divider): 0.5 x step-3 value | not equal to half of step 3 within 3 % |
| 10 | AP_RESET_N (PMIC PWROK) | RS1.2 (B, 135.6, 97.7) | goes high only after the rails are up | stays low: SoC is held in reset |
| 11 | PMU_IRQ_N | R42.1 (B, 141.8, 108.2) | high (4.7 k to +3V3_VCC_IO) | |

If the board does not power up at all after VBUS (no +3V3_VCC_IO), the AXP313A may need a PWRON event:
the PWRON net (U2.14, FPC J1.18) has only 1 nF + 100 nF and an ESD diode, no pull and no button.
Momentarily tie J1.18 to GND (see CR-3). The power-on source is OTP-defined and not published.

Idle current with SPL not running should be a few tens of mA. A hot AXP313A, U6 or U3 is a stop.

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

115200 8N1, 3.3 V logic (PH bank is on +3V3_VCC_IO). The header is the only console access; if the
header is left off, solder to the through-holes (CR-1 asks for dedicated pads).

## 3. FEL recovery over USB0

USB0 (U1 J19/J20) goes to TYPEC1, the same connector that powers the board, so a single USB-C cable
to a PC gives power and FEL. USB0 is device-only on this board (fixed CC pull-downs, no ID or VBUS-detect line to
the SoC), which is what FEL needs.

1. Enter FEL. With no SD card and a blank SPI NOR the boot ROM falls through to FEL by itself. To force it
   with media present, hold the FEL pin low during reset/power-up: net `Net-(U1C-FEL)` (U1 B17), pulled up by
   RS9 10 k to +3V3_VCC_IO, only brought out at test point **TP1** (B side, 137.08, 103.88, 1 mm pad). The
   nearest GND pad is a capacitor pad 1.7 mm away (CP10.2); see CR-2.
2. Check: `out/sunxi-fel ver` should print `AWUSBFEX soc=00001823(H616)`.
3. Run the image from RAM without writing anything: `out/sunxi-fel -v uboot out/u-boot-sunxi-with-spl.bin`
   (UART shows SPL, then U-Boot).
4. Write the SPI NOR (W25Q128, 16 MiB): `out/sunxi-fel -p spiflash-write 0 out/u-boot-sunxi-with-spl.bin`.
   The boot ROM reads SPL from offset 0 and SPL loads U-Boot from 0x8000 (`SYS_SPI_U_BOOT_OFFS`).
5. Write an SD card: `dd if=out/tau-zero-sd.img of=/dev/sdX bs=1M conv=fsync` (as a user who owns the device),
   or build your own with `scripts/make-sd-image.sh OUT.img out/u-boot-sunxi-with-spl.bin out/boot.scr out/sun50i-h616-tau-zero.linux.dtb [Image]`.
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
Then `boot.scr` drives WL_REG_ON/BT_REG_ON low, sleeps 1 s and boots `/Image` with
`/dtb/allwinner/sun50i-h616-tau-zero.dtb` from the first partition (ext4). Without `/Image` it says so and stays at the prompt.

## 5. DRAM test

1. Smoke test from U-Boot: BL31 sits at the start of DRAM (0x40000000, 256 KiB, `SUNXI_BL31_IN_DRAM`), U-Boot is
   loaded at 0x4a000000 and relocates near the top, so keep both out of the test window:
   `mtest 0x41000000 0x5c000000 0 5` (start, end, pattern, iterations; see `help mtest`; ~448 MiB).
   Quick checks: `mw.l 0x41000000 0xdeadbeef 0x100000; cmp.l 0x41000000 0x41400000 0x100000` after copying with `cp.l`.
   Linux `memtester` below covers the rest.
2. Stress from FEL, no OS needed (DRAM is initialised by the SPL only): 
   `sunxi-fel spl out/u-boot-sunxi-with-spl.bin`, then loop: `head -c 67108864 /dev/urandom > p; sunxi-fel write 0x40000000 p;
   sunxi-fel read 0x40000000 67108864 q; cmp p q` for offsets 0x40000000 + n x 64 MiB up to 0x5fffffff.
3. In Linux: `memtester 400M 5`, plus a CPU+GPU+USB load while watching the +1V35 rail with the scope.
4. Tuning knobs, in this order (all in the defconfig, source `arch/arm/mach-sunxi/dram_sun50i_h616.c`):
   - Failures at 648 MHz but not 480: drop `CONFIG_DRAM_CLK` (multiples of 24 MHz) to isolate timing from SI.
   - `CONFIG_DRAM_SUNXI_DX_ODT` (0x03030303) and `DX_DRI` (0x0e0e0e0e) per byte lane, `CA_DRI` (0x1c12) for address lines.
   - `TPR6` 0x33808080, `TPR10` 0x002f0006 (which training steps run), `TPR11` 0xddddcccc, `TPR12` 0xeddc7564
     (per-lane delay trims). These and the clock are the Yuzuki Chameleon values, tuned for a different board and chip.
   - Rail: 1360 mV vs 1500 mV (DCDC3).
5. Settings in this build: DDR3 mode (`SUNXI_DRAM_H616_DDR3_1333`), 648 MHz = DDR3-1296 (the 4 Gb Samsung DDR3L bin is
   rated well above that), PHY address map 0 (H616/H618), single rank, x16, A15 not connected on the DRAM (M7 is NC on the
   4 Gb die; the trace to U1 U18 is a reserved option for an 8 Gb part).
   The H616 to DRAM wiring is checked ball by ball against a working reference design by `check_pins.py`.

## 6. Wi-Fi and Bluetooth (AP6212)

Needs a kernel with `brcmfmac` and `hci_uart` and the firmware files from linux-firmware:
`brcm/brcmfmac43430-sdio.bin`, `brcm/brcmfmac43430-sdio.clm_blob`, an AP6212 NVRAM text as
`brcm/brcmfmac43430-sdio.tau,zero.txt` (from AMPAK), and `brcm/BCM43430A1.hcd` for Bluetooth.

Electrical first:
- 32.768 kHz LPO at UW1 pin 24 (net `/Wi-Fi BT AP6212/WL_LPO`, behind the RW9/RW10 divider from TCXO Y3): present within
  1 s of +3V3 (3 s worst case), within +/-30 ppm. Y3 output is at RW9.1 (B).
- WL_REG_ON (PG18, test pad R15.1 B, 123.5, 103.0) and BT_REG_ON (PG19) low from power-up (100 k pull-downs), still
  low >= 1 s after +3V3 rises, high only after the kernel mmc pwrseq (extra 1000 ms).

Software checks:
- `dmesg | grep -i -E 'mmc1|brcmfmac'`: SDIO card found on mmc1, firmware version printed, no timeout.
- `ip link` shows wlan0; `iw dev wlan0 scan | head`.
- Bluetooth: `dmesg | grep -i bluetooth`, `btmgmt info` or `bluetoothctl show`: controller present, `hciconfig -a` shows
  the BCM43438/AP6212. If the HCI never appears, check the UART lines (uart1 on PG6..PG9) with the scope and the
  `shutdown-gpios` level on BT_REG_ON.
- Wake lines: WL_WAKE_AP (PG15), BT_WAKE_AP (PG16), AP_WAKE_BT (PG17) are in the device tree; `cat /proc/interrupts` lists the host-wake IRQ.

## 7. HDMI

Upstream Linux v7.4 and U-Boot v2026.10 have no H616 HDMI or display-engine driver or device-tree node, so
the device tree only describes the connector and its 5 V switch. Until that exists, HDMI can only be verified
electrically:
- HDMI_5V at HDMI1.18 = 5 V (U5 TPS22950 is enabled by +3V3_VCC_IO).
- With a display attached the sink drives HPD: HHPD (U1 G18) is divided 10k/18k from the connector, 5 V in gives about 3.2 V.
  CEC and DDC idle high (RH13/RH14 2 k to +3V3_VCC_IO on the SoC side of the Q4/Q5 level shifters, pull-ups to HDMI_5V on the connector side).
- A picture needs a vendor BSP kernel (linux-sunxi H616 BSP) or newer upstream; test with that when needed.

## 8. USB

- USB0 (TYPEC1, device): from U-Boot `ums 0 mmc 0`, the PC sees the SD card; from Linux, `g_serial`/configfs gadget.
- USB1 (TYPEC2, host, DFP forced by TUSB320 PORT strapped high): VBUS (net USB1_VBUS, probe CP27.1 or R49.1) must be 0 V with
  nothing attached and 5 V within about 0.2 s of attaching a device (TUSB320 ID goes low, Q2 turns on, U4 TPS22950 switches).
  U-Boot: `usb start; usb tree`. Linux: `lsusb`, `dmesg`. Both plug orientations (CC1/CC2) must work.
- USB2 and USB3 (24-pin FPC J1 pins 3/4 and 5/6, 5 V on pin 1 unswitched): needs an FPC breakout; same tests.
- Current limits: U4 ILIM R45 1.5 k, U5 ILIM; verify a 0.5 A load on USB1 does not brown out +5V.

## 9. Automatic checks

- `build.sh` runs `check_pins.py` against the schematic netlist (kicad-cli export) and fails the build on any mismatch.
- `tests/test_check_pins.sh` mutates the device tree, defconfig and netlist (19 cases) and requires each to be rejected.

## Hardware access that is missing (schematic change requests)

Found by reading the netlist and the placed board (65.05 x 30.05 mm, 4 mounting holes).

| ID | Missing | Evidence | Request |
|---|---|---|---|
| CR-1 | Dedicated UART0 pads | UART0 exists only as DP40 pins 6/8/10 through R8/R9 (470 R). Fine if the header is fitted, no access if it is left off for a case | Add three SMD pads (or a 1x3 1.27 mm footprint) at the board edge: UART0_TX (after R8), UART0_RX (after R9), GND, no extra parts |
| CR-2 | FEL button / jumper | Only TP1: 1 mm pad on B at (137.08, 103.88) on `Net-(U1C-FEL)`; nearest GND pad is CP10.2, 1.7 mm away, under the SoC | Replace TP1 by a 2-pad FEL jumper or a tact switch from `Net-(U1C-FEL)` to GND at a board edge (keep RS9 10 k pull-up), plus a nearby GND pad. USB0 on TYPEC1 already carries FEL data and power |
| CR-3 | Reset and power buttons | No switch anywhere. SoC reset is `Net-(U1C-~{RESET})`, driven from PMIC PWROK (`AP_RESET_N`) through RS1 100 R, pulled up by RS7 10 k, CS3 1 nF. PWRON (U2.14) is only reachable on FPC J1.18 | Add SW_RST between `Net-(U1C-~{RESET})` (SoC side of RS1, so the PMIC output is not shorted) and GND; add a PWRON pad pair or switch to GND next to it, or at least test pads |
| CR-4 | Rail test points | Only TP1 exists. All rail probing today uses capacitor pads, mostly on B (table in section 1) | Add 1.0 mm test pads (same footprint as TP1) with silk names on: +5V, +3V3, +3V3_VCC_IO, +1V8, +0V9_VDD_SYS, +0V9_VDD_CPU, +1V35_VCC_DRAM, DDR_VREF, AP_RESET_N, WL_REG_ON, WL_LPO, PMU_SDA, PMU_SCK, TYPEC1_VBUS, USB1_VBUS, HDMI_5V, and three GND pads |
| CR-5 | Way to isolate the DRAM rail before SPL | DCDC3 OTP default is unpublished (R4.02); it feeds DRAM and U1 VCC_DRAM directly via LP3 and the +1V35 pour | Add a 0 R/solder-bridge pad in series with the DCDC3 output (LP3.2 to the +1V35 pour) so the PMIC rail can be measured unloaded on the first power-up. Optional, but it is the only first-power-up risk without a mitigation |
| CR-6 | Clear power-on path | PWRON has no pull or button and AXP313A power-on source is OTP (unknown) | Footprint for a pull-down/strap on PWRON (DNP 0 R to GND) so the board can be forced on without the FPC |
| CR-7 | Dropped features still wired | EPHY (J1 pins 8 to 12), TV_OUT (J1.20), LINEOUTL/R (J1.22/23) are still routed to the FPC though the brief drops them; the device tree leaves them out | Decide: remove the nets and ESD, or keep them as unused FPC pins. Not needed for boot |
| CR-8 | USB0 is device-only | TYPEC1 has fixed 5.1 k CC pull-downs (RP1/RP2), VBUS goes into eFuse U6, no ID/VBUS-detect line reaches U1. `dr_mode = "peripheral"` | The brief says USB0 OTG. OTG/host on TYPEC1 would need a CC controller and a VBUS source on the power-input port; not recommended. Confirm device-only is acceptable |
| CR-9 | +3V3 level | U3 SY8089 FB divider R40 47 k / R41 10 k. With V_FB = 0.6 V (check the datasheet) +3V3 is 3.42 V, not 3.30 V | If V_FB is 0.6 V and 3.3 V is wanted, R40 = 45.3 k (E96). Within H616/AP6212 ratings either way, so not a boot blocker |

Not requested: JTAG (U1 JTAG_SEL unconnected; H616 JTAG shares SDC0 pins), TUSB320 I2C (not connected; PORT strap and ID output
are enough for host-only).
