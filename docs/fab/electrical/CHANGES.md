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
| R8 | J1 has ACC_5V (+5V before 28 Dec) on 1, 12, 23 (1.2 A rated) and nine GND contacts; +3V3 moved from 13 to 9. Table in `firmware/BRINGUP.md`. No switch on this board. Since 28 Dec the pins have a stated budget shared with the header, not 1 A: see "Regulated 5 V" below |
| Nice to have | RH2/RH4 1.8k applied. RE2 1.21k was applied, reverted to 1.33k, and is now **1.27k** (3 A ceiling kept). Extra VDD_CPU bulk and lower-resistance inductors applied 28 Dec. Larger VBUS TVS rejected |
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
| TXC 7M26002003 C5203629 | 7 by the listing, **10 by its sheet** | not stated for this part | - | 15 pF | 2294 |
| TKD SX32Y026000M31T002 C20612973 | 7 by the listing, **10 by its sheet** | not stated for this part (series 10) | 3 / year | 10.5 pF | 2888 |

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
| Bulk capacitor on VDD_CPU and on VDD_SYS, **applied 28 Dec: C53, C54** | 22 uF 6.3 V 0603 each, at the SoC end | C59461, as C41 and C43 | 52 uF nominal per rail. Allwinner's guide (p9) adds up to 50.6 uF for VDD_CPU and 48.4 uF for VDD_SYS. Before: 30 uF. **For VDD_SYS this closes the total only.** The guide wants all of its 48.4 uF "close to the pins"; about 32 uF sit there (CS6, C54, CS7), the other 20 uF (CP4, CP5) are at the PMIC. `tools/rescope/bulk_place.py` checks where C53 and C54 sit. **29 Dec: C54 is 47 uF now**, GRM188R60J476ME15D, C140782, same land: 77 uF nominal on VDD_SYS, 67.1 at the SoC ([TABLES.md](TABLES.md) section 2d) |
| RH2, RH4 -> 1.8k | 0201 1 % | Not checked | Puts DDC inside 1.5-2.0k. Total becomes about 3.3 mA with R2 applied, so R2 comes first |
| RE2 1.33k -> **1.27k, applied 28 Dec** | RC0201DR-071K27L, Yageo, 0.5 % | C851667 (3929 on 28 Dec) | 2.63 A nominal, 2.30 to 2.96 A (11 % eFuse error, 0.5 % and 200 ppm/K resistor over 60 K). 1.33k gave 2.18 to 2.85 A. 1.21k stays rejected: up to 3.13 A, above a 3 A source. JLC has no 1 % part in this value (9 pieces of C367491, the rest 0), so the 0.5 % part is used. A 1 % part would also stay under the ceiling, at 2.98 A |
| Stronger VBUS TVS at ED2, **rejected 28 Dec** | ME24VZ1UABH | C53069235 | Rated 25 A, but it clamps at 28 to 35 V, over the 28 V of U6. The present part holds 17 V at its rated 1 A |
| Lower-resistance LP1-LP3 (<= 30 mOhm), **applied 28 Dec** | CMLO252010T1R0MTT | C5122469 (1840) | 30 mOhm at most, was 40 |

## Follow-up after the check rebuild, 27 Dec 2026
Parts below are in JLC assembly stock on 27 Dec 2026. The layout must be synced with `tools/rescope/sync_board.py`.

### Y3 supply rise: new RW22, CW27 100 nF -> 1 uF
- Requirement: Epson TG-3541CE rev 3.0 p6 section 10.1, tR1 = 1 ms/V minimum and 10 ms/V maximum from GND to 1.6 V. The unit is time per volt, so 1 ms/V is the **fastest** rise allowed: 1.6 to 16 ms to reach 1.6 V. Epson writes that tR1 "is needed for a proper power-on reset".
- Before: Y3.1-.3 sat on +3V3 from U3. SY8089 has a fixed 1.2 ms typical soft start to 3.32 V, so 0.36 ms/V, 2.8 times too fast. There is no soft-start pin to change.
- Change: +3V3 -> **RW22 10k** (RC0201FR-0710KL, C106225, stock 2357599) -> new net WL_LPO_VCC with Y3.1/.2/.3 and **CW27 1 uF** 10 V 0201 (CL03A105MP3NSNC, C170153, stock 450463). Both part numbers are already on the BOM. One extra 0201 part.
- Rise with the Samsung DC bias curve: 3.9 ms/V nominal, 2.3 to 6.2 ms/V over tolerance, temperature, ageing and a 0.3 to 3 ms soft start. The slope at any instant below 1.6 V stays within 1.9 to 6.1 ms/V.
- Supply drop: about 46 uA into the RW9/RW10 divider and Y3 itself give 0.45 to 0.47 V, so Y3 runs at 2.80 to 2.92 V. The 95 uA, 0.7 ms compensation peak (p5) dips it to 2.55 V. Epson allows 1.5 to 5.5 V (p4), 1 ppm/V.
- LPO at UW1.24: 2.04 to 2.13 V pk-pk against 0.4 to 3.3 V (A p15). Start-up: 1.6 V comes about 5 ms later, against the 3 s start-up time.
- Remaining condition: Epson asks for VCC = GND for 10 s after power-off (p6). A quick off and on can still miss the reset.

### CW23: 22 uF 6.3 V -> 22 uF 10 V, same 0603 land
- The 10 V is in Cypress CYW43438 002-14796 Rev O p74 Table 35 (core buck, SR_VDDBATP5V pin): "ceramic, X5R, 0603, ESR < 30 mOhm at 4 MHz, 4.7 uF +/-20 %, 10V", with at least 0.672 uF left after bias, temperature and ageing. AP6212 pin 9 (VBAT) feeds that pin, and AMPAK gives no rating of its own, so it stands.
- The old part was not overstressed (3.39 V on 6.3 V). It only missed the specified rating.
- Change: **CW23 = CL10A226MP8NUNE, C86295** (stock 693193), 22 uF 10 V X5R 0603. 9.6 uF nominal at 3.6 V (was 9.0). C41, C43 and CW25 keep C59461: they are not that capacitor.

### Lands: Y3 and RE2 use the makers' drawings
- Y3: new footprint `lcsc:OSC_Epson_TG-3541CE` from Epson TG-3541CE rev 3.0 p3. End lands 0.7 x 0.9 mm at x +/-1.55 mm, the rest 0.4 x 0.9 mm, rows at y +/-1.0 mm. The EasyEDA land had all lands 0.4 x 1.0 mm, end lands at +/-1.40 mm and rows at +/-1.13 mm. The two disagree by 0.13 to 0.20 mm, so no land can follow both.
- RE2: `lcsc:R_Yageo_RC0201`, the land of Yageo's mounting guide. RE2 is a Yageo RC0201 since 28 Dec. The EasyEDA land had centres at +/-0.24 mm instead of +/-0.325 mm.
- Assembly: every EasyEDA pad centre of Y3 falls inside the Epson land with the same number at 0 degrees and at no other quarter turn, so the JLC placement angle does not change. `tools/test_lands_6l.py` checks this and both footprints.

### 5 W load case: no headroom at 150 mOhm
Nothing changed on the schematic and the case still fails in the supply gate.
- Case: a 5.0 V source, 150 mOhm from source to +5V, 5 W used by the board at 80 % converter efficiency (6.25 W), and 0.567 A of external load (USB host port 0.5 A, HDMI 5 V 0.055 A, bleeders). The load, efficiency and path are engineering cases, not measurements.
- Result: 1.892 A and 4.716 V on +5V, **34 mV under** the 4.75 V that USB 2.0 asks of a high-power host port. Current is not the problem: the eFuse limit is 2.30 A at worst. At 100 mOhm the case passes with 63 mV.
- Limits: the path must stay below 0.133 Ohm for 5 W, or the board below 4.18 W at 150 mOhm. The eFuse alone is 28 to 45 mOhm, so cable and connector get about 88 mOhm.
- Can the loads occur together? Yes, and nothing on the board or in the firmware separates them.
- Loads used: the Allwinner H616 Hardware Design Guide V1.0 section 1.4.2 (PDF p9) gives 1.8 A for the CPU and 1.6 A at 0.94 V for SYS plus GPU. The CPU current is taken at 1.1 V, 1512 MHz: 1.98 W, scaled with frequency and voltage squared. SYS and GPU 1.50 W, +3V3 1.88 W (Wi-Fi transmit 0.32 A, SD 0.2 A), DRAM 0.95 W and IO plus +1V8 0.3 W (both assumed). USB 0.5 A and HDMI as above, 80 % efficiency.
- **CPU cap 1008 MHz** in the board device tree. The voltages are from sun50i-h616-cpu-opp.dtsi.

| Highest CPU clock | Useful load | +5V at 150 mOhm | Input current | +5V at 100 mOhm | Path that still gives 4.75 V |
|---|---|---|---|---|---|
| 1512 MHz, 1.10 V | 6.61 W | 4.648 V | 2.35 A, **above** the lowest eFuse limit of 2.30 A | 4.770 V | 108 mOhm |
| 1200 MHz, 1.05 V | 6.07 W | 4.672 V | 2.19 A | 4.785 V | 116 mOhm |
| 1008 MHz, 0.95 V | 5.62 W | 4.690 V | 2.06 A | 4.797 V | 122 mOhm |
| 1008 MHz, 1.02 V (speed grade 4) | 5.77 W | 4.684 V | 2.11 A | 4.793 V | 120 mOhm |
| 480 MHz, 0.90 V (lowest) | 5.05 W | 4.714 V | 1.91 A | 4.812 V | 132 mOhm |

- **No CPU cap holds 4.75 V at 150 mOhm.** Even at 480 MHz it needs SYS below 0.63 W (0.67 A), and no source gives SYS without the GPU. The path must be 120 mOhm or less. The eFuse takes 28 to 45 mOhm, so cable and connectors get 75 mOhm. Or the source must be set to 5.1 V.
- **A 5.1 V supply passes at its nominal voltage and fails at the low end of its tolerance.** Published source: Raspberry Pi 15W USB-C Power Supply, product brief of April 2024, p3 (https://datasheets.raspberrypi.com/power-supply/15w-usb-c-power-supply-product-brief.pdf): +5.1 V, 3.0 A, load regulation +/-5 %, line regulation +/-2 %. All loads at peak, cap on, 150 mOhm from the plug to +5V:

| Supply voltage at the plug | +5V, 5.62 W (0.95 V CPU) | +5V, 5.77 W (speed grade 4) | Input current | Path that still gives 4.75 V |
|---|---|---|---|---|
| 5.1 V, nominal | 4.795 V | 4.789 V | 2.03 / 2.07 A | 168 mOhm |
| 5.06 V | 4.753 V | 4.747 V | 2.04 / 2.09 A | 149 mOhm |
| 4.845 V, load regulation -5 % | **4.527 V** | **4.521 V** | 2.12 / 2.16 A | 46 mOhm |
| 4.743 V, load and line regulation -7 % | **4.420 V** | **4.413 V** | 2.16 / 2.20 A | none |

- So the brief does not support a 4.75 V floor, and **no waiver is applied**. The case still fails. The brief does not say whether its tolerance holds at the plug or before the 1.5 m cable. The input current stays under the lowest eFuse limit in every row. The 1.50 W for SYS and GPU is counted in full although the GPU is off, because no source gives SYS alone.
- What would settle it: a supply specified at 5.07 V or more at its plug at 2.1 A, or the measured SYS current of `firmware/BRINGUP.md` section 9 and a measured path.
- With the guide's 1 A for DRAM and 0.3 A for the 1.8 V and IO supplies as well, the input is about 2.4 A and no cap keeps it under 2.30 A. That table is for boards with more memory. Measure +5V at TP2 and the input current on the first board.
- Temperature, model of TABLES.md section 5: the SoC may use 1.92 W at 25 C air and 1.48 W at 40 C for 110 C. The 60 and 70 C trips slow the CPU to 480 MHz (0.42 W). With about 0.53 W for the DRAM interface that leaves 0.97 W and 0.53 W for SYS and GPU. At the 1.50 W of the guide the junction would pass 110 C even then (128 C and 143 C), so the critical trip shuts the board down. It is now 105 C: 110 C less the +/-5 C sensor error above 100 C (data sheet).

## Regulated 5 V for USB1 and HDMI, 28 Dec 2026 (branch fab/sch-5v, for trial)
The tables above are for the board without U8.
Numbers: `tools/rescope/five_volt.py`. All are calculated for the worst case, none is measured. "p" is TI TPS63802 SLVSEU9D.

New net **+5V1** from a TPS63802 buck-boost. It feeds the switches U4 (TYPEC2), U5 (HDMI) and U9 (J1 and the header, net ACC_5V) and nothing else.

| Reference | Part | LCSC (JLC stock 28 Dec) |
|---|---|---|
| U8 | TPS63802DLAR, VSON-HR-10 2 x 3 mm | C2845237 (17947) |
| L3 | Murata DFE201612E-R47M=P2, 0.47 uH. Lands 2.4 mm overall, J(E)TE243A-0006D-01 p5 | C668312 (17017) |
| C45, C48 in, C46, C47, C49 out | CL10A226MP8NUNE, 22 uF 10 V 0603 | C86295 (671654), already on the BOM |
| CU4, CC7 (+5V1), CH2 (HDMI_5V) | CL05A106MP5NUNC, 10 uF **10 V** 0402, was 6.3 V | C315248 (585767). Samsung marks it as not for new designs |
| C3 (ACC_5V, at DP40) | GRM035R61C225ME01D, 2.2 uF **16 V** 0201, was 4.7 uF 6.3 V | C6204143 (8660) |
| R50 / R51 | 90.9k / 10k, 0.1 % 0402 | C852949 (2619) / C852211 |
| R52 / R53 | 27k / 10k, 1 % 0201 | C273283 / C106225 |

- Pins: checked against Table 7-1 and the EasyEDA symbol, both agree. Land: TI drawing DLA0010A 4223750/D. Inductor land: Murata's data sheet p1.
- Output: 5.045 V nominal, 4.943 V lowest under load, 5.204 V highest at light load. USB asks for 4.75 to 5.25 V. 5.1 V nominal was not used: its light-load ceiling passes 5.25 V.
  Left for copper: 193 mV to 4.75 V at TYPEC2 before the switch, 143 mV to 4.8 V at HDMI.
- **Output capacitance**: TI asks for 7 uF effective at VOUT (p5). C46, C47 and C49 give 8.2 uF without CU4 and CC7: 2.7 uF each at 5.25 V after tolerance, bias, 15 % for heat, 5 % for
  age and 35 % for the small AC signal. In the harsher sensitivity case (10 % and 45 %) they give 6.5 uF, with CU4 and CC7 8.4 uF. C49 adds 4.3 mm2 of courtyard
  (2.96 x 1.46 mm), the larger lands of L3 add 1.4 mm2.
- **Voltage of the capacitors**: +5V1 and HDMI_5V reach 5.20 V, +5V 5.36 V with a 5.1 V supply at +5 %. The 10 V parts keep about 2.2 uF at 5.3 V, the same as the 6.3 V parts. C3 is
  only a local part at the header. No 0201 part with 4.7 uF and 10 V was found in stock.
- **Efficiency**: TI gives typical curves only and none for 5 V out at 0.57 A. The nearest is p23 Fig 10-10 (5.2 V out, 1 A). 90 % is our planning value, not TI's.

| Voltage at U8 | Fig 10-10 | Input current | Input current at 90 % |
|---|---|---|---|
| 4.7 V | 93.0 % | 0.654 A | 0.676 A |
| 5.0 V | 93.4 % | 0.612 A | 0.635 A |
| 5.2 V | 93.6 % | 0.587 A | 0.611 A |

- **eFuse margin**, whole board, 5.77 W at 80 %, 0.5 A on TYPEC2, HDMI connected, nothing on J1 and DP40, against the lowest limit of 2.299 A:

| At the TYPEC1 plug | Input at Fig 10-10 / 90 % | Margin at Fig 10-10 / 90 % |
|---|---|---|
| 4.75 V | 2.274 / 2.298 A | 0.025 / **0.001 A** |
| 4.845 V | 2.225 / 2.248 A | 0.074 / 0.051 A |
| 5.0 V | 2.150 / 2.172 A | 0.149 / 0.127 A |
| 5.1 V | 2.104 / 2.125 A | 0.195 / 0.174 A |

  At 4.75 V there is no usable margin. The rule is therefore at least 4.845 V at the plug, the low end of a 5.1 V supply with -5 % load regulation.
- **Enable and sequence**: EN comes from +5V through R52/R53. U8 starts at 3.83 to 4.32 V and stops at 3.47 to 3.94 V. It starts with +5V, before the PMIC rails. U4 still waits
  for a USB device (U7 and Q2, which need +3V3), U5 for +3V3_VCC_IO. So U8 starts into its own capacitors, CU4 and CC7 only: about 0.1 mC, an estimated 2 A for 0.1 ms.
- **Back-feed**: MODE is low (PFM), in which U8 does not take current back from its output. With EN low the output is disconnected (at most 0.6 uA into VOUT, given at 3.6 V in; TI does not
  give a figure for 0 V in). U4, U5 and U9 block reverse current from the ports before that, from about 44 mV on, and U6 blocks towards TYPEC1. 5 V fed into J1 or the header reaches TYPEC2 and HDMI only, and does not start the board.
- **Overload**: U4 may pass up to about 0.97 A before it limits. That can push U6 over its lowest limit, as before the change.
- **Feature loss, for the owner**: the FPC cannot supply two USB 2.0 ports at 500 mA. The 1 A allowance is replaced by one budget in watts for the TYPEC2 device, FPC and header,
  5 V and 3.3 V pins together: 2.9 W at 4.845 V at the plug, 3.2 W at 5.0 V, 3.5 W at 5.1 V. A 0.5 A device on TYPEC2 uses all of the first. The 3.3 V pins were left out before.
  Nothing on the board enforces it. Table and examples: `firmware/BRINGUP.md`, "FPC connector J1".
- **J1 runs from U8** (28 Dec): pins 1, 12 and 23 moved from +5V to +5V1, because J1 carries the host ports USB2 and USB3 and USB asks 4.75 V of them. The table is for that step alone, without U9 and without the header. These stay on +5V: the clamp ED11 (it protects USB0 at TYPEC1; its pin 5 is open since 29 Dec, see below), CP26 and TP2.

| Question | Result | Source |
|---|---|---|
| Load of U8, whole budget on TYPEC2 and J1, HDMI on | 0.584 A at 2.9 W, 0.691 A at 3.5 W, against 1.0 A. 0.5 A on both ports is 1.07 A and 5.6 W, far over the budget | five_volt.py |
| Heat | 0.33 to 0.39 W in U8 and L3 together. All of it in U8: 32 K over still air (81 K/W), 9 K over the board (23.5 K/W). Limit 125 C | TI p5 |
| L3 | peak 1.39 A at 4.32 V in, against 5.5 A for -30 % and 4.5 A for +40 K | TI p18 Eq 1 and 2, Murata DFE201612E p1 |
| eFuse | budget unchanged at 2.9 / 3.2 / 3.5 W. 1 A on J1 now counts 5.7 W, not 5.0, so J1 alone gets 0.52 A at 4.845 V, not 0.58. Worst margin of the three rows: 0.024 A at 5.1 V, and 0.012 A there with U8 1.6 % high | five_volt.py |
| Ribbon plugged with power on | +5V1 has only the capacitors behind U8, CP26 (150 uF then, 100 uF since 30 Dec) is on +5V: 25 uF typical, 10.5 uF in the low corner. 10 uF at the far end: 3.8 V, low corner 2.9 V. TYPEC2 allows 166 mV and HDMI 140 mV of dip, which 0.3 uF uses up in the low corner. U8 refills it in an estimated 0.03 ms. **Fails, so it is forbidden in BRINGUP.md** | charge balance over the bias curves, no help from U8 |
| Short on J1 | U8 limits the inductor to 4 to 5.75 A in boost, 3.8 A typical in buck: three times the 1.2 A of the contacts. TYPEC2 and HDMI go down with it. At 3.8 A the switches alone lose an estimated 1.2 W, so thermal shutdown at 150 C with a restart 20 K lower is expected. TI describes no other short-circuit mode | TI p6, p12, p16 |
| Way back into +5V | none: MODE is low, so U8 takes no current back, and with EN low the output is disconnected | TI p6, p13 |

- **J1 and the header share the limiter U9** (28 Dec). +5V1 -> U9 -> new net **ACC_5V** -> J1.1, .12, .23 and DP40.2, .4, with C3 and CC4 at the header. The net was J1_5V while it fed J1 alone. "p" is TI TPS22950 SLVSFJ2B here.

| Reference | Part | LCSC (JLC stock 28 Dec) |
|---|---|---|
| U9 | TPS22950YBHR, as U4 and U5 | C3230039 (4966) |
| R54, ILIM | 1.5k 1 % 0201, RC0201FR-071K5L, as R45 | C155737 (361166) |
| C50, U9 input | 10 uF 10 V 0402, CL05A106MP5NUNC, as CU4 | C315248 (593078) |
| C51, U9 output | 100 nF 16 V 0201, GRM033C71C104KE14D, as CP27 | C85923 (1405135) |
| C52, at J1 | 2.2 uF 16 V 0201, GRM035R61C225ME01D, as C3 | C6204143 (8660) |

  - **Limit**: 1.18 x 1.5^-1.072 = 0.764 A (p14 Eq 1). TI's table (p6) gives +/-25 % at 1.15k (0.75 / 1 / 1.25 A) and -24 / +24 % at 2.21k (0.38 / 0.5 / 0.62 A), and nothing between. With 27 % and the resistor:
    0.545 to 0.99 A. The largest load of J1 and DP40 together is therefore 0.52 A (2.9 W) at any plug voltage, also where the budget alone would leave 0.57 or 0.62 A. The contacts take 1.2 A.
  - **Enable**: ON is tied to +5V1, so to VIN. High from 1 V, 5.5 V recommended and 6 V absolute maximum (p5), +5V1 is 5.204 V at most. It cannot float.
  - **Voltage**: 0.52 A x 54 mOhm = 28 mV. 4.915 V at J1 and DP40 before copper, 165 mV over 4.75 V.
  - **Power-up with an accessory fitted**: the output rises in 600 us (p7, typical, 1 uF load), so 10 uF take about 0.07 A. The board has 4.6 uF on the net (C52 and C3 2.2 uF each, C51 and CC4), an accessory may have 100 uF, J1 and DP40 added up: 105 uF take about 0.7 A or the limit, for about 1 ms (at the lowest limit, 0.545 A, with no other load).
    An accessory that also draws its full 0.52 A from the first volt leaves only 25 mA for the capacitors in the low corner: an estimated 20 ms, with up to 2.8 W in U9, which may shut down and try again. Its converter should start after its input has settled. U4 and U5 come on later, so U8 has
    1.05 A at most. It can give an estimated 2.6 A in boost at 4.32 V in, so TYPEC2 and HDMI stay over their minimum. TI guarantees no rise time. These are typical figures.
  - **Plugging with power on is still forbidden**: the limit acts after 5 us (p6), 10 uF through 54 mOhm are full in an estimated 2 us.
  - **Short on J1**: 0.54 to 0.99 A and up to 5 W in U9, which cycles between 170 and 150 C (p7, p12). A hard short can collapse +5V1, so TYPEC2 and HDMI, for about 5 us before U9 reacts (p6).
    If the rest of the board is at its peak, the 5 W are over the 2.9 W budget: U6 can trip, the whole board loses power, and U6 tries again every 110 ms (SLVSFC9C, tRST) until the short is removed.
  - **Voltage pushed into J1 or DP40**: blocking starts at VOUT 44 mV over VIN or about 0.9 A (p7, p14). Below that the current **does reach +5V1**, TYPEC2 and HDMI,
    but not +5V. TI's 38 uA (p7) hold for a switch that is off. Here ON is tied to VIN: if the
    board loses power while the net is fed, U9 can stay on and hold +5V1 up. Up to 5.25 V breaks no limit, above that TYPEC2 is out of specification, above 6 V parts can be damaged. Accessories must not feed J1 or DP40. The cases "board off" and "board running" stand in `firmware/BRINGUP.md`.
  - **Checks**: `load_floors.py` now also fails if a pin of J1, TYPEC2, HDMI1, DP40 or a switch input is on the wrong 5 V net, if a switch has the wrong resistor, an open enable or ground, FLT not open, the wrong capacitor (a 6.3 V part has another code), a part around the switch, a limit at or below its load, or U9 a limit over 1.2 A.
- **Each load has its own minimum at its own pin** (`tools/rescope/load_floors.py`, sources in `rea/critical-limits.json`, section load_floors). A load without a sourced minimum fails.
  Decision of 28 Dec: 4.75 V is a USB port limit, so it follows the port to +5V1. No waiver. If TYPEC2 is ever put on +5V again, 4.75 V applies there again.

| Load | Minimum at the pin | Lowest calculated, before board copper | Left for copper |
|---|---|---|---|
| TYPEC2 VBUS | 4.75 V, USB 2.0 Table 7-7 (at most 5.25 V) | 4.916 V | 166 mV |
| HDMI 5 V, pin 18 | 4.8 V, HDMI 1.3 (at most 5.3 V) | 4.940 V | 140 mV |
| U8 | 4.33 V, highest start voltage set by R52/R53 | 4.659 V | 329 mV |
| J1 5 V pins | 4.75 V, host ports USB2 and USB3, USB 2.0 Table 7-7 p178 (at most 5.25 V) | 4.915 V | 165 mV |
| DP40 5 V pins | 4.75 V, kept. No source sets a minimum for a header | 4.915 V | 165 mV |
| U2 (AXP313A) / U3 (SY8089) | 3.0 V / 2.7 V, data sheets | 4.659 V | over 1.6 V |
| U4, U5, U9 / U6 | 1.8 V / 2.7 V, data sheets | 4.943 V / 4.788 V | over 2 V |

  The load line case 5 W at 150 mOhm gives 4.69 V on +5V. Its floor there is now 4.634 V: below it the board with the 2.9 W budget takes more than the lowest eFuse limit. The pins alone would allow 4.374 V. No load with a 4.75 V minimum is left on +5V. Loads and copper allowance: `docs/WAIVERS.md`, waiver 10. This floor is lower than the 4.75 V in `rea/critical-baseline.json`: waiver 10. `tools/rescope/rail_case.py` solves +5V on the copper of a layout at 4.845, 5.0 and 5.1 V at the plug, each with its budget. TYPEC2, HDMI, J1 and DP40 are judged behind U8. The copper of a layout is judged at each pin by
  section dc_drop of `rea/critical.json`, and with the whole 0.52 A on J1, on DP40 and half on each by `tools/rescope/j1_case.py`.
- **DP40 pins 2 and 4 moved from +5V to ACC_5V** (28 Dec), behind U9 together with J1. On +5V they had 4.659 V at 4.845 V at the plug, under the 4.75 V they are held to.
  - The 4.75 V came from commit 1542c19, "the USB 2.0 minimum at a high-power port". It was never sourced for a header, and no source sets a minimum there: not the Raspberry Pi HAT design guide (5 V +/-5 % is its rule for a supply that feeds the Pi),
    not the HAT+ specification, not the Orange Pi Zero 2W schematic. The nearest is the low-voltage warning of the Raspberry Pi at 4.63 V, "except the Zero range". A lower floor was therefore rejected and 4.75 V stays.
  - No second limiter: the budget is one, so 0.52 A for J1 and DP40 together is under U9's lowest limit of 0.545 A. The header had 0.58 A before.
  - **Feature loss, for the owner**: the board can no longer be powered through the header, as a Raspberry Pi can. HATs that feed 5 V back (UPS, battery, PoE) are not supported.
- **Protection gate**: rea-hardware v410 and newer follow a path through a converter. The numbers below were regenerated with v411 on 28 Dec and did not change. All three port paths (USB, HDMI, ACC_5V) go through U6 and U8. `rea/protection-6l.json` describes U8 to it, and v409 refuses that file. Least headroom of the lowest limit: U6 0.090 A (0.091 A with +3V3 at 3.39 V, 0.104 before U10).

| Number | Value | Source |
|---|---|---|
| Output | 4.943 to 5.204 V | five_volt.py and the feedback section, the wider of the two |
| Highest voltage at the port | USB, J1 and the header 5.25 V, HDMI 5.3 V | USB 2.0 Table 7-7 (p178), HDMI 1.3 (PDF p68) |
| Efficiency | 90 % | our planning value, TI's typical curve gives 93 % (p23 Fig 10-10) |
| Lowest input | 4.533 V | 5 V less the 467 mV of the budget "U8 start" (4.845 V at the plug, 4.33 V highest start voltage) |
| Input current | 0.744 A | 0.583 A at 5.204 V out, 90 %, 4.533 V in. Before: 0.654 A, at 5 V in and 5.045 V out |
| Output limit | 1.0 A | highest output current of TI's typical curves at 5.2 V out (p23, p24 Figs 10-10, 10-13, 10-14). TI guarantees none at 5 V: 2 A on p1 is for 3.3 V out. Eq 1 and 2 (p18) with the 4 A minimum peak current in boost (p6) give at least 2.6 A |
| U6 | 2.206 A against 2.297 A | sum of the case "Simultaneous load" against RE2 and the 11 % of TI TPS259470 SLVSFC9C |

  This case has only 17 mA on the 5 V pins of J1 and DP40 and is lighter than the full peak load above. The 0.051 A at 4.845 V in the table above still decides the power budget.
- **Checks still open**: (1) The protection gate was tried on layout M k14, which has U8 and U9: all three converter paths resolve. (2) The load case of dc_drop has only 17 mA on the 5 V pins of J1 and DP40, what the budget leaves beside a full TYPEC2. 0.52 A on J1, on DP40 and half on each, with only the bleeder on TYPEC2, are solved by `tools/rescope/j1_case.py`, a separate audit of check_design.py: the protection gate wants the full load of every port in every case of critical.json. The copper drop on +3V3 with a load on their 3.3 V pins is not checked.

## AVCC regulator, inductors, small values, 28 Dec 2026 (branch fab/sch-values)
Reasons and limits: [TABLES.md](TABLES.md). Both layouts must be synced with `tools/rescope/sync_board.py`.

| Reference | Change | LCSC (JLC stock 28 Dec) |
|---|---|---|
| U10, new | TLV76718DRVR, 1.8 V +/-1 % LDO, WSON-6 2 x 2 mm: +5V in, enabled by +1V8, out on the new net **+1V8_AVCC** | C2870458 (**216**). Second source: TLV75718PDRVR, C2861386 (3784): same package and land; pins 2 and 5 are no-connect and there is no SNS, so our SNS on OUT and pin 5 on GND are harmless; +/-1 % only to 85 C, +/-1.5 % to 125 C |
| U1.H17, D18, H20 | From +1V8 to +1V8_AVCC | - |
| C55 / C56 / C57, new | 2.2 uF 16 V 0201: input of U10, output of U10, at U1.H17/D18. U10 senses at C57 | C6204143 |
| R55, new | 1.5k from +1V8_AVCC to GND: 1.2 mA, over the 1 mA from which TI states the 1 %. It gives this load alone, whatever AVCC draws | C155737 (361156) |
| R56, new, **10k since 29 Dec, see the end** | 100k from +1V8 to GND: holds EN of U10 low while the PMIC is off (branch fab/avcc-hold) | C106224 (816743), already on the BOM |
| L2 | 2.2 uH 83 mOhm -> 1.5 uH 42 mOhm at most, AOTA-B252010S1R5MT. **New land** `tau_zero:L_Abracon_AOTA-B252010S`, two pads 1.0 x 2.0 mm at +/-0.9 mm | C24383011 (856) |
| LP1-LP3 | 40 -> 30 mOhm at most, CMLO252010T1R0MTT. **New land** `tau_zero:L_Cybermax_CMLO252010T`, two pads 0.9 x 2.1 mm at +/-0.95 mm: the outer ends stay, the gap goes from 1.2 to 1.0 mm | C5122469 (1840) |
| CP1, CP6, CP9 | 10 -> 22 uF 10 V, same 0603 land | C86295 (609060), already on the BOM |
| CS3 | 1 -> 100 nF, reset delay | C190183 (1958680) |
| R49 | 1k -> 100k, TYPEC2 VBUS to GND | C106224, already on the BOM |

- **Not changed, decided:** CS1, CS2 18 pF; CW20, CW21 24 pF; ED2; no 150 uF at TYPEC2.
- **Load of U10:** 0.013 A is planned on +5V, the share of three balls, 0.1 A at most. The 0.013 A take the same from the margin of U6 in the protection gate. The useful load of 5.77 W and the budget of 2.9 / 3.2 / 3.5 W were not changed.
- **Input of U10 on +5V, not +3V3:** figure 5-42 of the H616 sheet (p55) has AVCC in the first group with VCC_PLL. With +5V already there, AVCC follows +1V8 by about 1.2 ms (typical values). From +3V3 it came about 2 ms after VCC_IO, after two soft starts. EN is on +1V8. TI's sheet gives EN an internal pull-up of 400 nA (typical, no maximum), not a pull-down, so AVCC stays off only while something holds +1V8 below 0.4 V. R56 does this, see the next entry. U10 takes up to 16 V. It loses more: 0.36 W at 0.1 A. +3V3_VCC_IO as input would also save the soft start of U3, but heats the PMIC and hangs on its order.
- **R56, 100k from +1V8 to GND:** at the typical 400 nA EN sits at 0.04 V. TI's figure 7-30 shows at most about 0.53 uA at 5.9 V in and 150 C, also typical: 0.055 V with R56 at its highest value (104k: 1 %, and 200 ppm/K over 125 K). The limit of 0.4 V is reached at 3.8 uA, 9.6 times the typical current and 7 times the highest curve. TI gives no maximum, so this is margin, not proof. The load is 19 uA at most on the 300 mA of ALDO1, and 1.8 V over 100k is 33 uW. A smaller resistor is not needed. The X-Powers sheet (v1.0) gives ALDO1 its own discharge path when it is off and no limit against a resistor at the output. The H616 sheet asks that VCC_PLL and VCC_IO rise together (p55) and has no rule for power-off (p56): R56 changes neither. The second source of U10, TLV75718P, has no pull-up at EN (10 nA typical).
- **What R56 cannot hold:** more than 3.8 uA into +1V8 from outside. The one path found is an HDMI display that is on while our board is off: its 3.3 V termination reaches the TMDS balls of U1, which are in the VCC_HDMI domain (H616 sheet p25), and VCC_HDMI is on +1V8. No sheet says how much current gets through. +1V8 itself is then lifted too, so this is not AVCC alone. BRINGUP.md step 6b measures it.
- **Copper of AVCC:** 2 mV for each of H17, D18 and H20, supply and ground together. That is the guide's 1.78 V, not only the 1.764 V of the H616 sheet.
- **Heat of U3** is as before U10: 0.17 A on the 3.3 V pins at 50 C air needs an efficiency of 85 %. Typical: 94 %. Since 29 Dec 86 %, with the highest +3V3 at 3.401 V.
- **Start:** 36 uF more on +5V, and 2.2 uF of C55, which the model leaves out (under 1 %). The plug current during the ramp is 0.15 A nominal and 0.35 A at most, was 0.13 and 0.31 A.
- **Output ripple of U3** is about 47 % higher with the smaller L2. It is not calculated further.

## Bluetooth PCM dropped, 29 Dec 2026 (branch fab/no-bt-pcm)
The nets BT_PCM_CLK, BT_PCM_SYNC, BT_PCM_DIN and BT_PCM_DOUT are gone. They were not used by the device tree or the kernel, and their tracks were needed for other signals. All eight pins carry a no-connect flag.

| Net | U1 ball | H616 function (user manual p707) | UW1 pin (AP6212 sheet, PDF p14) |
|---|---|---|---|
| BT_PCM_CLK | B10, PG11 | H_I2S2_BCLK | 26 PCM_CLK |
| BT_PCM_SYNC | C9, PG12 | H_I2S2_LRCK | 28 PCM_SYNC |
| BT_PCM_DIN | C10, PG13 | H_I2S2_DOUT0 | 27 PCM_IN |
| BT_PCM_DOUT | B9, PG14 | H_I2S2_DIN0 | 25 PCM_OUT |

- **Safe open:** PG11 to PG14 reset to high impedance (H616 data sheet p23) and to "IO disable" (user manual p707, 0x7). The CYW43438 in the module pulls its PCM pins down out of reset and has a keeper (002-14796 rev *O, table 20, p58).
- **Lost:** hardware voice audio (SCO over PCM). Music (A2DP) goes over the UART. Voice over HCI is unproven. The UART, wake and enable lines stay.
- **Limits:** none of `rea/critical-baseline.json` named these nets, so `rea/critical-removed.json` has no row for them. The one check that goes is the 23 mm length budget of U1.B10 to UW1.26 in `tools/rescope/control_paths.py`, with its connection in `radio_connections.py`.
- `firmware/check_pins.py` no longer excuses PG11 to PG14: wiring one of them without a device tree binding fails. Nothing in the image sources changed.

## SDIO pull-ups RW1 to RW5 removed, 29 Dec 2026 (branch fab/no-rw-pullups)
RW1 (WL_SDIO_CMD), RW2 to RW5 (D0 to D3), 10k each to +3V3, are gone. The five nets keep U1 and UW1. Nothing else changed in the netlist. Both layouts must be synced with `tools/rescope/sync_board.py`.

- **Why it is allowed:** U1 has 15 kOhm +/-20 % on PG1 to PG5 (H616 data sheet p36), on from reset (user manual p711-713), and the CYW43438 sheet accepts pull-ups inside the host, 10 to 100 kOhm (p54). R15, RW21, RC4, RC5, R5, R6, R32, RC1 and RC3 stay and may stand anywhere on their nets. Table, reasons and what else could go: [TABLES.md section 6a](TABLES.md#6a-sdio-pull-ups-inside-u1-and-the-other-pull-resistors-at-the-radio-and-the-header).
- **Conditions:** `bias-pull-up` stays in the mmc1 pins of both device trees, and **WL_SDIO_D2 is never pulled low**: the radio would start in gSPI (CYW43438 p57). `check_built_limits.py` and `check_pins.py` hold these two.
- **Risk:** the boards we know fit external ones (27k to 47k). Ours is measured in BRINGUP.md 11.16. Checklist item R9.16 for it was added on 29 Dec with the approval of the orchestrator, not of the owner.
- **Firmware image:** no change, both built device trees already have the setting.
- **Checks that went with the parts:** 15 rows about their bodies and lands (`rea/critical-removed.json`), one contact and three branch lengths in `tools/rescope/control_paths.py`, two contacts in `radio_connections.py`. The lengths from U1 to UW1 stay checked.

## Conditions, not schematic changes
- Supply: a USB-C source rated 3 A that holds at least 4.845 V at the TYPEC1 plug at 2.3 A. At 4.75 V the calculated eFuse margin at full load is only 1 mA, so 4.75 V is not supported. Never feed 5 V into the header or the FPC: the board cannot be powered there.
- Heat: unthrottled full load fails in the model (about 130 C at 25 C air). Use a heatsink or frequency cap, and measure SoC power.
- Firmware: wait >= 1 s after +3V3 before enabling Wi-Fi (Y3 can need 3 s at the temperature limits, O p5). Use the Armbian or LibreELEC display patches for HDMI.

## Corrections to existing evidence
- `docs/rescope/thermal-v385` assumed 8 C/W junction-board and said no data was available. The H616 datasheet p57 gives 15.4.
- `firmware/BRINGUP.md` section 7 says HDMI needs a vendor BSP kernel. Armbian and LibreELEC carry it on current kernels.

## Stock to watch (JLC)
U10 C2870458: 216, second source above. L2 C24383011: 856. LP1-LP3 C5122469: 1840. ANT1 C50311081: 30 to be ordered (1 Jan 2027, 09:38), 0 at 08:55 the same day. TMDS ESD C970028: 154, and 5 boards use 40. H616 C5365289: 272. AP6212 C2798300: 698. Apart from C132554, every coded BOM line covers 5 boards.

## R56 from 100k to 10k, 29 Dec 2026 (branch fab/r56-10k)
| Part | Change | LCSC |
|---|---|---|
| R56 | 100k -> 10k, same 0201 land, +1V8 to GND | C106225, already on the BOM |

- **Why:** EN of U10 stays under 0.4 V up to 38 uA into +1V8 from outside, was 3.8 uA. A display that is on while the board is off can feed more than either, so the row in TABLES.md 2a stays open.
- **Nothing else changes:** no pin, no net, no other part. In the layouts only the value and the order code of R56.

## CS7 from 100 nF to 1 uF, 29 Dec 2026 (branch fab/cs7-1u)
| Part | Change | LCSC |
|---|---|---|
| CS7 | 100 nF -> 1 uF 10 V X5R 0201 CL03A105MP3NSNC, +0V9_VDD_SYS to GND | C170153, already on the BOM ten times |

- **Why:** the highest impedance of VDD_SYS at the balls on layout D falls from about 493 to 212 mOhm by our analysis (`fab/analysis`, `pdn.py`, 19567d1). The guide draws 2 x 2.2 uF beside the two 22 uF (G p9), so 1 uF is nearer to it than 100 nF.
- **The land changes:** from `lcsc:C_Murata_GRM033_KE14` to `lcsc:C_0201_0603Metric`, 1.10 x 0.40 mm of copper instead of 0.84 x 0.35. A layout has to be synced, not only relabelled.
- **Total on VDD_SYS:** 78 uF nominal instead of 77. X p26 asks for at least 10 uF and gives no largest value and no soft-start time, so the start stays a measurement: BRINGUP.md 11.12. The start of the input was calculated again with 130 uF on the core rails.
- **No 100 nF rule counted CS7:** the guide asks for none on VDD_SYS. The check of the capacitors (`board.decoupling`) treats up to 1 uF as a small part, so the same distances hold.

## ED11 and ED12 from USBLC6-2P6 to RClamp0502A, 29 Dec 2026 (branch fab/esd-usb)

**Replaced for h15g on 1 Jan 2027**, see the last section. It holds for boards up to h15f.
| Part | Change | LCSC |
|---|---|---|
| ED11, ED12 | ST USBLC6-2P6 (C15999) -> Semtech RClamp0502A, SOT-666, same pinout, same land | C117562, stock 1038 on 29 Dec |
| ED11 pin 5 | +5V -> **not connected** | - |
| ED12 pin 5 | stays on USB1_VBUS | - |

- **Why:** the ST part has up to 3.5 pF. With 10 pF assumed in the SoC the impedance step of USB0 lasts longer than the 800 ps of USB 2.0 7.1.6.2. With 0.9 pF it was 771 ps, USB1 752 ps. **Withdrawn 1 Jan:** these left the lands out. With them h15f has 972 and 867 ps, over the limit, TABLES.md section 9.
- **Why ED11 pin 5 is open:** +5V reaches 5.36 V, the part is made for 5.0 V. The sheet of this part does not describe it. Semtech does for a sister part of the same family (RClamp0504FA), see TABLES.md section 3 and row 26 (ED11) in WAIVERS.md.
- **What +5V loses:** one clamp at the rail, which it does not need. Since the header and J1 run from +5V1, no contact to the outside is on +5V, only parts and TP2. From TYPEC1 a strike or a wrong supply first meets ED2 (17 V at 1 A) and U6, which cuts off at 5.52 to 5.89 V in 1.2 us. Behind U6 stand 282 uF nominal: the 2.25 uC of a 15 kV strike (150 pF) would lift them by 8 mV, by 23 mV with only 100 uF left.
- **What USB0 loses:** the way of a strike from D+ or D- through the upper diode into the capacitors of +5V. All of it now goes through the TVS of ED11 to GND: at most 14 V at 1 A and 16 V at 3 A (Semtech p2; measured by the maker without a word on pin 5). A host on TYPEC1 can no longer feed +5V through the data lines.
- **CPL:** JLCPCB's drawing of C117562 lies a quarter turn from ours. Bottom angle 270 - K instead of 180 - K, `jlc_angles.BOTTOM_TURN`. By geometry only: look at pin 1 of both in the next preview.
- **In the layouts:** no pad moves. Value and order code of both parts; pad 5 of ED11 loses its net, so its +5V copper has to go.

## The same +3V3 in every calculation, 29 Dec 2026 (branch fab/true-power)
R40 and R41 stay at 45.3k and 10k. Only the calculation changes, no part and no copper.
- **Highest +3V3 is 3.401 V, not 3.39 V:** 60 K at 25 ppm/K and 50 nA into FB count too. The 5 V budget, the accessory power, the protection gate and the heat of U3 use it. The planned load of 5.77 W counts +3V3 at 3.318 V nominal; `five_volt.py` takes the divider, so another one changes the power by itself.
- **Waiver 10 keeps its floors**, 4.634 / 4.767 / 4.900 V at 4.845 / 5.0 / 5.1 V at the plug: the difference is under 1 mV and vanishes in the rounding. R9.12 keeps 4.64, 4.77 and 4.90 V. U6 keeps 0.090 A in the protection gate, 0.091 before.
- **Stricter: U3 needs 86 % efficiency at 0.74 A, not 85 %.** At 3.401 V the 0.17 A of the 3.3 V pins lose 0.4415 W at 85 %, 0.3 mW over what 170 C/W allow at 50 C air. Typical is 94 %.
- **Least copper a layout must keep, held by tests:** at most **61.6 mV** from the plug to U8.10 and back at 5.1 V (`test_rail_case_6l.py`; g1 56.0 mV, 5.6 left), and at most **6.1 mV** from U3 to UW1.9 and back in the load case of the board, or the
  30 mV reserve of the radio is gone (`test_board_current.py`; g1 6.2 mV, so 0.1 mV too much). No allowance was widened.

## CS20, 1 nF at LRADC, 29 Dec 2026 (only with a layout that has it in place)
| Part | Change | LCSC |
|---|---|---|
| CS20 | new, 1 nF 25 V X7R 0201 from LRADC (U1.L18) to GND | C272854, already on the BOM as CP13. JLC assembly stock 154940, LCSC 148700, 0.003 USD |

- **Why:** the H616 hardware design guide V1.0 s1.3.2 (PDF p8) draws 1 nF at KEYADC against bouncing keys. We had none.
- **Settling:** with the 10 % upper tolerance and 47k in the ladder on the accessory board (our assumption) a key step is within 1/4 LSB in about 0.3 ms, one clock of the ADC is 0.5 ms at the fastest rate.
- **Place:** on D at (146.03, 103.15), bottom side, found by its layout agent: 3.33 mm from the ball in a straight line, 8.04 mm along the copper. The guide gives no distance and the part works at a few kHz, so `control_paths.py` asks only that it is joined. GND by its own via.
- **Nothing else changes:** no other part, no other net. The boards need a sync, and fail `control_paths.py` until they have the part.

## Four parts the makers' drawings ask for, 30 Dec 2026 (branch fab/ds-parts)
| Part | Change | LCSC |
|---|---|---|
| CS21 | new, 10 uF 6.3 V X5R 0402, +1V35 to GND at U1.L9 to L13 | C15525, already on the BOM |
| C58 | new, 100 nF 50 V X7R 0402 CL05B104KB54PNC, TYPEC1_VBUS to GND at U6.5 | **C307331, new line**, JLC basic, stock 24.4 million, 0.0086 USD |
| C59 | new, 10 uF 10 V X5R 0402, +5V to GND at U6.6 | C315248, already on the BOM |
| ED16 | new, AZ5825-01F, RESET to GND at SW1 | C2905641, already on the BOM as ED8 |

- **Why:** a fresh comparison of layout `h9` with the makers' drawings. No net and no other part changes.
- **CS21:** the guide draws 10 uF at VCC-DRAM of the SoC (G p9). The two we had stand at the PMIC and beyond the DRAM.
- **C58, C59:** TI asks for at least 0.1 uF closest to IN and at least 1 uF close to OUT (SLVSFC9C p60 to p63). C5 is 6.54 mm away and has no legal place nearer. The BOM had no 0402 or 0201 part of 100 nF for more than 16 V, and TI wants twice the input voltage.
- **ED16:** the guide keeps an ESD part at RESET (G p8). It is on the BOM, stands 5 V on this 1.8 V line and adds 27 pF to 100 nF.
- **What it costs:** TYPEC1 has 10.1 uF nominal on VBUS, 4.8 uF effective; USB allows 10. +5V rises with 10 uF more behind the ramp of U6: calculated again, STARTUP.md.
- **Each is held to 3 mm** from its pin, land centre to pin centre (`control_paths.NEAR`). The makers say "close"; 3 mm is our own figure. Nearer is better, above all at U6.

## C40 from 10 to 22 uF, 30 Dec 2026 (branch fab/ds-parts)
| Part | Change | LCSC |
|---|---|---|
| C40 | 10 uF 25 V -> 22 uF 10 V X5R 0603 CL10A226MP8NUNE, same land, +5V to GND at U3.4 | C86295, already on the BOM nine times |

- **Why:** on layout `h10` C44, the second input capacitor of U3, stands 7.4 mm away through the copper. C40 alone now has the 22 uF that Silergy draws (p1); at least 10 uF are asked (p2). C44 stays as bulk of +5V.
- **What it costs:** 6.3 uF effective at 5.36 V, against 9.4 uF of two near 10 uF parts and 4.7 uF of one. TABLES.md 2b has the ripple.
- **In the layouts:** value and order code of C40 only.

## R33 from 10 to 33 Ohm, 30 Dec 2026 (branch fab/ds-parts)
| Part | Change | LCSC |
|---|---|---|
| R33 | 10 -> 33 Ohm 1 % 0201 RC0201FR-0733RL, same land, series resistor of WL_SDIO_CLK at U1 | **C295794, new line**, JLC extended, stock 374480, 0.001 USD |

- **Why:** the H616 guide asks for it (p13), and two H616 boards have it. Sources and the capacitor we leave out: TABLES.md 6a.
- **RS4:** changed later the same day, see below.
- **In the layouts:** value and order code of R33 only.

## RS4 from 10 to 33 Ohm, 30 Dec 2026 (branch fab/rs4-33, for `h14`)
| Part | Change | LCSC |
|---|---|---|
| RS4 | 10 -> 33 Ohm 1 % 0201 RC0201FR-0733RL, same land, series resistor of SDC0_CLK at U1 | **C295794, the part of R33**. C106226 is used nowhere any more |

- **Why:** the clock can overshoot the card's supply. By calculation at most 0.58 instead of 1.54 V; the limit of 0.3 V is kept from a 25 Ohm driver up, before only from about 45 Ohm. Still not provable: the driver of U1 is not published.
- **What it costs:** clock low 0.32 ns shorter (7.06 ns at 45 % duty, limit 7), hold 0.26 ns less. TABLES.md section 9, BRINGUP.md 11.29. These figures are for 50 MHz and a driver of at most 70 Ohm. With the drive level of that firmware the 7 ns were missed; since 30 Dec it runs the card at 40 MHz with new levels.
- **In the layouts:** value and order code of RS4 only. `h13` keeps 10 Ohm.

## ANT1 from Johanson to Abracon, with its matching, 30 Dec 2026 (branch fab/ant1-abracon)
| Part | Change | LCSC |
|---|---|---|
| ANT1 | Johanson 2450AT07A0100001T (C17531353) -> Abracon AANI-CH-0070-T, same land, same pins | C50311081, stock 43 on 30 Dec |
| R10 | 0 Ohm -> **5.1 pF** +/-0.25 pF C0G, Yageo CC0201CRNPO9BN5R1, same land | C541189, stock 12359 |
| CW29 | empty -> **2.2 nH** +/-0.1 nH, Murata LQP03HQ2N2B02D, same land | C1329438, stock 46362 |

- **Why:** C17531353 had no stock on 29 and 30 Dec, at JLCPCB and at LCSC.
- **No pad moves.** In the layouts the values and order codes of the three parts change, and CW29 is fitted. The references stay: R10 is now a capacitor, CW29 a coil. The ground strip, slit and feed patch of h11 (TABLES.md 6b) are needed with either antenna.
- **CPL: ANT1 gets half a turn more** (`jlc_angles.HALF_TURN`). JLCPCB's footprint has the feed on the other side than that of C17531353. Seen in the assembly preview of layout D on 30 Dec: pin 1 on our pad 1.
- **Matching:** the two values of the maker (p10), but the coil sits at the antenna, CW29, not at the radio. Calculated at R10.1 before tuning: **4.3 dB at worst, 7.4 dB median, against the 6.0 dB of R9.10** (`antenna_match.py`). This counts only with the strip, slit and feed patch of h11. R9.10 stays open until it is measured and tuned.
- **Clear ground is 0.5 mm less deep than Abracon asks**, 3.0 mm instead of 3.5 mm, on all six layers. By the loop model that shifts the antenna by at most +1.9 %; at that shift 2.5 dB at worst, 5.7 median.
- **CW28 stays empty:** a coil there would join the RF pin of the radio to GND for DC, and AMPAK does not say whether that is allowed. R10 blocks DC from CW29 and the antenna.
- **JLCPCB's BOM check, 30 Dec:** 5 boards of layout D with the three new codes, no shortage.
- **Better:** the sheet covers 2400 to 2500 MHz, so channel 13 is inside.

## ANT1 stays C50311081, with a written fallback, 1 Jan 2027 (branch fab/ant1-fallback)
No part and no value changes. C50311081 had no stock at JLCPCB at 08:55 and 30 to be ordered at 09:38, 7 needed. So its stock is read first on the day of the order.

- **Fallback: Abracon AANI-CH-0070-Q-T, C43716014**, the automotive grade, 37 to be ordered at 09:04. Not on the BOM.
- **It fits.** Both sheets side by side (Q: 12-18-24, SHA-256 d1a61249...3d44be8b; plain: 10-23-26, f393f5e6...c2d404a0) give the same body 1.00 x 0.50 x 0.40 mm, pins 1 and 4 feed, 2 and 3 GND (p3), land and 4.6 x 3.5 mm clear ground (Q p4, plain p5), 2400 to 2500 MHz, 2.8 dBi, 66/70/72 % (p2), return loss curve with 7.5 and 7.2 dB at the ends (Q p5, plain p6), matching 5.1 pF and 2.2 nH (Q p9, plain p10). Different: AEC-Q200, +125 instead of +85 C. Only value, MPN and order code would change; R10, CW29 and all copper stay.
- **Its angle has not been seen** ([record](../jlc-orientation.md#ant1-fallback-c43716014-angle-not-seen)). `tools/jlc_angles.py` refuses every code in no list, and no CPL is written. Before, a new code got its angle without the half turn and without a word.
- **Using it means** a new BOM and CPL, a new package with all its checks, and a new review.

## Larger capacitors at VCC_IO, +1V8 and AVCC, 30 Dec 2026 (branch fab/cap-values)
| Part | Change | LCSC | In the layout |
|---|---|---|---|
| CS19 (VCC_IO, at VCC_EPHY) | 100 nF -> 1 uF 10 V X5R 0201 CL03A105MP3NSNC | C170153 | value and order code only, same land |
| CS12 (+1V8) | 1 uF -> 4.7 uF 6.3 V X5R 0201 GRM035R60J475ME15D | C335103 | **land changes** to `lcsc:C_0201_0603Metric_C335103`: same centres, pads 0.35 instead of 0.46 mm long |
| C56, C57 (+1V8_AVCC) | 2.2 -> 4.7 uF 6.3 V X5R 0201 GRM035R60J475ME15D | C335103 | value and order code only, same land |

- **Why:** the whole maximum of a rail as one step in 100 ns, capacitors at their worst, regulator loop at 300 kHz (assumed). `pdn.py` on board h12b: VCC_IO holds 0.233 A of 0.2 (0.193 before), +1V8 0.105 of 0.1 (0.097), AVCC 0.074 of 0.1 (0.053). The guide gives 0.1 A for all 1.8 V pins together.
- **CS13 stays at 100 nF.** The guide asks for 100 nF at the pin of VCC-PLL (p9). With 1 uF there the impedance at U1.D12 would be up to 17 % higher from 15 to 24 MHz, next to the 24 MHz clock, and CS12 alone reaches the 0.1 A.
- **CS16, CS17 and CS18 stay at 100 nF.** The guide asks for 100 nF at VCC-IO and VCC-PC and 0.1 uF at VCC-USB (p9, p18), and says that the filter circuits must not be changed (p9). CS18 is at VCC-PI, for which it gives no value; it stays as well.
- **CS19 is at VCC_EPHY (U1.E18), for which the guide names no capacitor.** Alone it takes VCC_IO from 0.193 to 0.233 A. Highest impedance from 1 to 20 MHz on h12b, before and after: E18 761 -> 238 mOhm, D10 580 -> 358, J6 895 -> 485, F5 837 -> 459, M18 1117 -> 933. The peaks move: J6 and F5 rise at 7 MHz from about 145 to 389 and 296, and E18 rises from 71 to 192 at 20 MHz. From 50 MHz on it is the same within 2 %.
- **Tried instead, no gain:** CS14 (D10) at 4.7 uF gives 0.194 A, CP3 at the PMIC at 22 uF 0.195 A. What limits is the resonance of the small parts, not the bulk.
- **Temperature:** both new parts are X5R, rated to 85 C, the 100 nF was X7S, 125 C. CS7, CS12 and CS14 at the same SoC were X5R already.
- **Voltage:** 1 uF 10 V at 3.40 V at most, 4.7 uF 6.3 V at 1.85 V at most.
- **Start:** the LDOs of the PMIC now charge 12.3 uF at VCC_IO and 14.8 uF at +1V8 (11.4 and 11.1 before). X p26 gives a least value of 1 uF, **no largest one and no start-up current**. At the rated 0.5 and 0.3 A that is 0.08 and 0.09 ms. BRINGUP.md 11.2 shows the rise. U10 has 9.4 uF nominal, its sheet allows 1 to 220 (V p5).
- **Limits:** C335103 is now in the check of body gaps, 0.6 x 0.3 mm +0.09, so C4 and CP11 are checked too. CS19 keeps its gap of 0.2 mm.

## CP26 from T490 to a 10 V polymer T520, 30 Dec 2026 (branch fab/cp26-polymer, for h14)
| Part | Change | LCSC |
|---|---|---|
| CP26 | KEMET T490B157M010ATE500 (C696794), 150 uF 10 V 0.5 Ohm -> **KEMET T520B107M010ATE070**, 100 uF +/-20 % 10 V, at most 70 mOhm, case B 3528, same land, same polarity | **C600583**, stock 14630 on 30 Dec |

- **Why:** +5V reaches 5.36 V, and KEMET recommends at most 5.0 V on the T490 at any temperature, half of its rating (T2004 p7, table and chart; the table asks for 2.5 V from 40 to 85 C).
- **The rating itself is not clear above 40 C, page 7 contradicts itself.** Its table gives 5.0 V from 40 to 85 C. The chart beside it falls in a line from 10 V at 40 C to 5 V at 85 C: about 8.3 V at 55 C, and 5.36 V at about 82 C. So by the table +5V is over the rating above 40 C, by the chart only above 82 C.
- The audit had read the sheet of another series, T491, so this was missed. **h13 still has the T490: known fault, open FAIL in 02.05.**
- **New rating** (KEMET T2076_T52X-530 of 2026-12-03): the full 10 V up to 105 C, by the table on p7 and the rating on p24; 9.0 V recommended, by the chart on p32, flat from -55 to 105 C. Table and chart agree here.

| On +5V | Volt | Of the 10 V rating | Of the recommended 9.0 V |
|---|---|---|---|
| Highest in normal use | 5.36 | 54 % | 60 % |
| U6 cuts off, highest threshold (fault) | 5.89 | 59 % | 65 % |

  The surge limit, 13 V up to 105 C, is not needed for either.
- **Why not the 6.3 V T520B157M006ATE035 (C212682):** 5.67 V recommended leaves 0.31 V in normal use, and a fault at 5.89 V is over it. No 150 uF 10 V polymer in this case was found at JLCPCB.
- **No other part of this kind:** CP26 is the only tantalum, polymer or electrolytic capacitor on the board.
- **Land and mark:** table 2 of T2076 p37, case B, density B is W 2.23, L 1.80, S 1.12, the land of the T490. The stripe is plus (p40). The footprint keeps its name `KEMET_T490_B_3528_21_DensityB`, so nothing on the board moves.
- **In the layouts:** value and order code of CP26 only.
- **CPL: CP26 gets half a turn more** (`jlc_angles.HALF_TURN`). JLCPCB's library footprint of C600583 has + on the other side than that of C696794. By geometry; the preview of h14 must show the stripe over pad 1 (+5V).

What the 0.5 Ohm did, by simulation ([STARTUP.md](STARTUP.md), `startup_sim.py`; nothing is measured):

| | T490, 150 uF, 0.5 Ohm | T520, 100 uF, 0.07 Ohm |
|---|---|---|
| Plug current while +5V rises: nominal / highest | 0.17 / 0.38 A | 0.14 / 0.32 A |
| Lowest +5V at start, from 93 % of the plug voltage on, low capacitors (U8 needs 3.94 V) | 4.01 V | 4.00 V. Every corner comes up with both (TABLES.md 2f; the earlier 4.51, 4.32 and 4.04 V came from coarser sweeps and were too good) |
| Full load, end | 4.665 V | 4.665 V |
| Short on J1, board idle / at 60 %, lowest +5V | 4.63 / 4.44 V | 4.65 / 4.57 V |
| Device attached to TYPEC2, board at 100 %, lowest +5V | 4.65 V | 4.64 V |
| Cable pulled, board idle, time to 3.47 V: ours / second model | 0.76 / 0.46 ms | 0.63 / **0.33 ms, worse; the lower one counts** ([TABLES.md](TABLES.md) 2f says why they differ) |
| Highest pulse in CP26, contact lost for 60 us | 1.1 A | **4.2 to 6.1 A. KEMET publishes no limit** (TABLES.md 2f) |
| Highest source impedance of +5V, cable 0.05 to 1.5 uH | 0.33 Ohm | 0.22 Ohm (0.17 at 70 mOhm, 0.22 at an assumed 20) |

- **Before that point U8 may start several times, up to six in the sweep:** TABLES.md 2f. +5V1 always ends at 5.04 V.
- **Checked by a second model** (another agent, 30 Dec): highest impedance of +5V 0.21 Ohm against 0.35 with the T490, and no more ringing after a load step.
- **Stability of the converters on +5V:** the load at its peak looks like -2.07 Ohm, 9 times the highest source impedance. Ringing gets smaller, not larger. The ceramic capacitors at each converter stay.
- **USB hot-plug dip on +5V1:** unchanged, 2.76 V and 29.7 us at most; the accepted size is 2.8 V and 30 us. The model of that dip ends at the output of U8, so CP26 is not in it.
- **Live cable at U6:** unchanged. CP26 is behind U6, which is off at that moment.
- **Leakage:** 100 uA at most at 25 C instead of 15 uA. It comes from +5V, which is off when the cable is out. The back-feed rows do not change.
- **Assembly:** moisture level 3 instead of 1, 168 h out of the bag. At most 3 reflow passes, 260 C peak (p24, p39); two-sided assembly takes 2. ED7, ED9, ED10, ED15 and ED17 have level 3 as well.

## Resistors in the SDIO lines, 2.2 uF at the SoC, 30 Dec 2026 (branch fab/serr, for h15)
| Part | Change | LCSC | In the layout |
|---|---|---|---|
| RS10 to RS14 | new, 120 Ohm 0201 RC0201FR-07120RL, in SDC0_D0, D1, D2, D3 and CMD | C295718 | at most 7 mm of track from TF1. New nets TF_D0 to TF_D3 and TF_CMD between them and TF1; ED9 and ED10 are on that side, the pull-up RC1 stays on SDC0_CMD |
| RW11 to RW15 | new, 100 Ohm 0201 RC0201FR-07100RL, in WL_SDIO_D0, D1, D2, D3 and CMD | C77623, already on the BOM | at most 7 mm of track from UW1. New nets UW1_D0 to UW1_D3 and UW1_CMD |
| CS5 (VDD_CPU) | 100 nF -> 2.2 uF 6.3 V X6S 0201 GRM035C80J225ME01D | C5140319 | **land changes** to `lcsc:C_0201_0603Metric_C335103` |
| CS7 (VDD_SYS) | 1 uF -> the same 2.2 uF | C5140319 | **land changes** to the same one: Murata asks for a gap of 0.23 to 0.30 mm, the old land has 0.18 |
| CS22 (VDD_SYS) | new, the same 2.2 uF | C5140319 | on the back at ball F13 |
| CP15 (+1V35) | same part, 1 uF 0201, **new place**. Out on 30 Dec, back on 31 Dec: return path of the memory lines, see `ddr_gate.sh` and TABLES.md 2g | C170153 | on the back at (143.81, 105.22), turned by 270 degrees, 0.36 mm from U1.L12. The old place at (135.41, 102.30) was 9.1 mm from the nearest ball, 3 are asked |

- **Why the resistors:** by calculation CMD and the data lines went up to 1.29 V over the supply at the card (0.3 allowed) and 1.03 V at the radio (0.5 allowed), with the lowest drive level already in use. With them it is 0.24 and 0.15 V. Figures and assumptions: [TABLES.md](TABLES.md) 2g.
- **Why 120 Ohm at the card:** 100 Ohm leaves 0.38 V there.
- **The price:** set-up at the card falls from 7.25 to 6.26 ns, 6 are needed.
- **Why the capacitors:** the guide draws three 2.2 uF at VDD_CPU and two at VDD_SYS, "Close to SOC" (G p9). `h15a` had two and none.
- **Why X6S:** it is rated to 105 C, X5R to 85 C. CS5 was X7S, 125 C.
- **Height:** 0.55 mm at most, on the back, where 2.0 mm are allowed.
- **Start:** 136 instead of 130 uF nominal on the core rails. [STARTUP.md](STARTUP.md) was calculated again and does not change. X gives no largest value: BRINGUP.md 11.12.

## Six X5R capacitors at the SoC and the PMIC to X6S, 30 Dec 2026 (branch fab/serr, for h15)
| Part | Change, same value | LCSC | In the layout |
|---|---|---|---|
| CS8 (DXLDO_OUT, 220 nF) | GRM033R60J224ME15D -> GRM033C80J224ME90D, 6.3 V | C161457 | code only |
| CP12 (VREF of U2), CS11 (AC_VRA1), CS14 (VCC_IO), 1 uF | CL03A105MP3NSNC -> GRT033C81A105ME13D, 10 V | C2981729 | **land changes** to `lcsc:C_0201_0603Metric_C335103`: same centres, pads 0.35 instead of 0.46 mm long |
| CS9, CS10 (VRA1, VRA2, 470 nF) | CC0201KRX5R5BB474, 6.3 V -> MSASL063BC6474KFNB33, 10 V | C2169138 | **land changes** in the same way |

- **Why:** X5R ends at 85 C, X6S at 105 C. By the heat map of `h14`, in 40 C air with radio and HDMI, these six are at 79 to 81 C in the middle and 86 to 89 C at the hot end. So it is margin, not a cure: with everything in use all are over 105 C.
- **Why the land:** the bodies of the new 1 uF and 470 nF are +/-0.09 mm. Murata asks for a gap of 0.23 to 0.30 mm for that, the old land has 0.18.
- **CS19 (VCC_EPHY, U1.E18) keeps C170153, X5R, on its old land.** It is 0.4 K over 85 C at the hot end and 78 C in the middle. The X6S part there raises the resonance of VCC_IO at 6 MHz: U1.M18 951 -> 1148 mOhm, J6 480 -> 614, F5 455 -> 489 (calculated on `k3`, capacitors at worst). It also holds less in 10 ns, 0.231 instead of 0.239 A. At CS14 the X6S part raises no peak: VCC_IO holds 0.242 instead of 0.237 A in 100 ns. "Not provable" stays: that needs a regulator loop of 300 kHz, which is assumed.
- **CD2 to CD5 and CW27 keep C170153:** at most 84 C at the hot end. CW27 also sets the start of the 32 kHz clock.
- **Not changed, X5R stays:** the 10 uF (C15525) keep more at small signal than the X6S part; no 4.7 uF X6S in 0201 (CS12) and no 47 uF at 6.3 V (C54) was found; for the 22 uF 10 V (C86295) the only candidate has no curve that was read.
- **Capacitance left, typical, at small signal as `pdn.py` counts it:** 1 uF at 3.3 V 0.47 instead of 0.28 uF; 220 nF at 1.8 V 144 nF, the old part was not calculated this way; 470 nF loses 9 instead of 31 % at 1.8 V.

## ED11 and ED12 from one array to one diode per line, ED28 to ED30 new, 1 Jan 2027 (branch fab/usb-esd, for h15g)
| Part | Net | Change | LCSC |
|---|---|---|---|
| ED11 | USB0_DM | Semtech RClamp0502A -> Nexperia PESD5V0R1BSF, order code PESD5V0R1BSFYL | C461221, 436393 in stock, 436127 orderable, 1 Jan 2027, 09:32 IST |
| ED28 | USB0_DP | new, PESD5V0R1BSF | C461221 |
| ED12 | USB1_DM | RClamp0502A -> PESD5V0R1BSF | C461221 |
| ED29 | USB1_DP | new, PESD5V0R1BSF | C461221 |
| ED30 | USB1_VBUS | new, TI TPD1E05U06DPYR, does what pin 5 of ED12 did | C436349, 162925 in stock, 159613 orderable, same time |

- **Why:** 0.15 pF at most to GND instead of 0.9 pF (Nexperia p4). Two single parts also stand in the line, so the copper needs no stub to a six-pin land. With a linear edge and 10 pF in the SoC, h15f is over the 800 ps of USB 2.0 7.1.6.2: 972 ps on USB0, 867 on USB1. The new diodes alone are not reserve enough, so h15g also opens In1 under the data lands of the sockets and takes 0.10 mm data tracks. The figures stand in TABLES.md section 3: calculated with assumed values, not proven.
- **Lands:** the four stand on the land of ED20 to ED27, 0.25 x 0.30 mm at 0.40. Nexperia recommends 0.14 x 0.24 mm at 0.40, with a round paste deposit of 0.20 mm (p8). We print 0.24 mm along the part and 0.27 across per land (footprint `D_DFN0603-2_C461221`): 0.20 round would have an area ratio of 0.5 on a 0.10 mm stencil and print unreliably. Ours is larger, our own choice. ED30 has TI's land DPY0002A, 0.30 x 0.50 mm at 0.70 (p35).
- **Direction:** the four may lie either way round, both pins are cathodes (Nexperia p2). ED30 may not: pin 1 is the line (TI table 4-1).
- **Rows 25 and 26 of WAIVERS.md no longer apply.** They were about pin 5 of ED12 and of ED11. Single diodes have no such pin. ED30 is made for 5.5 V, USB1_VBUS reaches 5.204 V.
- **The strike on USB1_VBUS stays over the maximum of U4.** Estimated peak 22 to 23.5 V, and 33 to 35 V for about 1 ns with an assumed track inductance. U4 takes 6 V. Before it was 21 to 30 V. The figures 12.9 V and 14.0 to 15.1 V hold only if CP27 keeps its full 100 nF at 5 V, and it does not. See TABLES.md section 3.
- **A charger on TYPEC2 by mistake is over that maximum too.** A USB-A to C cable that already carries 5 V rings to an estimated 11.5 to 12.1 V (5.0 to 5.5 V at the source), before it was 13.6 to 15.3 V. No strike is needed. See TABLES.md section 3.
- **No damping part at TYPEC2.** 1.5 Ohm with 2.2 uF would bring the ringing to 7.2 to 8.1 V. No stocked resistor covers the cable and the strike by its pulse curve, and one that fails may go low. Left out on 1 Jan 2027.
- **The profile has to name both clamps of a port.** rea/critical.json and rea/critical-limits.json still name only ED11 and ED12, because v422 of the check tool takes one. The change to ED11 with ED28 and ED12 with ED29 is on fab/usb-esd-pin, together with the pin to v423. Without it the USB check is red on h15g.
- **Chosen first and left again on 1 Jan: Toshiba DF2B6M4SL, C1973332.** It has 0.30 pF and the same land, stands 5.5 V, and no driver can hold it on. With +10 % line capacitance, an ordinary production spread, USB0 comes to 806 ps with it and to 771 with the Nexperia part, limit 800. The price: the Nexperia part can be held on after a strike by a full-speed or low-speed driver, until the line next goes low. It clamps lower, 8.3 V at 30 ns after 8 kV (p6) against 21 V.
- **CPL:** both codes are new, and nobody has seen JLCPCB's drawing of them. `tools/jlc_angles.py` refuses them, so no CPL is written until the preview was looked at.
- **In the layouts:** five new lands, the two six-pin lands go, and so do the pin 1 dots of ED11 and ED12. ED30 gets one.

## CE2, 1 nF at the OVLO pin of U6, 2 Jan 2027 (branch fab/h15g-ce2-draft, for h15g)
**Draft, waits for both models.** Merge only together with a board that has it.

| Part | Change | LCSC |
|---|---|---|
| CE2 | new, 1 nF 25 V X7R 0201 from EF_OVLO (U6.2, R47, R48) to GND. The value may become 470 pF | C272854, already on the BOM as CP13 and CS20 |

- **Why:** the likely cure for the fault of +5V at the start and at a plug-in. Both models have to show it first.
- **Price, to be calculated before it is accepted:** R47 and R48 are 78.9 kOhm for this pin, so 1 nF gives a time constant of 79 us and 470 pF 37 us. The cut-off over 5.52 to 5.89 V then no longer comes after 1.2 us (TABLES.md section 3). How long +5V follows an overvoltage at the plug is open.
- **Place:** back, at (130.34, 95.90), turned by 90 or 270 degrees. 0.35 mm to the shield land TYPEC1.4, the same kind of place as ED2 (0.305 mm). The place is a proposal until D's board has it.
