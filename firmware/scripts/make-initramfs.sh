#!/usr/bin/env bash
# Build the bring-up root filesystem (initramfs) without root and the same way every time.
#   make-initramfs.sh OUT.cpio.gz GEN_INIT_CPIO BUSYBOX RADIO_DIR
# GEN_INIT_CPIO is built from scripts/gen_init_cpio.c of the kernel; it can make device nodes without root.
set -euo pipefail
OUT=${1:?}; GEN=${2:?}; BB=${3:?}; RADIO=${4:?}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/../rootfs" && pwd)
list=$(mktemp "${TMPDIR:?}/initramfs.XXXXXX"); trap 'rm -f "$list"' EXIT
{
    for d in /dev /proc /sys /bin /sbin /usr /usr/bin /usr/sbin /etc /mnt /tmp /root /lib /lib/firmware; do echo "dir $d 755 0 0"; done
    echo "nod /dev/console 600 0 0 c 5 1"; echo "nod /dev/null 666 0 0 c 1 3"
    echo "file /init $HERE/init 755 0 0"
    echo "file /bin/busybox $BB 755 0 0"
    echo "slink /bin/sh busybox 777 0 0"
    echo "file /bin/tau-check $HERE/tau-check 755 0 0"
    ( cd "$RADIO" && find . -mindepth 1 -type d | LC_ALL=C sort | sed 's,^\.,,' | while read -r d; do echo "dir /lib/firmware$d 755 0 0"; done
      find . -type f | LC_ALL=C sort | sed 's,^\./,,' | while read -r f; do echo "file /lib/firmware/$f $RADIO/$f 644 0 0"; done )
} > "$list"
"$GEN" -t "${SOURCE_DATE_EPOCH:?}" "$list" | gzip -9 -n > "$OUT"
echo "wrote $OUT ($(stat -c %s "$OUT") bytes, $(grep -c '^file' "$list") files)"
