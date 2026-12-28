# Build record

Source commit 6de736477a811698e42d35d55c797629f2d2bc73, built twice on 28 December 2026 with `firmware/build.sh`, each time from its own fresh clone with its own build folder. Both runs ended with exit code 0, and every file in the two `out/` folders is identical (`diff -r`).

- Checksums of all output files: [`../SHA256SUMS`](../SHA256SUMS)
- Log of the first run: [`build.log`](build.log)
- Pin check with planted faults: [`test_check_pins.log`](test_check_pins.log), run again later on 28 December with the newer `check_pins.py`, test script and schematic, on the output files of this build (same checksums)

The image has never run on a Tau Zero board. Both builds ran on the same computer, one after the other.

The commit that adds this record changes only this file, `SHA256SUMS`, `BRINGUP.md` and the logs, none of which goes into the image. Any later change to the sources needs a new build and a new record.

## Versions (`out/VERSIONS.txt`)

```
firmware commit 6de736477a811698e42d35d55c797629f2d2bc73
u-boot v2026.10 5508406582f6f7120dce0c4b3059819a41788db2 + u-boot/patches
tf-a v2.14.0 1d5aa939bc8d3d892e2ed9945fa50e36a1a924cc
linux v7.4 87b69755cfd30f028f8f8822a7f1ea88036f7d88 + linux/patches/series
sunxi-tools 2549daa189bb3559470a667bddfa6e3afbc428bc
toolchain arm-gnu-toolchain-13.3.rel1-x86_64-aarch64-none-linux-gnu sha256 322f0b4482fc0d9fa0bb468134841f08d8c554c54ff5aa29a13a7a24bf7e1eb5
busybox busybox-1.37.0.tar.bz2 sha256 3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
linux-firmware 6569e83cfaab540272bc7ae4a28957a00e9f8d1a
SOURCE_DATE_EPOCH 1791236133
```
