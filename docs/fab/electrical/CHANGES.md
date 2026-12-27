# W1: schematic changes needed

JLC assembly stock checked 27 Dec 2026. Evidence is in `TABLES.md`, which describes the schematic **before** these changes.

**Status: applied to the schematic on branch fab/schematic, 27 Dec 2026** (ERC 0, netlist diff reviewed, firmware pin check passes). The board is not synced yet.

| Item | Applied as |
|---|---|
| B1 | RS7, RP5, RP7 on +1V8. PMU_IRQ_N (R42) and FEL (RS9) stay at 3.3 V: PC9 and FEL are VCC_IO pins |
| B2 | U7 = TUSB320LIRWBR. Same pins, straps (PORT high = DFP, ADDR open = GPIO mode, EN_N to GND) and ID output. The datasheets differ only in debug-accessory reporting, which needs I2C and is not used here |
| B3 | YW1 = X3S026000BG1S-HU. CW20/CW21 = **24 pF** (C541209, 7262 in stock), not 22: 2 x (16 pF - 4 pF stray). See "26 MHz crystal" below |
| B4 | No isolation link: [DCDC3.md](DCDC3.md). Measure TP6 on the first board |
| B5 | SW1 RESET, SW2 FEL, TP2-TP16 |
| R1-R7 | All applied. New references: C44, CS16-CS19, CE1, CW28/CW29 (not fitted) |
| R8 | J1 has +5V on 1, 12, 23 (1.2 A rated) and nine GND contacts; +3V3 moved from 13 to 9. Table in `firmware/BRINGUP.md`. No switch on this board |
| Nice to have | RH2/RH4 1.8k applied. RE2 1.21k was applied, then **reverted to 1.33k** (3 A ceiling kept). Extra VDD_CPU bulk, larger VBUS TVS and lower-resistance inductors not applied |
| Scope | Ethernet, line audio, composite video removed: ED16, ED18, RS2 gone; unused U1 pins left open as on the Kononenko board. VCC_EPHY, VCC_TV and AC_AVCC stay powered |

DDC with these values: 4.6 V / 1.8k + 2.9 V / 10k = 2.85 mA nominal against the 3 mA I2C sink; about 3.0 mA at 5.25 V and 1 %.

### 26 MHz crystal
No 26 MHz 3225 part in JLC stock documents real margin against +/-20 ppm.
| Part | At 25 C | Over temperature | Ageing | CL | Stock |
|---|---|---|---|---|---|
| **X3S026000BG1S-HU C136078** (used) | 10 | 10, -20..70 C | 3 / year | 16 pF | 3038 |
| TZ0311B C337670 | 10 | 9, -20..75 C | 1 / year | 9 pF | 2755 |
| Epson TSX-3225 X1E0000210147 C255922 | 10 | 10, -20..75 C | 1 / year | 9 pF | 4788 |
| TXC 7M26000017 C337561 | 10 | 10 | 1 first year | 9 pF | 1225 |
| TXC 7M26002003 C5203629 | 7 | not stated for this part | - | 15 pF | 2294 |
| TKD SX32Y026000M31T002 C20612973 | 7 | not stated for this part (series 10) | 3 / year | 10.5 pF | 2888 |

The 9 pF parts are 1 ppm better on paper but pull about 15-16 ppm per pF of load error. A 16 pF part pulls roughly half that, so stray-capacitance error costs less. Worst case is 20 ppm new and 23 ppm after a year; the three terms added as squares give 14.5 ppm. Measure the carrier offset on the first article and trim CW20/CW21.

## Blockers
| # | Change | Part / value | LCSC (JLC stock) | Why |
|---|---|---|---|---|
| B1 | Move RS7.1, RP5.1 and RP7.1 from +3V3_VCC_IO to **+1V8** | No new parts | - | U1.A16, C18 and B18 are 1.8 V pins (2.1 V max). All three reference boards use 1.8 V |
| B2 | Replace U7 TUSB320LAIRWBR | TUSB320LIRWBR, same package and pinout | C2836598 (2001) | Fitted part C132554 has 4 in stock; 5 boards are planned |
| B3 | Replace YW1 | X3S026000BG1S-HU, 26 MHz, 16 pF, 3225; keep CW20/CW21 | C136078 (3038) | +/-30 ppm now against a +/-20 ppm limit. The new part is +/-20 ppm before aging (3 ppm/year), so **margin is zero**: trim the load capacitors on the first article |
| B4 | Settle the AXP313A power-on voltages and order **before the DRAM is exposed to them** | Either written X-Powers data for this part number, or measure a loose chip. Fallback: an open link in the +1V35 path to U1 and UD1, with CP10 and U2.4 on the PMIC side, closed after measuring | - | Not published. DCDC3 can reach 1.84 V; the DRAM limit is 1.80 V. Stop bring-up if the rail exceeds 1.45 V |
| B5 | Add bring-up access required by the brief | Reset button from AP_RESET_N to GND; FEL button from U1.B17 to GND; pads for +5V, +3V3, VCC_IO, +1V8, +1V35, VDD_CPU, VDD_SYS | Button B3U-1000P C231329 (53753), or pads only | Only TP1 (FEL) exists. The debug UART is already on DP40.8/.10 |

B4 is the only blocker that a schematic edit alone does not close.

## Strongly recommended
| # | Change | Part / value | LCSC (JLC stock) | Why |
|---|---|---|---|---|
| R1 | R40 47k -> 45.3k | 0402 0.1 % RT0402BRD0745K3L | C852795 (11272) | 3.42 V -> 3.32 V. Flash-to-SoC margin 6 mV -> 110 mV |
| R2 | RH13, RH14 2k -> 10k | RC0201FR-0710KL | C106225 (already on BOM) | DDC sink current 4.35 -> 2.99 mA |
| R3 | SY8089 input: replace C40 | 2 x 10 uF 0603 25 V | C96446 (already on BOM) | C40 is 2.1 uF at 5 V; two of these give 9.4 uF |
| R4 | Add 100 nF at U1.M18, F5, J6, E18 | 0201 | C85923 (already on BOM) | One 1 uF part serves five VCC_IO balls |
| R5 | CS9, CS10 -> 470 nF; CS8 -> 220 nF | 0201 | C326573 (75064); C76932 (276956) | Match both reference boards |
| R6 | Capacitor from U6.7 to GND | 3.3 nF 0201 | C285110 (25166) | Inrush falls from the 2.5 A limit to about 0.11 A |
| R7 | Two shunt pads around R10, not fitted | 0201 | - | The antenna cannot be tuned without them |
| R8 | Decide the FPC 5 V path (J1.1) | More 5 V contacts and a current-limited switch, or a stated 400 mA total | - | One 400 mA contact cannot feed two 500 mA USB ports |

## Nice to have
| Change | Part / value | LCSC (JLC stock) | Why |
|---|---|---|---|
| One more bulk capacitor on VDD_CPU | 10 uF 0402, or 22 uF 0603 | C15525 / C59461 (already on BOM) | Closer to the reference boards |
| RH2, RH4 -> 1.8k | 0201 1 % | Not checked | Puts DDC inside 1.5-2.0k. Total becomes about 3.3 mA with R2 applied, so R2 comes first |
| RE2 -> 1.21k: **rejected**, RE2 stays 1.33k | RTT011331FTH | C166360 (48264) | 1.21k gives 2.76 A nominal but up to 3.13 A (11 % eFuse error, 1 % and 200 ppm/K resistor), above a 3 A source. 1.33k gives 2.51 A nominal, 2.85 A at most |
| Stronger VBUS TVS at ED2 | Not selected | - | Present part is rated 1 A |
| Lower-resistance LP1-LP3 (<= 30 mOhm) | None found in 2520 | - | Guidance only |

## Conditions, not schematic changes
- Supply: a 5 V / 3 A USB-C source. Never feed the header or FPC +5V while relying on board protection.
- Heat: unthrottled full load fails in the model (about 130 C at 25 C air). Use a heatsink or frequency cap, and measure SoC power.
- Firmware: wait >= 1 s after +3V3 before enabling Wi-Fi. Use the Armbian or LibreELEC display patches for HDMI.

## Corrections to existing evidence
- `docs/rescope/thermal-v385` assumed 8 C/W junction-board and said no data was available. The H616 datasheet p57 gives 15.4.
- `firmware/BRINGUP.md` section 7 says HDMI needs a vendor BSP kernel. Armbian and LibreELEC carry it on current kernels.

## Stock to watch (JLC)
ANT1 C17531353: 43. TMDS ESD C970028: 154, and 5 boards use 40. H616 C5365289: 272. AP6212 C2798300: 698. Apart from C132554, every coded BOM line covers 5 boards.
