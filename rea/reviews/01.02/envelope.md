# 01.02 Operating envelope

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.

"Set" = a number we designed for. "None" = nobody has set one; it is not filled with a guess. **All figures are calculated for 25 C air unless a line says otherwise. No range of air temperature and no lifetime is claimed.**

| Quantity | Limit | Source | Test |
|---|---|---|---|
| Voltage at the TYPEC1 plug, under load | 4.845 to 5.355 V at full use. Under 4.845 V not supported | README "Power", TABLES.md 1c; highest value: the case in STARTUP.md | BRINGUP 11.11 |
| Input current | at most 2.299 A, the lowest limit of U6. Planned: 2.248 A at 4.845 V, 2.172 A at 5.0 V | TABLES.md 1c | 11.11 |
| Drop in cable and source | from the supply's no-load voltage down to 4.845 V at the plug. The board does not know the cable | README | voltmeter at the plug |
| Drop from plug to +5V | +5V at least 4.634 / 4.767 / 4.900 V at 4.845 / 5.0 / 5.1 V | WAIVERS.md 10 | 11.11 |
| Overvoltage | U6 cuts off at 5.52 to 5.89 V; its input survives 28 V | TABLES.md 3 | none, on purpose |
| Accessories, 5 V and 3.3 V together | 2.9 W at 4.845 V, 3.2 W at 5.0 V, 3.5 W at 5.1 V. Nothing enforces it | README "Accessory budget" | 11.11 |
| of it J1 and header, 5 V pins | 0.52 A | the same | 11.11 |
| of it J1 and header, 3.3 V pins | 0.17 A | the same | 11.15 |
| TYPEC2 | 0.5 A, USB 2.0 host | the same | BRINGUP section 8 |
| CPU | four cores, at most 1008 MHz; slows down from 70 C to 480 MHz | device tree, BRINGUP section 9 | `check_built_limits.py`, 11.7 |
| GPU | off | TABLES.md 1a: DCDC1 gives 1.5 A, the guide asks 1.6 A | BRINGUP "GPU: measure, then enable" |
| Memory | 512 MB DDR3L at 480 MHz, CL8, CWL6, refresh every 3.9 us | README, defconfig | BRINGUP section 5, 11.14 |
| Air temperature | limits are calculated at 25 and 40 C; the 3.3 V pins and U8 at 50 C. **None is claimed as a range of use** | TABLES.md 5, README "Heat" | 11.7 |
| Lowest air temperature | **None claimed** | - | none |
| Temperature inside parts | SoC 105 C (shutdown), memory case 95 C, other chips 125 C | H p35, D p44, TABLES.md 5 | 11.7, 11.11 |
| Enclosure, airflow | open board, still air. A closed case is worse and is not covered. A Pi Zero case does not fit | README, mechanical.md | 11.7 is for the open board |
| Heatsink | needed for steady 1008 MHz: 24 C/W at 1.68 W and 40 C air | TABLES.md 5a | 11.7 |
| Radio | 2.4 GHz only, 2400 to 2480 MHz. Channel 13 only if 11.9 passes there | checklist R9.10 | 11.9, 11.27 |
| Radio with HDMI on | weaker, amount open | README, TABLES.md 9 | 11.27 |
| HDMI | 720p60 and 1080p60, pixel clock at most 148.5 MHz | README, kernel patch 0018 | 11.25 |
| USB | 480 Mbit/s on four ports | README | 11.22 |
| Firmware | commit 505590df, checksums in `firmware/SHA256SUMS` | BUILD-RECORD.md | `sha256sum -c` |
| Lifetime, on-off cycles, humidity, vibration | **None claimed** | - | none |

## Least performance

| | Number | Source |
|---|---|---|
| Boot | 20 of 20 plug-ins reach the U-Boot prompt. One touch of TP13 at each plug-in is accepted by the owner instead | BRINGUP 11.18 |
| Memory | 0 errors, warm and cold | 11.14 |
| Sustained CPU clock | 480 MHz is the lowest step. **Full speed without a heatsink is not a goal** (owner, 28 Dec) | README "Heat" |
| No shutdown in 60 min at full load, open board, corrected to 40 C air | required by 11.7. By calculation it can fail | README "Heat" |
| Wi-Fi | 20 Mbit/s each way at 3 m, HDMI off. Our own choice | 11.27 |

## Air temperature and the 1008 MHz cap

Open board, still air, no heatsink, layout h12b, **not the final board**; middle and range of the assumptions (TABLES.md 5d). Air at which the SoC reaches the limit with the clock at 1008 MHz:

| Load | 70 C, slowing down starts | 105 C, shutdown |
|---|---|---|
| Four busy cores, 1.68 W | 10 C (0 to 16) | 49 C (40 to 54) |
| The same with radio and HDMI, 2.21 W | 2 C (-10 to 9) | 42 C (30 to 48) |
| Everything in use, 6.02 to 8.06 W | over it from 0 C up | over it from 0 C up |

So at 25 C air the cap is held only for a short time under full load. The final board (h14) replaces these numbers.

## Lifetime

None is claimed. Known effects of age: the 26 MHz crystal is over its limit as a plain sum after a year (TABLES.md 4), and capacitors lose value.
