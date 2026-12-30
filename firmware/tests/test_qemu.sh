#!/usr/bin/env bash
# Starts out/Image with out/initramfs.cpio.gz on the "virt" machine of QEMU and types into the shell.
# It proves that this kernel starts, unpacks the root file system and gives a working shell. QEMU has no H616: nothing here tests
# HDMI, radio, SD, USB, the PMIC, DRAM or the device tree of the board.
# Usage: QEMU="qemu-system-aarch64 [-L firmware-dir]" tests/test_qemu.sh   (after build.sh)
set -uo pipefail
FW=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); OUT=${TAU_OUT_DIR:-$FW/out}; LOG=${TMPDIR:?set TMPDIR}/qemu-start.log
# shellcheck disable=SC2086
( sleep "${WAIT:-30}"; echo 'echo sum=$((40+2)) $(uname -r); find /lib/firmware -type f | wc -l; zcat /proc/config.gz | grep DW_HDMI='; sleep 3; echo 'poweroff -f'; sleep 5 ) |
    timeout 120 ${QEMU:-qemu-system-aarch64} -M virt -cpu cortex-a53 -smp 4 -m 512 -nographic -nic none \
        -kernel "$OUT/Image" -initrd "$OUT/initramfs.cpio.gz" -append "console=ttyAMA0" > "$LOG" 2>&1
bad=0
for want in 'Run /init as init process' '== Tau Zero check, Linux 7.4.0-tau' '^sum=42 7.4.0-tau' '^7' '^CONFIG_DRM_SUN8I_DW_HDMI=y' 'reboot: Power down'; do
    if grep -q "$want" <(tr -d '\r' < "$LOG"); then echo "PASS  $want"; else echo "FAIL  $want"; bad=1; fi
done
if grep -E 'Kernel panic|Oops|BUG:|WARNING:' "$LOG"; then echo "FAIL  kernel fault"; bad=1; else echo "PASS  no kernel fault in the log"; fi
exit $bad
