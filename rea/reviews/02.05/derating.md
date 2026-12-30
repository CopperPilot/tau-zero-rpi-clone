# 02.05 Derating

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.

**One part fails: CP26.** Everything else is inside its rating. Written with `python tools/rescope/derating.py`; `tools/test_derating_6l.py` runs the same.

## CP26, the only tantalum, polymer or electrolytic part

| | On this branch and on h13 | Branch fab/cp26-polymer, for h14 |
|---|---|---|
| Part | T490B157M010ATE500, C696794, 150 uF, printed 10 V | T520B107M010ATE070, C600583, 100 uF, 10 V |
| The maker recommends, at most | **5.0 V up to 40 C** by table and chart. Up to 85 C the table says 2.5 V, the chart 5.0 V | 9.0 V up to 105 C, chart |
| Rated up to 40 C | 10 V | 10 V |
| Rated from 40 to 85 C | **the sheet contradicts itself.** Table: 5.0 V. Chart beside it: a line from 10 V at 40 C to 5 V at 85 C, about 8.3 V at 55 C and 5.36 V at about 82 C | 10 V up to 105 C, table and rating agree |
| +5V, highest in use | 5.36 V | 5.36 V |
| +5V when U6 cuts off late (fault) | 5.89 V | 5.89 V |
| Result | **FAIL, open until the branch is merged** | inside, 54 and 59 % of the rating |
| Source | KEMET T2004_T490, 2026-10-26, p6 and p7 | KEMET T2076_T52X-530, 2026-12-03, p7, p24 and p32 |

**What is certain on the T490:** 5.36 V are over the recommended 5.0 V at every temperature, in table and chart. Whether they are also over its rating depends on the reading: by the table above 40 C, by the chart above about 82 C. The table below uses 5.0 V as the limit of CP26.

Surge: U6 raises +5V at about 0.6 V/ms, so CP26 is charged with at most 0.38 A in all (STARTUP.md). The T520 allows 13 V as a surge up to 105 C (p36); that is not used.

## How to read the tables

- **Highest V:** TABLES.md 1d. A node without a figure of its own takes the highest supply that can reach it.
- **Left:** capacitance at that voltage by the makers' typical curves, then the worst case: tolerance 0.8 x temperature 0.85 x ageing 0.95. The curves end at 5.0 V, so parts on +5V and +5V1 have a little less than printed. Where Murata has no curve, that of a Samsung part of the same value and size stands in. "-": no curve; those parts are timing, filter or RF parts, C0G or lightly loaded.
- **Resistor power:** the highest voltage of its two nets across it for good. That is an upper bound.
- **Result** judges voltage and power only. Whether the capacitance left is enough: TABLES.md 2b and 9.

## Other points the item asks for

| Point | State |
|---|---|
| Resistor pulses | No resistor carries a pulse above its continuous rating. RS1 is the most loaded, 34 mW as a bound of 50 mW; it discharges CS3 when SW1 is pressed |
| Inductors, saturation and DCR | TABLES.md 1b. Isat: LP1 to LP3 4.8 A, L2 3.7 A, L3 5.5 A, LW1 0.95 A |
| Both footprints of C106224 | Closed: one footprint is left, on nine places: R15, R32, R44, R46, R48, R49, RC1, RC3, RW21 |
| Capacitance of the ESD parts | TABLES.md 3, 7 and 9 |
| BOM against the schematic | `tools/test_fitted_parts_6l.py`; stock and codes in rea/evidence/sourcing.md |

## Tables

102 capacitors, 69 resistors.

| Capacitors | Code, MPN | Value | Net | Highest V | Rated V | Use | Type, tolerance | Left, typical / worst, uF | Result |
|---|---|---|---|---|---|---|---|---|---|
| CP26 | C696794 T490B157M010ATE500 | 150uF | +5V | 5.36 | 5 | 107% | tantalum, MnO2, +/-20 % | - | **FAIL** |
| C11 C16 C17 CC1 | C15525 CL05A106MQ5NUNC | 10uF | +3V3 | 3.40 | 6.3 | 54% | X5R, +/-20 % | 2.54 / 1.6 | PASS |
| C41 C43 CW25 | C59461 CL10A226MQ8NRNC | 22uF | +3V3 | 3.40 | 6.3 | 54% | X5R, +/-20 % | 6.74 / 4.4 | PASS |
| CP11 | C335103 GRM035R60J475ME15D | 4.7uF | Net-(U2-RTCLDO) | 3.40 | 6.3 | 54% | X5R, +/-20 % | 0.553 / 0.36 | PASS |
| C4 | C335103 GRM035R60J475ME15D | 4.7uF | +3V3 | 3.40 | 6.3 | 54% | X5R, +/-20 % | 0.553 / 0.36 | PASS |
| CP3 | C15525 CL05A106MQ5NUNC | 10uF | +3V3_VCC_IO | 3.40 | 6.3 | 54% | X5R, +/-20 % | 2.54 / 1.6 | PASS |
| C59 | C315248 CL05A106MP5NUNC | 10uF | +5V | 5.36 | 10 | 54% | X5R, +/-20 % | 1.65 / 1.1 (at 5.0 V) | PASS |
| C40 C45 C48 CP1 CP6 CP9 | C86295 CL10A226MP8NUNE | 22uF | +5V | 5.36 | 10 | 54% | X5R, +/-20 % | 4.92 / 3.2 (at 5.0 V) | PASS |
| CP12 | C170153 CL03A105MP3NSNC | 1uF | Net-(U2-VREF) | 5.36 | 10 | 54% | X5R, +/-20 % | 0.179 / 0.12 (at 5.0 V) | PASS |
| C50 CC7 CU4 | C315248 CL05A106MP5NUNC | 10uF | +5V1 | 5.20 | 10 | 52% | X5R, +/-20 % | 1.65 / 1.1 (at 5.0 V) | PASS |
| C46 C47 C49 | C86295 CL10A226MP8NUNE | 22uF | +5V1 | 5.20 | 10 | 52% | X5R, +/-20 % | 4.92 / 3.2 (at 5.0 V) | PASS |
| CH2 | C315248 CL05A106MP5NUNC | 10uF | HDMI_5V | 5.20 | 10 | 52% | X5R, +/-20 % | 1.65 / 1.1 (at 5.0 V) | PASS |
| CW23 | C86295 CL10A226MP8NUNE | 22uF | +3V3 | 3.40 | 10 | 34% | X5R, +/-20 % | 7.29 / 4.7 | PASS |
| CW27 | C170153 CL03A105MP3NSNC | 1uF | WL_LPO_VCC | 3.40 | 10 | 34% | X5R, +/-20 % | 0.275 / 0.18 | PASS |
| CS14 CS19 | C170153 CL03A105MP3NSNC | 1uF | +3V3_VCC_IO | 3.40 | 10 | 34% | X5R, +/-20 % | 0.275 / 0.18 | PASS |
| C55 | C6204143 GRM035R61C225ME01D | 2.2uF | +5V | 5.36 | 16 | 34% | X5R, +/-20 % | 0.281 / 0.18 (at 5.0 V) | PASS |
| CP14 | C85923 GRM033C71C104KE14D | 100nF | PWRON | 5.36 | 16 | 34% | X7S, +/-10 % | 0.0363 / 0.023 (at 5.0 V) | PASS |
| CP27 | C85923 GRM033C71C104KE14D | 100nF | USB1_VBUS | 5.20 | 16 | 33% | X7S, +/-10 % | 0.0363 / 0.023 (at 5.0 V) | PASS |
| C3 C52 | C6204143 GRM035R61C225ME01D | 2.2uF | ACC_5V | 5.20 | 16 | 33% | X5R, +/-20 % | 0.281 / 0.18 (at 5.0 V) | PASS |
| C51 CC4 | C85923 GRM033C71C104KE14D | 100nF | ACC_5V | 5.20 | 16 | 33% | X7S, +/-10 % | 0.0363 / 0.023 (at 5.0 V) | PASS |
| CC8 | C85923 GRM033C71C104KE14D | 100nF | HDMI_5V | 5.20 | 16 | 33% | X7S, +/-10 % | 0.0363 / 0.023 (at 5.0 V) | PASS |
| CH1 | C85923 GRM033C71C104KE14D | 100nF | HDMI_HPD | 5.20 | 16 | 33% | X7S, +/-10 % | 0.0363 / 0.023 (at 5.0 V) | PASS |
| CP2 | C15525 CL05A106MQ5NUNC | 10uF | +1V8 | 1.85 | 6.3 | 29% | X5R, +/-20 % | 4.33 / 2.8 | PASS |
| CS8 | C76932 GRM033R60J224ME15D | 220nF | Net-(U1C-DXLDO_OUT) | 1.85 | 6.3 | 29% | X5R, +/-20 % | - | PASS |
| CS12 | C335103 GRM035R60J475ME15D | 4.7uF | +1V8 | 1.85 | 6.3 | 29% | X5R, +/-20 % | 1.13 / 0.73 | PASS |
| C56 C57 | C335103 GRM035R60J475ME15D | 4.7uF | +1V8_AVCC | 1.82 | 6.3 | 29% | X5R, +/-20 % | 1.15 / 0.74 | PASS |
| CS9 | C326573 CC0201KRX5R5BB474 | 470nF | Net-(U1C-VRA1) | 1.82 | 6.3 | 29% | X5R, +/-10 % | - | PASS |
| CS10 | C326573 CC0201KRX5R5BB474 | 470nF | Net-(U1C-VRA2) | 1.82 | 6.3 | 29% | X5R, +/-10 % | - | PASS |
| CD1 CP10 CS21 | C15525 CL05A106MQ5NUNC | 10uF | +1V35_VCC_DRAM | 1.40 | 6.3 | 22% | X5R, +/-20 % | 5.14 / 3.3 | PASS |
| C5 | C96446 CL10A106MA8NRNC | 10uF | TYPEC1_VBUS | 5.50 | 25 | 22% | X5R, +/-20 % | 3.56 / 2.3 (at 5.0 V) | PASS |
| C44 | C96446 CL10A106MA8NRNC | 10uF | +5V | 5.36 | 25 | 21% | X5R, +/-20 % | 3.56 / 2.3 (at 5.0 V) | PASS |
| CP13 | C272854 CC0201KRX7R8BB102 | 1nF | PWRON | 5.36 | 25 | 21% | X7R, +/-10 % | - | PASS |
| C12 C42 CC5 CC6 CS15 CU7 CW24 CW26 | C85923 GRM033C71C104KE14D | 100nF | +3V3 | 3.40 | 16 | 21% | X7S, +/-10 % | 0.0494 / 0.032 | PASS |
| CS16 CS17 CS18 | C85923 GRM033C71C104KE14D | 100nF | +3V3_VCC_IO | 3.40 | 16 | 21% | X7S, +/-10 % | 0.0494 / 0.032 | PASS |
| CC2 | C85923 GRM033C71C104KE14D | 100nF | SDC0_DET_N | 3.40 | 16 | 21% | X7S, +/-10 % | 0.0494 / 0.032 | PASS |
| CS3 | C190183 CC0201KRX5R6BB104 | 100nF | Net-(U1C-~{RESET}) | 1.85 | 10 | 19% | X5R, +/-10 % | - | PASS |
| CS11 | C170153 CL03A105MP3NSNC | 1uF | Net-(U1C-AC_VRA1) | 1.82 | 10 | 18% | X5R, +/-20 % | 0.48 / 0.31 | PASS |
| CP7 CP8 CS4 | C15525 CL05A106MQ5NUNC | 10uF | +0V9_VDD_CPU | 1.10 | 6.3 | 17% | X5R, +/-20 % | 5.71 / 3.7 | PASS |
| C53 | C59461 CL10A226MQ8NRNC | 22uF | +0V9_VDD_CPU | 1.10 | 6.3 | 17% | X5R, +/-20 % | 13.6 / 8.8 | PASS |
| CP4 CP5 CS6 | C15525 CL05A106MQ5NUNC | 10uF | +0V9_VDD_SYS | 0.99 | 6.3 | 16% | X5R, +/-20 % | 5.92 / 3.8 | PASS |
| C54 | C140782 GRM188R60J476ME15D | 47uF | +0V9_VDD_SYS | 0.99 | 6.3 | 16% | X5R, +/-20 % | 9.17 / 5.9 | PASS |
| CW22 | C368809 CL05A475KP5NRNC | 4.7uF | WL_BUCK_OUT | 1.50 | 10 | 15% | X5R, +/-10 % | 2.1 / 1.4 | PASS |
| CD2 CD3 CD4 CD5 CP15 | C170153 CL03A105MP3NSNC | 1uF | +1V35_VCC_DRAM | 1.40 | 10 | 14% | X5R, +/-20 % | 0.56 / 0.36 | PASS |
| CS13 | C85923 GRM033C71C104KE14D | 100nF | +1V8 | 1.85 | 16 | 12% | X7S, +/-10 % | 0.0658 / 0.042 | PASS |
| C58 | C307331 CL05B104KB54PNC | 100nF | TYPEC1_VBUS | 5.50 | 50 | 11% | X7R, +/-10 % | - | PASS |
| CE1 | C285110 0201B332K500NT | 3.3nF | EF_DVDT | 5.50 | 50 | 11% | X7R, +/-10 % | - | PASS |
| CS7 | C170153 CL03A105MP3NSNC | 1uF | +0V9_VDD_SYS | 0.99 | 10 | 10% | X5R, +/-20 % | 0.641 / 0.41 | PASS |
| CD10 CD11 CD12 CD13 CD6 CD7 CD8 CD9 | C85923 GRM033C71C104KE14D | 100nF | +1V35_VCC_DRAM | 1.40 | 16 | 9% | X7S, +/-10 % | 0.0704 / 0.045 | PASS |
| CS20 | C272854 CC0201KRX7R8BB102 | 1nF | LRADC | 1.82 | 25 | 7% | X7R, +/-10 % | - | PASS |
| CS5 | C85923 GRM033C71C104KE14D | 100nF | +0V9_VDD_CPU | 1.10 | 16 | 7% | X7S, +/-10 % | 0.0732 / 0.047 | PASS |
| CW20 | C541209 CC0201JRNPO9BN240 | 24pF | WL_XTAL_IN | 3.40 | 50 | 7% | NP0, +/-5 % | - | PASS |
| CW21 | C541209 CC0201JRNPO9BN240 | 24pF | WL_XTAL_X2 | 3.40 | 50 | 7% | NP0, +/-5 % | - | PASS |
| R10 | C541189 CC0201CRNPO9BN5R1 | 5.1pF | ANT_FEED / RF_LINE | 3.40 | 50 | 7% | NP0, +/-0.25 pF | - | PASS |
| CD14 CD15 | C85923 GRM033C71C104KE14D | 100nF | DDR_VREF | 0.70 | 16 | 4% | X7S, +/-10 % | 0.0758 / 0.049 | PASS |
| CS1 | C62164 0201CG180J500NT | 18pF | DXOUT | 1.85 | 50 | 4% | C0G, +/-5 % | - | PASS |
| CS2 | C62164 0201CG180J500NT | 18pF | DXIN | 1.85 | 50 | 4% | C0G, +/-5 % | - | PASS |
| CD16 | C85901 GRM0335C1H2R2CA01D | 2.2pF | DDR_CK_N / DDR_CK_P | 1.40 | 50 | 3% | C0G, +/-0.25 pF | - | PASS |

| Resistor | Code | Value | Highest V | Power, mW | Rated mW at 70 C | Allowed up to, C | Note | Result |
|---|---|---|---|---|---|---|---|---|
| RS1 | C77623 | 100R | 1.85 | 34.37 | 50 | 87 |  | PASS |
| R8 | C295802 | 470R | 3.40 | 24.58 | 50 | 98 |  | PASS |
| R9 | C295802 | 470R | 3.40 | 24.58 | 50 | 98 |  | PASS |
| RE2 | C851667 | 1.27k | 5.50 | 23.82 | 50 | 99 |  | PASS |
| RP6 | C57784 | 510R | 3.40 | 22.68 | 50 | 100 |  | PASS |
| RD4 | C77623 | 100R | 1.40 | 19.63 | 50 | 103 |  | PASS |
| R45 | C155737 | 1.5k | 5.20 | 18.05 | 50 | 105 |  | PASS |
| R54 | C155737 | 1.5k | 5.20 | 18.05 | 50 | 105 |  | PASS |
| RH2 | C295785 | 1.8k | 5.20 | 15.05 | 50 | 108 |  | PASS |
| RH4 | C295785 | 1.8k | 5.20 | 15.05 | 50 | 108 |  | PASS |
| R33 | C295794 | 33R | 3.40 | 12.00 | 50 | 112 | charging of 20 pF at 50 MHz, C V2 f, all of it counted here | PASS |
| RS4 | C106226 | 10R | 3.40 | 12.00 | 50 | 112 | charging of 20 pF at 50 MHz, C V2 f, all of it counted here | PASS |
| RD5 | C155745 | 240R | 1.40 | 8.18 | 50 | 116 |  | PASS |
| RD1 | C155745 | 240R | 1.40 | 8.18 | 50 | 116 |  | PASS |
| RP1 | C274341 | 5.1k | 5.50 | 5.93 | 50 | 118 |  | PASS |
| RP2 | C274341 | 5.1k | 5.50 | 5.93 | 50 | 118 |  | PASS |
| R7 | C327392 | 2k | 3.40 | 5.78 | 50 | 119 |  | PASS |
| RH12 | C138135 | 4.7k | 5.20 | 5.76 | 50 | 119 |  | PASS |
| R53 | C106225 | 10k | 5.36 | 2.87 | 50 | 122 |  | PASS |
| R51 | C852211 | 10k | 5.20 | 2.71 | 50 | 122 |  | PASS |
| RH3 | C106225 | 10k | 5.20 | 2.71 | 50 | 122 |  | PASS |
| RP4 | C138135 | 4.7k | 3.40 | 2.46 | 50 | 122 |  | PASS |
| R42 | C138135 | 4.7k | 3.40 | 2.46 | 50 | 122 |  | PASS |
| R4 | C274341 | 5.1k | 3.40 | 2.27 | 50 | 123 |  | PASS |
| R55 | C155737 | 1.5k | 1.82 | 2.20 | 50 | 123 |  | PASS |
| RD2 | C138165 | 1k | 1.40 | 1.96 | 50 | 123 |  | PASS |
| RP5 | C142018 | 2.2k | 1.85 | 1.56 | 50 | 123 |  | PASS |
| RP7 | C142018 | 2.2k | 1.85 | 1.56 | 50 | 123 |  | PASS |
| R41 | C852211 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R20 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R23 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R38 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RC4 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RC5 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R5 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R6 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RW9 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RW22 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R39 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R19 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RS9 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RH13 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| RH14 | C106225 | 10k | 3.40 | 1.16 | 50 | 124 |  | PASS |
| R52 | C273283 | 27k | 5.36 | 1.06 | 50 | 124 |  | PASS |
| RW20 | C100162 | 22R | 3.40 | 1.00 | 50 | 124 | in series with the 26 MHz crystal; power assumed | PASS |
| RH15 | C295780 | 18k | 3.40 | 0.64 | 50 | 124 |  | PASS |
| RD3 | C138165 | 1k | 0.70 | 0.49 | 50 | 124 |  | PASS |
| RW10 | C273283 | 27k | 3.40 | 0.43 | 50 | 125 |  | PASS |
| RH7 | C273283 | 27k | 3.40 | 0.43 | 50 | 125 |  | PASS |
| R56 | C106225 | 10k | 1.85 | 0.34 | 50 | 125 |  | PASS |
| RS7 | C106225 | 10k | 1.85 | 0.34 | 50 | 125 |  | PASS |
| R48 | C106224 | 100k | 5.50 | 0.30 | 50 | 125 |  | PASS |
| R50 | C852949 | 90.9k | 5.20 | 0.30 | 62.5 | 155 |  | PASS |
| R49 | C106224 | 100k | 5.20 | 0.27 | 50 | 125 |  | PASS |
| R40 | C852795 | 45.3k | 3.40 | 0.26 | 62.5 | 155 |  | PASS |
| RD6 | C106225 | 10k | 1.40 | 0.20 | 50 | 125 |  | PASS |
| R44 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| RC1 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| R46 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| RC3 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| R15 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| R32 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| RW21 | C106224 | 100k | 3.40 | 0.12 | 50 | 125 |  | PASS |
| RH6 | C77623 | 100R | 3.40 | 0.10 | 50 | 125 | CEC is open drain, 27 kOhm pull-ups at both ends: at most 0.26 mA | PASS |
| R47 | C327390 | 374k | 5.50 | 0.08 | 50 | 125 |  | PASS |
| RE1 | C327390 | 374k | 5.50 | 0.08 | 50 | 125 |  | PASS |
| RP3 | C138163 | 200k | 3.40 | 0.06 | 50 | 125 |  | PASS |
| RS8 | C274346 | 150k | 1.85 | 0.02 | 50 | 125 |  | PASS |
| RS3 | C295786 | 1M | 1.85 | 0.00 | 50 | 125 |  | PASS |
