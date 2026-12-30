# 05.09 What is assumed, and what would turn a result

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
"Turns" = the value at which the result changes. "Damage" and "No boot" say what the bad side would do. Details: the section of TABLES.md named.

## Assumptions that can turn a result

| Unknown | Taken | Turns at | Effect | Where | Closed by |
|---|---|---|---|---|---|
| **Factory voltage of DCDC3 (memory) before SPL** | about 0.9 V | over 1.575 V | **Damage** to UD1; highest code of the PMIC is 1.895 V with tolerance | 1e, DCDC3.md | BRINGUP 11.2, one board only |
| **PMIC starts at plug-in** | yes, as on other boards | factory option set otherwise | **No boot** without a touch of TP13 | 2a | 11.18 |
| Order and delay of the PMIC rails | VDD_SYS at least 8 ms after +1V8 | under 8 ms | No sure boot | 2a | 11.2 |
| **Drive of the SoC memory lines** | our codes mean 29 to 40 Ohm | write fails at 45 Ohm | **No boot** or memory errors | 9 | section 5, 11.14 |
| Edge of the memory lines | 114 or 400 ps | weak drive and fast edge together | Memory errors | 9 | 11.14 |
| Skew between SoC outputs, package | 100 ps; package not known | 91 ps are left at read, 115 at write (h12, `DX_ODT` 0x08080808). To be calculated again on h14 | Memory errors | 9 | 11.14 |
| PHY setting of the SoC at 500 MHz and below | works | no H616 board in U-Boot runs so slowly | No boot; 504 MHz avoids it | BRINGUP 5 | trial 3 |
| Efficiency of PMIC and U3 together | 80 % | under 77 % | U6 limits, the board restarts at full load | 1c, STARTUP | 11.11 |
| Efficiency of U3 | 86 % | under 86 % at 50 C air | U3 over 125 C | 1a | 11.11 |
| SYS current without the GPU | under 1.5 A | 1.5 A | VDD_SYS falls | 1a | 11.3 |
| **SYS power, heat** | 0 to 1.5 W | 0.82 W at 25 C, 0.39 W at 40 C, slowed down | Shutdown at 105 C | 5c | 11.3, 11.7 |
| Board to air | 19 C/W, 14 to 29 | see 5b | Shutdown | 5b | 11.7 |
| SD card, driver of U1 | clock 31.5 to 65 Ohm, CMD and data 35 to 234 Ohm | data under about 65 Ohm | CMD and data **over the card's limit** by up to 1.29 V of 0.3. The clock stays inside | 9 | 11.29 |
| Radio bus, driver of U1 | the same | data under about 50 Ohm | CMD and data **over the radio's limit**, up to 1.03 V of 0.5. The clock stays inside | 9 | 11.16 |
| SoC capacitance at USB | 1 to 10 pF | 10 pF leaves 29 ps on USB0 | USB errors | 9 | 11.22 |
| USB receive margin | 150 mV asked | 136 mV at worst, **already under** a recommended value | USB errors | 9 | 11.22 |
| HDMI driver, edge, pad | 98 mV left at 1080p60 | none of the assumed cases | Picture errors | 9 | 11.25 |
| Loop of the plug cable | at least 0.10 Ohm | under about 0.09 Ohm | **over U6's limit** of 10 V/us | 3 | 11.30, README |
| Loop of the regulators | 300 kHz | 200 kHz: VCC_IO and +1V8 no longer held | Noise, unsure boot | 9 | 11.23 |
| Soft start of U3 | 1.2 ms, a typical value | rise under 0.040 ms | outside the radio maker's limit | BRINGUP | 11.20 |
| Edges of switch nodes, noise figure 5 dB | 1 to 5 ns | see 06.07 | Weak radio | 9 | 11.27 |
| Ground around the antenna, phase | like the maker's | 4.3 dB before tuning, 6.0 asked | Weak radio | 6b | 11.9 |
| Stray capacitance at the crystals | 0.6 pF track, 0 to 7 pF in the chips | 26 MHz: 0 ppm left | Radio off channel | 4 | 11.5, 11.6 |
| Leakage of the DDR reference | small | VREF off by 1 % of +1V35 | Memory errors | 9 | 11.14 |
| Bending strain of a solder ball | yardstick of a secondary source | 1.0 mm board without spacer is over it | **Cracked joints** | 10 | README rule, not measured |
| JLCPCB's placement and lands | +/-0.05 mm each | see 02.03 | Weak joints | 02.03 | their X-ray |

## Assumptions that were swept and do not turn the result

| Unknown | Range | Result |
|---|---|---|
| Start of the 5 V tree | efficiency 75 %, PMIC 0 to 64 ms, U8 1.7 to 4 A, two loads, capacitors nominal and low, four U8: 3840 corners | +5V never under 4.00 V, 3.94 V needed. Every corner comes up |
| Capacitor bias, tolerance, ageing | 0.8 x 0.85 x 0.95 | stated per rail in 2b |
| Dielectric and thickness | stackup tolerance of the impedance table | rea/evidence/sensitivity.md |

## Not swept

- Temperature and supply voltage of the SoC's drivers: no data, only the resistance range stands for them.
- Several lines switching at once at the memory. Left out, named in TABLES.md 9.
- Two assumptions at their bad ends at once, except in the memory, SD and start-up rows.

## Corners that can damage or stop a board

| Corner | Decision |
|---|---|
| Factory voltage of DCDC3 | Accepted by the owner: one board may be lost |
| No start at plug-in | Accepted by the owner: one touch at each plug-in |
| Memory timing not provable | Accepted by the owner, not proven (30 Dec, second set, point D, Q12). The comparison with a board that runs at 720 MHz supports it |
| Overshoot on CMD and data of the SD card and the radio | Open. No remedy in the firmware is left; BRINGUP 11.16 and 11.29 measure it |
| Live cable at U6 | Accepted by the owner, not proven (30 Dec, second set, point A, Q11). Rule in README |
| Heat at full load in 40 C air | In README. Does not block (owner, 28 Dec) |
| **CP26 over the voltage its maker recommends** | Cured on h14: C600583, 10 V up to 105 C. h13 had the fault |

The decision on what is left belongs to the owner. This list does not take it.
