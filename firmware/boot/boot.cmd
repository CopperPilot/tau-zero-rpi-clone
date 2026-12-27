# Tau Zero boot script (compiled to boot.scr by build.sh). Runs from U-Boot's distro boot
# when found on the first partition of the SD card, or on SPI NOR with a second-stage layout.

# Radio reset lines: WL_REG_ON (PG18) and BT_REG_ON (PG19) have 100k pull-downs and are held
# low from power-up. Drive them low explicitly and hold them for 1 s so the 32.768 kHz TCXO (Y3,
# 1 s start-up, 3 s worst case over temperature) is running before anything releases them. The
# kernel's mmc-pwrseq then releases WL_REG_ON and waits another 1000 ms.
gpio clear PG18
gpio clear PG19
sleep 1

setenv bootargs "console=ttyS0,115200 earlycon root=/dev/mmcblk0p2 rootwait rw"

# SD card is mmc 0. Kernel and device tree sit on the boot partition.
if test -e mmc 0:1 /Image; then
    load mmc 0:1 ${kernel_addr_r} /Image
    load mmc 0:1 ${fdt_addr_r} /dtb/allwinner/sun50i-h616-tau-zero.dtb
    booti ${kernel_addr_r} - ${fdt_addr_r}
else
    echo "Tau Zero: no /Image on mmc 0:1, nothing to boot. Staying in U-Boot."
fi
