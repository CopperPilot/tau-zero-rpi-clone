# Boot, DRAM rail and Wi-Fi LPO (24 Dec 2026)

Datasheet and source review. Board unchanged: cbfc9b15. Nothing here was built or run on hardware.

## R5.03 Wi-Fi LPO: the fitted oscillator fails, swap planned

AMPAK AP6212 datasheet §10 (external LPO) requires **±30 ppm** at 32.768 kHz.

| Part | LCSC | Initial | Temperature | Other | Total | Verdict |
|---|---|---|---|---|---|---|
| Y3 now: SCTF SX1M32.768KM10F30TNN | C2901615 | ±10 ppm | ±30 ppm | ±3 ppm aging | **±43 ppm** | fails |
| Epson TG-3541CE 32.7680KXA3 | C1987384 | ±3.4 ppm (−40…85 °C, incl. initial) | — | ±1 VCC, ±3 aging, ±3 reflow | **≈ ±10.4 ppm** | passes, 3× margin |
| SiT1552AI-JE-DCC-32.768D | C367054 | ±5 ppm | incl. | | ≈ ±5–10 ppm | passes; 1508 CSP, 78 in stock |

Recommended: **TG-3541CE** (1157 in stock, $2.68, 3.2 × 2.5 mm, 10 pins).

- Pins: 1 OE, 2 VCC, 3 TEST→VCC, 4 OUT, 5/7/8 TEST→GND, 9 GND, 6/10 NC. Needs a 0.1 µF bypass at pin 2.
- The output feeds the existing RW9/RW10 divider into UW1.24 (WL_LPO), as Y3.3 does now.
- **Start-up 1 s max, 3 s at temperature extremes.** WL_REG_ON (U1 A2 = PG18) and BT_REG_ON (U1 B2 = PG19) are both GPIOs, so software must hold them low at least 1 s after +3V3 (3 s for the full range). In Linux this is the `mmc-pwrseq-simple` `post-power-on-delay-ms` / reset delay on the SDIO node; set it to ≥ 1000 ms.
- Not swapped on the board yet: Y3 sits on B.Cu under UW1 among U61, C11, C42, RW9, CW22, CW25 and DP40's THT pins. The 10-pin part goes in with the placement work that HDMI needs anyway (option B re-places U1/DDR). Land pattern from the Epson datasheet.

## R4.02 AXP313A DCDC3 (DRAM rail)

AXP313A datasheet (LCSC C5365290):

- DCDC3: 0.5–1.84 V, 10 mV steps up to 1.2 V then 20 mV steps, 2 A.
- Power-on default is listed as "定制" (customer OTP), so the datasheet does not give it. It cannot be confirmed without a part or Allwinner/X-Powers data.
- Why this is acceptable: mainline U-Boot `board/sunxi/board.c` calls `axp_set_dcdc3(CONFIG_AXP_DCDC3_VOLT)` **before** `sunxi_dram_init()`, and the BROM never touches DRAM. A low default only means DRAM is idle until SPL sets the rail. The risk is a default above the DRAM maximum (1.575 V); bring-up must measure the rail before loading SPL (checklist R9).
- `drivers/power/axp_spl.c` AXP313 DCDC3 entry: register 0x10 enable bit 2, voltage register 0x15 mask 0x7f, 500–1840 mV, 10 mV steps with 20 mV steps above register value 70. 1360 mV and 1500 mV are both reachable exactly.
- `Kconfig` default `AXP_DCDC3_VOLT` for AXP313 is **1100**: too low. The defconfig must set it.

## R5.02 DRAM init in mainline U-Boot

- DRAM: Samsung K4B4G1646E-BYMA (C2940213). Datasheet: DDR3L, dual voltage, operating at JEDEC 1.35 V (1.283–1.45 V) **and** 1.5 V (1.425–1.575 V).
- H616 DDR3 is supported in mainline: `CONFIG_SUNXI_DRAM_H616_DDR3_1333` (`arch/arm/mach-sunxi/dram_sun50i_h616.c`).
- Nearest mainline board: `yuzukihd-chameleon` (H618 + AXP313A + DDR3, PMIC on R_I2C). Tau's PMIC I²C is on PL0/PL1 (U1 C18/B18), the same R_I2C bus.
- Draft config: [tau-zero_defconfig.draft](tau-zero_defconfig.draft). It takes Chameleon's DRAM values (648 MHz, ODT/DRI/TPR) and starts at DCDC3 = 1500 mV, which the dual-voltage part allows and Chameleon uses. Move to 1360 mV for DDR3L after first boot. eMMC and SPI-flash options are dropped (Tau has microSD only).
- Orange Pi Zero2 (H616 + AXP305 + DDR3) values were compared as a second reference.
- Open: the device tree, and TPR tuning on real boards. Both are bring-up work (R9).

## Checklist

- R4.02: datasheet checked; default is OTP-customized and not published; SPL sets it before DRAM init; defconfig value fixed. Measure the rail at bring-up.
- R5.02: driver and config identified, draft defconfig written. Device tree and tuning at bring-up.
- R5.03: budget proven to fail with the fitted part; replacement chosen with 3× margin; enable delay specified (≥ 1 s, 3 s worst case). Part swap pending placement.

Fabrication hold.
