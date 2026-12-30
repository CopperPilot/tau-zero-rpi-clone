#!/usr/bin/env bash
# Reads out/tau-zero-sd.img back and checks that it is what the boot ROM, SPL and boot.scr will look for. Needs no root.
# Usage: tests/test_image.sh [IMAGE]   (after build.sh)
set -uo pipefail
FW=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); OUT=${TAU_OUT_DIR:-$FW/out}; IMG=${1:-$OUT/tau-zero-sd.img}
W=$(mktemp -d "${TMPDIR:?set TMPDIR}/image.XXXXXX"); trap 'rm -rf "$W"' EXIT
n=0; bad=0
t() { local name=$1; shift; if "$@" > /dev/null 2>&1; then echo "PASS  $name"; else echo "FAIL  $name"; bad=$((bad+1)); fi; n=$((n+1)); }
start=$(sfdisk -d "$IMG" | sed -n 's/.*start= *\([0-9]*\), size= *\([0-9]*\).*/\1/p' | head -1)
size=$(sfdisk -d "$IMG" | sed -n 's/.*start= *\([0-9]*\), size= *\([0-9]*\).*/\2/p' | head -1)
dd if="$IMG" of="$W/p1" bs=512 skip="$start" count="$size" status=none
get() { debugfs -R "dump $1 $W/f" "$W/p1" 2>/dev/null; [ -s "$W/f" ] && cmp "$W/f" "$2"; rc=$?; rm -f "$W/f"; return $rc; }
spl() { dd if="$IMG" bs=1 skip=$((8192 + 4)) count=8 status=none | grep -q 'eGON.BT0'; }
uboot() { cmp -n "$(stat -c %s "$OUT/u-boot-sunxi-with-spl.bin")" -i 8192:0 "$IMG" "$OUT/u-boot-sunxi-with-spl.bin"; }
t "eGON boot header at 8 KiB" spl
t "SPL, BL31 and U-Boot at 8 KiB are the built file" uboot
t "file system is clean" e2fsck -fn "$W/p1"
t "/boot.scr" get /boot.scr "$OUT/boot.scr"
t "/Image" get /Image "$OUT/Image"
# every file that boot.cmd loads must be on the card
while read -r f; do t "boot.cmd loads $f, and it is there" sh -c "debugfs -R 'stat $f' '$W/p1' 2>/dev/null | grep -q 'Type: regular'"; done \
    < <(sed -n 's/^ *load mmc 0:1 \${[a-z_]*} \(\/.*\)$/\1/p' "$FW/boot/boot.cmd")
t "device tree is the checked Linux one" get /dtb/allwinner/sun50i-h616-tau-zero.dtb "$OUT/sun50i-h616-tau-zero.linux.dtb"
t "/initramfs.cpio.gz" get /initramfs.cpio.gz "$OUT/initramfs.cpio.gz"
( mkdir "$W/r" && cd "$W/r" && gzip -dc "$OUT/initramfs.cpio.gz" | cpio -idm --quiet --no-absolute-filenames 'lib/*' 'init' 'bin/*' 2>/dev/null )
while read -r sha _ dest; do t "radio file $dest" sh -c "echo '$sha  $W/r/lib/firmware/$dest' | sha256sum -c --status -"; done < <(grep -E '^[0-9a-f]{64} ' "$FW/radio/files.txt")
t "no Bluetooth patch file in the released image" sh -c "! ls $W/r/lib/firmware/brcm/*.hcd"
# the image must not depend on who built it and when: build it again later, with another umask, and as another user ID
again() { ( umask 077; export SOURCE_DATE_EPOCH; SOURCE_DATE_EPOCH=$(awk '$1 == "SOURCE_DATE_EPOCH" {print $2}' "$OUT/VERSIONS.txt")
    "$@" "$FW/scripts/make-sd-image.sh" "$W/again.img" "$OUT/u-boot-sunxi-with-spl.bin" "$OUT/boot.scr" \
        "$OUT/sun50i-h616-tau-zero.linux.dtb" "$OUT/Image" "$OUT/initramfs.cpio.gz" ) && cmp "$W/again.img" "$IMG"; }
t "same image when built again at another time" again env
if unshare -r true 2>/dev/null; then t "same image when built by another user" again unshare -r; else echo "SKIP  no user namespaces: image not built as another user"; fi
echo; echo "$((n-bad)) passed, $bad failed"; [ "$bad" = 0 ]
