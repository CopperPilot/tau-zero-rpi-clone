# Build record

Source commit 1e33c7a8849e9c21a9455dc4efddd7e16c437206, built twice on 30 December 2026 with `firmware/build.sh`, each time from its own fresh clone with its own build folder. Both runs ended with exit code 0, and every file in the two `out/` folders is identical (`diff -r`).

- Checksums of all output files: [`../SHA256SUMS`](../SHA256SUMS)
- Log of the first run: [`build.log`](build.log)
- Pin check with planted faults: [`test_check_pins.log`](test_check_pins.log), 132 of 132

The image has never run on a Tau Zero board. Both builds ran on the same computer, one after the other.

Commits between the source commit and this record change only documents, `SHA256SUMS`, logs and tools for the layout, none of which goes into the image. The pin test ran on the first build. Any later change to the sources needs a new build and a new record.

## Getting the files

The output files are not in the repository, and nothing is published for download. Whoever has only the commit builds them again. In a clone of this repository with the present commit checked out:

```
R=$PWD; W=/path/with/20/GB
git clone "$R" "$W/repo" && git -C "$W/repo" checkout 1e33c7a8849e9c21a9455dc4efddd7e16c437206
"$W/repo/firmware/build.sh"                                             # network needed, no root. About 20 min with 4 jobs
(cd "$W/repo/firmware/out" && sha256sum -c "$R/firmware/SHA256SUMS")    # all 14 lines must say OK
python3 firmware/tests/check_built_limits.py "$W/repo/firmware/out"     # must end with PASS
```

Build the source commit above, not a later one: that is what was tested. The time stamps in the image come from the pinned U-Boot commit, so the day of the build does not matter. The same checksums on **another** computer are not tested. If a checksum differs there, the limits check says "is not the recorded one": such files are not the recorded image.

**Result, 30 December 2026,** on the outputs of both builds: 14 of 14 checksums OK in each, and `check_built_limits.py` ends with PASS, exit code 0, in each. Its lines, the same for both:

```
sun50i-h616-tau-zero.uboot.dtb: CPU at most 1008 MHz, slows down from 70 C, off at 105 C. SDIO pull-ups of PG1 to PG5 on. Card and radio at most 40 MHz, 3.3 V, drive level 3 for the clocks, 0 for the rest
sun50i-h616-tau-zero.linux.dtb: CPU at most 1008 MHz, slows down from 70 C, off at 105 C. SDIO pull-ups of PG1 to PG5 on. Card and radio at most 40 MHz, 3.3 V, drive level 3 for the clocks, 0 for the rest
SPL: refresh register 0x001d0054: every 3867 ns, 350 ns long, at 480 MHz
SPL: DRAM at 480 MHz (tCK 2.083 ns) with CL8, CWL6, WR8; tAA 16.67 ns
SPL: card at most 40 MHz, drive levels PF0 0, PF1 0, PF2 3, PF3 0, PF4 0, PF5 0
SPL: CPU starts at 408 MHz, then at most 1008 MHz
Image: HDMI pixel clock at most 148.5 MHz
PASS
```

- **Limit of the SPL line about the card:** `tests/spl_card.py` runs the machine code on a model. The model stops in `mmc_create`, at memory it does not know. The pins and the highest clock are set before that; a change after it would not be seen.
- **Limit of the SPL line about the CPU:** `tests/spl_cpu.py`, added after the build, reads which clocks the SPL sets, not in which order. The order is in the U-Boot source: 408 MHz first, 1008 MHz only after the AXP313A has taken all its voltages. The clock the boot ROM uses before that is not published. The check would also miss a second function that writes the CPU PLL behind a point where its model stops. For this build the reviewer looked at every place in the disassembly that forms an address at 0x0300xxxx: only `clock_h6_set_cpu_pll` reaches the CPU PLL.
- **The boot ROM** reads the SPL from the card with settings of its own. They cannot be changed and are not checked.
- **Drive levels and clock are read, the wave is not.** The overshoot on CMD and the data lines of card and radio stays open and not provable (TABLES section 9, BRINGUP 11.16 and 11.29).
- The checker also wants CKE low for at least 500 us after RESET (U-Boot patch 0003). It has no limit for drive and termination of the DRAM: `CONFIG_DRAM_SUNXI_DX_ODT=0x08080808`, `CONFIG_DRAM_SUNXI_DX_DRI=0x0e0e0e0e` and `CONFIG_DRAM_SUNXI_CA_DRI=0x0e0e` stand in `out/u-boot.config`.
- On the first build also `test_image.sh` 20 of 20, `test_drivers.py` 76 devices with a driver, and `test_qemu.sh` 7 of 7 (kernel and shell only, no H616 in it).

**The image before this one** (source commit 76e70cb9bed5b86d8d6e317a3d03bb3390689148, also 30 December) ran card and radio at 50 MHz with all their pins at drive level 2. It fails the present check, in both device trees and in the SPL. Use it only for comparison, if a board does not start from the card. Do not use any older one: they differ in DRAM termination and command drive.

**Other settings** (`DRAM=...`, BRINGUP section 5): only their SPL was built, not recorded here. The check accepts 648 MHz with CL9/CWL7 and refuses 648 MHz with CL13/CWL9.

## Versions (`out/VERSIONS.txt`)

```
firmware commit 1e33c7a8849e9c21a9455dc4efddd7e16c437206
u-boot v2026.10 5508406582f6f7120dce0c4b3059819a41788db2 + u-boot/patches
tf-a v2.14.0 1d5aa939bc8d3d892e2ed9945fa50e36a1a924cc
linux v7.4 87b69755cfd30f028f8f8822a7f1ea88036f7d88 + linux/patches/series
sunxi-tools 2549daa189bb3559470a667bddfa6e3afbc428bc
toolchain arm-gnu-toolchain-13.3.rel1-x86_64-aarch64-none-linux-gnu sha256 322f0b4482fc0d9fa0bb468134841f08d8c554c54ff5aa29a13a7a24bf7e1eb5
busybox busybox-1.37.0.tar.bz2 sha256 3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
linux-firmware 6569e83cfaab540272bc7ae4a28957a00e9f8d1a
SOURCE_DATE_EPOCH 1791236133
```
