# Manufacturing estimate: Tau Zero 2W 1GB Quad-Core SBC

**$704.07 for 5 units ($140.81 each).** A real quote is likely between $523 and $885.

| | Amount |
|---|---:|
| Circuit boards | $228.78 |
| Board assembly | $204.20 |
| Electronic parts | $248.59 |
| Shipping | $22.50 |
| **Total for 5** | **$704.07** |

Where the numbers come from: $251.28 assumption, $248.59 live, $204.20 published.

## Circuit boards: $228.78

### Main board: HDI (laser microvias, blind and buried vias), 4 to 24 layers (JLCPCB): $228.78

size mm [65.0, 30.0], layers 10, thickness mm 1.6, finish ENIG, quantity 5

| Line | Amount | Basis | Note |
|---|---:|---|---|
| Engineering fee | $220.00 | assumption | no published price; JLCPCB quotes HDI after review |
| 5 boards, 98 cm2 at $900 per m2 | $8.78 | assumption | no published price |

- Warning: JLCPCB quotes this board type only after its engineers review the files: treat the price as a guess

## Board assembly: $204.20

### Main board: Standard PCBA, one or both sides (JLCPCB): $204.20

sides 2, smt joints 1022, through hole joints 76, part types 59, extended types 0, quantity 5

| Line | Amount | Basis | Note |
|---|---:|---|---|
| Setup, both sides | $51.12 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| Stencil, both sides | $16.42 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| Loading 59 part type(s) | $90.27 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| 2 assembly fixture(s) | $16.42 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| Packing | $0.50 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| 1022 SMT joints x 5 boards | $8.18 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| 76 through-hole joints x 5 boards | $6.23 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| Hand-soldering labour | $3.58 | published | https://jlcpcb.com/help/article/pcb-assembly-price |
| X-ray of 7 BGA/QFN/LGA part type(s) | $11.48 | published | added automatically when the BOM has such parts |

- Warning: boards under 70 x 70 mm are assembled as a panel with rails on Standard PCBA
- Warning: Standard PCBA because of parts on both sides, 10 layers

## Electronic parts: $248.59

### Main board: 59 BOM lines (LCSC): $248.59

bom lines 59, parts per board 176, quantity 5

| Line | Amount | Basis | Note |
|---|---:|---|---|
| 5 x U.FL-R-SMT-1(80) (ANT1) | $0.50 | live | C88374 U.FL-R-SMT-1(80) |
| 80 x 10uF (C11, C16, C17, CC1...) | $1.51 | live | C15525 CL05A106MQ5NUNC |
| 115 x 100nF (C12, C42, CC2, CC4...) | $0.24 | live | C1525 CL05B104KO5NNNC |
| 20 x 4.7uF (C3, C4, CP11, CW1) | $0.13 | live | C23733 CL05A475MP5NRNC |
| 25 x 10uF (C5, C40, CP1, CP6...) | $0.61 | live | C96446 CL10A106MA8NRNC |
| 10 x 22uF (C41, C43) | $0.22 | live | C59461 CL10A226MQ8NRNC |
| 50 x 1uF (CD3, CD4, CD5, CD6...) | $0.23 | live | C52923 CL05A105KA5NQNC |
| 10 x 1nF (CP13, CS3) | $0.02 | live | C1523 0402B102K500NT |
| 5 x 150uF (CP26) | $4.44 | live | C696794 T490B157M010ATE500 |
| 10 x 18pF (CS1, CS2) | $0.02 | live | C1549 0402CG180J500NT |
| 5 x Red (D1) | $0.20 | live | C130719 NCD0402R1 |
| 5 x B5819WS (D17) | $0.13 | live | C22624 B5819WS |
| 5 x Green (D2) | $0.22 | live | C130723 NCD0402G1 |
| 5 x 2.54mm 2*20P (DP40) | $1.07 | live | C50980 2.54mm 2*20PStraight Pin Header |
| 40 x RCLAMP0524P (ED5, ED6, ED7, ED9...) | $1.53 | live | C907837 RCLAMP0524P |
| 10 x USBLC6-2SC6 (ED11, ED12) | $0.45 | live | C2827654 USBLC6-2SC6 |
| 25 x PESD24VF1BLYL (ED2, ED3, ED4, ED13...) | $0.86 | live | C2443373 PESD24VF1BLYL |
| 10 x AZ5825-01F (ED8, ED18) | $0.48 | live | C2905641 AZ5825-01F |
| 5 x 2.5A (F1) | $1.11 | live | C20803 SMD1206P250TF |
| 5 x A71-05H4-111N1 (HDMI1) | $2.86 | live | C2682170 A71-05H4-111N1 |
| 5 x 05A20L24P (J1) | $0.35 | live | C5362158 05A20L24P |
| 5 x 2.2uH (L2) | $0.30 | live | C412888 HEI252012A-2R2M-Q8 |
| 15 x 1uH (LP1, LP2, LP3) | $0.65 | live | C98348 WPN252012H1R0MT |
| 5 x 2.2uH (LW1) | $0.21 | live | C98350 WPN252012H2R2MT |
| 10 x AO3401A (Q2, Q3) | $0.79 | live | C15127 AO3401A |
| 10 x 2SK3018T106 (Q4, Q5) | $0.48 | live | C113315 2SK3018T106 |
| 20 x 0R (R10, R18, R42, RD6) | $0.02 | live | C17168 0402WGF0000TCE |
| 50 x 100k (R15, R32, R40, R44...) | $0.05 | live | C25741 0402WGF1003TCE |
| 90 x 10k (R5, R6, R19, R20...) | $0.08 | live | C25744 0402WGF1002TCE |
| 10 x 10R (R33, RS4) | $0.01 | live | C25077 0402WGF100JTCE |
| 15 x 5.1k (R4, RP1, RP2) | $0.01 | live | C25905 0402WGF5101TCE |
| 5 x 22k (R41) | $0.01 | live | C25768 0402WGF2202TCE |
| 5 x 8.2k (R45) | $0.01 | live | C25924 0402WGF8201TCE |
| 5 x 348k (R47) | $0.01 | live | C25780 0402WGF3483TCE |
| 5 x 1k (R49) | $0.01 | live | C11702 0402WGF1001TCE |
| 25 x 2k (R7, RH2, RH4, RH13...) | $0.05 | live | C4109 0402WGF2001TCE |
| 10 x 470R (R8, R9) | $0.01 | live | C25117 0402WGF4700TCE |
| 15 x 240R (RD3, RD4, RD5) | $0.03 | live | C114755 RC0402FR-07240RL |
| 5 x 15k (RH12) | $0.01 | live | C25756 0402WGF1502TCE |
| 5 x 18k (RH15) | $0.01 | live | C25762 0402WGF1802TCE |
| 10 x 100R (RH6, RS1) | $0.01 | live | C25076 0402WGF1000TCE |
| 5 x 27k (RH7) | $0.00 | live | C25771 0402WGF2702TCE |
| 10 x 36k (RP3, RP4) | $0.01 | live | C43676 0402WGF3602TCE |
| 10 x 2.2k (RP5, RP7) | $0.01 | live | C25879 0402WGF2201TCE |
| 5 x 510R (RP6) | $0.01 | live | C25123 0402WGF5100TCE |
| 5 x 6.04k (RS2) | $0.01 | live | C25913 0402WGF6041TCE |
| 5 x 1M (RS3) | $0.01 | live | C26083 0402WGF1004TCE |
| 5 x 150k (RS8) | $0.01 | live | C25755 0402WGF1503TCE |
| 5 x DM3AT-SF-PEJM5 (TF1) | $6.92 | live | C114218 DM3AT-SF-PEJM5 |
| 10 x TYPE-C-31-M-12 (TYPEC1, TYPEC2) | $1.86 | live | C165948 TYPE-C-31-M-12 |
| 5 x H616 (U1) | $35.62 | live | C5365289 H616 |
| 5 x AXP313A (U2) | $4.12 | live | C5365290 AXP313A |
| 5 x SY8089AAC (U3) | $1.65 | live | C5187495 SY8089AAC |
| 10 x SY6280AAC (U4, U5) | $0.86 | live | C55136 SY6280AAC |
| 5 x ETA7014S2G (U6) | $0.69 | live | C7465500 ETA7014S2G |
| 5 x AP6256 (U60) | $41.22 | live | C5248079 AP6256 |
| 5 x W25Q128JVSIQ (U61) | $10.39 | live | C97521 W25Q128JVSIQ |
| 5 x H9HCNNN8KUMLHR-NME (UD1) | $124.76 | live | C2912103 H9HCNNN8KUMLHR-NME |
| 5 x 24MHz (XS1) | $0.50 | live | C5210655 X201624MOB4SI |

## Shipping: $22.50

### Express shipping (JLC): $22.50

parcels 1, mass kg 0.05

| Line | Amount | Basis | Note |
|---|---:|---|---|
| 1 express parcel(s), 0.1 kg in all | $22.50 | assumption | each JLC site (boards, printed parts, machined parts) ships its own parcel |

## Not done by JLC

- Putting the boards, enclosure and bought parts together (box build): you, or a contract manufacturer
- Writing firmware (JLCPCB only loads a file you give it, on Standard PCBA): you
- FCC, CE and safety certification: a test lab

## How to read this

- Priced for 5 units, JLCPCB's minimum board order.
- Prices marked "published" are printed on a JLC page; "live" were read from the parts catalogue when this was made; "assumption" are ours, because JLC gives that price only in its quote tool; "agent" were found and cited by the review.
- Not included: import duty and tax, firmware, certification, packaging, and putting the product together.
- This is an estimate, not a quote. The first real JLC quote should be compared with it line by line.
