# Tau Zero boot script (compiled to boot.scr by build.sh). Runs from U-Boot's distro boot
# when found on the first partition of the SD card, or on SPI NOR with a second-stage layout.

# Radio enables: WL_REG_ON (PG18) and BT_REG_ON (PG19) have 100k pull-downs, so they are low from
# power-up. Drive them low and wait 3 s, so that the 32.768 kHz oscillator Y3 runs before Linux
# raises them: it needs up to 1 s at 25 C and up to 3 s over its temperature range. The wait is here
# because the delay of the kernel's mmc-pwrseq starts only when WL_REG_ON is already high.
gpio clear PG18
gpio clear PG19
sleep 3

# Kernel messages go to HDMI (tty0) and to the serial port. The initramfs starts the system on the second partition if there is one,
# otherwise it gives a shell. Without an initramfs the kernel mounts the second partition itself.
# 1080p60 (148.5 MHz) for the console. The kernel refuses everything above 148.5 MHz (linux/patches/0018), whoever asks. To try 2160p30 add
# sun8i_drm_hdmi.max_clock=297000 here: the HDMI lines of this board are designed for 1080p60 only.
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
