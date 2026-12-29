# AXP313A voltages and order at power-on (R4.02)

**Decision, 28 Dec 2026 (coordinator): accepted as a measurement at bring-up, with the stop rule below. It stays a stated risk: if the published evidence does not hold for our parts, one board is lost.**

Checked 28 Dec 2026. Nothing has been measured. No supplier was contacted.

**Conclusion.** The published evidence supports ordering the boards with the DRAM rail connected directly, as it is. It does **not** prove the value in our parts, because X-Powers publishes none. R4.02 stays open until TP6 is measured on the first board. If the evidence is wrong, one board is at risk, not the batch, as long as the first-article procedure below is followed.

## What is not published
| Item | Value | Source |
|---|---|---|
| Factory voltage of every output, start step, step interval | "Customization" | AXP313A v1.0 p18, registers 10H and 13H-17H default "XX" p19 |
| DCDC3 range and accuracy | 0.5 to 1.84 V, +/-3 %, so at most **1.895 V** | v1.0 p11. An earlier version of this page used +/-1.5 %, which is from the preliminary v0.1 |
| DCDC3 over-voltage shutdown | 120 % of the set value, so it does not catch a high setting | v1.0 p11, p24 |
| K4B4G1646E VDD, VDDQ absolute maximum | **1.80 V** (operating 1.283-1.45 V or 1.425-1.575 V) | Samsung Rev 1.1 p10 |
| H616 VCC_DRAM absolute maximum | 2.16 V | H616 data sheet p34 |

A factory value up to 1.74 V keeps the DRAM inside its absolute maximum at +3 %. The highest codes would not: 95 mV over it. The H616 is safe at any code.

## Published evidence
| # | Evidence | What it shows | Weight |
|---|---|---|---|
| 1 | Upstream U-Boot, cover letter of the AXP313 driver, A. Przywara (sunxi maintainer), 18 Oct 2023: "the reset default is to have all of them enabled. However the voltages need to be adjusted, especially the DRAM rail is typically at 900mV, for instance, which is too low." https://yhbt.net/lore/all/20231018155014.383566-1-andre.przywara@arm.com/ | Factory value of DCDC3 about 0.9 V, all rails on by themselves | Strong. A statement about H616 and H618 boards in general, without part markings |
| 2 | Patch 2/3 of the same series: "the DRAM rail is often not setup correctly at reset time" | Same. "Often" leaves room for parts with another setting | Strong |
| 3 | Orange Pi Zero 3 and Zero 2W: DCDC3 feeds LPDDR4 VDD2 and VDDQ directly (vendor schematic of the Zero 2W, sheet 4). LPDDR4 absolute maximum is 1.5 V (Micron MT53E1G32D2FW, table 150) | A factory value over 1.5 V would overstress each of these boards at every start | Medium: an inference |
| 4 | Upstream U-Boot v2026.10 has five boards with this PMIC: Orange Pi Zero 3, Zero 2W, Tanix TX1, Transpeed 8K618-T, YuzukiHD Chameleon. For this PMIC it can set only DCDC2 and DCDC3 (`drivers/power/Kconfig`: DCDC1 and the LDOs are not offered) | DCDC1 (SYS), ALDO1 (1.8 V) and DLDO1 (3.3 V) work at their **factory values** on all five, up to Linux | Strong for these three rails |
| 5 | Same five boards, and the MangoPi MQ-Quad schematic: 1.8 V printed at ALDO1, 3.3 V at DLDO1 (there only on a capacitor) | Same | Medium |
| 6 | Chameleon schematic: PWRON is open, there is no power button. BIGTREETECH CB1 (H616) and Orange Pi Zero 2W (H618): 100 nF at PWRON as ours. The manual of the Zero 2W says that it starts with the supply; for the CB1 it is an inference. TABLES.md 2a | The part starts by itself when the input rises | Medium: the setting of our lot is not published |

Read without a result: the vendor schematics print no DCDC voltage and no order. A public boot log of a TV box with this PMIC shows only the value its loader sets (1200 mV for LPDDR3). The chat log with a measurement that a mailing-list post refers to (https://lkml.iu.edu/2301.1/02061.html, 860 against 1200 mV) could not be opened. The post is about the voltage steps above 1.2 V, not about the factory value.

## Our wiring against the boards of the evidence
| Output | Ours | Zero 2W (H618) | Chameleon (H616) | MQ-Quad (H616) |
|---|---|---|---|---|
| DCDC1 | VDD_SYS, VDD_GPU | same | same | same |
| DCDC2 | VDD_CPU | same | same | same |
| DCDC3 | VCC_DRAM and **DDR3L** | VCC_DRAM and LPDDR4 | VCC_DRAM and DDR3 | VCC_DRAM and DDR3 |
| ALDO1 | all 1.8 V balls | same | same | same |
| DLDO1 | 3.3 V IO | same | same | **not used**: 3.3 V IO comes from an SY8008 on the 5 V input |
| PWROK | RESET, 1.8 V pull-up | RESET | same | same |

The Chameleon has the same rails, so the factory order that starts it starts ours. Its schematic says H616, upstream's device tree H618. The MQ-Quad (H616) has the same rails except VCC_IO, which there does not follow the PMIC (corrected 29 Dec). The Zero 2W and Zero 3 (rows 3 and 4 above) have an **H618**: they support this, but they are no H616 precedent. Ours adds U3, which follows DLDO1, and U8, which follows +5V. Neither feeds a rail of the sequence.

## What happens at 0.9 V until SPL runs
`board/sunxi/board.c` sets DCDC3 to 1.36 V before `sunxi_dram_init()`. The boot ROM and SPL run from internal SRAM. 0.9 V is under the operating range of the DRAM and far under its absolute maximum: it does not work, and is not damaged. If the I2C write fails, SPL continues and DRAM initialisation fails. That is visible on the console.

## What stays open, and the risk
| Open | Risk if wrong | How it shows |
|---|---|---|
| DCDC3 above 1.74 V in our lot | UD1 overstressed on the first board, perhaps a late failure | TP6 in step 1 below |
| DCDC3 between 1.45 and 1.74 V | None under 1.575 V, stress without immediate damage above | TP6 |
| DCDC1 outside 0.81-0.99 V, or an output off | Board does not boot | TP3-TP8 |
| Order of VDD18_DRAM, VCC_DRAM, VCC_IO, VCC_PLL and SYS | Leakage between 1.8 and 3.3 V domains, or no start | Scope on TP4, TP5, TP6, TP8 at plug-in |
| No start at plug-in | Needs a short touch of TP13 to GND, about 1 s, at each start. Over 6 s switches the PMIC off | Rails stay at 0 V |

## A start pulse on PWRON, on paper
Asked on 29 Dec: can a small change start the PMIC at each plug-in, whatever its factory setting? **Not guaranteed: two numbers are not published.** Nothing is changed in the schematic.

- **PWRON low is a start source in every setting in which the pin is PWRON.** X p15 marks VIN and IRQ as "can be customised", the key not. But the pin itself is an option, EN or PWRON, "PWRON by default" (X p15).
- **Not published:** how long it must be low (ONLEVEL); the pull-up inside the pin, its value, tolerance and supply; the switching level of PWRON; the tolerance of the 6 s (REG1EH); whether a pin that is low from the start counts, or only one that falls. Related X-Powers parts let ONLEVEL be 128 ms, 1, 2 or 3 s (Linux, `axp20x-pek.c`). That is no value for this part.
- **A larger CP14 cannot be shown to work.** The pulse is about 0.7 x R x C for a switching level of half the supply (assumed), and R is not known:

| C | R 10k | R 100k | R 1M |
|---|---|---|---|
| 100 nF, today | 0.7 ms | 7 ms | 70 ms |
| 22 uF | 0.15 s | 1.5 s | **15 s, over 6 s: the PMIC switches off** |

  With R open over a factor of 100, no value stays between 128 ms and 6 s. After a quick unplug and replug the capacitor is still charged, and nothing published says how fast it empties: there may be no pulse at all. A pull-up of our own does not help, it lies in parallel with the unknown one and X gives no voltage for it.
- **Best circuit found: a supervisor.** TPS3808G33DBVR (C43698, SOT-23-6, 15700 at JLC on 29 Dec, 0.79 USD), supply and SENSE on +5V, open-drain output on PWRON, 470 nF at CT, 100 nF at its supply ([TI SBVS050](https://www.ti.com/lit/ds/symlink/tps3808.pdf)).
  - Pulse: 0.62 to 1.44 s at 180 nF (p7), so 1.6 to 3.8 s at 470 nF by the formula on p11, 1.4 to 4.2 s with a 10 % capacitor. Under 6 s, with 1.8 s to spare for the unknown tolerance.
  - It counts from 3.07 V on +5V, so a rise of 5 to 26 ms does not matter. +5V has to fall through 3.07 V before the PMIC goes off at 2.6 V (X p16), so each loss of +5V that switches it off gives a new full pulse, a quick replug too. +5V of at most 5.89 V is inside its 6.5 V (p5).
  - **It covers an ONLEVEL of up to 1.4 s, not 2 or 3 s.** No capacitor covers 3 s and stays under 6 s: the delay spreads by a factor of 2.3, 2.8 with the capacitor, and only 2 is there.
  - Risks: three more parts and their area; if the VIN source is on, PWRON stays low for up to 4.2 s after the start, which X allows; if the pin is set as EN, the board starts 1.4 to 4.2 s late, and only if something pulls the pin up; a PMIC that switches off for another reason (DCDC under 85 %, heat) gets no pulse. The button of J1.18 goes on working.
- **Advice:** measure first (BRINGUP.md 11.2). Its reading of REG00H and one touch of TP13 of known length answer what X leaves open. Fit the supervisor only if the board does not start.

## First-article procedure
1. Assemble the boards. Power the first with no SD card and a blank NOR, and measure TP6 with a scope from switch-on. Expected: about 0.9 V. A value from 0.8 to 1.45 V is safe.
2. **Stop if TP6 exceeds 1.45 V.** Between 1.45 and 1.575 V the DRAM is still in its 1.5 V range: finish the check, then continue. Above 1.575 V, do not power the other boards.
3. Record TP4, TP5, TP6, TP7, TP8 and RESET on one scope screen. This closes the order rows of TABLES.md section 2a.
4. After SPL, TP6 must read 1.36 V (1.32-1.40 V).
5. If it is too high, a link in the DRAM rail on the next spin is needed.

## Why no isolation footprint
A series link carries the full DRAM current, adds resistance and inductance between LP3 and the DRAM plane, and needs area in the densest corner of the board. It would protect against a value that no published source shows, and the measurement finds the same thing on one board.
