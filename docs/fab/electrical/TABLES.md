# W1 "works as a computer": pass/fail tables

Netlist: `net.net`, exported from the `hardware/` copy. Pins are written ref.pin. Checked 27 Dec 2026. Nothing has been measured on hardware.
PASS = a datasheet number covers it. FAIL = outside a number or a brief item. UNKNOWN = no published number was found; treat it as not passed.
"Precedent" means a shipping board does the same thing. It is supporting evidence, not a datasheet pass.

## Sources
| Key | Document |
|---|---|
| H | H616 datasheet v1.0, https://datasheet.lcsc.com/datasheet/pdf/70d494d8126b37af902c2f2e0228af6d.pdf?productCode=C5365289 |
| HU | H616 user manual v1.0, https://widora.cn/_media/h616_user_manual_v1.0.pdf |
| X | AXP313A v1.0, https://datasheet.lcsc.com/datasheet/pdf/ace17b6ccf0935eec1dd20b25fd5d623.pdf?productCode=C5365290 |
| B | SY8089, https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495 |
| E | TPS25947 eFuse, https://www.ti.com/lit/ds/symlink/tps25947.pdf |
| L | TPS22950, https://www.ti.com/lit/ds/symlink/tps22950.pdf |
| T | TUSB320LAI, https://www.ti.com/lit/ds/symlink/tusb320lai.pdf |
| D | K4B4G1646E, https://datasheet.lcsc.com/datasheet/pdf/93e08929cb6df02951a3e8ade9d17a70.pdf?productCode=C2940213 |
| A | AP6212, https://datasheet.lcsc.com/datasheet/pdf/69794937cdd235c4db9e8e9c630bb070.pdf?productCode=C2798300 |
| C | CYW43438 (chip in the AP6212), https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf |
| O | TG-3541CE, https://download.epsondevice.com/td/pdf/app/TG-3541CE_en.pdf |
| J | Johanson 2450AT07A0100001T, https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf |
| S | Samsung MLCC DC-bias data, https://product.samsungsem.com/mlcc/<part number>.do (typical curves) |
| U | USBLC6-2, https://www.st.com/resource/en/datasheet/usblc6-2.pdf |
| R1 | Orange Pi Zero 2W schematic (H616 family, AXP313A), https://file1.elecfans.com/web2/M00/02/5E/wKgZoma7IIKAQdBFAAjYLi5kaM4604.pdf |
| R2 | MangoPi MQ-Quad schematic (H616 + DDR3 + AXP313A), https://widora.cn/_media/mq-quad-sch-v1p2.pdf |
| R3 | Yuzuki Chameleon schematic, https://cdn.hackaday.io/files/1871668007710144/SCH_Schematic1_2022-08-21.pdf |

LCSC part-datasheet pages (inductors, crystals, ESD parts) are at `https://www.lcsc.com/datasheet/<C-number>.pdf`; the copies read are in `ds/`.

## 1. Rails
### 1a. Load against rating
| Check | Netlist | Datasheet number (source) | Our value | Margin | Result |
|---|---|---|---|---|---|
| H616 current, every rail | U1 power balls | None: "contact Allwinner FAE" (H p35) | - | - | UNKNOWN |
| VDD_CPU supply | U2.1, LP2 -> U1.H8,H9,J8-J11,L8 | DCDC2 3 A (X p9-12) | Load unpublished | Precedent R1, R2, R3 | UNKNOWN |
| VDD_SYS + GPU supply | U2.16, LP1 -> U1.F8-F13,G8-G12 | DCDC1 1.5 A (X p9-12) | Load unpublished | Precedent R1, R2, R3 | UNKNOWN |
| DRAM, DDR3L device share | U2.4, LP3 -> UD1 VDD/VDDQ, U1.L9-L13 | DCDC3 2 A (X p9-12); IDD5B 210-220 mA, IDD4R 105 + IDDQ4R 93 mA (D p41, Table 44) | 0.27-0.31 A | about 1.7 A left for the SoC PHY, which is unpublished | PASS for DRAM; PHY UNKNOWN |
| 1.8 V rail | U2.15 -> U1.D11,D12,D18,F18,H17,H20,L14 | ALDO1 300 mA (X p9-12) | Only the 20 mA DRAM pad note exists (R2 p2) | - | UNKNOWN |
| 3.3 V IO rail | U2.12 -> U1.D10,E18,F5,J6,M18 + pull-ups | DLDO1 500 mA (X p9-12) | Load unpublished; R3 runs all of its 3.3 V from this output | - | UNKNOWN |
| +3V3 on-board load | U3 -> UW1.9/.22, TF1.4, U61.8, U1.D7, U7.12, Y3 | SY8089 2 A continuous, 3 A peak (B p1, p4) | AP6212 0.32 A Tx max (C p79) + SD 0.2 + flash 0.025 = 0.55-0.65 A | about 1.35 A for DP40.1/.17 and J1.9 | PASS |
| SY8089 heat | U3 | 170 C/W, 0.6 W at 25 C (B p2) | About 0.2 W at 0.65 A (assumes 90 % efficiency), +34 C | About 0.4 W at 25 C; 2 A continuous is not supported thermally | PASS at board load only |
| USB1 VBUS switch | U4.B1/B2, R45 1.5k | 2.7 A max (L p5); ILIM = 1.18 x R^-1.072 (L p15) | 0.764 A | +0.26 A over 500 mA advertised. Fed from +5V1 (U8) since 28 Dec | PASS |
| J1 5 V switch | U9.B1/B2, R54 1.5k | as USB1 | 0.764 A, 0.545-0.99 A worst case | +0.025 A over the 0.52 A of J1, 0.21 A under its contacts | PASS |
| HDMI 5 V switch | U5.B1/B2, RH12 4.7k | as above | 0.225 A | +0.17 A over the 55 mA HDMI minimum | PASS |
| eFuse continuous rating | U6.5 -> U6.6 | 5.5 A, 28.3 mOhm (E p1, p11) | 2.5 A limit, 0.18 W | 3 A | PASS |

### 1b. Inductors
| Check | Netlist | Datasheet number (source) | Our value | Margin | Result |
|---|---|---|---|---|---|
| PMIC inductor saturation | LP1, LP2, LP3 DFE252012F-1R0M | Isat 4.7 A, Itemp 3.3 A (C435392 p1); Isat >= 1.3 x load (X p26) | Peak 1.65 / 3.18 / 2.21 A; worst requirement 3.9 A | 0.8 A | PASS |
| PMIC inductor resistance | LP1-LP3 | <= 30 mOhm advised (X p26) | 40 mOhm max (C435392 p1) | -10 mOhm. R1 allows < 0.1 Ohm | FAIL (guidance only) |
| 3.3 V inductor | L2 HEI252012A-2R2M | Isat 3.0 A, Irms 2.5 A, 83 mOhm (C412888 p34); SY8089 suggests < 50 mOhm | Peak 2.32 A at 2 A; about 1 A at board load | 0.68 A Isat; -33 mOhm DCR | PASS current; FAIL DCR guidance |
| Wi-Fi buck inductor | LW1 4.7 uH, 0.95 A, 300 mOhm (C2849424 p10) | AP6212 gives no value; the bare chip shows 2.2 uH (C p75), 370 mA max | 4.7 uH | - | UNKNOWN |

### 1c. Input current
| Check | Netlist | Datasheet number (source) | Our value | Margin | Result |
|---|---|---|---|---|---|
| Input limit | U6.9, RE2 1.27k | ILIM = 3334/R (E p20) | 2.63 A nominal, **2.30-2.96 A worst case** (11 % eFuse error, E section 6.5; resistor 0.5 % and 200 ppm/K over 60 K). 2.98 A with a 1 % part | 0.036 A below a 3 A source | PASS |
| Realistic full load, USB2/3 and headers empty | All +5V loads | Estimate: core 1.0 A (assumed) + Wi-Fi 0.23 + SD 0.15 + USB1 0.5 + HDMI 0.055 A | 1.9-2.2 A including losses and allowance | 0.10-0.40 A below the lowest limit | UNKNOWN until measured |
| 5 W board load, USB1 and HDMI loaded | TYPEC1 -> U6 -> +5V | 4.75 V at a USB 2.0 high-power port | 4.716 V and 1.89 A with 150 mOhm from a 5.0 V source; 4.813 V with 100 mOhm. See CHANGES.md | -34 mV; 0.41 A below the lowest limit | FAIL at 150 mOhm, PASS at 100 mOhm. **Without U8.** With U8 the port has its own regulated supply: +5V 4.70 V, TYPEC2 4.916 V before copper, see CHANGES.md |
| Same plus USB2/USB3 at 500 mA each | J1.1, .12, .23 | as above | 2.9-3.2 A | -0.6 to -0.9 A | FAIL: **not supported**. Budget 2.9 W shared by TYPEC2, J1 and DP40, 5 V and 3.3 V pins, see BRINGUP.md |
| All loads at peak with U8, J1 and DP40 empty | TYPEC1 -> U6 | 2.299 A lowest limit | 2.248 A at 4.845 V, 2.172 A at 5.0 V at the plug (U8 at 90 %) | 0.051 / 0.127 A | PASS from 4.845 V; 1 mA left at 4.75 V |
| The accessory budget in full use | TYPEC1 -> U6 | 2.299 A lowest limit | 2.9 W at 4.845 V, 3.2 W at 5.0 V, 3.5 W at 5.1 V: 2.271, 2.259, 2.275 A | Worst 0.024 A, at 5.1 V. 0.012 A there with U8 1.6 % high | PASS. Not enforced by the board |
| FPC 5 V contacts | J1.1, .12, .23 | 400 mA per contact, 1.2 A (05A20L24P datasheet) | At most the shared budget: 0.52 A at 2.9 W, never more than 0.52 A at a higher plug voltage. U9 (TPS22950, R54 1.5k) limits at 0.54-0.99 A | +0.21 A | PASS |
| FPC 5 V, lowest voltage | J1.1, .12, .23 | 4.75 V, host port (USB 2.0 Table 7-7 p178) | 4.915 V behind U8 and U9 at 0.52 A | 165 mV for board copper | PASS |
| Header 5 V, lowest voltage | DP40.2, .4 | **4.63 V**, the low-voltage warning level of the Raspberry Pi. No source sets a minimum for these pins | 4.659 V behind U6 at 4.845 V at the plug, 4.814 V at 5.0 V | 29 mV for board copper, 184 mV at 5.0 V | OPEN: looser than the old 4.75 V, draft D4 of WAIVERS.md |
| FPC 3.3 V contact | J1.9 | 400 mA | Load not defined by us | - | State the limit |
| Stated source | TYPEC1 | - | A USB-C supply rated 3 A that holds at least 4.845 V at the plug is required. At 4.75 V only 1 mA of eFuse margin is left. The board cannot tell a 0.5 A source from a 3 A one: nothing reads Rp | - | Documentation condition |

### 1d. Voltages
| Check | Netlist | Datasheet number (source) | Our value | Margin | Result |
|---|---|---|---|---|---|
| +3V3 setpoint, as drawn | U3.5, R40 **47k**, R41 10k | VFB 0.588/0.600/0.612 V (B p4) | **3.346/3.420/3.494 V** | - | High, inside limits |
| AP6212 VDDIO | UW1.22 | 3.6 V max (A p6-8) | 3.494 V | 0.106 V | PASS, thin |
| VCC_PG, flash, SD | U1.D7, U61.8, TF1.4 | 3.63 / 3.6 / 3.6 V (H p35) | 3.494 V | 0.106 V | PASS, thin |
| Flash output into H616 PC pins | U61 -> U1 PC pins (VCC_IO domain) | VIH max VCC+0.3 (H p36) | 3.494 V against 3.500 V with VCC_IO at 3.20 V | **0.006 V** | PASS, no useful margin |
| +3V3 with R40 = 45.3k | - | as above | 3.246/3.318/3.390 V | 0.21 V and 0.11 V | PASS (recommended) |
| DRAM rail at 1.36 V +/-3 % | LP3.2 | 1.283-1.45 V (D p10; H p35) | 1.319-1.401 V | +36 / +49 mV | PASS |
| AVCC 1.8 V | U2.15 -> U1 AVCC balls | 1.764-1.836 V (H p35) | 1.746-1.854 V at ALDO1 +/-3 % | -18 mV each side; same as R1-R3 | FAIL on paper, precedent |
| Other 1.8 V balls | U2.15 | 1.62-1.98 V (H p35) | 1.746-1.854 V | 126 mV | PASS |
| PMIC input | U2.2/.17/.20 | 3.0-5.5 V, 7 V abs (X p9) | +5V, cut off at 5.52-5.89 V by OVLO | Up to 0.39 V above the recommended maximum, 1.1 V below abs max | PASS abs; transient above rec. |
| HDMI 5 V at connector | U8 -> U5.B2 | 4.8-5.3 V (HDMI) | +5V1 4.943-5.204 V, independent of the source | 143 mV at U8 for switch and copper | PASS at U8; copper to be checked on the layout |

### 1e. PMIC voltages at power-on
| Check | Netlist | Datasheet number (source) | Our value | Result |
|---|---|---|---|---|
| Default voltage of every output | U2.1,.4,.12,.15,.16 | X p18 Table 6-1 lists each one as "customization" | Not published; no public register dump found | **UNKNOWN** |
| DRAM survives any DCDC3 default | LP3.2 -> UD1 | 1.80 V abs max (D p10); DCDC3 can be set to 1.84 V (X) | Upper bound is 40 mV above abs max | **UNKNOWN**; the bound does not prove it safe |
| SoC DRAM pads survive any DCDC3 default | U1.L9-L13 | 2.16 V abs max (H p34) | 1.84 V | PASS, 0.32 V |
| Core rails at default | U1 VDD_CPU, VDD_SYS | Abs 1.3 / 1.1 V; rec 0.81-1.1 / 0.81-0.99 V (H p34-35) | Not published | **UNKNOWN** |
| Low DCDC3 default | - | SPL sets DCDC3 before DRAM init | Harmless | PASS |

Precedent: the same orderable part feeds LPDDR4 at 1.1 V (R1) and DDR3 at 1.5 V (R2, R3). That suggests a low default but does not prove it.

## 2. Sequencing and decoupling
### 2a. Sequencing
| Check | Netlist | Requirement (source) | Ours | Result |
|---|---|---|---|---|
| VCC_IO with VCC_PLL; VCC_DRAM not before VDD18_DRAM; VDD_SYS >= 8 ms after VCC_PLL | U2.12,.15,.4,.16 | H p55 | Order is fixed in PMIC OTP: 3 steps, 2-32 ms apart, not published (X p15-18) | **UNKNOWN** (precedent R1-R3) |
| RESET >= 8 ms after all rails | U2.13 -> RS1 -> U1.A16, CS3 1 nF | H p55 | PWROK stays low until outputs settle; the delay is not published | UNKNOWN |
| Automatic power-on at plug-in | U2.14, CP13, CP14 | X p15: OTP option | Same circuit as R1 | UNKNOWN |
| +3V3 follows VCC_IO | U3.1, R39 10k, R46 100k | EN high 1.5 V (B p4) | 3.0 V at EN; turns on near VCC_IO = 1.65 V | PASS, 1.5 V |
| +3V3 in the reset chain | U3 | - | Not monitored by PWROK | Note |
| AP6212 enables low at power-up | R15 -> UW1.12, RW21 -> UW1.34 | Low until >= 2 LPO cycles after 90 % supply (A p16-18) | 100k pull-downs | PASS |
| LPO start before Wi-Fi enable | Y3.4 | Up to 1 s, 3 s at temperature extremes (O p5) | Firmware must wait >= 1 s | Condition |
| PMIC IRQ pull-up | R42 | 4.7k (X p26) | 4.7k to VCC_IO; U1.F1 is a VCC_IO pin | PASS |

### 2b. Effective capacitance at bias
Typical values from S; no tolerance or temperature derating applied.

| Rail | Netlist | Requirement (source) | Nominal -> effective | Result |
|---|---|---|---|---|
| VDD_CPU 0.9-1.1 V | CP7, CP8, CS4 10 uF 0402, CS5 100 nF | >= 10 uF (X p26) | 30 -> 24.9 uF | PASS X. Below R2 (34.5 nominal) and R1 (about 117 nominal) |
| VDD_SYS 0.9 V | CP4, CP5, CS6, CS7 | >= 10 uF (X p26) | 30 -> 26 uF | PASS |
| +1V35 | CP10, CD1 10 uF; CD2-5, CP15 1 uF; CD6-13 100 nF | >= 10 uF (X p26) | 25.8 -> 19.7 uF | PASS |
| +1V8 | CP2 10 uF, CS12 1 uF, CS13 100 nF | >= 1 uF (X p26) | 11.1 -> 7.1 uF | PASS |
| VCC_IO 3.3 V | CP3 10 uF, CS14 1 uF | >= 1 uF (X p26) | 11 -> 4.1 uF | PASS X. **One 1 uF part serves five balls**; R2 fits 4 x 100 nF, R1 100 nF per domain |
| PMIC inputs | CP1, CP6, CP9 10 uF 0603 25 V | 4.7 uF (X p26) | 10 -> 4.72 uF each | PASS, zero margin |
| SY8089 input | C40 22 uF 0402, CU4 10 uF 0402 | 22 uF ceramic (B p7) | 32 -> **4.5 uF** | FAIL (22 uF 0402 is 2.1 uF at 5 V). CP26 150 uF tantalum is bulk only |
| SY8089 output | +3V3 capacitors | > 22 uF (B p7) | about 53 uF | PASS |
| VRA1, VRA2 | CS9, CS10 | R1 and R2 fit 470 nF | 100 nF | FAIL against references |
| DXLDO_OUT | CS8 | R1 and R2 fit 220 nF | 100 nF | FAIL against references |

## 3. USB-C
| Check | Netlist | Requirement (source) | Ours | Margin | Result |
|---|---|---|---|---|---|
| TYPEC1 sink, both orientations | TYPEC1.A5-RP1, TYPEC1.B5-RP2 | Separate 5.1k +/-10 % per CC (USB-C spec) | 5.1k 1 % each | 9 % | PASS |
| TYPEC1 VBUS capacitance | C5 ahead of U6.5 | <= 10 uF | 10 uF nominal, 4.7 effective | 0 nominal | PASS |
| eFuse enable | U6.1, RE1 374k | >= 350k when pulled to VBUS (E) | 374k | 24k | PASS |
| Overvoltage cut-off | U6.2, R47 374k / R48 100k | 1.2 V class threshold (E p9) | 5.52/5.69/5.89 V | 0.02 V above a 5.5 V source | PASS |
| Inrush | U6.7 open | Slew set by DVDT capacitor (E) | 12-28 V/ms typical into about 200 uF: reaches the 2.5 A limit | 3.3 nF gives about 0.11 A | FAIL (practice) |
| TYPEC2 role | U7.3, RP4 4.7k to +3V3 | PORT high = DFP, 4.7k (T p6) | 4.7k | - | PASS |
| TYPEC2 mode and enable | U7.5 open, U7.11 GND, U7.12 +3V3 | GPIO mode; EN_N low; 2.7-5 V (T p2-6) | 3.42 V | 0.7 V | PASS |
| VBUS only after attach | U7.9 -> Q2 -> U4.A1, R44 100k | ID pulls low on attach (T) | P-FET on, U4 on; off by default | - | PASS |
| TYPEC2 advertised current | U7 | 500 mA default (T p11) | U4 limit 0.764 A | +0.26 A | PASS |
| TYPEC2 data orientation | D+/D- A and B contacts tied | USB 2.0 rule | Tied | - | PASS |
| **U7 availability** | C132554 | 5 boards | JLC stock **4** | -1 before attrition | **FAIL** |
| CC ESD | ED3, ED4, ED13, ED14 PESD24VF1BL | Low capacitance | 0.45 pF max | - | PASS |
| VBUS surge | ED2 PESD24VF1BL | - | 1 A peak only; U6 input tolerates 28 V | Weak | PASS abs; upgrade advised |
| USB0/1 data ESD | USBLC6-2P6 | 3.5 pF max (U) | USB 2.0 only | - | PASS |
| TYPEC1 fed from +5V | U6 | Reverse blocking, <= 10 uA (E p10) | Blocked | - | PASS |
| TYPEC2 back into +5V1 | U4, then U8 (PFM, no reverse current) | <= 38 uA off; 44 mV trip when on (L p7) | Blocked | - | PASS |
| Header +5V fed from outside | DP40.2, DP40.4 -> U6.6 | U6 blocks OUT to IN "under all conditions" (SLVSFC9C 7.3.7), leakage 10.1 uA at most when off | Powers the board, TYPEC2, HDMI and J1. **No limit and no OVLO in this direction**. Does not reach the TYPEC1 plug | As on a Raspberry Pi | Allowed with 4.75-5.25 V, 3 A and TYPEC1 empty, see BRINGUP.md |

## 4. Clocks, reset, boot
| Check | Netlist | Requirement (source) | Ours | Margin | Result |
|---|---|---|---|---|---|
| **RESET level** | U1.A16, RS7.1 = +3V3_VCC_IO | VCC_PLL domain, 1.8 V (H pin table); VIH max VCC+0.3 = 2.1 V (H p36) | Pulled to **3.3 V** | **-1.2 V** | **FAIL** |
| **PMIC I2C level** | U1.C18/B18 (PL0/PL1), RP5.1, RP7.1 = +3V3_VCC_IO | as above | Pulled to **3.3 V** | **-1.2 V** | **FAIL** |
| Reference boards | - | R1, R2, R3 | All use 1.8 V for these nets | - | Confirms the fault |
| Boot straps | R38 PC3 up, R23 PC4 up, R19 PC5 down, R20 PC6 up | 10111 = SD then SPI NOR (HU p126) | Match | - | PASS |
| FEL | U1.B17, RS9 10k up, TP1 | Low at reset enters FEL (HU) | Pad only; needs a tool to ground it. VCC_IO domain, so the 3.3 V pull-up is right (H pin table) | - | PASS function, poor access |
| Debug UART access | U1.D16 -> R8 -> DP40.8; U1.D15 -> R9 -> DP40.10 | Brief, "Bring-up access" | On the 40-pin header | - | PASS |
| **Reset button and rail test points** | Only TP1 exists | Brief, "Bring-up access" | None | - | **FAIL** against the brief |
| 24 MHz load | XS1, CS1, CS2 18 pF | CL 12 pF | 9 + 2-5 stray = 11-14 pF | -1/+2 pF | PASS; measure |
| 24 MHz tolerance | XS1 | +/-20 ppm at 25 C (H p38) | +/-10 ppm | 10 ppm | PASS |
| 26 MHz load | YW1, CW20, CW21 22 pF | CL 16 pF | 11 + 2-5 = 13-16 pF | -3/0 pF | PASS; measure |
| **26 MHz tolerance** | YW1 X322526MQB4SI | +/-20 ppm total (C p15) | +/-10 initial +/-20 temperature = **+/-30 ppm** | **-10 ppm** | **FAIL** |
| LPO accuracy | Y3.4 | +/-30 ppm (A p15) | 3.4 + 1 + 3 + 3 = +/-10.4 ppm (O p5) | 19.6 ppm | PASS |
| LPO level | Y3.4, 10k/27k divider | 400-3300 mV pk-pk (A p15) | 2.04-2.13 V with RW22 | 1.2 V | PASS |
| LPO supply rise | Y3.2, RW22 10k, CW27 1 uF | 1-10 ms/V up to 1.6 V (O p6) | 2.3-6.2 ms/V (0.36 without RW22) | 1.3 ms/V | PASS |
| LPO duty | Y3 | 30-70 % (A p15) | 40-60 % (O) | 10 % | PASS |

## 5. SoC temperature at full load
Source assumed: 5 V / 3 A USB-C into TYPEC1. H616: 27.26 C/W junction-ambient, 15.4 junction-board, 13.47 junction-case (H p57). Limit 110 C recommended, 125 C absolute (H p34-35).
Model: SoC 2.5 W and 1.0 W elsewhere (both **assumed**), board-to-air 19 C/W (range 14-29, estimated). No measured power exists.

| Check | Ours | Limit | Margin | Result |
|---|---|---|---|---|
| Junction, 25 C air, no throttling | 130 C (112-165) | 110 C | -20 C | **FAIL** |
| Junction, 40 C air, no throttling | 145 C (128-180) | 110 C | -35 C | **FAIL** |
| DRAM, 25 / 40 C air | Board 92 / 106 C | 85 C at normal refresh, 95 C at 2x refresh (D) | -7 / -21 C to 85 C | FAIL |
| SoC power that holds the 70 C trip | 0.76 W at 25 C, 0.32 W at 40 C | 2.5 W assumed | - | Sustained load will throttle |
| SoC power that holds 110 C | 1.92 W at 25 C, 1.48 W at 40 C | 2.5 W assumed | - | - |
| Throttling configured | `cpu-supply` and the CPU OPP table are in the tau device tree; mainline has passive trips at 60/70 C and critical at 110 C | - | - | Present, untested |

What must be true: throttling works on the first article; a heatsink or lower CPU frequency cap is used for sustained load; DRAM refresh is doubled above 85 C; SoC power is measured.

## 6. Antenna and AP6212
Fitted: ANT1 Johanson 2450AT07A0100001T, 1.0 x 0.5 x 0.37 mm. Path: UW1.2 -> RF_LINE -> R10 0R -> ANT1.1/.4; ANT1.2/.3 GND.

| Layout requirement (testable) | Source | Base layout | Result |
|---|---|---|---|
| Copper-free area 5.0 x 3.0 mm on **every** layer | J p3 | Rule areas x 145.5-150.5, y 90-93 on F, B, In1-In4 | PASS |
| Area touches the board edge, mid-edge preferred | J p3 | Edge at y = 90 | PASS |
| Antenna centre 0.95 mm from the feed-side end, 4.0 mm to the far end | J p3 | Centre 146.45, 90.85 = 0.95 mm | PASS |
| GND pad centres 0.55 mm and feed pad centres 1.15 mm from the edge | J p3 | Centre at 0.85 mm | PASS |
| Pads 0.25 x 0.30 mm; GND pads tied to the edge ground strip; via fence around the clearance | J p3 | Not checked on the new layout | Layout check |
| 50 Ohm coplanar feed over unbroken ground | J p3 | 0.155 mm wide, about 20 mm long; must be recalculated for the final stackup | Layout check |
| Pi matching slots (shunt-series-shunt) at the antenna | J p3 | **Only series R10** | **FAIL** (recommendation) |
| Ground plane near 40 x 20 mm evaluation size | J p3 | Retune on the real board | Measure |
| Band | 2400-2480 MHz (J) | Channel 13 reaches 2483.5 MHz | FAIL by 3.5 MHz, channel 13 only |
| AP6212 land pattern: 0.9 mm pitch, 1.125 x 0.50 mm lands, three round 0.6 mm pads | A p14 | Compare footprint | Layout check |
| No parts within 1.5 mm of the module (1.0 mm minimum) | A p21-23 | - | Layout check |
| NC pins 5,8,29,30,32,35,37,38,47 left open | A | - | Layout check |
| AP6212 RF trace or keep-out rules | **Not published in A** | - | UNKNOWN; use the rows above |

ANT1 stock at JLC: 43.

## 7. HDMI
| Check | Netlist | Requirement (source) | Ours | Margin | Result |
|---|---|---|---|---|---|
| DDC level shift | Q4, Q5: gate +3V3_VCC_IO, source HSCL/HSDA, drain connector | Standard FET shifter | Correct orientation | - | PASS |
| DDC low-level current | RH2/RH4 2k to 5 V + RH13/RH14 2k to 3.3 V | 3 mA I2C minimum sink | 4.35 mA | **-1.35 mA** | FAIL |
| DDC connector pull-up | RH2, RH4 | 1.5-2.0k (HDMI) | 2k 1 % = 2.02k max | -20 Ohm | FAIL, marginal |
| Hot-plug detect | RH3 10k, RH15 18k -> U1 HHPD | No VIH or tolerance published | 3.21 V at 5 V in | R1, R2 drive it from 5 V through 1k | UNKNOWN, precedent |
| CEC | RH6 100R, RH7 27k, D17 | 27k with diode isolation | Same as R1, R2 | - | PASS, precedent |
| TMDS ESD | ED20-27 TPESD0P2RF | 0.5 pF: TI's HDMI 2.0 part (https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf) | 0.25 pF max (C970028) | 0.25 pF | PASS |
| 5 V current | U5, RH12 | 55 mA to 0.5 A (HDMI) | 0.225 A | +0.17 / -0.275 A | PASS |

### Linux support for H616 HDMI
| Tree | HDMI on H616 | Evidence |
|---|---|---|
| Mainline v7.4.0 | **No** | `sun50i-h616.dtsi` has no display-engine, TCON or HDMI nodes; `sun8i_hdmi_phy.c` has no H616 entry |
| Armbian (commit 2209253d8ec3) | **Yes** | `patch/kernel/archive/sunxi-7.3/patches.drm/` 0040, 0043, 0044, 0046, 0047 (enables OPi Zero 2/3 and Chameleon); also 6.18 and 6.12. https://github.com/armbian/build |
| LibreELEC (commit b6fa79282f44) | **Yes**, with audio | `projects/Allwinner/patches/linux/` 0209, 0211-0213, 0700, 0701, 0704, 0705, 0726. https://github.com/LibreELEC/LibreELEC.tv |
| Upstream progress | Partly posted | DE33 v2, May 2026: https://lkml.iu.edu/2605.1/02532.html. PHY and TCON are to follow: https://lkml.iu.edu/2510.3/12482.html |

These patches were read, not built or run for tau. HDMI output in U-Boot was not checked.
