# W1: schematic changes needed

JLC assembly stock checked 27 Dec 2026. The real design was not edited. Evidence is in `TABLES.md`.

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
| RE2 -> 1.21k | RC0201FR-071K21L | C273264 (4429) | Limit 2.76 A, but up to 3.03 A at tolerance, just above a 3 A source |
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
