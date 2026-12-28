#!/usr/bin/env bash
# Build a Tau Zero microSD image without root.
#
#   make-sd-image.sh OUT.img U-BOOT-WITH-SPL.bin BOOT.SCR DTB [KERNEL_IMAGE [INITRAMFS.cpio.gz]]
#
# Layout (512-byte sectors), matching what the H616 boot ROM reads:
#   sector 0         MBR (partition table only, boot code area is not used)
#   sector 16 (8 KiB) u-boot-sunxi-with-spl.bin  (SPL at 8 KiB, BL31 + U-Boot follow in the same blob)
#   sector 2048 (1 MiB) partition 1, ext4 "TAUBOOT", 96 MiB: /boot.scr, /dtb/allwinner/*.dtb, /Image,
#                       /initramfs.cpio.gz
#   rest of the image is free; make partition 2 (root filesystem) yourself, bootargs expect
#   /dev/mmcblk0p2.
# Needs: truncate, dd, sfdisk, debugfs, mke2fs (-d populates the filesystem, no mount, no root).
set -euo pipefail

OUT=${1:?usage: make-sd-image.sh OUT.img U-BOOT-WITH-SPL.bin BOOT.SCR DTB [KERNEL_IMAGE [INITRAMFS]]}
UBOOT=${2:?}; BOOTSCR=${3:?}; DTB=${4:?}; KERNEL=${5:-}; INITRAMFS=${6:-}
IMG_MIB=${IMG_MIB:-112}
P1_START_SECTORS=2048
P1_MIB=96
EPOCH=${SOURCE_DATE_EPOCH:-1767225600}

for f in "$UBOOT" "$BOOTSCR" "$DTB"; do [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }; done
UBOOT_SECTORS=$(( ($(stat -c %s "$UBOOT") + 511) / 512 ))
if [ $((16 + UBOOT_SECTORS)) -gt $P1_START_SECTORS ]; then
    echo "u-boot image ($UBOOT_SECTORS sectors) overlaps partition 1" >&2; exit 1
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/tau-sd.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/p1/dtb/allwinner"
cp "$BOOTSCR" "$work/p1/boot.scr"
cp "$DTB" "$work/p1/dtb/allwinner/sun50i-h616-tau-zero.dtb"    # the name boot.cmd loads
if [ -n "$KERNEL" ]; then cp "$KERNEL" "$work/p1/Image"; fi
if [ -n "$INITRAMFS" ]; then cp "$INITRAMFS" "$work/p1/initramfs.cpio.gz"; fi
chmod -R u=rwX,go=rX "$work/p1"; find "$work/p1" -exec touch -h -d "@$EPOCH" {} +

# Filesystem for partition 1 (fixed UUID and time so the image is reproducible)
rm -f "$work/p1.ext4"
E2FSPROGS_FAKE_TIME=$EPOCH mke2fs -q -t ext4 -O ^has_journal -L TAUBOOT \
    -U 5a7a0000-7a7a-4a7a-8a7a-7a7a7a7a7a7a -E hash_seed=5a7a0000-7a7a-4a7a-8a7a-7a7a7a7a7a7a,root_owner=0:0 \
    -d "$work/p1" "$work/p1.ext4" "${P1_MIB}M"
# mke2fs gives every file a random generation number and copies its change time, owner and group from this computer
{ find "$work/p1" -mindepth 1 -printf '/%P\n' | LC_ALL=C sort; echo /; echo /lost+found; } |
    while read -r f; do for set in "generation 0" "ctime @$EPOCH" "uid 0" "gid 0"; do echo "set_inode_field $f $set"; done; done > "$work/gen.cmd"
E2FSPROGS_FAKE_TIME=$EPOCH debugfs -w -f "$work/gen.cmd" "$work/p1.ext4" > /dev/null 2> "$work/gen.err" || true
if grep -v '^debugfs ' "$work/gen.err"; then echo "debugfs failed" >&2; exit 1; fi

rm -f "$OUT"
truncate -s "${IMG_MIB}M" "$OUT"
printf 'label: dos\nlabel-id: 0x7a7a7a7a\nunit: sectors\n\nstart=%d, size=%d, type=83\n' \
    "$P1_START_SECTORS" $((P1_MIB * 2048)) | sfdisk --quiet "$OUT"
dd if="$UBOOT" of="$OUT" bs=512 seek=16 conv=notrunc status=none
dd if="$work/p1.ext4" of="$OUT" bs=512 seek=$P1_START_SECTORS conv=notrunc status=none
echo "wrote $OUT ($(stat -c %s "$OUT") bytes): u-boot $(stat -c %s "$UBOOT") bytes at sector 16, partition 1 at sector $P1_START_SECTORS"
