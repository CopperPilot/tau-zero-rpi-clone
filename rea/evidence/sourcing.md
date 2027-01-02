# Sourcing: stock of every code for five boards

**DRAFT, NOT SIGNED.** Author: the JLCPCB agent. Lines marked **h13** are filled at the freeze, on the final BOM and on the day of the quote. Stock moves by the hour: the figures below are a snapshot, not a reservation.

## Method

- **BOM:** the schematic of fab/cap-values f3ce24a, 84 codes, 231 parts per board. It has the new values of CS12, CS19, C56 and C57. CW28 is not fitted.
- **Need:** 5 boards. **Plan:** the need or the placement floor in JLCPCB's catalogue, whichever is larger, plus its loss allowance for the code (`lcsc.assembly_plan`). This is our planning figure. Only JLCPCB's BOM page gives the billed quantity.
- **JLC and LCSC:** `python -m rea_hardware gates --only sourcing.bom`, which reads JLCPCB's assembly stock and LCSC's shop stock separately. Run on 30 Dec 2026, 09:03 to 09:04 IST.
- **Orderable:** a second reading, from the public part page of each code, 08:07 to 08:27 IST. JLCPCB shows there how many can be bought now, often fewer than the stock. A page that cannot be read counts as failed, never as zero. All 87 pages were read: the 84 codes and three alternates.
- Nothing was reserved, pre-ordered or put in the cart.

## Result

- **One code was missing on that BOM: C114218, TF1, the microSD socket.** 0 at JLCPCB and 0 at LCSC, 5 needed. The gate `sourcing.bom` failed for this alone. TF1 is now C49260564; the gate has not been run on the changed BOM.
- The other 83 codes covered the plan in all three columns.
- **Thinnest:** C970028 (ED20 to ED27), 137 orderable for a plan of 44; C50311081 (ANT1), 40 for 5, on 1 Jan 2027 0 at 08:55 and 30 at 09:38. Read both again right before the order.
- 79 of the codes are extended parts, each with a feeder fee.

## TF1

| Code | Part | JLC stock | Orderable | Time |
|---|---|---|---|---|
| C114218 | DM3AT-SF-PEJM5, the part until 30 Dec | 0 | 0 | 08:23 |
| C597971 | DM3AT-SF-PEJM5(40), branch fab/tf1-40 | 0 | 0 | 08:27 |
| C49260564 | DM3AT-SF-PEJM5(21) | 2373 | 2369 | 08:26 |
| C49260564 | DM3AT-SF-PEJM5(21), **on the BOM** | 2297 | 2293 | 16:24 |
| C114218 | DM3AT-SF-PEJM5 | 0 | not read | 16:24 |

C114218 had shown 5 listed and 0 orderable at 06:29 the same day. **C49260564 is chosen (30 Dec) because it is the only one of the three that can be bought, and it stays even if C114218 returns.** All stock is read again on the final BOM. Open with it: JLCPCB's library had no footprint for it, so its placement angle is an inference ([assembly.md](assembly.md)), and its plating may differ.

- **h13** TF1 that was chosen, by whom, and why: ____________

## Replaced parts

- ANT1 is C50311081 (Abracon) because C17531353 (Johanson) has no stock: 0 again at 08:27. It needs another matching network, R10 5.1 pF and CW29 2.2 nH. The values are calculated; the first board has to be tuned. If C50311081 has no stock on the day of the order, the fallback is C43716014, the automotive grade of the same antenna: it fits, but its angle has not been seen, so it needs a new package, its checks and a review ([CHANGES.md](../../docs/fab/electrical/CHANGES.md#ant1-stays-c50311081-with-a-written-fallback-1-jan-2027-branch-fabant1-fallback)).
- DP40 is C50980 on the BOM. The search for a narrower header is in [assembly.md](assembly.md).

## To fill in at the freeze

- **h13** Commit and BOM: ____________
- **h13** Gate `sourcing.bom`, date and hour, result: ____________
- **h13** Codes short of the plan, with the decision for each: ____________
- **h13** JLCPCB's BOM page: every code matched, billed quantities, price: ____________

## Stock of 30 Dec 2026

| Parts | Code | Model | Need | Plan | JLC | Orderable | LCSC |
|---|---|---|---|---|---|---|---|
| ANT1 | C50311081 | AANI-CH-0070-T | 5 | 5 | 43 | 40 | 36 |
| C3, C52, C55 | C6204143 | GRM035R61C225ME01D | 15 | 17 | 19082 | 16597 | 14135 |
| C4, C56, C57, CP11, CS12 | C335103 | GRM035R60J475ME15D | 25 | 35 | 308705 | 245679 | 199950 |
| C5, C44 | C96446 | CL10A106MA8NRNC | 10 | 28 | 6057210 | 4866309 | 1149360 |
| C11, C16, C17, CC1, CD1, CP2, CP3, CP4, CP5, CP7, CP8, CP10, CS4, CS6, CS21 | C15525 | CL05A106MQ5NUNC | 75 | 85 | 5636140 | 4409862 | 927900 |
| C12, C42, C51, CC2, CC4, CC5, CC6, CC8, CD6, CD7, CD8, CD9, CD10, CD11, CD12, CD13, CD14, CD15, CH1, CP14, CP27, CS5, CS13, CS15, CS16, CS17, CS18, CU7, CW24, CW26 | C85923 | GRM033C71C104KE14D | 150 | 160 | 1339988 | 1291475 | 1250850 |
| C40, C45, C46, C47, C48, C49, CP1, CP6, CP9, CW23 | C86295 | CL10A226MP8NUNE | 50 | 56 | 455792 | 245705 | 96520 |
| C41, C43, C53, CW25 | C59461 | CL10A226MQ8NRNC | 20 | 30 | 3981297 | 3215613 | 1016340 |
| C50, C59, CC7, CH2, CU4 | C315248 | CL05A106MP5NUNC | 25 | 37 | 290254 | 192171 | 190980 |
| C54 | C140782 | GRM188R60J476ME15D | 5 | 9 | 207813 | 140789 | 88760 |
| C58 | C307331 | CL05B104KB54PNC | 5 | 32 | 24244136 | 19183629 | 4621200 |
| CD2, CD3, CD4, CD5, CP12, CP15, CS7, CS11, CS14, CS19, CW27 | C170153 | CL03A105MP3NSNC | 55 | 75 | 412617 | 384053 | 358800 |
| CD16 | C85901 | GRM0335C1H2R2CA01D | 5 | 30 | 18146 | 18119 | 18100 |
| CE1 | C285110 | 0201B332K500NT | 5 | 30 | 24724 | 24442 | 24600 |
| CP13, CS20, CE2 (draft, 2 Jan) | C272854 | CC0201KRX7R8BB102 | 15 | 30 | 154980 | 151665 | 148600 |
| CP26 | C600583 (h14; read 30 Dec, h13 has C696794) | T520B107M010ATE070 | 5 | 5 | 14630 | not read | not read |
| CS1, CS2 | C62164 | 0201CG180J500NT | 10 | 30 | 1202197 | 1105117 | 1010100 |
| CS3 | C190183 | CC0201KRX5R6BB104 | 5 | 32 | 1902505 | 1655341 | 1412700 |
| CS8 | C76932 | GRM033R60J224ME15D | 5 | 30 | 196270 | 192534 | 188700 |
| CS9, CS10 | C326573 | CC0201KRX5R5BB474 | 10 | 30 | 45064 | 44847 | 45000 |
| CW20, CW21 | C541209 | CC0201JRNPO9BN240 | 10 | 30 | 7242 | 7221 | 7200 |
| CW22 | C368809 | CL05A475KP5NRNC | 5 | 34 | 1253424 | 1036033 | 826100 |
| CW29 | C1329438 | LQP03HQ2N2B02D | 5 | 9 | 46362 | 44162 | 41980 |
| D1 | C130719 | NCD0402R1 | 5 | 15 | 256940 | 240039 | 245380 |
| D2 | C130723 | NCD0402G1 | 5 | 13 | 443614 | 431390 | 423480 |
| D17 | C22624 | B5819WS | 5 | 28 | 297728 | 290327 | 292340 |
| DP40 | C50980 | 2.54mm 2*20PStraight Pin Header | 5 | 5 | 1041 | 860 | 690 |
| ED2, ED3, ED4, ED13, ED14 | C2443373 | PESD24VF1BLYL | 25 | 33 | 455388 | 455310 | 455380 |
| ED7, ED9, ED10, ED15, ED17 | C907837 | RCLAMP0524P | 25 | 31 | 323727 | 318773 | 318460 |
| ED8, ED16 | C2905641 | AZ5825-01F | 10 | 14 | 11676 | 11061 | 10600 |
| ED11, ED12, ED28, ED29 | C461221 | PESD5V0R1BSFYL | 20 | 28 | 436393 | 436127 | not read |
| ED30 | C436349 | TPD1E05U06DPYR | 5 | not read | 162925 | 159613 | not read |
| ED20, ED21, ED22, ED23, ED24, ED25, ED26, ED27 | C970028 | TPESD0P2RF-02LS | 40 | 44 | 138 | 137 | 130 |
| HDMI1 | C2682170 | A71-05H4-111N1 | 5 | 5 | 7585 | 7405 | 7231 |
| J1 | C5362158 | 05A20L24P | 5 | 5 | 3202 | 3147 | 3200 |
| L2 | C24383011 | AOTA-B252010S1R5MT | 5 | 7 | 856 | 851 | 855 |
| L3 | C668312 | DFE201612E-R47M=P2 | 5 | 7 | 16773 | 16595 | 16575 |
| LP1, LP2, LP3 | C5122469 | CMLO252010T1R0MTT | 15 | 19 | 1840 | 1840 | 1840 |
| LW1 | C2849424 | PNLS252010-4R7M 4.7UH | 5 | 9 | 1957 | 1957 | 1950 |
| Q2 | C15127 | AO3401A | 5 | 9 | 1413881 | 1278951 | 908130 |
| Q4, Q5 | C113315 | 2SK3018T106 | 10 | 14 | 54466 | 48164 | 42160 |
| R4, RP1, RP2 | C274341 | RC0201FR-075K1L | 15 | 40 | 93539 | 66461 | 39900 |
| R5, R6, R19, R20, R23, R38, R39, R53, R56, RC4, RC5, RD6, RH3, RH13, RH14, RS7, RS9, RW9, RW22 | C106225 | RC0201FR-0710KL | 95 | 107 | 2594699 | 2120745 | 1659600 |
| R7 | C327392 | RC0201FR-072KL | 5 | 32 | 298930 | 224752 | 151000 |
| R8, R9 | C295802 | RC0201FR-07470RL | 10 | 30 | 179399 | 140119 | 101500 |
| R10 | C541189 | CC0201CRNPO9BN5R1 | 5 | 30 | 12359 | 12315 | 12300 |
| R15, R32, R44, R46, R48, R49, RC1, RC3, RW21 | C106224 | RC0201FR-07100KL | 45 | 57 | 772162 | 600647 | 435500 |
| R33 | C295794 | RC0201FR-0733RL | 5 | 32 | 373198 | 346303 | 320100 |
| R40 | C852795 | RT0402BRD0745K3L | 5 | 28 | 10230 | 10129 | 10220 |
| R41, R51 | C852211 | RT0201BRD0710KL | 10 | 14 | 31240 | 25089 | 19850 |
| R42, RH12, RP4 | C138135 | RC0201FR-074K7L | 15 | 32 | 3975414 | 3813412 | 3659200 |
| R45, R54, R55 | C155737 | RC0201FR-071K5L | 15 | 30 | 350364 | 305513 | 260700 |
| R47, RE1 | C327390 | RC0201FR-07374KL | 10 | 30 | 7271 | 7270 | 7200 |
| R50 | C852949 | RT0402BRD0790K9L | 5 | 28 | 2549 | 1822 | 2550 |
| R52, RH7, RW10 | C273283 | RC0201FR-0727KL | 15 | 30 | 60564 | 60389 | 60500 |
| RD1, RD5 | C155745 | RC0201FR-07240RL | 10 | 30 | 266796 | 251843 | 240000 |
| RD2, RD3 | C138165 | RC0201FR-071KL | 10 | 32 | 1338811 | 947039 | 558600 |
| RD4, RH6, RS1 | C77623 | RC0201FR-07100RL | 15 | 32 | 1193191 | 995197 | 825200 |
| RE2 | C851667 | RC0201DR-071K27L | 5 | 30 | 3929 | 3907 | 3900 |
| RH2, RH4 | C295785 | RC0201FR-071K8L | 10 | 30 | 5730 | 5514 | 5700 |
| RH15 | C295780 | RC0201FR-0718KL | 5 | 30 | 29724 | 29670 | 29700 |
| RP3 | C138163 | RC0201FR-07200KL | 5 | 30 | 551363 | 525633 | 501500 |
| RP5, RP7 | C142018 | RC0201FR-072K2L | 10 | 30 | 888373 | 847109 | 807600 |
| RP6 | C57784 | RC0201FR-07510RL | 5 | 30 | 452313 | 445081 | 438300 |
| RS3 | C295786 | RC0201FR-071ML | 5 | 34 | 1807831 | 1748936 | 1709100 |
| RS4 | C106226 | RC0201FR-0710RL | 5 | 34 | 171452 | 102024 | 34100 |
| RS8 | C274346 | RC0201FR-07150KL | 5 | 30 | 42574 | 37365 | 32300 |
| RW20 | C100162 | CR0201JH0220G | 5 | 30 | 807 | 794 | 800 |
| SW1, SW2 | C231329 | B3U-1000P | 10 | 12 | 4415 | 2989 | 4670 |
| TF1, until 30 Dec | C114218 | DM3AT-SF-PEJM5 | 5 | 7 | 0 | 0 | 0 |
| TYPEC1, TYPEC2 | C165948 | TYPE-C-31-M-12 | 10 | 10 | 159717 | 142469 | 137755 |
| U1, U1, U1, U1 | C5365289 | H616 | 5 | 5 | 267 | 255 | 267 |
| U2 | C5365290 | AXP313A | 5 | 5 | 2172 | 2134 | 2095 |
| U3 | C5187495 | SY8089AAC | 5 | 7 | 7485 | 7301 | 7270 |
| U4, U5, U9 | C3230039 | TPS22950YBHR | 15 | 15 | 4958 | 4956 | 4945 |
| U6 | C3662799 | TPS259470ARPWR | 5 | 5 | 11007 | 10502 | 10895 |
| U7 | C2836598 | TUSB320LIRWBR | 5 | 5 | 1213 | 1071 | 1213 |
| U8 | C2845237 | TPS63802DLAR | 5 | 5 | 19288 | 18822 | 18717 |
| U10 | C2870458 | TLV76718DRVR | 5 | 5 | 211 | 207 | 211 |
| U61 | C190862 | W25Q128JVPIQ | 5 | 5 | 16962 | 16632 | 16992 |
| UD1 | C2940213 | K4B4G1646E-BYMA | 5 | 5 | 1448 | 1442 | 1448 |
| UW1 | C2798300 | AP6212 | 5 | 5 | 684 | 662 | 684 |
| XS1 | C5210655 | X201624MOB4SI | 5 | 9 | 6422 | 6270 | 6115 |
| Y3 | C1987384 | TG-3541CE 32.7680KXA3 | 5 | 5 | 1088 | 978 | 905 |
| YW1 | C136078 | X3S026000BG1S-HU | 5 | 7 | 3038 | 3036 | 3035 |

## What this does not show

Stock says that a part can be bought, not that it is the right part: values, ratings and derating are item 02.05, in [parts-audit.md](../../docs/fab/parts-audit.md). Lifecycle status was not read.
