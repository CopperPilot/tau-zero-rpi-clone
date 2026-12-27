# DCDC3 (+1V35_VCC_DRAM) before the SPL sets it

Checked 27 Dec 2026. Nothing has been measured.

**Conclusion: keep the direct connection. No isolation footprint.** The datasheets alone do not prove it safe; shipping boards wired the same way do support it. Measure TP6 on the first board before trusting it.

## The question
From power-on until SPL writes the PMIC, DCDC3 sits at a factory default. That rail feeds UD1 (VDD, VDDQ) and U1 VCC_DRAM directly.

| Item | Value | Source |
|---|---|---|
| DCDC3 programmable range | 0.5 to 1.84 V, +/-1.5 %, so at most 1.868 V | AXP313A v1.0 p1, p11, p21 |
| DCDC3 default voltage and on/off state | "Customization": **not published** | AXP313A p18, p20 |
| DCDC3 over-voltage shutdown | 120 % of the set value; does not catch a high default | AXP313A p12, p16 |
| K4B4G1646E VDD/VDDQ absolute maximum | **1.80 V** (operating 1.283-1.45 V or 1.425-1.575 V) | Samsung datasheet p10 |
| H616 VCC_DRAM absolute maximum | 2.16 V | H616 datasheet v1.0 |

If the default were the top code, the DRAM would see up to 68 mV more than its absolute maximum. A default up to 1.76 V stays inside it at +/-1.5 %. The H616 is safe at any code.

## When SPL lowers it
`board/sunxi/board.c` in the pinned U-Boot v2026.10 calls `axp_set_dcdc3()` at line 609 and `sunxi_dram_init()` at line 656. The boot ROM and SPL run from internal SRAM, so nothing uses the DRAM earlier. The exposure lasts until SPL runs. In FEL with no SPL loaded, or with no boot media, it lasts as long as the board is powered.
If the I2C write fails, SPL continues and the DRAM runs at the default voltage. The RESET and I2C pull-up fix (+1V8) matters for this too.

## What working boards do
| Board | PMIC and DRAM | Connection | Evidence |
|---|---|---|---|
| YuzukiHD Chameleon | AXP313A, DDR3 | DCDC3, 1 uH, VCC_DRAM. No link or switch | schematic; mainline defconfig sets 1500 mV |
| MangoPi MQ-Quad | AXP313A, DDR3 | direct | schematic |
| Transpeed 8K618-T | AXP313A, DDR3 | DCDC3 = vdd-dram, 1.36 V | mainline device tree. No schematic seen |
| Orange Pi Zero 3, Zero 2W | AXP313A, LPDDR4 | direct to VDD2/VDDQ, 1.1 V | vendor schematics |
| Kononenko H616_DDR3 | **AXP305**, not AXP313A | direct from DCDCD | schematic; says nothing about the AXP313A default |

The LPDDR4 boards are the strongest evidence. LPDDR4 VDD2/VDDQ absolute maximum is 1.5 V (Micron MT53E1G32D2FW, Table 150), so a default above 1.5 V would overstress each of them at every power-up. That holds for us only if our AXP313A carries the same factory setting. C5365290 is sold as plain "AXP313A" with no variant suffix, but X-Powers does not state that all lots match.
One mailing-list measurement on an H616 board with this PMIC read 1200 mV where the register value should mean 860 mV by the datasheet (https://lkml.iu.edu/2301.1/02061.html). It shows that the documentation cannot be trusted, not what the default is.

## Why no isolation footprint
- A series 0 ohm link or solder bridge carries the full DRAM current, adds resistance and inductance between LP3 and the DRAM plane, and needs area in the densest corner of the board.
- It would protect only against a default that no known board shows. A board check finds the same thing for free.
- The PMIC can be checked before the DRAM is at risk: see the next section.

## First-article procedure
1. Assemble the boards. Power the first with no SD card and a blank NOR, and measure TP6 with a scope from switch-on.
2. **Stop if TP6 exceeds 1.45 V.** Between 1.45 and 1.575 V the DRAM is still in its 1.5 V range: finish the check, then continue. Above 1.575 V, do not run the other boards.
3. If it is too high, a written NVM setting from X-Powers or a link on the next spin is needed. One board is at stake, not the batch.
4. After SPL, TP6 must read 1.36 V (1.32-1.40 V).

To remove the residual risk before ordering, ask X-Powers or the LCSC seller for the C5365290 default table, or power one loose chip.
