# 04.04 Boot media

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
**No case below has been tried.** "Expected" is read from the H616 user manual v1.0 p125 to p132 and from our boot script. The manual has no words about damaged media, only the arrows of its flow charts.

## What selects the medium

| Input | On the board | Effect |
|---|---|---|
| FEL, U1.B17 | 10k up (RS9), SW2 and TP1 to GND | low at reset: FEL over USB0 |
| PC3, PC4, PC5, PC6 | R38 up, R23 up, R19 down, R20 up = 1101 | SD card first (SMHC0), then SPI NOR, then FEL |
| eFuse BOOT_MODE | not burnt, assumed for a new chip | if burnt, it would replace the pins |

| Medium | Wiring | Where the boot ROM reads |
|---|---|---|
| TF1, SDC0, 3.3 V | detect: RC3 100k up, CC2. CMD: RC1 100k up. Clock: RS4 | sector 16, 8 KiB |
| U61 W25Q128, SPI0, 3.3 V | CS: R38 10k up. /WP and /HOLD tied to +3V3. One data line, 40 MHz | offset 0; SPL then loads U-Boot from 0x8000 |

U61 gets its supply from +3V3 and the pins of U1 from +3V3_VCC_IO. The boot ROM does not look at the card detect line; Linux does.

## Matrix

| SD card | SPI NOR | FEL button | Expected | Seen as | Repair |
|---|---|---|---|---|---|
| none | blank | no | FEL | `sunxi-fel ver` answers | write one of the two |
| any | any | held at reset | FEL | the same | - |
| good | any | no | Linux from the card | log of BRINGUP section 4 | - |
| blank, no boot loader | good | no | SPL and U-Boot from NOR | "Trying to boot from SPI" | write the card |
| none | good | no | U-Boot from NOR. **It stays at the prompt: the NOR holds no Linux** | "Trying to boot from SPI", then the prompt | insert a card |
| boot loader good, no `/Image` | any | no | U-Boot from the card stays at the prompt | "no /Image on mmc 0:1" | copy the files |
| SPL damaged, checksum wrong | good | no | NOR, if the ROM goes on after a bad checksum. **Not certain** | "SPI" in the log | write the card |
| SPL damaged | blank | no | FEL. **Not certain** | `sunxi-fel ver` | write the card |
| SPL good, U-Boot behind it damaged | any | no | **Not known.** The ROM is done by then, so it does not try the NOR | log stops after "Trying to boot from MMC1" | FEL button |
| `/Image` or device tree damaged | any | no | U-Boot loads it; `booti` refuses it or Linux hangs. No checksum is tested | log stops | write the card |
| none | damaged | no | FEL. **Not certain** | `sunxi-fel ver` | FEL, write the NOR |
| pulled out while running | any | no | the bring-up system runs from memory and goes on; a write to the card is lost | `dmesg` | restart |

FEL by button does not depend on either medium. So every damaged case can be repaired, if USB0, the SoC and its supplies work. Writing the NOR through FEL also needs no working DRAM by its method; never tried (item 04.07).

## Test on the first board

After BRINGUP section 5 has passed: rows 1 to 6 once each. Then the damaged cases on a card written for it: overwrite 1 KiB at sector 16 (SPL), and in another copy 1 KiB in U-Boot. Write down which medium the log names. This is not in BRINGUP.md yet.

## Images

14 checksums in `firmware/SHA256SUMS`, from commit 505590df. Two builds from two fresh clones gave the same files (firmware/logs/BUILD-RECORD.md). `tests/test_image.sh` reads the card image back. `tests/test_qemu.sh` starts only the kernel and the root file system, on a machine that is no H616: it says nothing about the boot ROM, SPL or DRAM.
