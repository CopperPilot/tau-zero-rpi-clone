# Tau Zero boot script (compiled to boot.scr by build.sh). Runs from U-Boot's distro boot
# when found on the first partition of the SD card, or on SPI NOR with a second-stage layout.

# Radio reset lines: WL_REG_ON (PG18) and BT_REG_ON (PG19) have 100k pull-downs and are held
# low from power-up. Drive them low explicitly and hold them for 1 s so the 32.768 kHz TCXO (Y3,
# 1 s start-up, 3 s worst case over temperature) is running before anything releases them. The
# kernel's mmc-pwrseq then releases WL_REG_ON and waits another 1000 ms.
gpio clear PG18
gpio clear PG19
sleep 1

# Kernel messages go to HDMI (tty0) and to the serial port. The initramfs starts the system on the second partition if there is one,
# otherwise it gives a shell. Without an initramfs the kernel mounts the second partition itself.
# 1080p60 (148.5 MHz) on every display: a 4K display would ask for 594 MHz, for which the HDMI lines of this board are not checked.
setenv bootargs "console=tty0 console=ttyS0,115200 earlycon video=HDMI-A-1:1920x1080@60"

# SD card is mmc 0. Kernel and device tree sit on the boot partition.
if test -e mmc 0:1 /Image; then
    load mmc 0:1 ${kernel_addr_r} /Image
    load mmc 0:1 ${fdt_addr_r} /dtb/allwinner/sun50i-h616-tau-zero.dtb
    if test -e mmc 0:1 /initramfs.cpio.gz; then
        load mmc 0:1 ${ramdisk_addr_r} /initramfs.cpio.gz
        booti ${kernel_addr_r} ${ramdisk_addr_r}:${filesize} ${fdt_addr_r}
    else
        setenv bootargs "${bootargs} root=/dev/mmcblk0p2 rootwait rw"
        booti ${kernel_addr_r} - ${fdt_addr_r}
    fi
else
    echo "Tau Zero: no /Image on mmc 0:1, nothing to boot. Staying in U-Boot."
fi
