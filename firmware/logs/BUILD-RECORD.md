# Build record

Source commit 505590df24541839e4d483a66f7adaf1d501ba1e, built twice on 30 December 2026 with `firmware/build.sh`, each time from its own fresh clone with its own build folder. Both runs ended with exit code 0, and every file in the two `out/` folders is identical (`diff -r`).

- Checksums of all output files: [`../SHA256SUMS`](../SHA256SUMS)
- Log of the first run: [`build.log`](build.log)
- Pin check with planted faults: [`test_check_pins.log`](test_check_pins.log), 132 of 132

The image has never run on a Tau Zero board. Both builds ran on the same computer, one after the other.

The commit that adds this record changes only this file, `SHA256SUMS` and the logs, none of which goes into the image. Any later change to the sources needs a new build and a new record.

## Getting the files

The output files are not in the repository, and nothing is published for download. Whoever has only the commit builds them again. In a clone of this repository with the present commit checked out:

```
R=$PWD; W=/path/with/20/GB
git clone "$R" "$W/repo" && git -C "$W/repo" checkout 505590df24541839e4d483a66f7adaf1d501ba1e
"$W/repo/firmware/build.sh"                                             # network needed, no root. About 20 min with 4 jobs
(cd "$W/repo/firmware/out" && sha256sum -c "$R/firmware/SHA256SUMS")    # all 14 lines must say OK
python3 firmware/tests/check_built_limits.py "$W/repo/firmware/out"     # must end with PASS
```

Build the source commit above, not a later one: that is what was tested. The time stamps in the image come from the pinned U-Boot commit, so the day of the build does not matter. The same checksums on **another** computer are not tested. If a checksum differs there, the limits check says "is not the recorded one": such files are not the recorded image.

**Result, 30 December 2026,** on the outputs of both builds: 14 of 14 checksums OK in each, and `check_built_limits.py` ends with PASS, exit code 0, in each: CPU at most 1008 MHz, slowing down from 70 C, off at 105 C, and the SDIO pull-ups of PG1 to PG5 on, in both device trees; refresh every 3867 ns at 480 MHz, CL8 with CWL6 in the DRAM, the controller and the PHY, in the SPL; HDMI pixel clock at most 148.5 MHz in the kernel. New since the image before this one: the checker also reads INIT0 from the SPL and wants CKE low for at least 500 us after RESET (U-Boot patch 0003). The value 0x000200eb was also read by eye in the disassembled SPL of the first build. The checker does not look at the command drive: `CONFIG_DRAM_SUNXI_CA_DRI=0x0e0e` stands in `out/u-boot.config`. On the first build also `test_image.sh` 20 of 20, `test_drivers.py` 76 devices with a driver, and `test_qemu.sh` 7 of 7 (kernel and shell only, no H616 in it).

**The image before this one** (source commit 36cb8b53ecd05a828906bab0dd46beee7a9dedad, 29 December) has the same clock, 480 MHz with CL8 and CWL6, but the command drive CA_DRI 0x1c12 and no patch 0003: the wait between RESET and CKE is then whatever the chip starts with. It fails the present check: four checksums are not the recorded ones, and "the DRAM settings in the SPL cannot be read", because INIT0 is not set to a known value there. Do not use it.

**Other settings** (`DRAM=...`, BRINGUP section 5): only their SPL was built, not recorded here. The check accepts 648 MHz with CL9/CWL7 and refuses 648 MHz with CL13/CWL9.

## Versions (`out/VERSIONS.txt`)

```
firmware commit 505590df24541839e4d483a66f7adaf1d501ba1e
u-boot v2026.10 5508406582f6f7120dce0c4b3059819a41788db2 + u-boot/patches
tf-a v2.14.0 1d5aa939bc8d3d892e2ed9945fa50e36a1a924cc
linux v7.4 87b69755cfd30f028f8f8822a7f1ea88036f7d88 + linux/patches/series
sunxi-tools 2549daa189bb3559470a667bddfa6e3afbc428bc
toolchain arm-gnu-toolchain-13.3.rel1-x86_64-aarch64-none-linux-gnu sha256 322f0b4482fc0d9fa0bb468134841f08d8c554c54ff5aa29a13a7a24bf7e1eb5
busybox busybox-1.37.0.tar.bz2 sha256 3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
linux-firmware 6569e83cfaab540272bc7ae4a28957a00e9f8d1a
SOURCE_DATE_EPOCH 1791236133
```
