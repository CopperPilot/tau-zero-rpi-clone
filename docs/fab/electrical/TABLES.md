# Electrical pass/fail tables

Schematic of 28 Dec 2026, branch fab/sch-values: with U8, U9, C53, C54, the AVCC regulator U10, new inductors and capacitors. Pins are written ref.pin. Page numbers are PDF pages.
**Nothing here is measured. No board exists.** Checklist items: R4.05 (section 1), R4.07 and R4.08 (section 2), R4.06 (section 3), R5.04 (section 4), R7.01 and R7.04 (section 5), R4.10 (section 8, open blockers).

| Mark | Meaning |
|---|---|
| **D** | Both sides are data sheet numbers |
| **C** | Our side is calculated from data sheet numbers and the schematic |
| **A** | Our side rests on an assumed number, named in the row |
| **P** | A shipping board does the same. Supports a decision, does not pass a row. |

PASS = covered by D or C. "PASS if" = the same, under the condition named. FAIL = outside a published number. OPEN = no published number, or only P or A. An OPEN row is not passed. **R9, first board** (section 8) = only a real board can close the row. The owner moved it behind the order on 28 Dec, it has a step with a limit in BRINGUP.md, and it does not block R1 to R8. It is not a PASS. **"Accepted by the owner, not proven"** = the owner took the risk without a proof ([BRIEF.md](../../BRIEF.md), "Owner decisions, 30 Dec, second set"). It is not a PASS either; the points stand in one table in section 8.

## Sources
| Key | Document |
|---|---|
| H | H616 datasheet v1.0, https://datasheet.lcsc.com/datasheet/pdf/70d494d8126b37af902c2f2e0228af6d.pdf?productCode=C5365289 |
| HU | H616 user manual v1.0, https://widora.cn/_media/h616_user_manual_v1.0.pdf |
| G | Allwinner H616 Hardware Design Guide V1.0 (2019). Copyrighted, not in this repository |
| X | AXP313A **v1.0**, May 2021, https://datasheet.lcsc.com/datasheet/pdf/ace17b6ccf0935eec1dd20b25fd5d623.pdf?productCode=C5365290 |
| X01 | AXP313A v0.1, Nov 2020, https://widora.cn/_media/axp313a_datasheet_v0.1-20201105.pdf. Preliminary: used only where v1.0 is silent, and marked |
| B | SY8089, https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495 |
| E | TPS25947 eFuse, SLVSFC9C, revised May 2026, https://www.ti.com/lit/ds/symlink/tps25947.pdf |
| L | TPS22950, SLVSFJ2B, https://www.ti.com/lit/ds/symlink/tps22950.pdf |
| K | TPS63802, https://www.ti.com/lit/ds/symlink/tps63802.pdf |
| V | TLV767 LDO, SLVSE84D, July 2021, https://www.ti.com/lit/ds/symlink/tlv767.pdf |
| T | TUSB320LI, https://www.ti.com/lit/ds/symlink/tusb320li.pdf |
| D | K4B4G1646E Rev 1.1, https://datasheet.lcsc.com/datasheet/pdf/93e08929cb6df02951a3e8ade9d17a70.pdf?productCode=C2940213 |
| A | AP6212, https://datasheet.lcsc.com/datasheet/pdf/69794937cdd235c4db9e8e9c630bb070.pdf?productCode=C2798300 |
| C | CYW43438 (chip in the AP6212), https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf |
| O | TG-3541CE, https://download.epsondevice.com/td/pdf/app/TG-3541CE_en.pdf |
| J | Johanson 2450AT07A0100001T, https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf |
| AB | Abracon AANI-CH-0070, revised 10-23-26, https://www.lcsc.com/datasheet/C50311081.pdf (SHA-256 f393f5e6...c2d404a0) |
| S | Samsung MLCC DC-bias data, https://product.samsungsem.com/mlcc/<part number>.do (typical curves) |
| U | USB 2.0 specification, usb.org |
| TC | USB Type-C specification R2.5, March 2026, usb.org |
| SD | Transcend USDC10M-2 microSD data sheet, https://uk.transcend-info.com/products/images/modelpic/585/Product%20Sheet_USDC10M-2.pdf |
| SA | ATP SLC microSD specification 2.1. Pages are PDF pages. The public edition of the SD standard leaves these sections blank |
| SB | Transcend microSDHC10, Ver 1.2, https://www.farnell.com/datasheets/2020824.pdf |
| N1 | Review of the MangoPi MQ Quad (H616, AXP313A, DDR3, 65 x 30 mm): power, https://bret.dk/mangopi-mq-quad-review/, and temperature without cooling, https://bret.dk/?p=2765 |
| N2 | NanoPi M1 Plus schematic (AP6212), https://wiki.friendlyelec.com/wiki/images/archive/8/85/20170518070417%21NanoPi-M1-Plus-1702-Schematic.pdf |
| R1 | Orange Pi Zero 2W schematic (**H618**, AXP313A). Not an H616 board: it supports a choice, but is no precedent for an H616 limit, https://file1.elecfans.com/web2/M00/02/5E/wKgZoma7IIKAQdBFAAjYLi5kaM4604.pdf |
| R2 | MangoPi MQ-Quad schematic (H616, DDR3, AXP313A), https://widora.cn/_media/mq-quad-sch-v1p2.pdf |
| R3 | Yuzuki Chameleon schematic (H616, DDR3, AXP313A), https://cdn.hackaday.io/files/1871668007710144/SCH_Schematic1_2022-08-21.pdf |
| R4 | BIGTREETECH CB1 V2.2 schematic (**H616**, DDR3, AXP313A), dated 12 Aug 2022, https://github.com/bigtreetech/CB1/blob/master/Hardware/BIGTREETECH_CB1_V22_220812_SCH.pdf (sha256 faf2ea99...b44ef) |
| R4M | Its maker's user manual, covers V2.1 and V2.2, https://github.com/bigtreetech/CB1/blob/master/BIGTREETECH%20CB1%20User%20Manual.pdf (sha256 5a87ccac...d3835) |
| R1M | User manual v1.1 of the Orange Pi Zero 2W by its maker, Shenzhen Xunlong, 331 pages. Read in a mirror copy, https://www.nikom.biz/pic_info/A704017/OrangePi_Zero2w_H618_User-Manual_v1.1.pdf (sha256 212a5d40...db58) |

LCSC part data sheets (inductors, crystals, ESD parts) are at `https://www.lcsc.com/datasheet/<C-number>.pdf`.
**Correction:** some documents here used +/-1.5 % for the AXP313A outputs. That number is from the preliminary v0.1. The released v1.0 (p10-12) gives +/-3 % above 1 V and +/-30 mV below 1 V for every output, and these tables use it.

## 1. Rails
### 1a. Load against rating
Allwinner's data sheet gives no currents ("contact Allwinner FAE", H p35), but its design guide has a table of scene maximum currents (G p9). The guide's board uses another PMIC (AXP305), up to 1.5 GHz and 1.5 V DRAM, so its currents are upper planning values for us.

| Check | Netlist | Rating (source) | Load | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| VDD_CPU | U2.1, LP2 -> U1.H8,H9,J8-J11,L8 | DCDC2 3 A at 5 V in (X p11) | 1.8 A at 1.5 GHz (G p9). We cap at 1008 MHz | 1.2 A | D | PASS |
| VDD_SYS and VDD_GPU, GPU in use | U2.16, LP1 -> U1.F8-F13,G8-G12 | DCDC1 1.5 A (X p10) | 1.6 A for both (G p9) | **-0.1 A** | D | **FAIL**: the GPU stays disabled in the device tree |
| VDD_SYS, GPU off | as above | 1.5 A | No source splits the 1.6 A | - | - | **OPEN**: measure, BRINGUP.md section 9 |
| DRAM rail | U2.4, LP3 -> UD1, U1.L9-L13 | DCDC3 2 A (X p11) | 1 A at 1.5 V (G p9). Chip alone: IDD5B 210, IDD4R 120 + IDDQ4R 93, IDD7 195 mA (D p41, 1866 column) | 1.0 A | D | PASS |
| 1.8 V rail | U2.15 -> U1.D11,D12,F18,L14, U10.4 (enable only), R56 (0.19 mA) | ALDO1 300 mA (X p11) | At most 100 mA, which G p9 gives for all 1.8 V pins, AVCC included | 200 mA | D | PASS |
| AVCC regulator, new | U10.6 (+5V) -> U10.1 -> U1.D18,H17,H20 | 1 A (V p5) | At most 100 mA, the same 1.8 V total of G p9. No source gives AVCC alone | 0.9 A | D | PASS |
| AVCC regulator heat | U10 | 77.7 C/W (V p6), Tj 125 C | (5.36 - 1.78 V) x 0.1 A = 0.36 W, +28 C, with the whole 1.8 V total. 0.013 A planned: 0.05 W, +4 C | Air up to 97 C | C | PASS |
| 3.3 V IO rail | U2.12 -> U1.D10,E18,F5,J6,M18 and pull-ups | DLDO1 500 mA (X p12) | 200 mA (G p9) | 300 mA | D | PASS |
| +3V3, on-board load | U3 -> UW1.9/.22, TF1.4, U61.8, U1.D7, U7.12, Y3 | SY8089 2 A (B p1), 2 A used as the limit | Wi-Fi Tx 0.32 A (C p79), SD 0.2 A at most (SD, high speed mode), flash 0.025 A, rest 0.02 A = 0.57 A | 1.43 A | C | PASS. Some industrial cards take up to 0.4 A: then 1.23 A |
| +3V3 with accessories | plus J1.9, DP40.1, .17 | as above | + 0.17 A, the limit for the 3.3 V pins (heat, two rows down) | 1.26 A | C | PASS if the limit is kept. Nothing enforces it |
| SY8089 heat, on-board load | U3 | 170 C/W, Tj 125 C (B p2) | 1.92 W out. About 95.9 % at 0.6 A (typical curve, B p5); 85 % taken: 0.34 W, +58 C | Air up to 67 C | C | **PASS if the efficiency is at least 85 %**. The sheet gives typical values only |
| SY8089 heat, accessories on 3.3 V | U3 | as above. At 50 C air: 0.441 W | **0.17 A for the 3.3 V pins of J1 and the header together** (0.73 W of the budget): 0.7356 A at 3.401 V, 2.50 W out, 0.4415 W at 85 %, 0.3 mW too much; 0.407 W at 86 % | 0.034 W at 86 %; the typical value is 94 % | C | **PASS if the efficiency is at least 86 %** (85 % until 29 Dec, with 3.39 V, which left out temperature and the FB current) and the limit is kept. The earlier 0.67 A passed only up to 47 C at 90 %. U10 is fed from +5V, so AVCC adds nothing here |
| PMIC heat | U2 | 32.6 C/W to air, 6.82 to the board (X p10); warning at 125 C (X p16) | CPU 0.99, SYS 1.5, DRAM 1.36 W at 85 % (assumed) and both LDOs: 0.68 + 0.66 = 1.3 W: +9 C over the board, +44 C over air | Stays under 125 C at 40 C air for any efficiency over 66 % (57 % stood here, without the LDOs) | A | **OPEN**: X gives no efficiency. No part change helps: R1, R2 and R3 use the same PMIC. **Its shutdown at 125 C is off by default** (REG1AH bit 1 = 0, X p22): firmware can switch it on |
| USB1 VBUS switch | U4.B1/B2, R45 1.5k | 2.7 A max (L p5); ILIM = 1.18 x R^-1.072 (L p14) | Limit 0.764 A, 0.545-0.99 A worst case | +0.045 A over 0.5 A at the lowest limit | C | PASS |
| J1 and header 5 V switch | U9.B1/B2, R54 1.5k | as USB1 | as above, load at most 0.52 A by the budget | +0.025 A. Under the 1.2 A of three FPC contacts by 0.21 A | C | PASS |
| HDMI 5 V switch | U5.B1/B2, RH12 4.7k | as USB1 | Limit 0.225 A, 0.164-0.285 A worst case; load 0.061 A | +0.10 A | C | PASS |
| 5 V converter | U8, L3 | 2 A class; L3 5.5 A Isat | 0.584 A out at 4.845 V at the plug, 0.691 A at 5.1 V; L3 peak 1.40 A | over 1.3 A | C | PASS |
| 5 V converter heat | U8 | 81 C/W, Tj 125 C (K p5) | 0.33-0.39 W at 90 % (planning value; TI suggests it, K p18), +32 C. The typical curve for 5.2 V out gives about 93 % at 1 A (K p23, figure 10-10) | Air up to 93 C. At 50 C air it holds for any efficiency over 79 % | A | **OPEN**, wide margin: a typical curve is no guaranteed value |
| eFuse continuous rating | U6.5 -> U6.6 | 5.5 A (E p8), 45 mOhm max (E p9) | 2.96 A highest limit, 0.39 W, +16 to +29 C (E p8) | 2.5 A | C | PASS |

### 1b. Inductors
| Check | Netlist | Requirement (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| PMIC inductor saturation | LP1-LP3 CMLO252010T1R0MTT | Isat at least 1.3 x load (X p26) | 4.8 A (C5122469 data sheet) against 1.3 x 3 A. Heating current 4.1 A | 0.9 A | D | PASS |
| PMIC inductor resistance | LP1-LP3 | At most 30 mOhm (X p26) | 30 mOhm max, 25 typical (C5122469 data sheet) | **0** | D | PASS, no margin |
| 3.3 V inductor current | L2 AOTA-B252010S1R5MT, 1.5 uH | Peak 1.25 A + 0.42 A half ripple at 5.36 V in. 2.44 A at the full 2 A and 5.5 V | Isat 3.7 A, 3.6 A thermal (C24383011 data sheet) | 2.0 A; 1.2 A | C | PASS |
| 3.3 V inductor value | L2 | L = Vout x (1 - Vout/Vin) / (1 MHz x 40 % x 2 A), "slightly off" is allowed (B p7): 1.39 uH at 5.0 V, 1.58 uH at 5.36 V | 1.5 uH | +8 % / -5 % | C | PASS. The ripple is 0.74 to 0.84 A, about 47 % more than with 2.2 uH |
| 3.3 V inductor resistance | L2 | Under 50 mOhm (B p8) | 42 mOhm max | 8 mOhm | D | PASS |
| Wi-Fi buck inductor | LW1 4.7 uH | AP6212 gives no value; the bare chip shows 2.2 uH (C p10), 370 mA max (C p9) | 4.7 uH, 0.95 A, 300 mOhm (C2849424 p10) | - | P | **OPEN**, supported: N2 fits 4.7 uH, 2.5 x 2.0 mm (VLS252012ET-4R7M) at the same pins of the AP6212 |

### 1c. Input current
| Check | Requirement (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|
| Input limit, U6.9, RE2 1.27k | ILIM = 3334/R (E p30); 11 % between the test points of E p9 | 2.63 A nominal, 2.299-2.964 A over part, 0.5 % and 200 ppm/K | 0.036 A below a 3 A source | C | PASS |
| Planned full load, 1008 MHz, TYPEC2 0.5 A, J1 and DP40 empty | 2.299 A, the lowest limit | 5.77 W of load, 7.21 W at +5V, made up below: 2.248 A at 4.845 V at the plug, 2.172 A at 5.0 V (PMIC and U3 at 80 %, U8 at 90 %) | 0.051 / 0.127 A | A (efficiency, DRAM, IO) | **OPEN**. Inside from 4.845 V; 1 mA left at 4.75 V. N1 measured 0.431 A at 5.12 V for a similar board at full CPU load. R9.12 closes it |
| Each rail at its own maximum at once, TYPEC2 0.5 A | as above | 8.85 W at +5V: 2.62 A at 4.845 V, 2.53 A at 5.0 V, 2.48 A at 5.1 V | **-0.33 / -0.24 / -0.18 A** | A (efficiency) | **OPEN**. Not expected: no board measured near it (N1: 2.2 W). U6 may then switch off and the board restarts. R9.12 closes it |
| The accessory budget in full use | as above | 2.271 A (2.9 W at 4.845 V), 2.259 A (3.2 W at 5.0 V), 2.275 A (3.5 W at 5.1 V) | 0.024 A | A (efficiency) | **OPEN**. The board does not enforce the budget |
| Two USB devices at 0.5 A on J1 | as above | 1.07 A out of U8, 5.6 W | over the budget by 2.7 W | C | **FAIL, accepted by the owner on 29 Dec**: not required, the budget stays. Section 8 row 13 |
| FPC 5 V contacts, J1.1, .12, .23 | 0.4 A each, 1.2 A (05A20L24P) | 0.99 A, highest limit of U9 | 0.21 A | C | PASS |
| FPC 3.3 V contact, J1.9 | 0.4 A | Load is the user's | - | - | Condition in BRINGUP.md |
| Source | - | USB-C supply rated 3 A that holds at least 4.845 V at the plug. The board does not read Rp, so it cannot tell a weaker source | - | - | Condition |

**Two sets of loads, for two questions.** The input current, the accessory budget and the start-up model take what the rails are planned to draw **together**: 5.77 W. Copper, heating (5e) and voltage drops take the maximum of **each rail alone**, as in 1a, because each rail must carry its own.

| Part of the 5.77 W | Load | Where it comes from | Against 1a |
|---|---|---|---|
| CPU | 1.13 W | 1.8 A at 1.1 V and 1512 MHz (G p9), scaled to 1008 MHz and 1.02 V | Lower than 1.8 A, by our clock cap |
| SYS with GPU | 1.50 W | 1.6 A at 0.94 V (G p9), in full although the GPU is off | The same |
| +3V3 | 1.88 W | 0.566 A: radio sending 0.32 (C p79), SD card 0.2, flash 0.025 A and small ones | The same |
| DRAM | 0.95 W | 0.7 A at 1.36 V: **assumed** | **Lower**: 1.0 A, 1.36 W |
| IO and +1V8 | 0.3 W | **Assumed** | **Lower**: 0.2 and 0.1 A. Both regulators are linear, so 1.5 W at +5V instead of 0.38 W |

### 1d. Voltages
Board md5 `1980e4c3`.

The copper drops are calculated on the release board h15f (`links/dc_drop.txt` and `links/rail_case.txt` of the run, copper at 85 C, each rail at its own maximum). The voltages of the regulators come from the data sheets.

| Check | Netlist | Limits (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| +3V3 | U3.5, R40 45.3k, R41 10k | VCC_PG 2.97-3.63 V (H p35), AP6212 VDDIO up to 3.6 V (A p8), flash U61 W25Q128JVPIQ (C190862) up to 3.6 V, 4.6 V absolute (Winbond rev F, 9.1 and 9.2, PDF p61), VFB 0.588-0.612 V (B p4) | 3.236 / 3.318 / 3.401 V, with 0.1 % and 25 ppm/K over 60 K on both and +/-50 nA into FB (B p4). Ripple 1 mV each way, not in it | 0.18 V | C | PASS |
| Flash and SD card outputs into PC and PF pins | U61, TF1 (+3V3) -> U1 (VCC_IO) | VIH max VCC + 0.3 V (H p36; SD card table: VCCQ + 0.3 V) | 3.402 V with ripple against 3.501 V with VCC_IO at 3.201 V | 0.099 V, less up to 29 mV when the radio stops (0.32 A, plot on B p6, scaled to 3.3 V: an estimate) and less the drop of VCC_IO to ball F5. **At the planned 0.06 A**: 8.4 mV, 0.061 V left. **At 0.2 A, the maximum of the rail** (G p9): 28.2 mV, 0.041 V left | C | **PASS** at both loads |
| VCC_IO | U2.12 | 2.97-3.63 V (H p35) | 3.3 V +/-3 %: 3.201-3.399 V | 0.23 V | D | PASS |
| DRAM rail, set to 1.36 V | LP3.2 | 1.283-1.45 V (D p10, H p35) | +/-3 % (X p11): 1.319-1.401 V. With +/-5 % for light-load mode (X01 p12): 1.292-1.428 V | 36 / 49 mV; 9 / 22 mV | D | PASS, ripple not included |
| VDD_CPU at 1008 MHz | LP2.2 | 0.81-1.1 V (H p35) | 0.95 V (1.02 V for speed grade 4), SPL 1.00 V, +/-3 %: 0.92-1.05 V | 50 mV | D | PASS |
| VDD_SYS | LP1.2 | 0.81-0.99 V (H p35); guide 0.94 V (G p9) | Factory value, not set before Linux | - | P: five upstream boards run it unprogrammed | **OPEN**: see 1e |
| AVCC, AC_AVCC | U10.1 -> U1.H17,D18; U10.2 senses at C57 | 1.764-1.836 V (H p35); 1.8 V +/-1 %, never under 1.78 V (G p9) | +/-1 % from 1 mA to 1 A with at least 3.0 V in, -40 to 125 C (V p6): 1.782-1.818 V. R55 draws the 1 mA | **2 mV** to 1.78 V for copper, 18 mV to H's 1.764 V | D | **PASS by calculation, little margin.** Copper takes 1.08 mV to H17 and 1.41 mV to D18 of the 2 mV, supply and ground together, at 0.1 A on the three balls: **0.59 mV left at D18** |
| VCC_TV | U10.1 -> U1.H20 | 1.78-1.98 V (H p35) | 1.782-1.818 V | **2 mV** for supply and ground copper together, the tightest row | D | **PASS by calculation.** Copper takes 0.90 of the 2 mV, 1.10 mV left |
| Other 1.8 V balls | U2.15 -> U1.D11,D12,F18,L14 | 1.62-1.98 V, VDD18_DRAM 1.70-1.98 V (H p35) | 1.746-1.854 V | 46 mV | D | PASS |
| PMIC, U3 and U8 input | U2.2/.17/.20, U3.4, U8.10 | 5.5 V recommended (X p9, B p2, K p5), 6 V absolute for U3 and U8 | At most 5.36 V with a 5.1 V +5 % supply. The cut-off of U6 is at 5.52-5.89 V | 0.14 V; 0.11 V to absolute at the cut-off | C | PASS; between 5.5 and 5.89 V above recommended |
| CP26 on +5V | T520B107M010ATE070 | 10 V up to 105 C, 9.0 V recommended (KEMET T2076 of 2026-12-03, p7, p24, p32) | At most 5.36 V; 5.89 V when U6 cuts off late | 3.6 V; 3.1 V in the fault | D | PASS for the voltage. **Pulse current of up to 6.1 A: stated risk, no pass** (2f). h14 carries it. **h13 has the T490B157M010ATE500: FAIL,** 5.36 V is over the 5.0 V that KEMET recommends at most at any temperature (T2004 p7). Its rating above 40 C is 5.0 V by the table there, by the chart beside it 8.3 V at 55 C and 5.36 V at about 82 C |
| +5V, lowest | U6.6 | The floor of waiver 10 (docs/WAIVERS.md) | 4.661 V at 4.845 V at the plug with the full budget | Copper to U8.10: 20.2 mV left at 4.845 V at the plug, 41.0 at 5.0 V, **7.0 at 5.1 V**, each with its accessory budget in full use | A (efficiency) | **OPEN**: inside on this layout by calculation, then measured |
| TYPEC2, J1 and header 5 V | U4.B2, U9.B2 | 4.75-5.25 V (U p178 printed) | 4.916 / 4.915 V lowest, 5.204 V highest | After the copper: TYPEC2 91, J1 87, DP40 85 mV left | C | PASS |
| HDMI 5 V | U5.B2 | 4.8-5.3 V (HDMI 1.3 p68) | 4.940-5.204 V | After the copper 112 mV left | C | PASS |

**Copper to the other loads**, margin left to the limit in `dc_drop` of `rea/critical.json`, worst ball: VDD_CPU 2.3 mV (L8, at 1.8 A), VDD_SYS 4.8 mV (F13, at its maximum there), +1V35 10.4 mV at the SoC (L9) and 10.6 mV at the memory (B2), +1V8 43 mV (F18), VCC_IO 65 mV (M18), radio supply 31 mV. All inside.

### 1e. PMIC voltages at power-on
Evidence and risk: [DCDC3.md](DCDC3.md).

| Check | Limit (source) | Ours | Basis | Result |
|---|---|---|---|---|
| Factory voltage of each output | - | "Customization", not published (X p18-22) | - | **OPEN** |
| DRAM at the factory value of DCDC3 | 1.80 V abs max (D p10) | "typically at 900mV", upstream U-Boot. Highest code 1.84 V +3 % = 1.895 V | P | **OPEN**: the bound does not prove it safe, the evidence does support it |
| SoC DRAM pads | 2.16 V abs max (H p34) | 1.895 V at the highest code | D | PASS, 0.26 V |
| Core rails at the factory value | 1.3 V CPU, 1.1 V SYS and GPU abs max (H p34) | About 0.9 V expected | P | **OPEN** |

## 2. Sequencing and decoupling
### 2a. Sequencing (R4.08)
Requirements: H p55, figure 5-42. No rule for power-off (H p56).

| Check | Netlist | Requirement (source) | Ours | Basis | Result |
|---|---|---|---|---|---|
| VCC_IO together with VCC_PLL | U2.12, U2.15 | "Start to ramp up at the same time to avoid the electric leakage between 1.8 V and 3.3 V" (H p55, G p10). **No tolerance is given** | Same PMIC, 3 start steps 2, 4, 16 or 32 ms apart (X p18): 0 to 64 ms apart, either one first. Leakage outside the SoC while VCC_IO is on alone, all pull-ups into the 1.8 V domain of HDMI: 2 x 0.34 + 0.13 = at most 0.81 mA. No other part joins the two rails. Inside the SoC it is not published | P | **OPEN, moved to R9 by the owner on 29 Dec**: R9.03, BRINGUP.md 11.2, section 8 row 19. A waiver "at most 64 ms" was refused on 29 Dec, no source supports the number. R2 has it further apart: its VCC_IO comes from a buck on the 5 V input, not from the PMIC |
| VCC_DRAM not before VDD18_DRAM | U2.4, U2.15 | T4 >= 0 (H p55) | as above | - | **OPEN**: R9.03, BRINGUP.md 11.2 |
| VDD_SYS after VCC_PLL | U2.16, U2.15 | T1 >= 8 ms, "recommended" (H p55) | as above. Two steps of at most 32 ms can give it | - | **OPEN**: R9.03, BRINGUP.md 11.2 |
| RESET after all rails | U2.13 -> RS1 -> U1.A16, CS3 100 nF | T2 >= 8 ms (H p55) | PWROK follows the last output by 8 or 32 ms, a factory option (X p15, figure 6-2), without a tolerance. CS3 with RS7 10k adds about 1.2 ms up to 0.7 x 1.8 V | P | **OPEN**: R9.11, BRINGUP.md 11.10. 1.2 ms of margin with the 8 ms option. CS3 is 100 nF as in R2 and R3 since 28 Dec. Not more: the PMIC watches this line while it starts, and for how long is not published |
| AVCC, order | U10.4 on +1V8, U10.6 on +5V | In the first group, with VCC_PLL, before VDD_SYS. The next step may start only when it is inside 90 to 110 % (H p55, figure 5-42). T2 >= 8 ms before RESET | About 1.2 ms after +1V8, calculated from typical values: U10 turns on where EN passes about 0.85 V (1.2 V at most, V p6), is at 90 % 1.0 ms and settled 1.2 ms later (V figure 7-21, 3.3 V version; soft start 0.5 ms typical, p1). It cannot come before +1V8. T1 of at least 8 ms would cover it | P | **OPEN**: R9.11, BRINGUP.md 11.10. The PMIC steps are not published, and V gives no longest start time. PWROK does not watch AVCC. Scope +1V8_AVCC (C57) with +1V8, +0V9_VDD_SYS and RESET. Until 28 Dec the input was +3V3: about 2 ms after VCC_IO |
| AVCC off while the PMIC is off | U10.4, R56 10k to GND (100k until 29 Dec) | EN at most 0.4 V; EN has a pull-up of 400 nA typical, no maximum (V p6) | 0.004 V typical, 0.0055 V at the highest curve of figure 7-30. 0.4 V is reached at 38 uA | P | **R9, first board**: moved by the owner on 30 Dec, **not proven**. Only typical values, and a display can break it, see below. R9.20, BRINGUP.md 11.19, section 8 row 23. The owner accepts that a bad result could cost one board |
| 24 MHz clock after RESET | XS1 | T3 >= 4 ms (H p55) | Made inside the SoC ("controlled internally", G p10) | D | Nothing on the board sets it, and no source promises the 4 ms. **Accepted by the owner, not proven (30 Dec, second set, point C, Q9a)** as a permanent known limit, stated in README. The step `oscillator` of the gate stays red |
| Order of the three rails, precedent | - | - | R1 and R3 connect the same outputs to the same rails with no other sequencing. **R2 does so for all but VCC_IO**, which its SY8008 makes from the 5 V input; its DLDO1 feeds only a capacitor (R2 sheet 3, corrected 29 Dec) | P | Supports, does not pass |
| Automatic power-on at plug-in | U2.14 PWRON: CP13 1 nF, CP14 100 nF, no pull. U2.11 IRQ: R42 4.7k to VCC_IO, U1.F1 | VIN rising, or IRQ low for 16 ms. Both "can be customised" (X p15) | Ours offers both: +5V rises, and IRQ is low because VCC_IO is still 0 V. Boards with the same PWRON circuit start with the supply, evidence below. Which source our lot has is not published | P | **R9, first board**: moved by the owner on 29 Dec, **not proven**. 20 of 20 plug-ins, R9.19, BRINGUP.md 11.18, section 8 row 22. The owner accepts that the setting of our lot is unknown and, if it does not start, a touch of TP13 to GND for about 1 s at each plug-in |
| DDR3L start: supply, RESET, CKE | UD1.B2, UD1.T2 (RD6 to GND), UD1.K9 | JESD79-3, as printed in Winbond W634GU6MB A01 8.2.1: +1V35 from 0.3 V to its minimum (1.283 V) in at most 200 ms; RESET low at least 200 us after that; CKE low 10 ns before RESET rises and 500 us after; clock stable 10 ns or 5 tCK before CKE. tXPR 270 ns (D). The `ddr3-*` steps of `rea/critical.json` | **The supply waits at about 0.9 V until SPL sets 1.36 V**, so the 200 ms include PWROK, the boot ROM and loading SPL. **Calculated below: about 120 to 210 ms from SD, not surely inside.** RESET stays low meanwhile. RESET, CKE and clock are made by the DRAM controller. U-Boot (`dram_sun50i_h616.c`) starts its own sequence, but no register of it is documented. Other boards with this PMIC wait at 0.9 V as well ([DCDC3.md](DCDC3.md), row 1) | P | **R9, first board**: moved by the owner on 30 Dec, **not proven**. R9.25, BRINGUP.md 11.24, section 8 row 24: rise of +1V35, then the memory test. Covers the six `ddr3-*` steps this row names, and the gate stays red for them. The owner accepts that a bad result could cost one board |
| RESET of the SoC against +1V35 | U2.4, U2.13 -> U1.A16 | Every rail inside 90 to 110 % of its nominal value 8 ms before RESET (T2, H p55). Step `reset-dram` | +1V35 waits at the default of the PMIC, expected about 0.9 V (not published), when RESET rises. SPL sets 1.36 V later, before the DRAM is used. So this rail cannot meet T2 as it is written | P | **R9, first board**: accepted by the owner, **not proven** (30 Dec, second set, point A, Q7). R9.27, BRINGUP.md 11.26, section 8 row 25. The step `reset-dram` of the gate stays red. A MangoPi MQ-Quad does the same by necessity, so it is likely harmless; but nobody measured it there, and draft B26 stays refused ([COMMON_ROWS.md](../COMMON_ROWS.md)). The owner accepts that a bad result could cost the first boards |
| RESET held during plug-in | SW1 -> U1.A16, RS1 100R -> U2.13 | The PMIC watches PWROK while it starts (REG1AH bit 5 = 1, X p22) | A held button keeps PWROK low | D | Condition: do not hold SW1 while plugging in |
| RESET while running | SW1 | PWROK low restarts the PMIC only if REG1AH bit 4 is set, default 0 (X p22) | SoC resets, the rails stay | D | PASS |
| +3V3 follows VCC_IO | U3.1, R39 10k, R46 100k | EN high 1.5 V (B p4) | 2.91-3.09 V at EN, so on from VCC_IO = 1.65 V | C | PASS |
| +3V3 in the reset chain | U3 | T2 >= 8 ms after the last rail (H p55) | Not watched by PWROK. Soft start 1.2 ms typical (B p4). How long PWROK waits in our lot is not published (8 or 32 ms, a factory option, X p15) | P | **OPEN**: R9.11, BRINGUP.md 11.10. Measure +3V3 against RESET with the RESET row above |
| AP6212 enables low at power-up | R15 -> UW1.12, RW21 -> UW1.34 | Low until 2 LPO cycles after 90 % supply (A p18-20) | 100k pull-downs | D | PASS |
| LPO before Wi-Fi enable | Y3.4 | Starts in 1 s, 3 s over temperature (O p5) | `boot.cmd` waits 3 s before Linux raises the enables | D | PASS. The wait starts only after SPL and U-Boot, so it is longer than 3 s after +3V3. **Only when our own `boot.cmd` starts the board:** this row and seven radio steps of `rea/critical.json` (`script-*`, `sdio-after-enable`) do not hold with another system image, or with a kernel started over FEL |
| PMIC IRQ pull-up | R42 | 4.7k (X p26) | 4.7k to VCC_IO | D | PASS |

**Automatic power-on, the evidence.** Schematics read sheet by sheet, 29 Dec.

| Board | PWRON | IRQ | What its maker says |
|---|---|---|---|
| **R4, H616** | 100 nF to GND, 1k to a connector pin, no pull (sheet 5) | Test pad only | Pin 92 PWRON: "Power switch (useless)" (R4M PDF p7). "Insert the MicroSD card to the motherboard, and wait for the system to load after power on" (R4M PDF p19). **That it starts by itself is our inference** from the two, the manual does not say it |
| R1, **H618**, the clearest statement | 100 nF to GND, test pad, connector (sheet 4) | To PC9, as ours, no pull-up seen | "You only need to connect the Type-C power supply" to start the system in the flash (R1M PDF p38). After `poweroff`: "unplug and replug the power supply before it can be turned on" (R1M PDF p251-252) |
| R2, H616 | Open, no button on the board (sheet 3) | Open | No statement found. N1 ran it, so its part starts from VIN alone: an inference |
| R3, H616 | Open, no power button (sheet 1) | To the SoC, 0 Ohm | No statement found |

- **Same part?** R1, R2 and R3 print "AXP313A". **R4 prints two names:** AXP313A on sheets 1 and 5, AXP1530A in the block diagram on sheet 3. These are different chips to software: U-Boot (`drivers/power/axp313.c`) knows chip number 0x48 for the AXP1530 and 0x4b for the AXP313A. So it is not certain which one a CB1 carries. LCSC sells C5365290 as "AXP313A", QFN-20, no suffix. X has no table of order codes, and the marking (X p29) shows the name, lot and date, no setting. The sheet calls the start sources, voltages and steps customer options, so more than one factory setting can exist under the same name, and neither the order code nor the marking tells them apart. Whether X-Powers sells such parts to others is not published.
- **Uncertain:** the setting of our lot. IRQ is not wired as on R4: ours has the 4.7k pull-up X asks for (p26), to a rail that is 0 V before the start. X lists IRQ low only as a way to start, never as a block. Our +5V rises in 5 to 26 ms behind U6, theirs with the plug; X names no slowest edge.
- **After `poweroff`:** with IRQ low as a start source our board may start again by itself. R1 has IRQ on the same SoC ball and stays off, so its part does not seem to use that source.
- **If ours does not start:** a short touch of TP13 to GND starts it (key, X p15). BRINGUP.md section 1. The owner accepts that at each plug-in, so no circuit is added.

**AVCC off while the PMIC is off: which current breaks it.** EN of U10 may be at most 0.4 V (V p6). R56 is 10k since 29 Dec, was 100k: it takes 38.6 uA at 0.4 V at its highest value (1 %, and 200 ppm/K over 125 K), and the pull-up in EN needs 0.4 uA of that (typical). **So about 38 uA from a display is enough, was 3.4 uA.**

| Way in from the display, board off | What the HDMI specification lets come | Against 38 uA |
|---|---|---|
| TMDS, U1.C19, C20, D20, D21, E19, E20, F20, F21, eight lines at 3.3 V through 50 Ohm in the display | 10 mV per line (HDMI 1.3a table 4-15, PDF p59): 0.2 mA each, 1.6 mA in all | Not covered |
| CEC, U1.G17 through RH6 100R; the display pulls it to 3.3 V through 27k | Our board may take 1.8 uA at most when it is off (HDMI 1.3a, CEC line). Up to 0.1 mA can come | Not covered |
| HPD, U1.G18 through RH3 10k, RH15 18k to GND | Nothing: a display may drive it only while it sees our 5 V, which is off then. One that does it all the same gives up to 0.4 mA | Covered only for a display that keeps the rule |
| DDC, U1.F19 and G21 behind Q4 and Q5 | Nothing: the gates are at 0 V and the body diodes point to the connector | Covered |

- **The row is not proven because of the display.** All these balls are in the VCC_HDMI domain (H p25), and VCC_HDMI is on +1V8. The H616 sheet does not say how much current passes from them into VCC_HDMI while it is off. No data sheet found settles it.
- **What helps, without a number:** the PMIC discharges an output that is off (X p18, no resistance given), and RS7 (10k) pulls +1V8 down too while the PMIC holds PWROK low. With RS7 the room would be about 80 uA.
- **A smaller R56 does not settle it either:** 1.6 mA needs 250 Ohm, which would take 7 mA all the time.
- **What 10k costs, checked:** 0.19 mA on the 300 mA of ALDO1 (X p11 gives no lowest or highest resistor load) and 0.34 mW in R56 (0201, 50 mW). EN is wired straight to +1V8, so its level when on (1.75 V at least, 1.2 V needed) and the start order do not change: AVCC still follows +1V8 by about 1.2 ms. At switch-off R56 empties +1V8 faster. H has no rule for power-off (p56).
- **If it breaks:** U10 puts 1.8 V on the analog supply while the other rails of U1 are off. H p55 does not allow that order. No source gives the damage.

**DDR3L start: the 200 ms.** From 0.3 V on +1V35, through the wait at about 0.9 V, to 1.283 V when SPL has set 1.36 V.

| Part of the time | ms | Source |
|---|---|---|
| +1V35 on until the last rail is on | 0 to 64 | At most two steps of 32 ms, factory option (X p18) |
| Last rail on until PWROK, plus CS3 with RS7 | 9 to 33 | 8 or 32 ms, factory option (X p15), and 1.2 ms |
| RESET until the loader runs, SD card, 4 lines | about 100 | **Log of another H616 board, support only:** Orange Pi Zero 2, DDR3, boot0 from the SD card, "[100]HELLO! BOOT0 is starting", ["[137]DRAM_VCC set to 1500 mv"](https://forum.armbian.com/topic/21662-pi-zero-2-first-boot-problem). The numbers are ms of its own counter; that it starts at RESET is assumed |
| Our SPL (40 KiB) until it writes DCDC3 | about 10 | Estimate: one line of text at 115200 baud is up to 7 ms, the I2C write under 1 ms. Allwinner's boot0 needed 37 ms there |
| **Sum** | **about 120 to 210** | Without the PMIC's options known. Over 200 ms only near the slowest setting |

- **No upper limit can be given.** Allwinner does not publish the clock of the boot ROM. 40 KiB take 3 ms at 25 MHz on 4 lines, but 820 ms at 400 kHz on one. The start time of the card is not known either. A second H616 log, booted from eMMC, has boot0 at 153 ms and the DRAM supply at 189 ms ([log](https://gist.github.com/heitbaum/c6b266a8e32dd14c8824ef7fcf067207)): the same with our SPL gives 170 to 260 ms. From the SPI flash it was not found.
- **In FEL or without a bootable medium the time has no end.** The supply then stays at 0.9 V until a loader comes over USB.
- **Does 0.9 V matter?** The text (Winbond W634GU6MB A01 8.2.1, PDF p12, the wording of JESD79-3) asks for at most 200 ms "between 300 mV to VDD min." and gives no reason and no consequence. A wait at 0.9 V counts as ramp by the words. The other conditions of that step are met or start later: VDD and VDDQ are one net, VREF is half of it, there is no slope back, and the 200 us with RESET low count from **stable** power, so after 1.36 V.
- **RESET of the SoC rises while +1V35 still waits at about 0.9 V.** H p55 wants every rail inside 90 to 110 % of its nominal value 8 ms before RESET (T2). 0.9 V is 66 % of 1.36 V, so this rail cannot meet T2 as it is written, and BRINGUP.md 11.10 can only show that its first step is over by then. Every board with this PMIC whose loader sets the voltage does the same. The boot ROM and SPL run from SRAM and do not use the DRAM. No statement of Allwinner covers it. The first owner decision of 30 Dec does not name it, so it has its own row above; the second set does (point A, Q7): accepted, not proven.
- **RESET is low the whole time.** The ball U1.U21 is high impedance at reset (H p22) and RD6 (10k) pulls it to GND. RESET is asynchronous (D p8), and the DRAM starts its own set-up only when it rises (Winbond 8.2.1 step 2), long after 1.36 V. That speaks for no harm. **It is an argument, not a statement of a maker.**
- **The Samsung sheet itself (D) has no power-up sequence and no ramp time.** It only says: VDD and VDDQ within 300 mV of each other, VREF at most 0.6 VDDQ, free up to 300 mV while they are under 500 mV (p10); RESET active low (p8). All met. Its separate document "DDR3 device operation" could not be opened.
- **Every H616 or H618 board with this PMIC that waits at 0.9 V does the same**, and so do boards with another PMIC whose loader sets the DRAM supply, as in the log above. Support, not proof.
- **What settles it:** the capture and the memory test of BRINGUP.md 11.24, which also says what to do if the rise is over 200 ms and the memory test passes.

### 2b. Capacitance (R4.07)
Effective value: Samsung's typical bias curve at the rail voltage. No tolerance, temperature or ageing taken off. Distances to the balls are checked on the layout.

| Rail | Netlist | Guidance (source) | Ours, nominal -> effective | Basis | Result |
|---|---|---|---|---|---|
| VDD_CPU | C53 22 uF, CP7, CP8, CS4 10 uF, CS5 2.2 uF (100 nF until 30 Dec) | PMIC: at least 10 uF (X p26) **near the inductor** (X p28); its circuit draws 2 x 10 uF at LX2 (X p27). **X gives no largest value** | 54.2 nominal, 27.5 uF effective without C53 | C | Value on the rail: enough. **Place: FAIL up to `h9`, no capacitor near LP2.2** (the nearest, CP8, is 18 mm away in a straight line), see below. Start and load step: scope, BRINGUP.md section 1 |
| VDD_CPU | as above | 22 uF at the DCDC **and** 22 + 3 x 2.2 = 28.6 uF at the SoC (G p9) | 54.2 uF nominal. On `h9`, with 52: 42 of them at the SoC and 0 at the DCDC | D | **The total alone is no pass.** SoC: `bulk_place.py`. DCDC: `converter_caps.py`, **FAIL on `h9`** |
| VDD_SYS + GPU | CP4, CP5, CS6 10 uF, C54 47 uF, CS7, CS22 2.2 uF | PMIC: 10 uF (X p26). No largest value | 81.4 nominal, 30 uF effective without C54 | C | PASS: value enough, and CP4 stands 0.89 mm from LP1 on `h9` |
| VDD_SYS + GPU | CS6, CP5 10 uF, C54 47 uF, CS7, CS22 2.2 uF at the SoC; CP4 10 uF at the PMIC | SoC: 2 x 22 + 2 x 2.2 uF **close to the pins** (G p9) = 48.4 uF nominal, about 44 uF at 0.94 V. For the load steps when the GPU switches its cores | 71.4 uF nominal at the SoC, 61.5 uF at 0.94 V, with CP5 at the SoC. The two 2.2 uF near the balls are section 2g | D | **PASS by value** since C54 is 47 uF (29 Dec): section 2d. Distances are checked on the layout. The GPU stays off until it is measured (BRINGUP.md section 9) |
| +1V35 | CP10, CD1, CS21 10 uF; CD2-5 1 uF; CD6-13 100 nF. CP15 1 uF is for the memory lines and not counted for the PMIC or the SoC | 10 uF at the PMIC (X p26, p28), 10 uF at the SoC (G p9) | 34.8 -> 26 uF | C | Rail: enough. **CP10 has nothing spare:** 5.14 uF typical and 3.3 uF at worst at 1.40 V, against the 10 uF nominal that X asks for. **Place: FAIL on `h9`**: CP10 4.97 mm through the copper from LP3.2, 3 asked (our choice). At the SoC `h9` has no 10 uF, nor has the reference: CD1 stands beyond the DRAM. **CS21 is new for this (30 Dec)**, at most 3 mm from U1.L11 (`control_paths.NEAR`, our own figure) |
| +1V8 | CP2 10 uF, CS12 4.7 uF (1 uF until 30 Dec), CS13 100 nF | 1 uF (X p26); 100 nF at VCC-PLL and at VCC-EFUSE (G p9) | 14.8 -> 8.3 uF; one 100 nF for four balls. X gives no largest value | C | PASS for X; one of the 100 nF parts of G is missing |
| +1V8_AVCC | C56 at U10.1, C57 at U1.H17/D18, 4.7 uF 6.3 V each (2.2 uF until 30 Dec) | 1 to 220 uF nominal, 0.5 uF effective (V p5; the nominal value allows for a loss of 50 %, V section 9.1) | 9.4 -> 3.8 uF, by the curve of the Samsung part of the same value and size | D | PASS. The bias curve of the Murata part itself was not obtained. V also asks for 2 to 500 mOhm ESR: not in the sheet of the capacitor |
| U10 input | C55 2.2 uF 16 V | 1 uF recommended, not needed for stability (V section 9.1) | 2.2 uF nominal, less at 5 V. The bias curve was not obtained | D | PASS, not needed for stability |
| VCC_IO | CP3 10 uF, CS14 1 uF, CS16-CS18 100 nF, CS19 1 uF (100 nF until 30 Dec) | 1 uF (X p26); 100 nF at each supply pin (G p9) | 12.3 -> 5.0 uF, five balls with five small parts. X gives no largest value | C | PASS. CS19 is at VCC_EPHY, for which G names no value: CHANGES.md, 30 Dec |
| VCC_PG | C12 100 nF | 100 nF (G p9) | 100 nF | D | PASS |
| PMIC inputs | CP1, CP6, CP9 22 uF 0603 10 V (C86295) | None in X | 22 -> about 6.9 uF each | P | **OPEN**, no requirement published. R1 fits 22 uF, R3 4.7 uF. Decided 28 Dec |
| SY8089 input | C40 22 uF 0603 10 V at U3.4; C44 10 uF 0603 25 V as bulk, without a distance | 22 uF drawn (B p1), one 22 uF 6.3 V ceramic (B p6); at least 10 uF (B p2) | C40: 22 -> **6.3 uF at 5.36 V, 6.5 at 5.25 V** (typical curve). Two 10 uF kept 9.4 uF together, C40 alone as 10 uF 4.7. C44 4.7 uF, plus 13.8 uF of C45 and C48 and 20.7 uF of CP1, CP6 and CP9 on the same net | C | PASS by nominal value, which is all that B names. **The price:** on `h10` C44 stands 7.4 mm away, so the pin has 6.3 uF effective instead of the 9.4 of two near parts. Ripple: see the note below |
| SY8089 output | 3 x 22, 22, 5 x 10, 4.7 uF on +3V3 | Over 22 uF (B p7), 2 x 22 uF drawn (B p1) | about 54 uF on the rail. At L2.2 on `h9`: C41 22 uF only | C | Rail: enough. **Place: FAIL on `h9`**, `converter_caps.py`. C43 moves to L2.2 |
| U8 input | C45, C48 | 4 uF effective (K p5) | 4.1 uF each with the losses of the note below | C | PASS with C45 alone. C48 counts when it gets a GND via (3.07 mm on `h9`) |
| U8 output | C46, C47, C49 | 7 uF effective (K p5); 2 x 22 uF nominal above 3.6 V (K p19); no upper limit (K p19) | C46 and C47: 8.4 uF. With the loss at a small signal as well: 5.4 uF, with C49 8.2 uF | C | PASS with C46 and C47, see the note on losses below. C49 is reserve |
| AP6212 | CW22-CW26 | Bare chip table 35 (C) | `rea/critical.json`, section mlcc | C | Values: enough. **Place: FAIL on `h9`** at UW1.9 (CW23 and CW24 without a near GND via), `converter_caps.py` |
| VRA1, VRA2 | CS9, CS10 | 470 nF (G p11) | 470 nF | D | PASS |
| DXLDO_OUT | CS8 | 220 nF (G p7) | 220 nF | D | PASS |
| PMIC VREF | CP12 | 1 uF (X p7) | 1 uF | D | PASS |
| **TYPEC2 VBUS** | CP27 100 nF behind U4 | At most 330 mV droop when a load of 10 uF and 44 Ohm is plugged in at the end of a cable; 120 uF for a hub (U PDF p205, p207) | 0.1 uF. +5V1 dips 1.7 to 2.0 V for about 12 us with a 1 m cable, 2.7 V without: section 2c | A | **FAIL, accepted by the owner on 29 Dec** at the size in section 8 row 6: only for a device plugged in behind an adapter that is already powered. The guide draws 100 nF, 10 uF and 220 uF at VBUS of both ports (G p13, section 1.11, printed 12) |

**Ripple current in C40** (B p7, `I x sqrt(D x (1 - D))`): 0.59 A at the 1.25 A peak load of U3, 0.95 A at its full 2 A. Samsung's typical curve of C86295 has 1.1 K of its own heating at 1.03 A and 1 MHz. So the current is no problem, even with C40 alone.
B p7 also says that "more than 1 pcs 22 uF" handles the ripple at 2.0 A. Read as "two or more", one is not enough for 2 A; B p1 draws a single one for the same part, and our load is 1.25 A at most. The voltage ripple at the pin is up to 44 mV at 1.25 A with 6.3 uF, 30 mV with the 9.4 uF before; the other 38 uF of the rail lower it and are not counted.

**Place of the converters' capacitors** (`tools/rescope/converter_caps.py`, checklist R4.12). The makers say "near" or "as close as possible", without a figure. **3 mm through the copper is our own choice**, and a GND via within 1.0 mm.

| Converter | Asked (source) | On `h9` | Result |
|---|---|---|---|
| LP1 of U2, VDD_SYS | 10 uF nominal (X p26, p28) | CP4 10 uF, 0.89 mm | PASS |
| LP2 of U2, VDD_CPU | the same | none. The shortest way through the copper is 24.6 mm, to C53 | **FAIL** |
| LP3 of U2, +1V35 | the same | none. CP10 10 uF 5.0 mm | **FAIL** |
| U2.2, U2.17, U2.20, input | 4.7 uF nominal at each (X p27, p28) | CP1 22 uF at 0.34, 2.26 and 1.22 mm. CP6 and CP9 have their GND vias 2.6 and 2.0 mm away and do not count | PASS |
| L2 of U3, +3V3 | over 22 uF nominal (B p7). B p8 does not list this capacitor among the parts near the IC, so only our 3 mm ask for the place | C41 22 uF, 1.81 mm | **FAIL** |
| U3.4, input | 22 uF nominal as drawn (B p1), at least 10 uF (B p2) | C40, 22 uF in the netlist since 30 Dec (C86295), 1.25 mm on `h10` | PASS. With the 10 uF that `h9` and `h10` still carry for C40 the row fails, also with C44 (20 uF). C44 is no longer asked for by name |
| L3 of U8, +5V1 | 7 uF effective (K p5) | C46, C47 8.4 uF, 1.95 and 2.12 mm | PASS |
| U8.10, input | 4 uF effective (K p5) | C45 4.1 uF, 1.95 mm | PASS, hardly any reserve |
| LW1 of UW1 | 2.02 uF effective (C p74, table 35). The sheet of the AP6212 names pins 21 and 23 only | CW22 2.54 uF, 3.00 mm | PASS, at the limit of place |
| UW1.9, input | 0.672 uF effective (C p74) | CW23 and CW24 stand at 1.37 and 0.79 mm, their GND vias 2.33 and 1.17 mm away | **FAIL** |

A capacitor near several input pins of one chip must cover the sum of the pins: 14.1 uF for the three of U2.

**Capacitors round the DRAM** (`tools/rescope/dram_caps.py`, checklist R4.13). Every supply ball of UD1 (18) and every VCC-DRAM ball of U1 (5) needs a capacitor of 0.1 uF or more within **4 mm in a straight line, our own choice**.
- **Source:** Micron TN-41-13 Rev. B p8 and 9 asks for four capacitors round the part, one in each quarter of the ball grid, "as close to the device as practical". It gives no distance. Its figure 3 has no dimensions. Scaled by the 0.8 mm ball pitch, the worst supply ball there (D7) is about 4.8 mm from a capacitor, so our 4 mm is stricter than the drawing.
- **`h9` and `h10` fail:** R9 6.44, N9 6.20, K8 5.88, G7 5.11, H9 4.92 mm. The lower half of columns 7 to 9 has no capacitor. U1 passes, its worst ball L13 has 3.21 mm.
- **What this does not say:** the reference board (Kononenko-K H616_DDR3) boots with R9 at 7.44 mm and eight balls over 4 mm. So it is a weakness against the maker's advice, not proof that the board fails.
- **10 uF at the SoC** (G p9) is asked by `bulk_place.py` now: `h9` and `h10` have none there.
- **Small capacitors at the SoC** (since 30 Dec): the sum let one 47 uF part stand for everything. `bulk_place.py` now counts the 2.2 uF parts that G p9 draws "close to SOC" as well, 3 on VDD_CPU and 2 on VDD_SYS. A larger part counts too. G gives no distance: the limit is the farthest such part of the reference board through the copper, 2.55 mm on VDD_SYS (it has 7 there) and 2.15 mm on VDD_CPU (4). **`h15a` fails:** VDD_CPU 2 of 3 (CS4, CP8 10 uF; CS5 is 100 nF), VDD_SYS 0 of 2 (CS7 is 1 uF).

**Which losses count for "effective".** Two models are in use, and they answer two questions:

| Model | Losses | CW22 at 1.45 V | C46 + C47 at 5.25 V |
|---|---|---|---|
| **The makers' minimum** (`converter_caps.py`) | tolerance, bias, 15 % heat, 5 % ageing | **2.54 uF** of 2.02 | **8.4 uF** of 7 |
| Small signal (`pdn.py`: impedance at a few mV) | the same, and the lower value at a small AC voltage | 1.4 to 1.6 uF | 5.4 to 6.4 uF |

- C p74, note 2: "Minimum capacitor value refers to the residual capacitor value after taking into account the part-to-part tolerance, DC-bias, temperature, and aging." K p17, note 2: "Capacitance tolerance and DC bias voltage derating is anticipated. The effective capacitance can vary by 20% and –50%." Neither names the small signal, so the minimum is held against the first model.
- **The bias curves are typical, not guaranteed.** In the second model both would be under the makers' figure. That is why the first board is measured: LW1 in BRINGUP.md 11.8, the load step of U8 in 11.1, VDD_CPU in section 1, VDD_SYS in 11.12. And why C49 stays.
- The section mlcc of `rea/critical.json` also takes 20 % (CW22) and 35 % (U8) for the signal: stricter than the makers ask, and kept. CW22 has 2.036 uF there, now against 2.02 instead of the rounded 2.0.

### 2c. USB hot-plug on TYPEC2
Simulated with `tools/rescope/startup_sim.py`, worst case: 8.2 uF left on +5V1, U4 passes everything for 5 us and then 0.99 A. Assumed: the response of U8 (set to TI's plot, K p25), 60 mOhm of contacts, 0.46 Ohm and 1 uH for the cable.

| Case | Dip of +5V1 | Over 330 mV for |
|---|---|---|
| Device plugged into TYPEC2 itself. U4 is off until then and rises in 0.6 ms | 0.02 V | 0 |
| Behind a powered adapter, 1 m cable | 1.7 to 2.0 V | 11 to 13 us |
| Behind a powered adapter, plugged in directly (memory stick) | 2.7 to 2.8 V | 15 to 30 us |
| 150 uF, 35 mOhm fitted (C212682, -20 %), 1 m cable | 0.26 to 0.33 V | 0 |
| The same, plugged in directly | 1.0 V | 3 to 5 us |

- **What the dip does:** HDMI 5 V and the 5 V of J1 and the header share +5V1. They fall below their limits (4.8 V and 4.75 V) for 10 to 30 us, and a device there can restart. +5V, the SoC and the SD card do not see it. +5V1 stays at about 2.2 V or more, over the 1.8 V that U5 and U9 need. What C52, C3 and CH2 hold up behind the switches was not simulated.
- **The references:** R1 has 10 uF (C5) directly on its 5 V input, R2 47 uF (C79) on the input shared with the board. Neither has a switch. R3 has no capacitor at the port. None has 120 uF. **Allwinner's guide has more:** 100 nF, 10 uF and an electrolytic of 220 uF at VBUS of each port, behind the switch SY6280 (G p13, section 1.11, printed 12). That is the case "behind U4" below.
- **What a capacitor would do:** KEMET T520B157M006ATE035, 150 uF, 6.3 V, 35 mOhm, 3528 (C212682), on USB1_VBUS beside TYPEC2. It meets the rule for a load behind a cable, with nothing to spare.
  It needs 3.5 x 2.8 mm. Its price: U4 then charges up to 180 uF at each attach. With the board at its absolute peak and 4.845 V at the plug, **+5V falls to 3.4 V and the board resets**. With the copper of h15f that already happens at 60 % of the peak; at 50 % it holds (one-point model: holds at 60 %, falls at 70 %).
  On +5V1 it works as well, but a short on J1 then resets the board at 60 % load, where it survives now. TC allows it (up to 3000 uF, table 4-2).
- **Decided 28 Dec: not fitted.** The rule protects the neighbours on a hub. Here a short dip on HDMI and J1 would be traded for a reset of the whole board. The limit is stated in README: plug the device into the adapter first, then the adapter into the board.
- **Overshoot of +5V1 after the dip: CALCULATED, NOT PROVABLE.** [BRINGUP.md 11.35](../../../firmware/BRINGUP.md#1135-overshoot-of-5v1-when-a-device-is-plugged-in), R9.38. A device plugged into an adapter that already sits on TYPEC2 pulls +5V1 down, and U8 overshoots when it recovers.
  - **Limits:** 6.0 V is the absolute maximum at VOUT of U8 (K 8.1) and at VIN and VOUT of U4, U5 and U9 (L 7.1). U4, U5 and U9 are recommended for 5.5 V.
  - With U8's cut-off **about 5.9 to 6.1 V is expected in the worst case: 6.0 V can be passed.** We cannot show that +5V1 stays under it, and these parts can break.
  - **Cases,** `startup_sim.py` of fab/droop-inputs, 32 for each way of plugging in: U8's lag 2 and 4 us (assumed); +5V1 with 11.3 uF (worst) and 19 uF (typical); U8's output 4.95 and 5.2 V; U8 at most 2.1 and 2.6 A (estimated); U4 28 and 34 mOhm. The load is 10 uF beside 44 Ohm, plugged in directly (60 mOhm, 20 nH) or through a 1 m cable (0.524 Ohm, 1 uH).

    | Peak of +5V1 | Plugged in directly | Through a 1 m cable |
    |---|---|---|
    | without U8's cut-off | 5.67 to 6.98 V | 5.29 to 6.23 V |
    | cut-off at 5.9 V, its highest threshold (K 9.3.9), acting after 0.5 us | up to 6.00 V | not calculated |
    | the same, after 1 us | up to 6.06 V | up to 5.99 V |
    | the same, after 2 us | up to 6.18 V | not calculated |

  - TI publishes no reaction time, so those times are assumed. Energy left in U8's coil is not in the model and would add up to about 0.1 V (estimate by hand). U8 cannot take current back with MODE low.
  - **Time over 5.5 V,** plugged in directly: 35 to 170 us without the cut-off, 35 to 90 us with it. **The dip before it,** same cases: up to 2.5 V, 44 to 137 us over 330 mV.
  - **HDMI pin 18 at 5.9 to 6.1 V:** over HDMI's 4.8 to 5.3 V for that time. What a display stands is not known: not provable. On the board nothing there is over a rating: CH2 10 V, CC8 16 V, ED8 starts to conduct at 6 V or more, the SoC's DDC lies behind Q4 and Q5.
  - **J1 and DP40 at 5.9 to 6.1 V:** on the board nothing is over a rating, C3 and C52 stand 16 V. Over the 5.25 V of USB; what a connected accessory stands is not known.
- **Accepted by the owner on 29 Dec at this size:** at most 2.8 V, and at most 30 us over 330 mV. `startup_sim.py` ends with an error if a later calculation is worse.

**Option of the reviewer, 29 Dec: an inductor before U4 and more ceramic on +5V1. Result: as drawn it does not work. With a freewheel diode only a board can tell.** On paper only, no schematic change.
Calculated with `tools/rescope/choke_option.py`: 10 uH with 20 Ohm across it, 0.2 Ohm, 8 to 10 uH, saturation at 2.2 to 3 A, CU4 (1.3 uF left) stays at U4.VIN, U8 with the two responses of above. The plug-in cases were repeated in ngspice and agree within 0.1 V.

| Case | Dip of +5V1, 4 x 47 uF (+23 uF) | 5 x 47 uF (+29 uF) | U4.VIN without a diode | with a diode |
|---|---|---|---|---|
| Plugged in directly | 0.31 to 0.55 V | 0.28 to 0.48 V | **7.7 to 8.2 V** | 5.5 V |
| 1 m cable | 0.27 to 0.46 V | 0.24 to 0.40 V | **7.0 to 7.4 V** | 5.5 V |
| Short at TYPEC2, 0.5 A before | 0.36 to 0.70 V | - | **9.8 to 10.6 V** | 5.4 V |

- **What breaks it:** the inductor carries 2 to 6 A when the device is full or U4 begins to limit, and that current has to go somewhere. U4 allows 6 V at VIN (L p5). A Schottky from U4.VIN back to +5V1 takes it. The model gives the diode 0.3 V + 0.1 Ohm; a small one has 0.9 V at 3 A (B5819WS, C64886), so U4.VIN comes to about 6 V again. It needs a larger diode.
- **The limit of 0.33 V:** met for the fast response of U8 with 29 uF, missed by up to 0.05 V for the slow one, with a diode. The 0.18 to 0.32 V of the reviewer assume that U8 answers stronger in proportion to the added capacitance. TI does not say so. U4.VIN also falls to about 1.1 V, under the 1.8 V that U4 needs: whether it then starts anew is not published.
- **Inductor at the limit of U4:** 0.99 A is no problem for ZETC303015D-100MT-LF (C49009100, 3 x 3 x 1.5 mm, 10 uH, 185 mOhm, 2.2 A / 3 A, 3004 at JLC). In the 5 us before U4 limits it saturates: 3.7 to 5.9 A.
- **TYPEC2 under 0.5 A:** 4.916 - 0.10 = 4.81 V, inside 4.75 V. For copper 66 mV are left instead of 165.
- **Start of U8 and stability:** 188 uF nominal more. TI: "There is no upper limit for the output capacitance value" (K p19), a longer soft start (K p11). Its table of tried filters ends at 100 uF (K table 10-1, p17). In the simulation every start holds, +5V dips no deeper, U6 is over 2 A for 0.25 instead of 0.09 ms.
- **New harm:** a short on J1 at 60 % load and 5.1 V resets the board. Today it survives that.
- **Parts and area:** GRM21BR61A476ME15L (C124129, 47 uF 10 V 0805, 202575 at JLC, -70.6 % at 5.25 V, 5.8 uF each after all losses). Five of them, the inductor and a diode with JLC's part gaps take about 42 mm2, estimated from land sizes. Neither layout has kept that free.

### 2d. VDD_SYS bulk: C54 = 47 uF, applied 29 Dec (row 5)
**What the guide asks** (G p9, section 1.4.1, text and figure): SYS and GPU share one supply, and the GPU draws a large current for a moment when it switches cores. So two 22 uF go "as close as possible to the pins". The figure draws C11, C12 22 uF 0603 and C14, C16 2.2 uF 0402, marked "Close to SOC". It gives no distance and no value under bias.
Value at 0.94 V from the makers' typical curves (25 C, 120 Hz, 0.5 Vrms for both makers; Samsung's points interpolated, Murata's read off its graph to about +/-0.5 uF). No tolerance or ageing taken off. Ripple is far below 0.5 Vrms, so all of them have less in use. The two 2.2 uF of the guide are counted in full.

| At the SoC | Nominal | At 0.94 V |
|---|---|---|
| Guide | 48.4 uF | 2 x 20.0 + 4.4 = 44.4 uF |
| Before 29 Dec: C54 22, CS6 10, CP5 10, CS7 0.1 uF | 42.1 uF | 20.0 + 8.7 + 8.7 + 0.1 = 37.5 uF |
| C54 = 47 uF of Murata, rest as it is | 67.1 uF | 40.1 + 8.7 + 8.7 + 0.1 = 57.6 uF |
| 29 Dec: CS7 = 1 uF as well | 68 uF | 40.1 + 8.7 + 8.7 + 0.9 = 58.4 uF |
| **Now, 30 Dec: CS7 and CS22 = 2.2 uF** (2.01 uF each at 0.95 V, Murata's curve) | **71.4 uF** | 40.1 + 8.7 + 8.7 + 4.0 = **61.5 uF** |
| The same with 47 uF of Samsung | 71.4 uF | 29.0 + 8.7 + 8.7 + 4.0 = 50.4 uF |
| If CP5 has to go back to the PMIC: C54 47 uF of Murata, the rest as now | 61.4 uF | 40.1 + 8.7 + 4.0 = 52.8 uF, still enough |

| 47 uF 6.3 V X5R 0603 | At 0.94 V | State at the maker | JLC, 29 Dec | Body |
|---|---|---|---|---|
| **GRM188R60J476ME15D**, Murata, C140782 | -14.6 % = **40.1 uF** | **In production** (product page) | 195713, $0.156 | 1.6 x 0.8 x 0.8, each +/-0.2 mm |
| CL10A476MQ8QRNC, Samsung, C730416 | -38.4 % = 29.0 uF | **NRND, "not recommended for new designs"**. Its successor CL10A476MQ8I3W keeps 38.2 uF, but JLC does not list it | 143422, $0.14 | the same |

- **Changed on 29 Dec:** C54 from CL10A226MQ8NRNC (C59461) to **GRM188R60J476ME15D, C140782**. It is the better one: 11 uF more, and still in production. TI names the same part for U8 (K table 10-3). Same land, same body. No other schematic change, no part moves. C53 stays.
- **Condition for the layouts:** CP5 and CS6 stay at the SoC, CP4 stays at the PMIC, which needs 10 uF (X p26). Way through copper from the pad to the nearest ball, 29 Dec: M n6q CS6 0.54, CP5 1.19, **C54 5.26 mm** (over our 5 mm of `bulk_place.py`). D base_d10 C54 4.47, **CP5 5.54, CS6 6.04 mm**, CS6 without a GND via of its own. On D r7 C54 is not joined yet.
- **Where the Murata figures come from:** product page https://pim.murata.com/en-us/pim/details/?partNum=GRM188R60J476ME15%23, opened 29 Dec 2026. It needs JavaScript, so a plain download is empty; a headless Chrome showed it. Above the part number it says "In Production".
  The graph "C-DC bias (Cap Change)", 25 C, 0.5 Vrms, was measured in pixels: -5.9 % at 0.6 V, **-14.6 % at 0.94 V**, -16.6 % at 1.0 V, -44.2 % at 2 V, so 47 x 0.854 = 40.1 uF, good to about +/-0.5 uF. SHA-256 of the capture: 1b74043b455f5175583537739037cebf8c7cd0551ca4027c38e080521ed2959c.
  Size, rating and tolerance are in the reference sheet GRM188R60J476ME15-01A, 10 Jun 2026, p2 ([link](../parts-audit.md#data-sheet-links)). It has no bias curve.
- **Room for error:** CS6, CP5, CS7 and CS22 give 21.4 uF, the guide 44.4. So C54 needs 23.0 uF: **24 uF at 0.94 V, 49 % less than nominal, would still meet the guide.**
- **More for the PMIC to charge:** 81.4 instead of 52 uF nominal on DCDC1, about 70 instead of 46 uF at 0.94 V. X p26 asks for at least 10 uF. It gives **no largest value, no soft-start time and no current limit** of a DCDC, so no calculation can show that it starts. Measured on the first board with limits: [BRINGUP.md 11.12](../../../firmware/BRINGUP.md#1112-start-and-load-step-of-vdd_sys-with-c54).
- **Second source:** the Samsung part, 50.4 uF in all, still over the 44.4 uF of the guide. Only for boards built from stock.
- Working boards have less: R2 14.5 uF at the SoC and 20 uF at the PMIC, R3 44.3 uF in all. Both read from their schematics.

### 2e. CC7 stays 10 uF 0402
Decided by the coordinator, 29 Dec: CC7 at U5.B1 stays C315248. An 0201 is dropped: the best one found keeps 0.59 uF at 5.25 V before tolerance and ageing, and our check asks for 1.0 uF effective (`make_critical.py`).

### 2f. +5V with CP26 = T520 100 uF: start, hold-up, pulse current, 30 Dec 2026
Calculated, not measured. Two models that share no code: ours, `startup_sim.py` (ngspice), and that of a second agent.

**U8 at plug-in.** U8 starts at 3.83 to 4.32 V on +5V and stops at 3.47 to 3.94 V (TI SLVSEU9D p6 with R52, R53; the highest stop is 3.943 V with 1 %, 200 ppm/K over 60 K and 0.2 uA). After a stop it needs its start voltage again. 3840 corners: four U8 (start and stop at 4.32/3.94, 4.32/3.70, 4.09/3.94 and 3.83/3.47 V), PMIC rails after 0 to 64 ms, in steps of 0.05 ms up to 1 ms and of 0.02 ms from 0.3 to 0.6 ms, 1.7 to 4 A from U8, idle or half the peak load, 75 % efficiency, 4.845 V at the plug, U6 at its lowest limit.

| | Capacitors nominal | Capacitors low |
|---|---|---|
| Lowest +5V after it has passed 93 % of the plug voltage, 4.5 V | 4.21 V | **4.00 V** |
| Its corner: PMIC after / U8 gives / U8 starts and stops at | 0.75 ms / 2.2 A / 4.32, 3.94 V | 0.40 ms / 2.2 A / 4.32, 3.70 V |
| The same for a U8 that starts at 4.32 V and stops at 3.94 V | 4.21 V | 4.06 V |
| Lowest +5V from the first start of U8 on, before 93 % | 3.41 V | 3.42 V |
| Starts of U8 in all | 1 to 6 | 1 to 5 |
| Corners that do not come up | **none** | **none** |
| +5V1 at the end | 5.04 V | 5.04 V |

- "Low": CP26 -20 % (80 uF), ceramics on +5V 48.4 uF (152 nominal), behind U8 69 (96) and behind U3 123 uF (145).
- **0.06 V are left to 3.94 V, in a calculated model with assumed efficiencies.** The U8 of that corner stops only at 3.70 V. The one that stops at 3.94 V has 0.12 V over its own stop.
- **At 70 % efficiency, outside the sweep, calculated again for h15f:** every one of the 3840 corners comes up, with up to seven starts of U8. One-point model: 3.90 V for the U8 that stops at 3.70 V, so it goes on; 3.93 V for the one that stops at 3.94 V: it stops for a moment after 93 %, in one corner. With a path of 45 or 60 mOhm instead of 36: 3.89 and 3.90 V, and U8 does not stop. Two-point model with the copper of h15f: 4.13 V, U8 does not stop.
- **Copper of h15f (md5 1980e4c3):** the table is the one-point model, which takes +5V as one voltage. With the 35.3 mOhm of h15f between U6 and U8, and CP26 and U3 on the side of U8, the lowest voltage at U8 is 4.055 V, 0.115 V over 3.94 V; up to six starts, every corner up. The lower figure, 4.00 V, stays the one that counts. [STARTUP.md](STARTUP.md) has the copper and the output files.
- An aged or cold CP26 of 60 uF, 5 to 70 mOhm, gives 3.97 V for a U8 that stops at 3.94 V, and 3.93 V for one that stops at 3.70 V. Neither stops, both come up.
- **How often U8 starts depends on its hysteresis**, and the sheet gives no smallest one. With 4.32/3.94 V up to three starts, with 4.09/3.94 V up to six; four or more in 95 of the 960 corners of that chip. All come up, and none falls under 4.5 V after 93 %.
- The old T490 is not better: 4.01 V with low capacitors, also every corner up.
- **Correction of 30 Dec:** until then the sweep had 48 corners, skipped PMIC delays between 0 and 2 ms and used nominal capacitors, and its U8 went on without its start voltage. Its 4.32 V was too good. The next sweep, 1680 corners, gave 4.04 V and at most three starts: its steps were too coarse, and it had no chip with a small hysteresis.

**If +5V does fall under 3.94 V**, U8 can stop. +5V1 is gone until +5V is back over at most 4.32 V, then U8 starts again, in about 0.3 ms.

| +5V falls under | What stops | What the user notices |
|---|---|---|
| 3.94 V | U8 | At plug-in nearly nothing: TYPEC2 and HDMI come up a moment later. An accessory on J1 or the header loses its 5 V for a moment and may restart. Later, in use: the picture and the USB devices drop out and come back |
| 3.69 V | U3 leaves regulation, +3V3 falls | Wi-Fi and SD card can fail. At plug-in the SoC is still in reset; in use the system can hang |
| 3.0 V | the PMIC is outside its range, at 2.6 V it switches off | The board does not start, or restarts. Pull the plug and plug in again |

The other loads: U3 needs 3.69 V, with an assumed highest resistance of its switch (the sheet has 110 mOhm typical only). U10 is specified from 3.3 V in, 1.5 V over its output. The dropout of the PMIC's 3.3 V output is not published.

**Suspended 2 Jan, recalculation with U6's real behaviour:** WAIVERS.md row 38 and the start figures of this section do not count until then.

**Limits for the first board (BRINGUP 11.18, WAIVERS.md row 38):** +5V at least 3.94 V after it has passed 4.5 V, 20 of 20 starts end at 5.04 V nominal on +5V1. The number of starts of U8 is recorded, it is no limit. More than six, or a +5V1 that does not settle, is a finding. Inside the sweep, at 75 % efficiency, six is the most; seven is calculated only at 70 %. So seven starts on the first board point to a low efficiency and are recorded as a finding.

**Hold-up: time from a pulled cable until +5V is under 3.47 V.**

| | Ours | Second model |
|---|---|---|
| Board idle | 0.63 ms | **0.33 ms, this one counts** |
| Load assumed as idle, at +5V | 1.33 W | 1.86 W |
| CP26 | 80 uF, tolerance alone | 60 uF, tolerance and cold or aged |
| Before the break | 5.0 V source | 4.845 V at the plug |
| Board at its peak, 7.2 W | **0.06 ms** | 0.07 ms |
| T490, idle | 0.76 ms | 0.46 ms |

With 1.36 W the second model gives 0.46 ms. The rest of the difference is the capacitance and the voltage: the energy between the start voltage and 3.47 V, divided by the load, gives 0.61 and 0.32 ms by hand.

What needs the hold-up:

| | Needs | With 0.33 / 0.06 ms |
|---|---|---|
| Saving data at a loss of power | nothing is built for it: no power-fail signal, no routine | A write to the SD card can be lost, as before. README says to shut down first |
| Breaks of 1 ms and longer, BRINGUP 11.13 | a clean restart, no ride-through | The board stops and restarts, as with the T490 |
| A bad contact for up to 60 us, 4.9 W | +5V over 3.0 V (PMIC), 3.69 V (U3), 3.94 V (U8) | 3.72 V (T490: 3.66 V). SoC and +3V3 go on; **U8 can stop for a moment, and TYPEC2, HDMI, J1 and the header lose 5 V**. The same as before |
| The same for 20 us at 7.2 W | the same | 3.96 V at 105 mOhm: all go on, by 0.02 V. T490: 3.69 V |

**Pulse current of CP26.** Second model, contact lost for 60 us at 4.9 W and then back: 4.2 A at 70 mOhm (the highest in the sheet), 6.1 A at an assumed 5 mOhm. T490: 1.1 A. **KEMET publishes no limit for a surge or pulse current.** T2076 of 2026-12-03 says "100% surge current tested" (p1) and gives neither current nor conditions. What it does give:

| In T2076 | Value | Fits a single pulse? |
|---|---|---|
| Ripple current, p24 | 1.3 A effective, 100 kHz, 45 C; 0.7 of it from 45 to 85 C (p34) | no, it is a limit of heating. 6.1 A for 60 us in 5 mOhm is 0.01 mJ, 4.2 A in 70 mOhm 0.07 mJ, against 127 mW allowed all the time (p35) |
| Surge voltage, p36 | 13 V, tested through 33 Ohm, so 0.4 A | no, it says nothing about 6 A |

**Stated risk, not a pass:** the pulse is not proven to be allowed, and nothing found forbids it. It only comes from a bad contact under load. To settle it: ask KEMET for the current of its surge test.

### 2g. Small capacitors at VDD_CPU and VDD_SYS, resistors in the SDIO lines, 30 Dec 2026
**Calculated, not measured.** The rows and figures named h15f are from the release board (MD5 1980e4c3); the comparison before and after the change is history, from `h15a` (MD5 fb736464).

**What is asked.** Allwinner's guide (G p9) draws 2.2 uF parts "Close to SOC": three at VDD_CPU, two at VDD_SYS and GPU. It gives no distance. `bulk_place.py` counts them within our own limit, taken from the reference board. `h15a` had two at VDD_CPU and none at VDD_SYS.
**What changed.** CS5 (100 nF) and CS7 (1 uF) are 2.2 uF now, and CS22 with 2.2 uF is new at ball F13. All three are GRM035C80J225ME01D (C5140319): X6S up to 105 C, 6.3 V, 0201. **At 0.95 V 1.56 uF are left typically and 0.93 uF at worst** (small signal by Murata's impedance curve 1.71 uF, bias x 0.915, tolerance 20 %, temperature 22 %, ageing 5 %, the last one assumed).

Impedance at the worst ball in mOhm, and the dip for 1 A in 10 ns:

| Rail | 7.4 MHz | 19 MHz | 30 MHz | 50 MHz | 100 MHz | Dip |
|---|---|---|---|---|---|---|
| VDD_SYS, `h15a` as it is | 12 | 70 | 115 | 193 | 384 | 70.5 mV |
| **VDD_SYS, CS7 and CS22 2.2 uF** | 10 | 41 | 67 | 112 | 222 | 41.0 mV |
| **VDD_SYS, release board h15f** | 13 | 48 | 77 | 129 | 257 | 46.4 mV |
| VDD_SYS, reference board | 24 | 70 | 111 | 185 | 368 | 64.7 mV |
| VDD_CPU, `h15a` as it is | 27 | 40 | 87 | 148 | 287 | 56.8 mV |
| **VDD_CPU, CS5 2.2 uF** | 19 | 55 | 88 | 146 | 288 | 51.8 mV |
| **VDD_CPU, release board h15f** | 18 | 54 | 86 | 143 | 282 | 50.5 mV |
| VDD_CPU, reference board | 36 | 107 | 171 | 284 | 564 | 99.1 mV |

- **The coordinator's condition was "nowhere above the reference board". It is not met word for word.** Near 3 MHz the reference has a dip of its own. VDD_SYS is above it from 1.6 to 4.1 MHz, at most 34 against 4 mOhm at 3.1 MHz; VDD_CPU from 2.8 to 4.1 MHz, at most 7 against 5 mOhm at 3.0 MHz. **From 5 to 100 MHz both are below it.** On h15f this holds at the five frequencies of the table; near 3.1 MHz VDD_SYS still has 31 mOhm against 4.
- **Both were above it near there before the change too,** VDD_SYS with 75 against 13 mOhm at 5.0 MHz. The coordinator decided for the change knowing this.
- **Worse than before the change:** VDD_SYS from 1.0 to 3.3 MHz, at most 33 instead of 21 mOhm at 3.0 MHz; its peak of 75 mOhm at 5.1 MHz becomes 34 at 3.1 MHz (accepted by the coordinator, 30 Dec). VDD_CPU from 2.8 to 4.3 MHz, at most 13 instead of 11 mOhm, and from 17 to 33 MHz, at most 55 instead of 39 mOhm at 19 MHz; its peak of 80 mOhm at 15.5 MHz is gone.
- **Assumed:** regulator loop 300 kHz; every capacitor at its worst; CS22 0.35 mm from its vias. The capacitors of the reference board are not known by type, so they count as the values of ours on 0402 lands, its 2.2 uF with Samsung's curve. Capacitance in the package and chip of the H616 is not published and left out.
- **CP15 stays, as return path of the memory lines:** 1 uF from +1V35 to GND, on the back at (143.81, 105.22), 0.36 mm from U1.L12. No maker's count needs it for the supply, and it was out for a day for that reason. At its old place, 9.1 mm from the nearest ball, without it the smallest margin of the commands was 142 ps, with it 603 ps (`ddr_gate.sh` on the trial of `h15e`, 31 Dec, bound with the capacitors only; the cause is ringing on DDR_CS_N). Both are above 0. **At the new place, on the release board `h15f` (md5 1980e4c3): commands 603 ps, write 133, read 92,** the same bound, `ddr_gate.sh` at commit 356f4b84. **No capacitor and no GND via leaves the board without a run of `ddr_gate.sh` on the result.**

**Resistors in CMD and D0 to D3.** 120 Ohm at the card (RS10 to RS14), 100 Ohm at the radio (RW11 to RW15), at most 7 mm of track from the contact (`control_paths.py`, our own limit). 40 MHz, U1 at its lowest drive level. Highest voltage over the supply, mirrored below 0 V:

| Direction | Limit | Without | Resistor at the contact or land | 7 mm away |
|---|---|---|---|---|
| U1 drives (35 Ohm), at the card | 0.3 V | 1.27 V on `h14` | 0.24 V | 0.04 V |
| Card drives (15 Ohm), at U1 | 0.3 V | 2.40 V | 0.02 V | 0.03 V |
| U1 drives (35 Ohm), at the radio | 0.5 V | 0.99 V | 0.15 V | 0.04 V |
| Radio drives (15 Ohm), at U1 | 0.3 V | 2.01 V | 0.06 V | 0.13 V |

- **Time on h15f:** card set-up 6.25 ns of 6 (D2) and hold 3.74 of 2 (D1); radio 7.06 (D2) and 3.83. **Hold is not provable:** no least output delay of U1 is published; the typical quarter period (H p42), 6.25 ns at 40 MHz, is used.
- **D2 of the radio is apart: the 0.15 V does not hold for it.** On the release board h15f it reaches up to **0.13 V**, with crosstalk up to **0.30 V**; with a driver of 25 Ohm up to 0.44 V, and **with crosstalk 0.61 V, over the limit of 0.5 V**. 5.1 mm of it on In3 have no GND beside them, and the return runs partly through the supply planes VDD_CPU (4.2 mm), VDD_SYS (0.6) and +3V3 (0.3) (`tools/rescope/serial_timing/run.sh`, resistors 3 %; the worse of two cases). Shared with the GND plane behind, nothing goes over the supply without crosstalk and 0.17 V with it, with 25 Ohm 0.19 and 0.36 V. When the radio drives, U1 sees up to 0.26 V of 0.3 V with crosstalk. **OPEN, not provable.**
- **If the driver of U1 had only 25 Ohm,** the card would still see 0.52 V, over its limit.
- **Low level:** RC1 (100k, on the side of U1) and the pull-up in U1 (15k, at least 12k) lift a low together by about 74 mV when U1 drives (234 Ohm), 8 of them from RC1, and by about 43 mV when the card drives (15 Ohm behind RS14), 5 of them from RC1. Calculated by hand. The limit is 0.85 V.
- **Assumed:** drivers 35 to 234 Ohm for the lowest level, 15 Ohm for the strongest card or radio; edge 0.3 ns for the peaks, up to 2 ns for the time; card 2 to 10 pF, radio and U1 2 to 5 pF. The peaks in the table above are from the lines before h15 and without neighbours switching. Time and D2 on h15f are with them and with resistors at 3 %. "7 mm" is 7.0 to 8.7 mm on most lines, 6.7 on CMD of the radio.

## 3. USB-C (R4.06)
| Check | Netlist | Requirement (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| TYPEC1 sink, both orientations | TYPEC1.A5-RP1, TYPEC1.B5-RP2 | Separate 5.1k +/-10 % per CC (USB-C specification) | 5.1k 1 % each | 9 % | D | PASS |
| TYPEC1 VBUS capacitance | C5, C58 before U6.5 | 1-10 uF (U PDF p207) | 10.1 uF nominal, 4.8 effective at 5 V | -0.1 nominal, 5.2 effective | C | PASS by the effective value. C58 (100 nF, 30 Dec) puts the nominal sum 1 % over |
| U6, capacitor at IN | C58 at U6.5 | At least 0.1 uF ceramic, closest to IN and GND; rating at least twice the input (E p60 to p62) | 100 nF, 50 V, at most 3 mm (`control_paths.NEAR`, our own figure) | 50 V is 9 times the 5.36 V of normal use and 2.5 times the 20 V of a faulty charger | D | PASS once a layout has it. On `h9` C5 is 6.54 mm away |
| U6, capacitor at OUT | C59 at U6.6 | At least 1 uF ceramic, close to the OUT pins (E p61, p63) | 10 uF 10 V, 2.3 uF effective at 5.3 V, at most 3 mm | 1.3 uF | D | PASS once a layout has it |
| eFuse enable | U6.1, RE1 374k | At least 350k to VBUS (E p8) | 374k | 24k | D | PASS |
| Overvoltage cut-off | U6.2, R47 374k, R48 100k | Threshold 1.183-1.223 V (E p9); at most 1.5 V at the pin (E p8) | 5.52 / 5.69 / 5.89 V, 1.2 us (E p11) | 0.02 V above a 5.5 V source | C | PASS |
| Coming back after that cut-off | the same | Falling threshold 1.076-1.116 V (E p9) | U6 switches on again under 5.02 / 5.17 / 5.37 V. The leakage of the pin, at most 0.1 uA (E p9), is not in these figures or in those of the cut-off: up to 0.04 V more on either side through R47 | A supply of 5.1 V +5 % holds up to 5.36 V. **After a spike over 5.52 to 5.89 V a U6 with a low threshold stays off while the supply holds over 5.02 V.** Nothing breaks. Other values of R47 and R48 do not cure it: that needs a cut-off over the 6.0 V of U3 and U8 | C | **To be asked of the owner**, section 8 |
| Input survives a wrong supply | U6.5 | 28 V abs max (E p7) | 20 V from a faulty charger; ED2 is a 24 V part | 8 V | D | PASS |
| **U6 IN, slew when a live cable is plugged in** | U6.5, C5, C58 | Rise at most 100 V/us, fall at most 10 V/us, 28 V; absolute maximum (E p7, new in Rev. C of May 2026) | It rings. Contact at 5.5 V, cable 0.05 to 1.5 uH: rise at most 28.6 V/us, peak at most 17.5 V. **Fall at most 9.3 V/us with 0.10 Ohm in the whole loop of charger and cable, 13.2 at 0.07, 18.1 at 0.05** | Rise 71 V/us, peak 10.5 V. Fall: over the limit below about 0.09 Ohm | C; loop resistance and C5 above 5 V assumed | Rise and peak PASS. **Fall: not provable.** **Accepted by the owner, not proven (30 Dec, second set, point A, Q11)**, R9.31. Only a source that is live before contact, such as a USB-A charger, with a short thick cable can pass the limit; a USB-C charger switches VBUS on after contact. No value on an existing land cures it. README tells the user how to plug in. First board: [BRINGUP.md 11.30](../../../firmware/BRINGUP.md#1130-input-voltage-when-a-live-cable-is-plugged-in) |
| U6 IN, slew at unplug and in a short | U6.5, C5, C58 | The same | Unplug at 2.96 A: 1.5 V/us. **A dead short at the plug: about 25 V/us.** Taken: 2 uF at 5 V, short 20 nH, assumed | 8.5 V/us; **-15 in the short** | A | Unplug PASS. **A dead short at the plug is over the limit: a fault, and forbidden** (README "Power", BRINGUP.md section 0) |
| Inrush | U6.7, CE1 3.3 nF | SR = 2000/C (E p30), 0.5-0.61 V/ms typical (E p12) | 0.14 A nominal, 0.05 to 0.32 A over the spread, calculated in [STARTUP.md](STARTUP.md). Then 0.1 ms at the limit of U6 while U8 and U3 start | at most 0.32 A during the ramp | C | PASS |
| TYPEC2 role | U7.3, RP4 4.7k to +3V3 | PORT high = DFP, 4.7k (T p5) | 4.7k | - | D | PASS |
| TYPEC2 controller supply | U7.12 +3V3, U7.11 GND | 2.7-5 V, ramp within 25 ms (T p4) | 3.236-3.401 V, 1.2 ms | 0.5 V | D | PASS |
| VBUS only after attach | U7.9 -> Q2 -> U4.A1, R44 100k | ID low on attach (T p5) | Off by default | - | D | PASS |
| TYPEC2 advertised current | U7 | 500 mA default (T p11) | U4 0.545 A at the lowest | +0.045 A | C | PASS |
| TYPEC2 data, both orientations | A and B contacts tied | USB 2.0 through USB-C | Tied | - | D | PASS |
| CC ESD | ED3, ED4, ED13, ED14 PESD24VF1BL | Low capacitance | 0.45 pF max | - | D | PASS |
| **VBUS surge, TYPEC1** | ED2 PESD24VF1BL | **None published:** USB Type-C R2.5 and USB 2.0 have no surge test or level (full text searched, 29 Dec), and the brief asks for an ESD table only. U6 takes 28 V (E p7) | ESD: 10 kV by IEC 61000-4-2 (C2443373 p1). Surge: 1 A at 8/20 us, at most 17 V there; over 1 A not rated. What the board makes itself (E p61, eq. 24): U6 cuts 2.96 A off with 1 uH of cable (assumed) and 4.7 uF: 5.36 + 1.4 = 6.8 V. A cable that rings at plug-in: at most 17.5 V (row "slew when a live cable is plugged in") | 10.5 V to U6 | C | PASS: no published requirement is broken. **Stated limit: a surge over 1 A is not covered.** ED2 stays, decided 28 Dec: the larger ME24VZ1UABH clamps at 28 to 35 V, over the 28 V of U6 |
| **Over-current on J1 and TYPEC2** | U9, U4 | "The host and all self-powered hubs must implement over-current protection", resettable without user action (U PDF p201) | U9 and U4 limit after 5 us and try again by themselves (L p12) | - | D | PASS |
| **Over-current report to the software** | U4.A2, U9.A2 (FLT) | "The hub must have a way to detect the over-current condition and report it to the USB software" (U PDF p201) | FLT of U4 and U9 is not connected. **It would not help much:** FLT stays open while the current is limited, also at a short. It goes low only at thermal shutdown or reverse current (L table 9-1, p15) | - | D | **FAIL, accepted by the owner on 29 Dec**: Linux does not learn of an overload. Section 8 row 18 |
| USB0/1 data ESD | ED11, ED28 on USB0, ED12, ED29 on USB1: Nexperia PESD5V0R1BSF, C461221 | The TDR reading, incident edge 400 ps, may leave 70 to 110 Ohm for at most 800 ps at a time (USB 2.0 7.1.6.2). Lines at most 3.6 V, 5.25 V if a broken cable puts VBUS on them | 0.15 pF max, 0.10 typical; V_RWM 5.0 V, as the RClamp0502A before; breakdown at least 6 V at 1 mA (p4). In the 5.25 V fault the part is 0.25 V over V_RWM and 0.75 V under its lowest breakdown, and the sheet gives no leakage there. ESD 10 kV contact. Clamping 6 V at 8 A, 9.2 V at 15 A, typical TLP figures, no limits. **It can be held on after a strike:** it falls back to 2.7 V or less (p5). Holding voltage and current are not in the sheet: 1.4 V, 16 mA and 1.24 V are figures of the same family, from excerpts of a web search, not from this part's sheet. With them a full-speed or low-speed driver holds it on until the line next goes low: one broken packet, calculated, not measured. By the maker, never on a supply (p7), so USB1_VBUS has ED30. If a broken cable holds VBUS on the line when the strike comes, the line does not go low: two faults at once, and no proof that the part survives. **Time outside the window, worst of three edge shapes** (ramp, double boxcar, Gaussian, each 400 ps from 10 to 90 %, our reading of the standard), with SoC 10 pF and open contact 0.5 pF: USB0 735 ps, USB1 762 ps, the worse side of the plug each. Lands and part +10 %: 742 and 764 ps. With +10 % line capacitance 769 and 771 ps. Pair finished at 81 Ohm (-10 %): 784 and 769 ps. **With the open contact at 1.0 pF it does not hold on USB0: 857 ps**; USB1 798 ps. With that and a pair of 81 Ohm up to 881 ps. 800 ps are reached at 79.1 Ohm finished, at 80.4 Ohm with lands and part +10 %. Sending, least over template 1: +34 and +38 mV. Copper of `h15g_d8` (md5 38b6cb6c), openings read from its fill; the cases beside the nominal one on `h15g_d7`, whose copper is the same. **Release run pending** | 65 and 38 ps in the nominal case, 16 and 29 ps in the worst of the three +/-10 % cases | A | **Calculated with assumed values, not proven.** SoC 10 pF: H gives no value, it is the guideline of USB 2.0 7.1.6.2 for a transceiver. Open contact 0.5 pF: assumed, no maker's figure found; at 1.0 pF it does not hold on USB0. **The nominal case is the condition of the order (owner, 1 Jan, point F); 1.0 pF, +10 % and the spread of production: accepted by the owner, not proven** |
| ED30 on USB1_VBUS, working voltage | ED30.1 | V_RWM 5.5 V, breakdown at least 6.5 V (TI SLVSBO7O p7). No shorted-on state: below the trigger it goes back to passive (p12) | 5.204 V highest | 0.296 V to V_RWM, 1.296 V to the breakdown | D | PASS. TPD1E05U06, C436349 |
| **ESD strike on USB1_VBUS, seen by U4** | U4.B2 behind TYPEC2, ED30, CP27 | U4: 6 V absolute maximum at VOUT (L section 7.1). L gives 2 kV HBM and nothing for a strike of 8 kV at the connector | **Estimated peak 22 to 23.5 V without the inductance of the tracks, 33 to 35 V for about 1 ns with an assumed one** (0.25 to 0.5 nH per mm, 0.3 nH a via, CP27 at 36 and 24 nF, the tracks of `h15g_d5`), and 20 to 24 V after 5 ns. **With the port switched on** U4's input, on the side of +5V1, sees about 21 V as well, over 6 V for 50 to 60 ns; +5V1 at its capacitors stays at or under 5.36 V. TI gives no rating for such a pulse: not provable. An earlier estimate, with CP27 flat above 5 V, began at 17 V. With pin 5 of the RClamp0502A, up to h15f, 21 to 30 V; without a clamp 38 V and more. 8 kV by IEC 61000-4-2 (150 pF, 330 Ohm), ED30 at its typical 9.2 V + 0.8 Ohm. CP27 has 36 nF typical and 24 nF at its worst at 5.2 V: no bias curve of its maker is at hand, taken is that of a Samsung 0201 of the same value. It ends at 5 V; above that it falls on by 18 % per volt, assumed. With the full 100 nF it would be 12.9 V, before 14.0 to 15.1 V | **-16 V and more, about -29 V for 1 ns** | A | **Over the 6 V maximum of U4, as it was before.** **Accepted by the owner, not proven (1 Jan, point G)**, for 17 to 23 V. **The higher figures are not covered, they are with the owner.** Known limit in README. ED30 makes it some 4 to 6 V better. That is an estimate and does not show that U4 survives. In the model USB1_VBUS also stays above 6 V for longer than the 5 us that were calculated: ED30 stops conducting at 9.2 V, and no load and no leakage were counted that would empty CP27. Every clamp we looked at for this line stays above 6 V |
| **Live cable pushed into TYPEC2, seen by U4** | U4.B2 behind TYPEC2, ED30, CP27 | U4: 6 V absolute maximum at VOUT (L section 7.1) | **Estimated peak 11.5 V at 5.0 V, 11.8 V at 5.25 V, 12.1 V at 5.5 V**, in the worst of our loops, 9.8 V in the best at 5.5 V: the line rings when a cable that already carries 5 V makes contact. With pin 5 of the RClamp0502A, up to h15f, 13.6 to 15.3 V. Assumed, without a source for the loop values: 5.5 V at the source is a cautious value for a USB-A charger; 0.05 to 1.5 uH and 0.05 or 0.25 Ohm in the loop, USB1_VBUS empty before, CP27 as in the row above, ED30 at its typical curve. Contact bounce is not in it | **-5.5 to -6.1 V** in the worst loop | A | **Over the 6 V maximum of U4, as it was before. No strike is needed.** **Accepted by the owner, not proven (1 Jan, point G)**, with the labels "PWR" and "USB" and as a known limit in README. It takes a supply on the wrong port: TYPEC2 is a host port and gives 5 V itself. A USB-A to C cable on a charger carries 5 V without asking, so a mistake with a normal cable is enough. A C to C cable gives no 5 V while the board is on, since TYPEC2 shows itself as a source. With the board off, U7 shows Rd (dead battery, TUSB320LI 7.3.3) and the charger switches 5 V on, but only after contact, so without this ringing |
| **Resistance VBUS to GND, TYPEC2 off** | R49 100k; output discharge of U4 | At least 72.4k while no device is attached (TC table 4-2, PDF p152) | R49 alone 100k, was 1k. U4: L contradicts itself. p1, p7 and p11 give a discharge of 150 Ohm when off, the function table on p15 says high impedance | 27.6k for R49 | D | R49: PASS. U4: **OPEN**, measure the resistance on the first board. If U4 discharges, it is far under 72.4k. That matters only for a cable that brings its own 5 V: 38 mA flow, 0.17 W in U4. If it does not, R49 empties CP27 in about 20 ms, against 650 ms allowed (TC tVBUSOFF) |
| +5V back into TYPEC1 | U6 | Blocks from 22-36 mV, 10.1 uA leakage (E p10) | Blocked | - | D | PASS |
| TYPEC2 back into +5V1 | U4 | At most 38 uA off; blocks from 44 mV or about 0.9 A on (L p7, p14) | Reaches +5V1, not +5V: U8 passes nothing back with MODE low (K p4, p13) | - | D | PASS for +5V |
| 5 V fed into J1 or the header | DP40.2, .4, J1.1, .12, .23 -> U9 -> U8.6 | as TYPEC2 | Reaches +5V1, TYPEC2 and HDMI. **Does not reach +5V and does not start the board** | Unlike a Raspberry Pi | D | Forbidden, BRINGUP.md |

## 4. Clocks, reset, boot (R5.04)
| Check | Netlist | Requirement (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| RESET, ESD part | ED16 at SW1 | RC and an ESD part at RESET (G p8, AU0511P1) | AZ5825-01F as at HDMI_5V: stand-off 5 V on a 1.8 V line, 27 pF beside CS3 100 nF, clamps at 8.5 V at 1 A | 3.2 V | D | PASS once a layout has it |
| RESET level | U1.A16, RS7 10k | VCC_PLL domain, 1.8 V (H p24); max VCC + 0.3 V (H p36); pull-up and 1 nF (G p8) | Pulled to +1V8, CS3 100 nF as R2 and R3 | same supply | D | PASS |
| PMIC I2C level | U1.C18/B18, RP5, RP7 2.2k | Pull-up to VCC-PLL (G p9) | +1V8 | same supply | D | PASS |
| PMIC I2C high level | U2.5, U2.6 | 0.7 VCC (X p10) | 1.8 V bus, supply range 1.8-3.3 V (X p10) | - | D | PASS |
| Boot straps | R38 PC3 up, R23 PC4 up, R19 PC5 down, R20 PC6 up | 1101 = SPI NOR (G p8); SD card first (HU p126) | 1101 | - | D | PASS |
| FEL | U1.B17, RS9 10k up, SW2, TP1 | Low at reset enters FEL (H p29) | Button and pad | - | D | PASS |
| Reset button | SW1 | Brief, "Bring-up access" | SW1 | - | D | PASS |
| Rail test points | TP2-TP8 | Brief | One per rail except +5V1 and ACC_5V (measure at C50, C51). List in BRINGUP.md | - | D | PASS |
| Debug UART | U1.D16 -> R8 -> DP40.8, TP14; U1.D15 -> R9 -> DP40.10, TP15 | Brief | Header and pads | - | D | PASS |
| **24 MHz load** | XS1 12 pF, CS1, CS2 18 pF | 12 pF (C5210655). G p7 asks for capacitors plus stray = load of the crystal | Per leg 18 pF + 0.72 pF lands + about 0.6 pF track (assumed) + 0 to 7 pF inside the SoC (DCXO_TRIM, default 3.5 pF, HU p287; per leg or across is not stated). With up to 3 pF inside the crystal: **11.4 to 13.1 pF** | -0.6 to +1.1 pF | A | **OPEN, 18 pF stays, decided 28 Dec.** 12 pF would give 8.4 to 10.1 pF, 1.9 to 3.6 under. R2 and R3 fit 22 pF; against it stand R1 (H618, 12 pF at a 12 pF crystal) and G (18 pF at a 16 pF one). The capacitance of the pads is not published. Measure the clock, then trim |
| 24 MHz tolerance | XS1 | +/-20 ppm at 25 C (H p38, G p7) | +/-10 ppm at 25 C (C5210655) | 10 ppm | D | PASS |
| 26 MHz load | YW1 16 pF, CW20, CW21 24 pF | 16 pF (C136078) | Per leg 24 pF + 1.40 / 1.68 pF lands + about 0.6 pF track (assumed) + 0 to 7 pF of the chip (C table 3, XTAL_XOP); the copper inside the AP6212 is not published: **13.1 to 16.6 pF** | -2.9 to +0.6 pF | A | **OPEN, 24 pF stays, decided 28 Dec.** 22 pF would give 12.1 to 15.6 pF. The final value is measured on the first board |
| 26 MHz tolerance, new | YW1 | +/-20 ppm total (C p15) | +/-10 at 25 C, +/-10 over -20 to 70 C (C136078 p1) = +/-20 ppm | **0** | D | PASS, no margin |
| **26 MHz tolerance, after a year** | YW1 | as above | + 3 ppm ageing = +/-23 ppm | **-3 ppm** | D | **FAIL** as a plain sum; 14.5 ppm as root sum of squares. N2 has a "26MHz/10ppm/12pF" crystal at its AP6212, the same class. JLC, 28 Dec: no 26 MHz 3225 part with a data sheet better than +/-10 and +/-10 ppm. Two are listed with 7 ppm (C5203629, C20612973), but their own sheets say +/-10: no gain |
| LPO accuracy | Y3.4 | +/-30 ppm (A p17) | 3.4 + 1 + 3 ppm (O p5) = 7.4, 10.4 with load change | 19.6 ppm | D | PASS |
| LPO level | Y3.4, RW9 10k, RW10 27k | 0.4-3.3 V pk-pk (A p17) | 2.04-2.13 V | 1.2 V | C | PASS |
| LPO supply rise | Y3, RW22 10k, CW27 1 uF | 1-10 ms/V up to 1.6 V (O p7) | 2.3-6.2 ms/V | 1.3 ms/V | C | PASS |
| LPO duty | Y3 | 30-70 % (A p17) | 40-60 % (O) | 10 % | D | PASS |

## 5. SoC temperature at full load, 1008 MHz cap (R7.01, R7.04)
From `tools/rescope/thermal.py`. **Not measured on our board, not a simulation.** Nothing here is a PASS: the best evidence is another board.

**What the firmware does.** Clock cap 1008 MHz, slowing down from 70 C on in steps to 480 MHz, shutdown at 105 C, DRAM refresh every 3.9 us. `firmware/tests/check_built_limits.py` confirms these four in the **built** device trees and binaries, and `tools/release.py` runs it.
**What the owner asks (28 Dec):** sustained full speed without a heatsink is not required, slowing down is fine. A condition that is calculated above a limit does not block R7.01 or R7.04, but README must list it.

### 5a. From a measured board
**The temperatures and heatsink values in 5a are an estimate, not limits.** N1: MangoPi MQ Quad, the same SoC, PMIC and DRAM type, 65 x 30 mm. 0.97 W idle and 2.21 W with four busy cores at 1.5 GHz. Without cooling in 24.4 C air it settles at about 80 C, at 1.0 to 1.2 GHz.
That is 25.2 to 33.1 C/W from the SoC to the air for the power of the whole board. The range is there because the power at 80 C was not published.
Power and temperature come from two separate tests. The review does not say how the board was cooled in the power test.
**33.1 C/W is not an upper bound.** If that board runs at 0.9 V at the lower clock, it takes about 1.5 W, which gives about 36 C/W. Then the upper ends below are 5 to 7 C higher: 86 and 101 C at 1.68 W, 105 and 120 C at 2.21 W.
Scaled to 1008 MHz with clock and voltage squared (1.02 V against an assumed 1.1 V) it takes about 1.68 W. The second row stands for radio or HDMI in use as well (assumed).

| Whole board | 25 C air | 40 C air | Against 105 C shutdown |
|---|---|---|---|
| 1.68 W, CPU at 1008 MHz for a long time | 67 to 81 C | 82 to 96 C | **OPEN**, inside |
| 2.21 W | 81 to 98 C | 96 to 113 C | **OPEN**, inside at 25 C, may shut down at 40 C |

**Heatsink for 1008 MHz without slowing down**, estimate (70 C, 33.1 C/W beside the sink, 1 C/W for the pad assumed, junction to case 13.47 C/W, H p57):

| Whole board | 25 C air | 40 C air |
|---|---|---|
| 1.68 W | at most 126 C/W, any small one | at most 24 C/W |
| 2.21 W | at most 39 C/W | at most 9 C/W: needs moving air |

**SYS power:** less than the 0.97 W of that whole board at idle, against 1.5 W of the guide for SYS with the GPU. Under load it is not known.

### 5b. Upper end, from the maxima of the design guide
Two resistances in series: junction to board 15.4 C/W (H p57, JEDEC board), board to still air 19 C/W (14 to 29, **assumed**, `docs/rescope/thermal-v385`).
CPU 0.98 W (1.13 W at 1.02 V) at 1008 MHz and 0.42 W at 480 MHz, scaled from 1.8 A at 1.1 V and 1512 MHz (G p9). The rest of the board 1.0 W: **assumed**. SYS: 0 W, or 1.50 W as in G p9 with the GPU.
DRAM interface inside the SoC, **assumed**: 0.53 W of the planned 0.95 W, or 0.94 W if the rail takes the 1 A of G p9 (1.36 W). In both the memory chip itself takes the other 0.42 W (0.31 A, D p41).
N1 shows that this is pessimistic: its CPU and SYS maxima do not occur together in a CPU test.

| Board / junction | 0.53 W, 25 C air | 0.53 W, 40 C air | 0.94 W, 25 C air | 0.94 W, 40 C air |
|---|---|---|---|---|
| 1008 MHz, SYS 0 W | 73 / 96 C | 88 / 111 C | 81 / 110 C | 96 / 125 C |
| 1008 MHz, SYS 1.5 W | 101 / 148 C | 116 / 163 C | 109 / 162 C | 124 / 177 C |
| 480 MHz, SYS 0 W | 62 / 77 C | 77 / 92 C | 70 / 91 C | 85 / 106 C |
| 480 MHz, SYS 1.5 W | 91 / 128 C | 106 / 143 C | 98 / 142 C | 113 / 157 C |

With 0.94 W only 480 MHz without SYS at 25 C stays under 105 C. What is above goes into README and does not block (owner, 28 Dec).

SoC power that holds a limit: 70 C 0.76 W / 0.32 W (25 / 40 C air), 105 C 1.77 W / 1.34 W, 110 C 1.92 W / 1.48 W.

### 5c. Result
| Check | Limit (source) | Ours | Result |
|---|---|---|---|
| Full CPU load at 1008 MHz for a long time, no heatsink | 110 C (H p35) | 67 to 96 C by 5a, up to 177 C by 5b | **OPEN** |
| The same with the cooling map | No unplanned shutdown | The CPU slows down from 70 C, to 480 MHz at the lowest | In the firmware, confirmed in the built image. Whether it is enough: next row |
| Slowest clock still under 105 C | 105 C | 5b: SYS up to 0.82 W at 25 C, 0.39 W at 40 C. With 0.94 W for the DRAM interface 0.41 W at 25 C, and at 40 C none: 106 C | **OPEN** until SYS is measured |
| DRAM case temperature | 85 C with 7.8 us refresh, 95 C with 3.9 us (D p44) | Board at most 3.16 W at 25 C air, 2.37 W at 40 C for 85 C; 3.68 and 2.89 W for 95 C | **OPEN**: 1.68 to 2.21 W stay under it, a board with radio and SD at their peak may not |
| **DRAM refresh** | as above | 3.9 us always (3867 ns at 480 MHz, read back from the built SPL) | Right up to 95 C case temperature. Nothing limits the DRAM temperature itself |

**Assumptions**: still air, open board, no case. A closed case is worse.

**What needs the final copper**: board to air (copper coverage of the outer layers, planes under U1), junction to board (number of thermal vias at the ground balls of U1; 15.4 holds for the JEDEC board only), the hot spot between U1 and UD1, which are both on the back in the present layouts, and the distance to U2, U3 and UW1. With the final board a 2-D copper model can replace the one board temperature.
**What needs a measurement**: SYS current (BRINGUP.md section 9), then this table is redone. A CPU test with the temperature read every minute replaces 5a. A heatsink on U1 needs its own height check, because the back faces the carrier or case.

### 5d. To do on the final copper (R7.01, R7.04)

Board md5 `1980e4c3`.

**Done on the release board h15f by the map below.** Repeated only if the board changes before the order. 5a and 5b do not know our copper; the map does. It is marked "calculated, not measured", with every source and assumption. Nothing below needs a real board.

| Needed from the final board | How | Replaces |
|---|---|---|
| Copper share of F.Cu, B.Cu and the ground planes, after refill | filled zones and tracks of each layer over the 65 x 30 mm | the assumed 14 / 19 / 29 C/W, `BOARD_TO_AIR` in `tools/rescope/thermal.py` |
| Number, drill and plating of the ground vias under U1, and which planes they reach | vias inside the ball field of U1 | 15.4 C/W of the JEDEC board, `JUNCTION_TO_BOARD` |
| Side of U1 and UD1, their distance, and that of both to U2, U3, U8 and UW1 | placement | one temperature for the whole board. A 2-D copper model gives the hot spot at U1 and the case of UD1 |
| Room for a heatsink on U1: free area and height | 3D check | the estimate in 5a, which knows no size |

Stays an assumption until R9: SYS current (BRINGUP.md 11.3), power of the DRAM interface and of the rest of the board. The conditions that come out above 105 C at the SoC or 95 C at the DRAM go into the list in README, "Heat".

#### Temperature map of the board
**Calculated, not measured.** `python tools/rescope/field.py BOARD.kicad_pcb --png MAP.png`, 15 minutes. Board h15f, the release board; tools at commit d4f81c73. Against h14 (md5 43e7134c) no temperature of a part moves by more than 1 K. C, middle and range of the assumptions.

| Condition | Heat | Air | U1 junction | UD1 | U2 | U3 | U8 | UW1 | Board, mean / highest | U1, sink 126 / 24 C/W | Sink 24 C/W and fan 2 m/s, U1 / UD1 / U2 / U3 / UW1 / U8 | U1 / UD1, closed case | From idle to 70 C |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Four busy cores, 1.68 W | 1.68 W | 25 C | **83** (78 to 92) | 57 (54 to 63) | 69 (64 to 76) | 59 (55 to 64) | 48 (46 to 52) | 56 (53 to 61) | 55 / 71 C | 74 / 55 C | 50 / 37 / 47 / 41 / 36 / 32 C | 100 / 74 C | 16 to 20 s |
| The same with radio and HDMI, 2.21 W | 2.21 W | 25 C | **90** (85 to 100) | 63 (59 to 69) | 79 (73 to 88) | 64 (60 to 70) | 58 (55 to 62) | 76 (71 to 83) | 63 / 79 C | 81 / 60 C | 53 / 40 / 54 / 43 / 51 / 39 C | 112 / 84 C | 15 to 19 s |
| Everything in use, 1008 MHz, SYS 0 W | 6.02 W | 25 C | **151** (140 to 186) | 111 (102 to 130) | 146 (134 to 179) | 131 (121 to 150) | 113 (105 to 127) | 134 (124 to 156) | 110 / 145 C | 136 / 96 C | 81 / 69 / 102 / 93 / 92 / 78 C | 196 / 155 C | 4 to 5 s |
| Everything in use, 1008 MHz, SYS 1.5 W | 8.06 W | 25 C | **205** (191 to 247) | 131 (121 to 153) | 187 (171 to 225) | 145 (135 to 166) | 125 (116 to 140) | 157 (145 to 180) | 131 / 185 C | 186 / 128 C | 112 / 80 / 133 / 101 / 106 / 84 C | 259 / 184 C | about 2 s |
| Everything in use, 480 MHz, SYS 0 W | 5.06 W | 25 C | **124** (115 to 156) | 100 (93 to 119) | 126 (115 to 156) | 123 (114 to 142) | 107 (100 to 121) | 122 (113 to 143) | 100 / 125 C | 112 / 80 C | 67 / 64 / 88 / 89 / 85 / 75 C | 164 / 140 C | 10 to 13 s |
| Everything in use, 480 MHz, SYS 1.5 W | 7.09 W | 25 C | **180** (167 to 218) | 122 (112 to 142) | 168 (153 to 204) | 139 (128 to 158) | 119 (111 to 134) | 146 (135 to 169) | 122 / 166 C | 162 / 113 C | 97 / 75 / 118 / 97 / 99 / 81 C | 230 / 171 C | 2 to 3 s |
| Four busy cores, 1.68 W | 1.68 W | 40 C | **97** (92 to 106) | 71 (68 to 77) | 82 (78 to 89) | 72 (69 to 77) | 62 (60 to 65) | 70 (67 to 74) | 69 / 85 C | 88 / 70 C | 65 / 52 / 62 / 56 / 51 / 47 C | 112 / 86 C | at once |
| The same with radio and HDMI, 2.21 W | 2.21 W | 40 C | **104** (98 to 113) | 76 (72 to 82) | 92 (87 to 101) | 77 (74 to 83) | 71 (69 to 76) | 89 (84 to 96) | 76 / 93 C | 95 / 74 C | 67 / 54 / 68 / 58 / 66 / 54 C | 123 / 95 C | at once |
| Everything in use, 1008 MHz, SYS 0 W | 6.02 W | 40 C | **162** (152 to 196) | 122 (114 to 141) | 158 (146 to 190) | 142 (133 to 161) | 125 (117 to 138) | 145 (136 to 166) | 122 / 156 C | 148 / 109 C | 96 / 83 / 116 / 107 / 106 / 92 C | 205 / 164 C | at once |
| Everything in use, 1008 MHz, SYS 1.5 W | 8.06 W | 40 C | **216** (202 to 256) | 142 (133 to 163) | 198 (182 to 235) | 157 (146 to 176) | 136 (128 to 150) | 168 (157 to 190) | 142 / 195 C | 198 / 142 C | 126 / 93 / 146 / 114 / 119 / 98 C | 267 / 192 C | at once |
| Everything in use, 480 MHz, SYS 0 W | 5.06 W | 40 C | **136** (127 to 167) | 112 (105 to 130) | 138 (128 to 167) | 135 (127 to 153) | 119 (112 to 132) | 134 (125 to 154) | 112 / 137 C | 124 / 94 C | 81 / 78 / 102 / 103 / 99 / 89 C | 173 / 149 C | at once |
| Everything in use, 480 MHz, SYS 1.5 W | 7.09 W | 40 C | **191** (178 to 228) | 133 (124 to 153) | 179 (165 to 214) | 150 (140 to 169) | 131 (123 to 145) | 157 (147 to 179) | 133 / 177 C | 174 / 126 C | 112 / 88 / 132 / 111 / 113 / 95 C | 238 / 179 C | at once |

[Map](field-h15f.png) for "everything in use, 1008 MHz, SYS 0 W" in 25 C air.

**Commands**, with the packages of `tools/check_design.py`; the zones of the board must be filled:

| Table | Command |
|---|---|
| Temperature map and its list | `python tools/rescope/field.py BOARD.kicad_pcb --png MAP.png` |
| U3 by efficiency, heatsinks, air temperature, heatsink with the X5R capacitors | `python tools/rescope/cooling.py BOARD.kicad_pcb REF,REF,...` |
| X5R capacitors | `python tools/rescope/field.py BOARD.kicad_pcb --lands REF,REF,...` |
| Conditions that README has to name | `python tools/rescope/heat_list.py MD5 MAP.txt LANDS.txt` |

The tool's own list, unchanged. README "What to do and what to avoid" has to name each of these conditions (owner, 28 Dec, point 3), held by `tools/rescope/heat_list.py` and a test. **Named is accepted, not passed.**

Above a limit at the hot end of the range, for the list in README:
- Everything in use, 1008 MHz, SYS 0 W, 25 C air, in C: U1 151 (140 to 186), limit 105; UD1 111 (102 to 130), limit 95; U2 146 (134 to 179), limit 125; U3 131 (121 to 150), limit 125; U8 113 (105 to 127), limit 125; UW1 134 (124 to 156), limit 125
- Everything in use, 1008 MHz, SYS 1.5 W, 25 C air, in C: U1 205 (191 to 247), limit 105; UD1 131 (121 to 153), limit 95; U2 187 (171 to 225), limit 125; U3 145 (135 to 166), limit 125; U8 125 (116 to 140), limit 125; UW1 157 (145 to 180), limit 125
- Everything in use, 480 MHz, SYS 0 W, 25 C air, in C: U1 124 (115 to 156), limit 105; UD1 100 (93 to 119), limit 95; U2 126 (115 to 156), limit 125; U3 123 (114 to 142), limit 125; UW1 122 (113 to 143), limit 125
- Everything in use, 480 MHz, SYS 1.5 W, 25 C air, in C: U1 180 (167 to 218), limit 105; UD1 122 (112 to 142), limit 95; U2 168 (153 to 204), limit 125; U3 139 (128 to 158), limit 125; U8 119 (111 to 134), limit 125; UW1 146 (135 to 169), limit 125
- Four busy cores, 1.68 W, 40 C air, in C: U1 97 (92 to 106), limit 105
- The same with radio and HDMI, 2.21 W, 40 C air, in C: U1 104 (98 to 113), limit 105
- Everything in use, 1008 MHz, SYS 0 W, 40 C air, in C: U1 162 (152 to 196), limit 105; UD1 122 (114 to 141), limit 95; U2 158 (146 to 190), limit 125; U3 142 (133 to 161), limit 125; U8 125 (117 to 138), limit 125; UW1 145 (136 to 166), limit 125
- Everything in use, 1008 MHz, SYS 1.5 W, 40 C air, in C: U1 216 (202 to 256), limit 105; UD1 142 (133 to 163), limit 95; U2 198 (182 to 235), limit 125; U3 157 (146 to 176), limit 125; U8 136 (128 to 150), limit 125; UW1 168 (157 to 190), limit 125
- Everything in use, 480 MHz, SYS 0 W, 40 C air, in C: U1 136 (127 to 167), limit 105; UD1 112 (105 to 130), limit 95; U2 138 (128 to 167), limit 125; U3 135 (127 to 153), limit 125; U8 119 (112 to 132), limit 125; UW1 134 (125 to 154), limit 125
- Everything in use, 480 MHz, SYS 1.5 W, 40 C air, in C: U1 191 (178 to 228), limit 105; UD1 133 (124 to 153), limit 95; U2 179 (165 to 214), limit 125; U3 150 (140 to 169), limit 125; U8 131 (123 to 145), limit 125; UW1 157 (147 to 179), limit 125

- **Correction of 30 Dec: the heat of "everything in use" was too low**, by 0.35 W at the peak (7.71 instead of 8.06 W). The energy balance at the plug found it. Flash and small loads of +3V3 were missing (0.16 W); U3 counted at 85 % left a part of the loss of the planned 80 % for U2 and U3 together to nobody (0.13 W); U6, copper and the reserve on +5V1 (0.06 W). Now the sum is what goes in at the plug less what leaves through TYPEC2 and HDMI, held by a test. On h12b at 25 C air, old and new, 480 MHz and SYS 1.5 W: board 119 and 122 C, SoC 177 and 180, PMIC 158 and 167, radio 143 and 146, U3 137 and 139, memory 119 and 122, U8 117 and 119. Earlier maps with the old heat: [M b25](field-m-b25.png), [D base_d25](field-d-base_d25.png).
- **Everything in use** is the planned load of 1c without a pause: CPU, DRAM, radio sending, SD card, HDMI and 0.5 A on TYPEC2, SYS at 0 W or at the planned 1.5 W. In 25 C air at 480 MHz the board gets to 100 C on average with SYS at 0 W and to **122 C with 1.5 W**. **The SoC (limit 105 C) and the memory (95 C) are then above the limit in both cases, the PMIC (125 C) too: 126 and 168 C.** The radio (125 C) is at 122 and 146 C, U8 (125 C) at 107 and 119 C.
- **What guards it:** the firmware slows down after seconds and shuts down at 105 C at the SoC. The other parts have no guard in the firmware. By their sheets U3 stops itself at 160 C (B) and the radio chip sends less when hot (C p85); the shutdown of the PMIC is off by default (1a), and nothing watches the memory.
- **U3 may exceed 125 C, it is not certain.** Its load is that of 1c: 0.566 A, each part at its maximum at the same time (radio 0.32 A, sending all the time, SD card 0.2 A, flash 0.025 A). The 0.17 A of the 3.3 V pins is not in it, because the 0.5 A on TYPEC2 uses the budget. The efficiency is not known to be better than the 85 % that BRINGUP 11.11 asks; the typical curve gives 94 to 96 %. At 480 MHz, 25 C air:

| U3, junction, 25 C air, 480 MHz | SYS 0 / 1.5 W |
|---|---|
| 45 C/W to the board, 85 % | 123 / 139 C |
| 45 C/W to the board, 94 % | 99 / 115 C |
| 130 C/W to the board, 85 % | 151 / 166 C |
| 130 C/W to the board, 94 % | 109 / 124 C |

  85 % at 45 C/W is the case of the map. 94 % is the typical curve. 130 C/W is the sheet's value to the case, taken here for the way to the board as the worst case.

- **Four busy cores alone** reach 83 C in 25 C air. N1 measured about 80 C in 24.4 C air at 1.0 to 1.2 GHz: the model is about 3 K warmer there.

**Air temperature and the 1008 MHz cap**, no heatsink, open board, h15f. Middle (range of the assumptions), air at which the SoC reaches:

| Air at which U1 reaches, at 1008 MHz | 70 C | 105 C |
|---|---|---|
| Four busy cores, 1.68 W | 10 C (0 to 16) | 49 C (39 to 54) |
| The same with radio and HDMI, 2.21 W | 2 C (-10 to 9) | 42 C (30 to 48) |
| Everything in use, 1008 MHz, SYS 0 W | below 0 C | below 0 C |
| Everything in use, 1008 MHz, SYS 1.5 W | below 0 C | below 0 C |

The second column holds if the clock stayed at 1008 MHz; slowing down lowers the heat. N1 measured 80 C where the model gives 83, see below.

- **Against the lumped model:** 1.68 W warms the board by 18 K per W on average, 5b takes 19 (14 to 29). The SoC gets hotter than in 5a, because its heat does not spread evenly.
- **A heatsink of 24 C/W** brings the SoC to 70 C at 40 C air with four busy cores, as 5a says. With everything in use at 1008 MHz and SYS 0 W it does not: 96 C, and 109 C in 40 C air. **With a fan as well** (2 m/s along both faces, assumed) SoC, memory, PMIC, converters and radio stay inside their limits in 25 C air at 480 MHz at the middle of the assumptions, also with SYS at 1.5 W: SoC 97 C, PMIC 118 C. In 40 C air that holds only with SYS at 0 W. **The X5R capacitors do not**, and at the hot end with 1.5 W neither do the SoC and the PMIC:

| Heatsink on U1, middle (hot end) | Heatsink | Fan | Air | U1, limit 105 C | U2, limit 125 C | Hottest X5R capacitor, limit 85 C |
|---|---|---|---|---|---|---|
| Four busy cores, 1.68 W | 126 C/W | none | 40 C | 88 (94) | 79 (84) | 76 (83) |
| Four busy cores, 1.68 W | 24 C/W | none | 40 C | 70 (72) | 70 (75) | 66 (70) |
| The same with radio and HDMI, 2.21 W | 126 C/W | none | 40 C | 95 (101) | 88 (96) | 83 (91) |
| The same with radio and HDMI, 2.21 W | 24 C/W | none | 40 C | 74 (76) | 80 (86) | 75 (80) |
| Everything in use, 480 MHz, SYS 0 W | 24 C/W | 2 m/s | 25 C | 67 (76) | 88 (103) | 77 (90) |
| Everything in use, 480 MHz, SYS 0 W | 24 C/W | 2 m/s | 40 C | 81 (91) | 102 (117) | 91 (104) |
| Everything in use, 480 MHz, SYS 1.5 W | 24 C/W | 2 m/s | 25 C | 97 (108) | 118 (137) | 101 (116) |
| Everything in use, 480 MHz, SYS 1.5 W | 24 C/W | 2 m/s | 40 C | 112 (122) | 132 (151) | 114 (130) |

  So README advises against everything in use also with heatsink and fan, and names 24 C/W for the busy cores.
- **Heatsink and PMIC** (h15f, 25 C air, middle, C; everything in use at 480 MHz, SYS 0 / 1.5 W; `field.py`, for the wide one both parts on one plate of 24 C/W):

| Heatsink, 25 C air, 480 MHz, SYS 0 / 1.5 W | U1 | U2 | UD1 | UW1 |
|---|---|---|---|---|
| None | 124 / 180 | 126 / 168 | 100 / 122 | 122 / 146 |
| Fan alone, 2 m/s | 95 / 146 | 97 / 133 | 72 / 89 | 93 / 112 |
| 24 C/W on U1 | 80 / 113 | 109 / 144 | 84 / 98 | 107 / 125 |
| 24 C/W on U1, fan | 67 / 97 | 88 / 118 | 64 / 75 | 85 / 99 |
| 24 C/W on U1 and U2 | 82 / 116 | 82 / 109 | 84 / 98 | 100 / 116 |
| 24 C/W on U1 and U2, fan | 69 / 101 | 69 / 93 | 64 / 75 | 81 / 94 |

  A sink on U1 alone cools U2 only through the board. For the wide one U2 has a pad of 0.5 mm with 3 W/(m K) on 3 x 3 mm, 18.5 C/W. Heights by the 3D models: U1 1.25, U2 0.76, LP1 and LP3 1.0, UW1 1.51, TYPEC1 and TYPEC2 3.23 mm. So it needs that pad, clears LP3 by 0.25 mm and has to leave out UW1 and the sockets. Its effect on the antenna is not calculated.
- **A closed case** makes the SoC about 17 K hotter with four busy cores and 40 to 54 K with everything in use.
- **How:** copper and laminate of all six layers in cells of 0.5 mm, read from the saved fills, tracks, lands and vias at 0.05 mm, with every plated barrel. The heat that a cell passes on lies between two bounds, and the middle is taken. Natural convection on both faces of a horizontal board (Goldstein, Sparrow and Jones 1973; McAdams) and radiation, each cell at its own temperature.
- **Package paths**, junction to board / to case in C/W: U1 15.4 / 13.47 (H p57), U2 6.82 / 12.32 (X p10), U8 23.4 / 36.4 (K p5), UW1 15.38 / 7.16 (C p85: the chip alone, not the module), U4 39.5 / 1.4 (L p5), U6 27.6 (E p8). U3: its sheet gives 170 to the air and 130 to the case (B p2), nothing to the board. 45 is taken from TI's converters in the same SOT23-5: [TLV62568](https://www.ti.com/lit/ds/symlink/tlv62568.pdf) 44.5 (191.6 to the air, 141.4 to the case), [TLV62569](https://www.ti.com/lit/ds/symlink/tlv62569.pdf) 41.2 (188.2, 137.5). Memory: no source, its row is the board at its lands.
- **Top of a part:** the box around its lands, exact also for a part smaller than a cell. Until 30 Dec whole cells were counted: a small part such as U4 could get no top at all, and the tool stopped. U6 and TF1 have no value for the way to the top, so all their heat goes into the board. A part of the list that does not lie on the board is an error.
- **Assumed**, with the range in brackets that makes the range of the SoC: convection +/-20 %; emissivity 0.9 (0.8 to 0.95); laminate 0.23 W/(m K) across (to 0.30); DRAM interface 0.53 W (to 0.94); efficiency 80 % for U2 and U3 together, 85 % for U3 alone, 90 % for U8; heat of plug contacts, copper and small loads spread over the board (0.46 W at the peak); how the 1.68 and 2.21 W of N1 divide among the parts. Time: 0 to 4 J/K of connectors. Case: 75 x 36 x 14 mm of plastic without vents, 4 mm of air on both sides.
- **Left out:** plugs and cables, which take heat away, and the neighbours of the board. On the earlier layouts, in cells of 0.25 mm the SoC comes out 3 to 4 K hotter and U8 up to 7 K.
- **Checked** in `tools/test_field_6l.py`: an even board, a strip heated at one end (fin of the textbook), warming up (exponential), laminate and barrels from face to face, cut copper. The SoC on the board of JESD51-7 gives 26.5 to 30.3 C/W to the air; its data sheet says 27.26 (H p57).

#### X5R capacitors against 85 C
**Calculated, not measured.** Release board h15f. `python tools/rescope/field.py BOARD.kicad_pcb --lands CP1,CP3,...`, with the 54 X5R parts that `tools/release.py` takes from the schematic. Hottest cell of the board under the lands in C, middle (hot end of the assumptions), in 25 / 40 C air, without a heatsink. X5R is specified up to 85 C.

- **With the slowdown working no X5R capacitor is over 85 C at the middle.** At the hot end 12 of the 54 are, only in 40 C air with radio and HDMI, by 1 K at most: CP1, CP2, CP3, CP5, CP6, CP8, CP9, CP15, CS4, CS6, CS12, CS19.
- **If the clock stayed at 1008 MHz**, with radio and HDMI in 40 C air, 20 are over at the middle and 31 at the hot end, CS4 by 4 K (14 K). In 25 C air none is at the middle and 4 at the hot end. With the busy cores alone 12 are at the hot end in 40 C air, CS4 with 91 C, and none in 25 C air.
- **With everything in use all 54 are over**, already in 25 C air at 480 MHz: 93 to 115 C with SYS at 0 W, 106 to 151 C with 1.5 W. These are steady values. The SoC is above its 105 C in all these cases, so the firmware switches off before they are reached; how hot the capacitors get until then is not calculated.
- **Own assumption: slowdown not below 480 MHz.** The clock falls until the SoC is at 70 C or 480 MHz is reached. What U1 and U2 take above idle goes with clock x voltage squared. Only the busy cores in 25 C air get back to 70 C; the others stay at 480 MHz with the SoC at 75 C (radio and HDMI, 25 C air), 81 and 88 C (40 C air).
- **Nine capacitors at the SoC and the PMIC are X6S, up to 105 C,** since 30 Dec and not in this table: CP12, CS5, CS7 to CS11, CS14, CS22. On h15f they stay under 105 C with four busy cores, also with radio and HDMI and in 40 C air: at most 90 C at 1008 MHz, 100 C at the hot end. **With everything in use all nine are above the limit,** already in 25 C air at 480 MHz: 109 to 116 C with SYS at 0 W, 143 to 151 C with 1.5 W (`field.py --lands` with these nine; its column "over 85 C" does not apply to them).
- **The capacitors' own heating is not in it.** Ripple current adds to these figures.
- **What it means above 85 C:** the +/-15 % of X5R no longer holds, and life gets shorter; [Murata's rule of thumb](https://www.murata.com/en-global/support/faqs/capacitor/ceramiccapacitor/qlty/0012) halves it for each 8 K. A sudden fault is not excluded by the makers. Murata: do not exceed the maximum operating temperature (GRM035R60J475ME15 p25); not following the cautions may, worst case, end in a short circuit and smoking (p24). Samsung: do not use an MLCC over it (CL05A106MQ5NUNC p34).

"Slowed": four busy cores, 1.68 W and 2.21 W before the slowdown. Sorted by the fourth column.

| Part | Busy cores, slowed | + radio and HDMI, slowed | Over 85 C, 40 C air | Busy cores, held at 1008 MHz | + radio and HDMI, held at 1008 MHz | Everything in use, 480 MHz, SYS 0 W | Everything in use, 480 MHz, SYS 1.5 W |
|---|---|---|---|---|---|---|---|
| CP1 | 57 (61) / 69 (74) | 66 (73) / 79 (86) | -6 (+1) | 64 (71) / 77 (84) | 74 (83) / 87 (96) | 115 (143) / 127 (154) | 151 (183) / 161 (193) |
| CP3 | 56 (60) / 69 (74) | 66 (73) / 79 (86) | -6 (+1) | 64 (71) / 77 (84) | 74 (83) / 87 (95) | 115 (143) / 127 (154) | 150 (182) / 161 (192) |
| CP8 | 59 (64) / 71 (78) | 65 (73) / 79 (86) | -6 (+1) | 68 (78) / 82 (91) | 76 (86) / 89 (99) | 110 (137) / 122 (148) | 147 (181) / 158 (191) |
| CS4 | 59 (64) / 71 (78) | 65 (73) / 79 (86) | -6 (+1) | 68 (78) / 82 (91) | 76 (86) / 89 (99) | 110 (137) / 122 (148) | 147 (181) / 158 (191) |
| CP9 | 56 (59) / 68 (73) | 65 (73) / 79 (86) | -6 (+1) | 63 (70) / 77 (83) | 74 (82) / 87 (95) | 114 (140) / 125 (151) | 147 (178) / 158 (188) |
| CS6 | 57 (61) / 69 (74) | 65 (73) / 79 (86) | -6 (+1) | 65 (73) / 78 (86) | 75 (84) / 88 (97) | 110 (135) / 122 (146) | 144 (174) / 155 (184) |
| CP6 | 56 (60) / 68 (73) | 65 (73) / 79 (86) | -6 (+1) | 63 (70) / 76 (83) | 73 (82) / 86 (95) | 114 (141) / 126 (152) | 148 (179) / 159 (189) |
| CP5 | 57 (62) / 69 (75) | 65 (73) / 79 (86) | -6 (+1) | 66 (75) / 79 (88) | 75 (85) / 88 (98) | 109 (136) / 121 (146) | 144 (177) / 155 (187) |
| CP15 | 59 (64) / 71 (77) | 65 (72) / 78 (85) | -7 (+0) | 68 (77) / 82 (91) | 76 (85) / 89 (98) | 110 (136) / 122 (147) | 147 (180) / 158 (190) |
| CP2 | 55 (59) / 67 (72) | 65 (72) / 78 (85) | -7 (+0) | 62 (68) / 75 (82) | 73 (81) / 86 (94) | 113 (139) / 125 (150) | 145 (175) / 156 (185) |
| CP10 | 57 (60) / 69 (74) | 65 (72) / 78 (85) | -7 (-0) | 64 (71) / 78 (85) | 74 (82) / 87 (95) | 111 (136) / 123 (147) | 145 (174) / 156 (184) |
| CS19 | 58 (62) / 70 (76) | 65 (72) / 78 (85) | -7 (+0) | 67 (75) / 80 (88) | 75 (84) / 88 (97) | 110 (136) / 122 (147) | 146 (178) / 157 (188) |
| CS12 | 59 (64) / 71 (77) | 65 (72) / 78 (85) | -7 (+0) | 68 (77) / 81 (90) | 75 (85) / 88 (98) | 109 (136) / 121 (147) | 146 (179) / 157 (189) |
| C54 | 57 (61) / 69 (74) | 65 (72) / 78 (85) | -7 (-0) | 65 (73) / 78 (86) | 74 (84) / 87 (96) | 108 (133) / 120 (144) | 142 (172) / 153 (182) |
| CS3 | 56 (60) / 68 (73) | 64 (71) / 78 (84) | -7 (-1) | 64 (71) / 77 (84) | 73 (82) / 86 (94) | 111 (136) / 123 (147) | 145 (174) / 156 (184) |
| CP11 | 56 (60) / 68 (73) | 64 (72) / 78 (85) | -7 (-0) | 63 (70) / 77 (83) | 73 (81) / 86 (94) | 113 (139) / 124 (150) | 147 (178) / 158 (187) |
| C57 | 58 (62) / 70 (76) | 64 (71) / 77 (84) | -8 (-1) | 66 (75) / 80 (88) | 74 (83) / 87 (96) | 109 (134) / 120 (145) | 144 (175) / 155 (185) |
| CP4 | 54 (58) / 67 (72) | 64 (71) / 77 (84) | -8 (-1) | 61 (68) / 75 (81) | 72 (80) / 85 (93) | 111 (136) / 123 (147) | 143 (172) / 154 (182) |
| C16 | 53 (55) / 65 (69) | 64 (70) / 77 (83) | -8 (-2) | 60 (65) / 73 (78) | 71 (79) / 85 (92) | 110 (132) / 121 (143) | 138 (163) / 149 (173) |
| CD5 | 59 (63) / 71 (77) | 64 (71) / 77 (84) | -8 (-1) | 68 (76) / 81 (89) | 74 (83) / 87 (96) | 109 (134) / 120 (145) | 144 (176) / 155 (186) |
| CS21 | 58 (62) / 70 (76) | 63 (70) / 77 (84) | -8 (-1) | 67 (75) / 80 (88) | 73 (83) / 87 (95) | 108 (133) / 120 (144) | 142 (173) / 154 (183) |
| CP7 | 57 (61) / 69 (75) | 63 (70) / 77 (83) | -8 (-2) | 66 (74) / 79 (87) | 73 (82) / 86 (95) | 106 (130) / 118 (141) | 140 (169) / 151 (179) |
| CW23 | 52 (54) / 64 (68) | 63 (69) / 76 (82) | -9 (-3) | 58 (63) / 72 (76) | 70 (77) / 83 (90) | 108 (129) / 120 (140) | 135 (157) / 146 (167) |
| C59 | 55 (58) / 67 (72) | 63 (69) / 76 (82) | -9 (-3) | 62 (68) / 75 (81) | 71 (78) / 84 (91) | 109 (133) / 121 (144) | 142 (170) / 153 (180) |
| C11 | 50 (52) / 63 (66) | 62 (68) / 75 (81) | -10 (-4) | 56 (61) / 70 (74) | 69 (76) / 82 (88) | 105 (124) / 117 (135) | 129 (150) / 140 (160) |
| C53 | 52 (55) / 65 (68) | 62 (68) / 75 (81) | -10 (-4) | 58 (63) / 72 (76) | 69 (76) / 82 (88) | 106 (127) / 118 (138) | 134 (157) / 145 (167) |
| CW22 | 50 (52) / 62 (65) | 62 (67) / 75 (81) | -10 (-4) | 56 (60) / 69 (73) | 68 (75) / 81 (88) | 104 (123) / 116 (134) | 127 (147) / 138 (157) |
| CW25 | 49 (51) / 62 (65) | 61 (67) / 74 (80) | -11 (-5) | 55 (59) / 68 (72) | 67 (74) / 80 (87) | 102 (121) / 114 (132) | 125 (145) / 136 (155) |
| C56 | 55 (59) / 67 (72) | 61 (67) / 74 (80) | -11 (-5) | 62 (69) / 76 (83) | 69 (77) / 83 (90) | 103 (126) / 115 (137) | 134 (160) / 145 (170) |
| C17 | 49 (51) / 62 (64) | 61 (66) / 74 (79) | -11 (-6) | 55 (58) / 68 (72) | 67 (73) / 80 (86) | 102 (120) / 114 (131) | 124 (143) / 135 (153) |
| CU4 | 53 (56) / 65 (69) | 60 (65) / 73 (78) | -12 (-7) | 60 (65) / 73 (79) | 67 (74) / 81 (87) | 103 (123) / 115 (134) | 132 (155) / 143 (165) |
| C5 | 51 (53) / 63 (66) | 59 (65) / 73 (78) | -12 (-7) | 57 (61) / 70 (74) | 66 (72) / 79 (85) | 101 (120) / 113 (131) | 127 (147) / 138 (157) |
| CW27 | 48 (50) / 61 (64) | 59 (65) / 73 (78) | -12 (-7) | 54 (58) / 67 (71) | 65 (71) / 78 (84) | 99 (116) / 110 (127) | 120 (138) / 131 (148) |
| C52 | 49 (51) / 62 (64) | 59 (64) / 72 (77) | -13 (-8) | 54 (58) / 68 (72) | 65 (71) / 78 (84) | 99 (116) / 110 (127) | 121 (140) / 132 (150) |
| C55 | 53 (56) / 65 (69) | 58 (63) / 71 (76) | -14 (-9) | 59 (65) / 73 (78) | 65 (72) / 78 (85) | 99 (119) / 111 (130) | 125 (147) / 136 (157) |
| CD3 | 50 (53) / 63 (67) | 55 (59) / 68 (73) | -17 (-12) | 56 (61) / 69 (74) | 61 (67) / 74 (80) | 98 (116) / 110 (127) | 118 (137) / 129 (148) |
| CD4 | 50 (53) / 63 (67) | 55 (60) / 68 (73) | -17 (-12) | 55 (61) / 69 (74) | 61 (67) / 74 (80) | 98 (116) / 110 (127) | 118 (138) / 129 (148) |
| CD2 | 50 (53) / 63 (66) | 54 (59) / 68 (72) | -17 (-13) | 55 (60) / 69 (74) | 60 (66) / 74 (79) | 98 (115) / 110 (126) | 117 (136) / 128 (146) |
| C40 | 49 (52) / 62 (66) | 54 (59) / 67 (72) | -18 (-13) | 54 (59) / 67 (72) | 59 (65) / 72 (78) | 103 (121) / 115 (132) | 119 (138) / 130 (148) |
| CD1 | 49 (52) / 62 (65) | 54 (58) / 67 (71) | -18 (-14) | 54 (59) / 68 (73) | 60 (65) / 73 (78) | 96 (112) / 108 (123) | 115 (132) / 126 (143) |
| C43 | 48 (50) / 60 (64) | 52 (56) / 66 (70) | -19 (-15) | 52 (56) / 66 (70) | 57 (62) / 71 (75) | 98 (113) / 110 (124) | 113 (129) / 124 (140) |
| C41 | 47 (50) / 60 (64) | 52 (56) / 66 (69) | -19 (-16) | 52 (56) / 65 (69) | 57 (62) / 70 (75) | 97 (113) / 109 (124) | 112 (129) / 123 (139) |
| C44 | 46 (48) / 59 (62) | 51 (54) / 64 (68) | -21 (-17) | 50 (54) / 63 (67) | 55 (60) / 69 (73) | 95 (110) / 107 (121) | 109 (124) / 120 (135) |
| CC7 | 46 (48) / 59 (61) | 50 (54) / 64 (67) | -21 (-18) | 49 (53) / 63 (67) | 55 (59) / 68 (72) | 94 (108) / 106 (120) | 107 (122) / 119 (133) |
| C3 | 45 (47) / 58 (61) | 50 (54) / 64 (67) | -21 (-18) | 50 (53) / 63 (67) | 55 (59) / 68 (72) | 95 (109) / 107 (120) | 109 (124) / 120 (134) |
| C45 | 45 (47) / 58 (60) | 50 (54) / 64 (67) | -21 (-18) | 48 (52) / 62 (65) | 54 (59) / 68 (72) | 95 (109) / 107 (120) | 108 (123) / 119 (133) |
| C48 | 45 (47) / 58 (61) | 50 (54) / 64 (67) | -21 (-18) | 49 (52) / 62 (66) | 54 (59) / 68 (72) | 95 (109) / 107 (120) | 108 (123) / 120 (134) |
| C46 | 44 (46) / 57 (60) | 50 (53) / 63 (67) | -22 (-18) | 48 (51) / 62 (65) | 54 (58) / 67 (71) | 95 (109) / 107 (120) | 107 (122) / 119 (132) |
| C47 | 44 (46) / 57 (60) | 50 (53) / 63 (67) | -22 (-18) | 48 (51) / 62 (65) | 54 (58) / 67 (71) | 95 (108) / 107 (120) | 107 (122) / 118 (132) |
| C49 | 44 (46) / 57 (60) | 50 (53) / 63 (66) | -22 (-19) | 48 (51) / 62 (65) | 54 (58) / 67 (71) | 94 (108) / 106 (120) | 107 (121) / 118 (132) |
| C50 | 44 (46) / 57 (60) | 49 (53) / 63 (66) | -22 (-19) | 48 (52) / 62 (65) | 54 (58) / 67 (71) | 94 (109) / 106 (120) | 107 (122) / 119 (133) |
| CH2 | 44 (46) / 57 (60) | 49 (53) / 63 (66) | -22 (-19) | 48 (52) / 62 (65) | 54 (58) / 67 (71) | 94 (109) / 106 (120) | 107 (122) / 118 (132) |
| CC1 | 44 (46) / 58 (60) | 49 (53) / 63 (66) | -22 (-19) | 48 (52) / 62 (65) | 54 (58) / 67 (71) | 94 (108) / 106 (119) | 107 (122) / 118 (132) |
| C4 | 44 (46) / 57 (60) | 49 (53) / 63 (66) | -22 (-19) | 48 (52) / 62 (65) | 54 (58) / 67 (71) | 93 (107) / 105 (119) | 106 (121) / 118 (132) |

### 5e. Narrow power copper

Board md5 `1980e4c3`.

**The release board h15f passes with a small margin, 0.60 of 10 K: highest rise 9.40 K, at LX2 of U2.** Limit: supply copper at most **10 K** hotter than the board around it, taken as the mean of its ground copper. The coordinator's own choice, no source. Calculated, not measured.

`python tools/rescope/necks.py BOARD.kicad_pcb`, tools at commit d4f81c73, 21 load cases, each net at its worst one, exit 0. The output, unchanged:

| Net | Worst case | Current | Drop, whole net | Highest rise, calculated | Of it the ground | Where | Heat in the net |
|---|---|---|---|---|---|---|---|
| Net-(U2-LX2) | 4.845 V, 0.17 A at J1.9 | 1.65 A | 16.4 mV | 9.40 K | 5.2 K | F at (132.4, 100.8) | 27 mW |
| Net-(U2-LX1) | 4.845 V, 0.17 A at J1.9 | 1.50 A | 8.3 mV | 8.16 K | 5.2 K | F at (132.2, 100.4) | 12 mW |
| TYPEC1_VBUS | 4.845 V, 0.17 A at J1.9 | 2.71 A | 9.3 mV | 5.94 K | 4.7 K | F at (129.5, 95.3) | 25 mW |
| GND | 4.845 V, 0.17 A at J1.9 | 3.00 A | 7.6 mV | 5.92 K | 5.2 K | In1 at (132.6, 100.3) | 34 mW |
| +5V | 4.845 V, 0.17 A at J1.9 | 2.71 A | 40.1 mV | 5.63 K | 4.2 K | F at (133.9, 93.3) | 64 mW |
| +3V3_VCC_IO | 4.845 V, 0.17 A at J1.9 | 0.20 A | 30.1 mV | 5.61 K | 5.4 K | In2 at (132.4, 97.8) | 5 mW |
| +3V3 | 4.845 V, 0.17 A at J1.9 | 0.74 A | 29.4 mV | 5.45 K | 5.0 K | In2 at (132.5, 91.6) | 17 mW |
| +1V8 | 4.845 V, 0.17 A at J1.9 | 0.10 A | 6.7 mV | 5.43 K | 5.2 K | In3 at (133.0, 93.9) | 1 mW |
| +0V9_VDD_SYS | 4.845 V, 0.17 A at J1.9 | 1.50 A | 22.0 mV | 5.40 K | 5.4 K | In4 at (132.1, 99.1) | 33 mW |
| +1V35_VCC_DRAM | 4.845 V, 0.17 A at J1.9 | 1.00 A | 21.0 mV | 5.35 K | 5.0 K | In4 at (134.3, 98.4) | 21 mW |
| Net-(U2-LX3) | 4.845 V, 0.17 A at J1.9 | 1.01 A | 2.7 mV | 5.35 K | 5.4 K | F at (133.3, 98.9) | 3 mW |
| +0V9_VDD_CPU | 4.845 V, 0.17 A at J1.9 | 1.65 A | 41.4 mV | 5.31 K | 4.9 K | In4 at (130.8, 102.7) | 67 mW |
| WL_BUCK_LX | 4.845 V, budget on 5 V pins | 0.37 A | 6.1 mV | 4.77 K | 2.6 K | B at (121.8, 111.7) | 2 mW |
| WL_BUCK_OUT | 4.845 V, budget on 5 V pins | 0.37 A | 7.0 mV | 4.57 K | 2.5 K | B at (125.5, 112.9) | 3 mW |
| USB1_VBUS | 5.1 V, 0.17 A at J1.9 | 0.01 A | 0.2 mV | 4.56 K | 4.0 K | B at (135.6, 93.2) | 0 mW |
| +5V1 | all loads | 0.58 A | 71.4 mV | 4.17 K | 3.7 K | B at (137.4, 92.9) | 38 mW |
| ACC_5V | 4.845 V, budget on 5 V pins | 0.52 A | 90.9 mV | 3.29 K | 2.3 K | In4 at (132.4, 116.5) | 45 mW |
| +1V8_AVCC | 5.1 V, 0.17 A at J1.9 | 0.10 A | 1.5 mV | 3.19 K | 3.2 K | F at (139.4, 100.8) | 0 mW |
| Net-(U3-LX) | all loads | 0.67 A | 1.3 mV | -0.67 K | -1.3 K | B at (162.8, 91.9) | 1 mW |
| Net-(U8-L2) | 5.1 V, budget on 5 V pins | 1.35 A | 3.7 mV | -1.39 K | -2.8 K | B at (174.5, 103.2) | 5 mW |
| Net-(U8-L1) | all loads | 1.20 A | 3.3 mV | -1.57 K | -2.5 K | B at (173.4, 103.2) | 4 mW |
| HDMI_5V | all loads | 0.06 A | 2.2 mV | -1.62 K | -1.8 K | B at (166.8, 93.2) | 0 mW |

- **0.6 K are left at LX2 and 1.8 K at LX1**, both at the lands of U2. All other nets stay under 6 K. Both places had fine cells in the block. On h14 (md5 43e7134c) LX2 had 9.37 K and LX1 8.43 K.
- **A rise under 0** means cooler than the mean of the ground.
- **Correction of 29 Dec: the mesh behind this table reads too high at narrow copper.** It lets the laminate carry heat only straight down. For a 0.2 mm track 0.6 mm from its ground it gives 27.6 K where the exact solution is 8.0 K. `necks.py` therefore solves the same heat again in the whole board as a block (`block.py`), and judges every net in every load case by that. The mesh only says where the block gets fine cells: wherever it has over 8 K. The limit is unchanged. On D's g1, an earlier layout, (md5 2d774d7c), in K:

| Net | Mesh | Block | Block, cells of 0.025 mm |
|---|---|---|---|
| LX2 of U2 | 11.74 | **10.49, over the limit** | 10.21 |
| LX1 of U2 | 10.85 | 9.82 | 9.51 |
| +5V | 12.02 | 7.91 | 7.77 |
| VDD_SYS | 10.05 | 7.39 | 7.26 |

- **D's next layout g8 (md5 55b73a57) passes with 8.9 K**, all 21 cases, mesh to block: LX1 10.01 to 8.86, LX2 10.01 to 8.77, +5V 10.33 to 7.13, VDD_SYS 8.70 to 6.61, +1V35 8.33 to 6.70, ACC_5V 8.42 to 3.50.
- **The block:** all six copper layers with the copper of every net, three layers in each laminate up to 0.2 mm and six in each of 0.6 mm, cells of 0.05 mm around the places looked at and 0.15 mm elsewhere. The laminate has the same 0.23 W/(m K) in all directions; along the glass it is usually better. Same heat, loads, vias, air and reference as the mesh. No solder mask and no laminate between the tracks of F.Cu and B.Cu: with laminate there LX2 comes to 9.91 K. Finer cells give less, so the cells used err to the high side.
- **Checked against known answers:** a thin strip over a ground, exact by conformal mapping: 1 % low at 0.003 mm cells, and 4 to 9 % low in conductance at 0.025 to 0.05 mm, so too warm. A track of 20 to 100 mil alone in still air, against the fit of Brooks and Adam to IPC-2152 ([Signal Integrity Journal, 8 Oct 2019](https://www.signalintegrityjournal.com/articles/1406-pcb-trace-currenttemperature-relationships-and-their-dependencies), eq. 1): within 10 % at 0.5 W/(m K), the middle of the range they give. That range, 0.4 to 0.7, moves it by -17 to +14 %.
- **How, first step:** `tools/rescope/necks.py` solves the heat on the mesh of the voltage. Each triangle makes the heat of its own current; copper and via barrels conduct it; it leaves straight through the laminate into the first ground copper above and below, only where such copper lies opposite. Copper at 85 C, k = 2.23e-8 x 358 K / rho = 369 W/(m K).
- **The ground is solved with it:** all its copper and vias, warmed by every rail at once and by its own return current. It passes the heat to the air by the highest resistance of 5b, 29 C/W for the board, spread evenly. The mean of the ground is the temperature of the board. With only the four rails over 1 A of base_d17 and 10 W/(m2 K) on both faces the ground at the +5V neck is 2.9 K warm; a separate model of the reviewer gives 1.8 to 3.3 K.
- **Load cases:** 21. All loads with J1 and the header empty; 0.52 A on J1, on the header and half on each; the whole budget at 4.845, 5.0 and 5.1 V, on the 5 V pins alone and with 0.17 A at each 3.3 V pin; 0.52 A at one 5 V pin of the header, 0.4 A at one contact of J1. The table has the worst for each net, and its largest current at one pin.
- **Loads of the PMIC rails, with their source**, the same for the heat (`LOADS` in `necks.py`) and for the voltage drops (`rea/critical.json`). Tests hold both to 1a:

| Rail and coil node | Load | Source | In the voltage drops before 29 Dec |
|---|---|---|---|
| VDD_CPU, LX2 | 1.65 A | Planning load of the ten-layer profile. 1a: 1.2 A at our cap | 1.65 A |
| VDD_SYS, LX1 | **1.5 A** | Limit of DCDC1 (X p10). No source gives the load without the GPU (1a, OPEN) | 1.10 A |
| +1V35, LX3 | **1.0 A** | 1a (G p9). 0.31 at UD1, the most it takes (D p41), and the other 0.69 at U1 | 0.70 A |
| +3V3_VCC_IO | **0.2 A** | 1a (G p9) | 0.06 A |
| +1V8 | **0.1 A** | 1a (G p9), AVCC included | 0.046 A |
| +1V8_AVCC | 0.1 A | 1a (G p9) | 0.1 A |

- **+5V follows:** the inputs of U2 take the added power at 80 % efficiency, those of the LDOs the added current. +5V and TYPEC1_VBUS then carry up to 2.7 A: over the lowest limit of U6 (2.30 A), under its highest (2.96 A). So all of it at once is only possible with a U6 that limits late.
- **Voltage drops with these loads, earlier layouts of 29 Dec: no margin is negative.** Least margin of the rail in mV, before and now. D base_d25: SYS 15.0 to 11.1, DRAM 19.6 to 15.5 at UD1 and 15.2 at the SoC (VCC_DRAM, a row of its own since 29 Dec), CPU 9.2 to 8.6, AVCC 0.5 to 0.4; +3V3_VCC_IO and +1V8 are not joined there. M b25: **SYS 8.1 to 1.3**, IO 71.6 to 18.7, CPU 18.2 to 16.4, DRAM 27.5 to 25.6 at UD1 and 20.4 at the SoC, 1.8 V 39.0 to 17.3, AVCC 1.0 to 0.7. No limit was changed.
- **The +5V side of the voltage drops keeps the balance of 28 Dec**, 0.97 A into U2, which is SYS 1.1, DRAM 0.7, IO 0.06 and +1V8 0.046 A. So do the input current, the budget for accessories, and the start-up simulation. That is on purpose, see 1c: loads together and the maximum of each rail alone are two questions.
- **Switch nodes:** effective current of load and ripple: PMIC 3 MHz (X p11, typical), U3 1 MHz, coils 30 % under their value. For U8 the peak of L3 as if it flowed all the time, 1.35 A. LW1 at 0.37 A (C p9).
- **Laminate:** read from the board file. h15f is JLC06101H-1080B: 0.0764 mm between F.Cu and In1 and between In4 and B.Cu, 0.3 mm between In1 and In2 and between In3 and In4, 0.0918 mm between In2 and In3. The figures of g1, g8 and the earlier layouts in this section were made on JLC06161H-1080A, with 0.6 instead of 0.3 mm. FR-4 at 0.23 W/(m K) ([TI SNVA419C](https://www.ti.com/lit/an/snva419c/snva419c.pdf) PDF p4), the lower of two values found; [TI SNVA183B](https://www.ti.com/lit/an/snva183b/snva183b.pdf) p8 uses 0.3. JLC gives none for this laminate.
- **Left out in both steps, makes the result too high:** heat through the parts and their leads, and the current enters a land at a spot of half its width. With every land of a surface part as one contact, the lower bound for a soldered lead, LX2 of g1 comes to 8.7 K and LX1 to 8.2 K. The tool keeps the spot: where between the two a real joint lies is not known.
- **Left out on the mesh only, too high as well:** heat into other nets and sideways in the laminate. 
- **Where the mesh reads too low:** wide copper of two nets above each other, both on the same side of the ground. The heat of the outer net then passes the laminate under the inner one as well, and the mesh does not add it. In the test case the mesh passes a board with 8.4 K that has 10.4 K. Here that can happen on B.Cu over In4, both cooled by In3. In narrow copper the sideways loss outweighs it.
- **The worst load case of the mesh need not be that of the block:** a net with a narrow and a wide track, each loaded in a case of its own, had 13.5 and 12.7 K on the mesh and about 4 and 10.6 K in the block. That is why the block solves all cases.
- **Still coarse:** copper that the mesh has under 8 K gets cells of 0.15 mm. They can read about 0.3 K low: with such cells everywhere the reviewer got -0.29 K for VDD_SYS on g8, +0.97 K for VDD_CPU, +0.64 K for LX1 and -0.04 to +0.36 K for the others. So a net over 9 K at a place without fine cells must be solved again with fine cells there. The tool does not do that by itself; no net on g1 or g8 comes near it.
- **Left out, makes the result too low:** the heat of the parts themselves. It belongs to the temperature of the board (5d), but near U1, U2 and U3 the board is warmer than its mean. The resistivity stays that of 85 C, 0.4 % more heat per K.
- **Pulses are counted:** a converter takes its current in pulses, and what differs from the mean runs between its pin and its capacitors: 0.68 A effective at U2.17, 0.61 at U2.20, 0.46 at U2.2, up to 0.36 at U3.4 and 0.46 at U8.6. They add 1.5 K to +5V on D base_d22 (9.5 K without, 11.0 K with them, and the hottest place moves to U2) and 0.03 K on M b24. The way back in the ground is not counted.
- **Checked** in `tools/test_thermal_6l.py`: a cooled strip and a ground strip heated at one end, both with a closed solution; no loss gives back the bound for cooled ends only (Kohlrausch with Wiedemann and Franz: Falcon, Castaing, Creyssels, [arXiv cond-mat/0311453v2](https://arxiv.org/abs/cond-mat/0311453), eq. 3 to 5); a 1 x 25 mm neck beside a denser spot. Half the mesh size changed the rails of base_d17 by at most 1.8 %, twice the mesh size of the ground by 0.1 K.
- **L of copper** is about 2.23e-8 at 0 C (quoted from Kittel, not checked in the book). IPC-2221 is not used: its curves are for a long track alone.
- **When the board changes:** `necks.py` runs again on it with its zones filled, in the environment of `tools/check_design.py`, 6 to 8 minutes. It exits 1 over 10 K, or when a load is not joined. Its output replaces the table and the md5 at the top.

## 6. Antenna and AP6212
Fitted since 30 Dec 2026: ANT1 Abracon AANI-CH-0070-T (C50311081), 1.0 x 0.5 x 0.40 mm (0.45 at most). Before: Johanson 2450AT07A0100001T, for which the board is laid out; no stock. Same land, same pins: 1 and 4 feed, 2 and 3 GND (AB p3). Fallback, not on the BOM: AANI-CH-0070-Q-T (C43716014), same figures, angle not seen ([CHANGES.md](CHANGES.md#ant1-stays-c50311081-with-a-written-fallback-1-jan-2027-branch-fabant1-fallback)).
Path: UW1.2 -> RF_LINE -> R10 **5.1 pF** in series -> ANT1.1/.4 with CW29 2.2 nH to GND; ANT1.2/.3 GND. CW28 at the radio side stays empty. **CW29 is a coil and R10 a capacitor**; the references stay, so that no silkscreen changes.

| Layout requirement (testable) | Source | Base layout | Result |
|---|---|---|---|
| Copper-free area 5.0 x 3.0 mm on **every** layer | J p3 | Rule areas x 145.5-150.5, y 90-93 on F, B, In1-In4 | PASS |
| Copper-free area **4.6 x 3.5 mm** on every layer | AB p2, p5 | 5.0 x 3.0 mm: 0.4 mm wider, **0.5 mm less deep** | **Not met by 0.5 mm, and it stays so.** By the loop model of 6b it shifts the antenna by at most +1.9 %. Tuned on the first board |
| Area touches the board edge, mid-edge preferred | J p3 | Edge at y = 90 | PASS |
| Antenna centre 0.95 mm from the feed-side end, 4.0 mm to the far end | J p3 | Centre 146.45, 90.85 = 0.95 mm | PASS |
| GND pad centres 0.65 mm and feed pad centres 1.25 mm from the edge | J p3 (Rev 4.1); AB p5 0.35 and 0.95 | 0.55 and 1.15 mm | **0.1 mm nearer to the edge than J**, 0.2 mm further in than AB. No tolerance is given; the parts stay, 6b |
| Pads 0.25 x 0.30 mm; ground strip, slit and feed patch | J p3, AB p5 | **Missing on every layout up to h9**, 6b | **FAIL until h11**, `tools/rescope/antenna.py` |
| 50 Ohm coplanar feed over unbroken ground | J p3 | 0.155 mm wide, about 20 mm long; must be recalculated for the final stackup | Layout check |
| Pi matching slots (shunt-series-shunt) at the antenna | J p3, AB p10 | CW28 empty, R10 5.1 pF, CW29 2.2 nH. The maker has the same two values with the coil on the radio side | PASS on the schematic; tune on the first board |
| No DC path from the RF pin of the radio to GND | A says nothing about DC on WL_BT_ANT | **CW28 stays empty**, and R10, a capacitor, separates the pin from CW29 and the antenna | PASS on the schematic. Never a coil at CW28 |
| Ground plane near 44 x 19 mm evaluation size | AB p6 | Retune on the real board | Measure |
| Band | 2400-2500 MHz (AB p2) | Channel 13 reaches 2483.5 MHz | PASS by the sheet, on the maker's board |
| AP6212 land pattern: 0.9 mm pitch, 1.125 x 0.50 mm lands, three round 0.6 mm pads | A p14 | Compare footprint | Layout check |
| No parts within 1.5 mm of the module (1.0 mm minimum) | A p21-23 | - | Layout check |
| NC pins 5,8,29,30,32,35,37,38,47 left open | A | - | Layout check |
| AP6212 RF trace or keep-out rules | **Not published in A** | - | UNKNOWN; use the rows above. Copper and parts near the module: **Accepted by the owner, not proven (30 Dec, second set, point A, Q6)**, R9.28 |

Stock at JLCPCB on 30 Dec 2026: ANT1 C50311081 43, R10 C541189 (Yageo CC0201CRNPO9BN5R1, +/-0.25 pF) 12359, CW29 C1329438 (Murata LQP03HQ2N2B02D, +/-0.1 nH, Q 20 at least at 500 MHz) 46362.

**CPL of ANT1: half a turn more than before.** JLCPCB's library footprint of C50311081 has the feed where ours has GND. `jlc_angles.HALF_TURN`; with the old angle the feed would be on GND. `tools/jlc_angles.py` refuses any other code for ANT1 until a picture shows its pin 1.

### 6b. Ground loop of the antenna, 30 Dec 2026
Board md5 `1980e4c3`.

**The release board h15f has the copper that was ordered for h11:** strip 0.4 mm wide, no copper in the slit, 0.3 mm from feed copper to strip, no part of the feed patch missing (0.004 mm2 at a corner), 3 ground vias in the strip and 1 more near the clear area. `tools/rescope/antenna.py` passes. So the column "h11, ordered" and the return loss below hold for it. The columns h9 and h11 stay as history.

**Every layout up to h9 leaves the loop of the antenna open.** It has no ground strip along the board edge, a track joins pins 2 and 3, and the feed is a thin track. No check looked for it. All antenna figures from before this section assumed the makers' copper and are void. `tools/rescope/antenna.py` now demands strip, slit and patch.

AB = Abracon AANI-CH-0070, https://www.lcsc.com/datasheet/C50311081.pdf. J p3 = Rev 4.1. In mm; "from the edge" is the board edge at y 90.

| Dimension | J p3 | AB p5 | h9 | h11, ordered | Follow |
|---|---|---|---|---|---|
| Clear ground, wide x deep, all layers | 5.0 x 3.0 | **4.6 x 3.5** | **5.0 x 3.0** | the same | J yes. **AB no**: 0.4 wider, 0.5 less deep. By the loop model that shifts AB by at most +1.9 %, 5.0 x 3.5 by -2.5 % |
| Ground strip across the clear area, from the edge | 0.1 to 0.8 | 0 to 0.5 | **none** | 0.3 to 0.7 | **Partly**: 0.4 wide instead of 0.7 and 0.5, because our copper ends 0.3 from the edge, see below |
| Slit between pins 2 and 3, to the edge | 0.1 | 0.1 | **bridged by a track** | 0.1 | Yes |
| Slit from the feed side of the clear area | 0.9 | 1.0 | 0.9 | 0.9 | J yes, AB 0.1 off |
| Ground lands from the edge | 0.5 to 0.8 | 0.2 to 0.5 | 0.4 to 0.7 | the same | Between the two, the parts stay |
| Lands, gap along and across | 0.25 x 0.30, 0.1, 0.3 | the same | the same | the same | Yes |
| Feed copper under pins 4 and 1, long x wide | 1.5 x 0.7 | 1.4 x 0.5 | **track 0.122** | 1.5 x 0.7 | Yes, J |
| Feed copper to ground strip | 0.3 | 0.3 | - | 0.3 | Yes |
| Clear below the feed copper | 1.2 | 2.2 | - | 1.3 | Yes, J |
| Ground vias round the clear area | row on three sides ("highly recommended") | row on three sides | 2 near it | 4 | **Not met.** More where the nets allow it; In2 and In4 carry +3V3 there |
| Matching parts beside the clear area | yes | yes | yes | yes | Yes |
| Board | 40 x 20 | 44 x 19 | 65 x 30 | 65 x 30 | No, so it is measured and tuned |

- **Feed patch:** the drawing decides. By estimate it takes 0.2 to 0.3 nH out of the way from CW29 to the antenna. In the model every 0.3 nH more costs 0.4 to 0.8 dB at worst.
- **Slit: 0.1 mm between the lands, at least 0.25 mm between our tracks.** The makers draw 0.1 mm all along. JLCPCB's row "Same-net track spacing 0.25 mm" holds for our tracks; for two pads of one net it lists nothing (0.15 mm is for different nets, 0.10 mm the least for the soldermask bridge). The lands fill 0.3 of the 0.4 mm, so only 0.1 mm of the slit gets wider. Estimated: 1.5 to 2.3 fF less, at most +0.2 % in frequency; return loss at worst 4.3 to 4.0 dB (Abracon) and 8.1 to 7.5 dB (Johanson). R9.10 tunes that.
- **0.3 mm to the edge** makes the strip narrower than drawn, so the loop is larger by calculation: at most -4.1 % in frequency against Johanson's board, +1.9 % against Abracon's. With 0.2 mm it would be -2.8 and +3.0 %. It stays 0.3 mm for the Abracon part. For a Johanson part 0.2 mm would be better.
- **"At most" holds for the loop alone.** The size of the board, the missing row of vias, parts nearby and a case can shift the antenna further; none of that is calculated.

**Return loss at R10.1, 2400 to 2483.5 MHz, before tuning, with the copper of h11.** `tools/rescope/antenna_match.py`. The limit is 6.0 dB.

| | Abracon: R10 5.1 pF, CW29 2.2 nH, **CW28 empty** | Johanson: R10 0 Ohm, CW28 and CW29 empty |
|---|---|---|
| **Measured by the maker**, on its own board | 7.5 / 12.5 / 7.2 dB at 2400 / 2450 / 2500 MHz, with 5.1 pF and the coil on the **radio** side (AB p6, p10) | 8.1 / 20.7 / 12.5 / 8.6 dB at 2400 / 2450 / 2480 / 2500 MHz, no matching parts (J p4) |
| **Calculated**, ground like the maker's | **4.3 dB at worst, 7.4 median** of 32 antenna models, with part tolerances | **8.1 dB**, straight from the curve |
| Calculated at the largest shift of the loop alone | +1.9 %: 2.5 dB at worst, 5.7 median | -4.1 %: 2.7 dB |
| **Assumed** | The phase, which no sheet gives (hence the models), Q of the parts, line lengths on the maker's board | The curve only moves in frequency and keeps its shape |

- **Neither is shown to reach 6.0 dB before tuning. R9.10 stays OPEN** until it is measured and tuned on the first board. No fixed set of parts reaches 6.0 dB in every corner.
- **The Johanson part stays first choice if it comes back**: its clear ground is met and it needs no matching parts. Its lead goes if our loop really sits 2 % or more low.
- **No DC path to the radio:** CW28 stays empty and R10 is a capacitor. AMPAK does not say whether a DC path at WL_BT_ANT is allowed. With the Johanson part and R10 0 Ohm the antenna itself may be such a path; its sheet does not say.
- **After a measurement**, two or three parts chosen for the measured antenna gave at least 6.3 dB in every model tried from -1 to +2 % shift, 4.6 dB at worst at -4 %. Ranges: R10 2.7 to 33 pF, CW29 coil 1.0 to 4.7 nH, CW28 empty or a capacitor of 0.5 to 2.2 pF, never a coil.

### 6a. SDIO pull-ups inside U1, and the other pull resistors at the radio and the header
RW1 to RW5 (10k from +3V3 on WL_SDIO_CMD and D0 to D3) are gone since 29 Dec. They blocked tracks between U1 and the header.

| Check | Requirement (source) | Ours | Basis | Result |
|---|---|---|---|---|
| Pull-up on CMD and D0 to D3 | 10 to 100 kOhm "during all operating states by using external pull-up resistors or properly programming internal SDIO host pull-ups" (C p54, from section 6 of the SDIO specification) | PG1 to PG5: 15 kOhm +/-20 % = 12 to 18 kOhm (H p36) | D | PASS |
| From reset until the driver runs | as above | On from reset: PG_PULL0 defaults to 0x0000_0554, that is pull-up on PG1 to PG5 (HU p711-713). SPL does not touch port G. R15 holds the radio off until Linux has set the pins | D | PASS |
| In U-Boot and Linux | as above | `bias-pull-up` in `mmc1_pins` of both device trees. `firmware/tests/check_built_limits.py` reads it in the **built** trees and fails without it | D | PASS |
| WL_SDIO_D2 when WL_REG_ON rises | High = SDIO, the default. Low = gSPI (C p57, table 18) | High by the pull-up in U1 | D | PASS. **D2 must never be pulled low**: `firmware/check_pins.py` allows only U1, RW13 (100 Ohm in series) and UW1 on the two nets of this line |
| Rise time with the pull-up alone | No limit found. The drivers are push-pull; the pull-up only holds the idle level. Linux uses open drain only for MMC memory, not for SDIO | 15 to 25 pF estimated, 18 kOhm: 0.6 to 1.0 us, 10 to 90 %. With RW1 to RW5 it was 0.2 to 0.3 us | A | Measure, BRINGUP.md 11.16 |

- **Against us:** every board with a radio that we could read fits external ones: Orange Pi Zero 2W 27k (R1), Orange Pi Zero 2 30k (its schematic, p11), MangoPi MQ-Quad 47k (R2) and Yuzuki Chameleon 47k (R3). So no known board shows that the inner ones alone are enough. The data sheets of both chips allow it. The AP6212 sheet (A) says nothing in its text.
- **For us:** RW1 to RW5 were in parallel with the inner pull-ups, which are on from reset. 10k with 15 kOhm is about 6 kOhm, under the 10 kOhm minimum. The other boards get 9.6 to 11.4 kOhm (27k to 47k with 15 kOhm), if their inner ones are on.
- **What is lost:** no pads for a repair. If step 11.16 fails, only software is left (a lower SDIO clock), or a new board.

**The other resistors.** Nothing else was removed. All of them may stand anywhere on their net, also outside the lane between U1 and the header.

| Part | Net | Could it go? |
|---|---|---|
| R15, RW21, 100k to GND | WL_REG_ON, BT_REG_ON | **No.** The radio has only 200 kOhm inside (C p55), which software can turn off (C p58). 10 uA leakage of U1 (H p36) makes 2.0 V across that, and 0.67 V with the 100k. The radio takes up to 0.80 V as low (C p61, "other digital pins", assumed for these two) |
| RC4, RC5, 10k to +3V3 | I2C1 on the header, PI7, PI8 | **No.** The bus is open drain, the pull-ups in U1 are 100 kOhm (H p36) and off after reset (HU p723) |
| R5, R6, 10k to +3V3 | BT_UART_RTS_N, BT_UART_CTS_N, PG9, PG8 | Yes, if `bias-pull-up` (100 kOhm) is added to `uart1_rts_cts_pins`. Today the device tree sets none, so they stay |
| R32, 100k to GND | AP_WAKE_BT, PG17 | Yes: the Bluetooth driver drives the line, and R2 leaves this resistor unfitted. R1 fits it |
| RC1, RC3, 100k | SDC0_CMD (PF3), SDC0_DET_N (PF6) | Yes: 15 kOhm inside (H p36), on from reset (HU p705), and G p12 allows it |
| R33, 33R in series | WL_SDIO_CLK | Not a pull resistor. Must stay **at U1**. Value: see below |
| RS10 to RS14, 120R, and RW11 to RW15, 100R, in series | SDC0 and WL_SDIO, D0 to D3 and CMD | **No**, and not pull resistors. They hold the peak voltage at the card and at the radio inside the limits by calculation: section 9 |
| R8, R9, 470R in series | UART0 on the header | Not pull resistors. Anywhere in the line |

**R33 is 33 Ohm since 30 Dec 2026, as in the guide; it was 10 Ohm.** The guide (G p13, section 1.12) asks for 33 Ohm in series and 5.6 pF to GND on the SDIO clock, both at the SoC (G p19), because this clock can disturb the radio itself.
- **Where the 10 Ohm come from:** R33 and RS4 had 10 Ohm from the first commit on. The Orange Pi Zero 2W (R1 sheet 1) has the same two parts with the same names and value. No reason of our own was written down. R1 carries an H618.
- **The other two boards have 33 Ohm:** MangoPi MQ-Quad (R2 sheet 1, H616, radio with the pinout of ours) and Yuzuki Chameleon (R3 sheet 3, H616). **None of the three has the 5.6 pF.**
- **Decided by the coordinator and applied: R33 = 33 Ohm, C295794** (Yageo RC0201FR-0733RL, 1 %, same 0201 land). With 15 pF at the radio (assumed) the clock edge comes about 0.35 ns later than with 10 Ohm, of a period of 20 ns at 50 MHz.
- **The 5.6 pF of the guide are missing on purpose.** They would need a new place at U1, and none of the three boards has them. If the radio is deaf near the clock's harmonics on the first board, the first remedy is a weaker drive of PG0 in the device tree.
- **RS4 (SD clock) is 33 Ohm since 30 Dec 2026, the same C295794; it was 10 Ohm.** The guide asks for a series resistor near the SoC there and gives no value (G p12 section 1.10, p18 section 2.9). R1 has 10 Ohm. A published H616 board that runs has 33 Ohm, and so do three drawings of the same family. At 40 MHz clock low is 9.01 ns with it, limit 7; section 9 has the figures.

## 7. HDMI
| Check | Netlist | Requirement (source) | Ours | Margin | Basis | Result |
|---|---|---|---|---|---|---|
| DDC level shift | Q4, Q5: gate VCC_IO, source HSCL/HSDA, drain connector | Standard FET shifter | Correct orientation | - | D | PASS |
| DDC low-level current | RH2, RH4 1.8k to 5 V; RH13, RH14 10k to 3.3 V | 3 mA, I2C minimum sink | 2.85 mA nominal, about 3.0 mA at 5.25 V and 1 % | 0 | C | PASS, no margin |
| DDC connector pull-up | RH2, RH4 | 1.5-2.0k (HDMI) | 1.8k 1 % | 0.18k | D | PASS |
| **DDC and HPD level at the SoC** | U1.F19, G21, G18 | These pins are in the VCC_HDMI domain (H p25), 1.8 V here. No level or tolerance is published for them | 3.3 V pull-ups on DDC, 3.21 V on HPD (RH3 10k, RH15 18k) | - | P | **Waiver W-B, accepted.** R2 (H616) is harsher: DDC pulled to 5 V through 1.8k and 100 Ohm, HPD from 5 V through 1k, straight to the same pins, read from its schematic. The guide adds that DDC and CEC have a built-in level shifter and may connect to the display directly (G p11); it does not name HPD |
| CEC | RH6 100R, RH7 27k, D17 | U1.G17 is in the VCC_HDMI domain (H p25), 1.8 V here. No level or tolerance is published | At most 3.40 V through 27k and a diode, 100 Ohm to the pin. R2 is the same: 3.3 V, diode, 27k, 100 Ohm (R2 sheets 1 and 3, checked 29 Dec). G p11: CEC has a built-in level shifter and may connect to the display directly | - | P | **Waiver 21, accepted 29 Dec** |
| TMDS ESD | ED20-27 TPESD0P2RF | 0.5 pF: TI's HDMI 2.0 part (https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf) | 0.25 pF max (C970028) | 0.25 pF | D | PASS |
| 5 V current | U5, RH12 | 55 mA to 0.5 A (HDMI) | 0.164-0.285 A limit | +0.10 / -0.21 A | C | PASS |

### Linux support for H616 HDMI
| Tree | HDMI on H616 | Evidence |
|---|---|---|
| Mainline v7.4.0 | **No** | `sun50i-h616.dtsi` has no display-engine, TCON or HDMI nodes; `sun8i_hdmi_phy.c` has no H616 entry |
| Armbian (commit 2209253d8ec3) | **Yes** | `patch/kernel/archive/sunxi-7.3/patches.drm/` 0040, 0043, 0044, 0046, 0047 (enables OPi Zero 2/3 and Chameleon); also 6.18 and 6.12. https://github.com/armbian/build |
| LibreELEC (commit b6fa79282f44) | **Yes**, with audio | `projects/Allwinner/patches/linux/` 0209, 0211-0213, 0700, 0701, 0704, 0705, 0726. https://github.com/LibreELEC/LibreELEC.tv |
| Upstream progress | Partly posted | DE33 v2, May 2026: https://lkml.iu.edu/2605.1/02532.html. PHY and TCON are to follow: https://lkml.iu.edu/2510.3/12482.html |

The image of 28 Dec builds Linux v7.4 with 17 patches of the same author (`firmware/linux/patches/series`). They have never run on this board. U-Boot v2026.10 has no H616 display driver, so it shows nothing.

## 8. Open blockers (R4.10)
Every FAIL and OPEN row above, with what closes it. Owner decision 4 of 28 Dec ([BRIEF.md](../../BRIEF.md)): rows 2, 3, 6a, 8, 8a, 9, 11 (LW1 only), 12, 15 and 16 are closed on a real board. They moved to R9 and do not block R1 to R8. The shortfalls stated in rows 2, 8 and 12 (channel 13 only) are accepted.
Owner decisions of 29 Dec: rows 6, 13 and 18 are accepted (decisions 3, 4 and 5), rows 19, 20 and 21 moved to R9 (decision 6). The owner accepts that a bad result there could cost one board. Later on 29 Dec the owner moved row 22, automatic power-on, as well. Only that point.
Owner decisions of 30 Dec: rows 23 and 24, "AVCC off while the PMIC is off" and "DDR3L start", moved to R9. The owner accepts that a bad result could cost one board, and wants no further circuit change or bench test for them before the order. The 1.0 mm board is accepted (section 10).
Owner decisions of 30 Dec, second set: row 25 moved to R9 (point A, Q7), and the points of the table "Second set of 30 Dec" below are accepted, not proven. The owner accepts that a bad result could cost the first boards, for the memory timing the whole first batch.
Owner decisions of 1 Jan 2027, answers to the third letter and points F to I: the table "Set of 1 Jan 2027" below. Accepted, not proven. The owner accepts that a bad result could cost the whole first batch, and no more boards are ordered until these tests pass.
**Still open before the order**, so R4.10 is **not** met:
- the layout conditions of rows 1, 5 and 12, the antenna layout among them;
- the temperature table for the final copper, section 5d, and the necks of the power copper, section 5e;
- the final copper in the start-up model ([STARTUP.md](STARTUP.md));
- row 6, the dip of +5V1: calculated up to 2.5 V for up to 0.15 ms, accepted were 2.8 V and 30 us. The question is still to be asked;
- the other rows of "With the owner since 1 Jan 2027" below;
- the figures of the "Set of 1 Jan 2027" on the release board: `tools/rescope/owner_bounds.py` has to find none worse than in the letter. The memory margins of section 9 must still be positive there;
- the condition for USB0 and USB1 (point F of 1 Jan) on the release board;
- the static discharge on TYPEC2's supply pin: 22 to 23.5 V, and 33 to 35 V for about 1 ns, accepted were 17 to 23 V (point G of 1 Jan).

| # | Row | Kind | What closes it | State, 30 Dec |
|---|---|---|---|---|
| 1 | 1d AVCC and VCC_TV | closed | U10, a 1.8 V +/-1 % regulator. W-A refused | Done on fab/sch-values, **if the copper holds**: 2 mV each for H17, D18 and H20, checked on the layout. H20 (VCC_TV, unused) is the tightest by the H616 sheet itself |
| 2 | 1e, 2a PMIC factory voltages and start order | OPEN | Measurement on the first board with stop rules, DCDC3.md | **R9, first board**: [BRINGUP.md 11.2](../../../firmware/BRINGUP.md#112-pmic-factory-voltages-and-start-order). The owner accepts that it could cost one board |
| 3 | 1a SYS current without the GPU | OPEN | Measurement. Firmware keeps the GPU off until then | **R9, first board**: [BRINGUP.md 11.3](../../../firmware/BRINGUP.md#113-sys-current-with-the-gpu-off) |
| 4 | 1a U3 heat with 3.3 V accessories | closed | 3.3 V pins limited to 0.17 A in README and BRINGUP.md | Done |
| 5 | 2b VDD_SYS bulk close to the pins | closed by value | C54 = 47 uF of Murata on the same land: 71.4 uF nominal at the SoC (CS7 and CS22 2.2 uF) against 48.4, section 2d | Done in the schematic, 29 and 30 Dec. The layouts take over the fields of C54; CP5 and CS6 stay at the SoC |
| 6 | 2c USB droop on TYPEC2 | FAIL behind an adapter | Stated limit in README. No 150 uF: it would trade the dip for a reset of the board | **Accepted by the owner, 29 Dec**, at the size calculated in 2c: +5V1 dips by at most **2.8 V** and is over 330 mV low for at most **30 us**. A worse value is a new question. `startup_sim.py` fails then |
| 6a | 3 VBUS to GND under 72.4k | OPEN | R49 is 100k. TI's sheet contradicts itself on the discharge of U4: measure it | **R9, first board**: [BRINGUP.md 11.4](../../../firmware/BRINGUP.md#114-resistance-of-typec2-vbus-to-gnd). The switch stays |
| 7 | 3 VBUS surge clamp ED2 | closed | No USB document sets a surge level, the brief asks for ESD, and ED2 is rated for ESD (section 3). Limit: a surge over 1 A is not covered | Closed by the coordinator, 29 Dec. Limit stated in README and BRINGUP.md |
| 8 | 4 26 MHz crystal after ageing | FAIL by sum | Trim and measure on the first board; no better part in stock | **R9, first board**: [BRINGUP.md 11.5](../../../firmware/BRINGUP.md#115-26-mhz-crystal-of-the-radio). The shortfall of 3 ppm is accepted |
| 8a | 4 load capacitors of both crystals | OPEN | 18 pF and 24 pF stay, sums in section 4. Measure both clocks and trim | **R9, first board**: [BRINGUP.md 11.6](../../../firmware/BRINGUP.md#116-load-capacitors-of-both-crystals) |
| 9 | 5 SoC temperature | OPEN | Measured power and temperature, then heatsink or stated limits | **R9, first board**: [BRINGUP.md 11.7](../../../firmware/BRINGUP.md#117-soc-and-dram-temperature). The table for the final copper (5d) stays before the order |
| 9a | 5 DRAM refresh, cooling map; 2a LPO wait | closed | All three are in the firmware, the first two confirmed in the built image | Done |
| 10 | 7 DDC and HPD level at a 1.8 V domain | closed | W-B accepted | Done |
| 11 | 1b inductor resistance, LW1 value | closed; OPEN | LP1-LP3 at 30 mOhm and L2 at 42 mOhm are inside. W-C refused. LW1 as N2: measure the 1.35 V output | LW1: **R9, first board**: [BRINGUP.md 11.8](../../../firmware/BRINGUP.md#118-output-of-the-wi-fi-buck-lw1) |
| 12 | 6 matching network, channel 13 | layout, OPEN | Measure on the first board; disable channel 13 by the country setting if needed | **R9, first board**: [BRINGUP.md 11.9](../../../firmware/BRINGUP.md#119-antenna-matching-and-channel-13). The accepted shortfall on channel 13 was that of the Johanson part; the sheet of the Abracon part covers it. **The antenna layout (section 6) must pass before the order** |
| 13 | 1c two USB devices at 0.5 A on J1 | FAIL | Stated limit in README. The brief does not ask for it | **Accepted by the owner, 29 Dec**: not required. The budget of 2.9 / 3.2 / 3.5 W stays |
| 14 | [STARTUP.md](STARTUP.md) a short on J1 or the header while the board is busy | closed | **5 V pins:** the board resets, no part is overloaded: U9 limits at 0.99 A (L), three contacts carry 1.2 A, U6 limits at 2.96 A. USB 2.0 asks for a limiter, and says that after an over-current "subsequent operation of the USB is not guaranteed" until the bus starts again "as would be done upon power-up" (U PDF p201). No source asks that the host keeps running. For the header no source sets a rule. **3.3 V pins** (J1.9, DP40.1, .17): no switch, they are +3V3 itself. U3 is C5187495, SY8089AAC, so the SY8089 and not the SY8089A (order code SY8089AAAC, B p1). At a short its output falls under 40 % and it **stays off until IN or EN is recycled** (B p7). EN follows VCC_IO, so SW1 does not bring it back: pull the plug. Until then Wi-Fi, SD card, flash, VCC_PG and U7 have no supply. An overload that is no short is not held: U3 gives 3.5 A or more (B p4), the contact of J1.9 carries 0.4 A | Closed by the coordinator, 29 Dec. Limits stated in README and BRINGUP.md |
| 15 | 2a RESET delay, AVCC order | OPEN | CS3 is 100 nF. RESET against every rail and against +1V8_AVCC on the scope | **R9, first board**: [BRINGUP.md 11.10](../../../firmware/BRINGUP.md#1110-reset-delay-and-avcc-order) |
| 16 | 1a PMIC and U8 heat, 1c input current, 1d +5V | OPEN, only an efficiency is assumed | No published curve. The rows state how bad it may be. Measure input current and temperature | **R9, first board**: [BRINGUP.md 11.11](../../../firmware/BRINGUP.md#1111-input-current-5v-heat-of-u2-and-u8) |
| 17 | 2b PMIC input capacitors | closed, no requirement published | CP1, CP6, CP9 are 22 uF 10 V, as R1 | Done |
| 18 | 3 over-current report of U4 and U9 | FAIL | Accept: the hardware protects, the software is not told. FLT on a GPIO would only be a late heat alarm | **Accepted by the owner, 29 Dec**. Stated limit in README |
| 19 | 2a VCC_IO starts together with VCC_PLL | OPEN | H p55 says "at the same time" and gives no tolerance. X gives the steps, not the order | **R9, first board**: [BRINGUP.md 11.2](../../../firmware/BRINGUP.md#112-pmic-factory-voltages-and-start-order), with limits of our own |
| 20 | [STARTUP.md](STARTUP.md) PMIC and U3 together at least 77 % efficient at full load; 1a U3 alone at least 86 % | OPEN | X publishes no efficiency, B only typical curves | **R9, first board**: [BRINGUP.md 11.11](../../../firmware/BRINGUP.md#1111-input-current-5v-heat-of-u2-and-u8) |
| 21 | [STARTUP.md](STARTUP.md) PMIC starts again after an undervoltage | OPEN | X does not publish it | **R9, first board**: [BRINGUP.md 11.13](../../../firmware/BRINGUP.md#1113-restart-after-a-short-loss-of-power) |
| 22 | 2a automatic power-on at plug-in | not proven | X calls the start source a customer option, and our lot's is not published. Boards with the same circuit start by themselves | **R9, first board**: [BRINGUP.md 11.18](../../../firmware/BRINGUP.md#1118-start-at-plug-in). The owner accepts the unknown factory setting and, if needed, a touch of TP13 for about 1 s at each plug-in |
| 23 | 2a AVCC off while the PMIC is off | OPEN | A display may push current into +1V8 through U1. No source says how much | **R9, first board**: [BRINGUP.md 11.19](../../../firmware/BRINGUP.md#1119-avcc-while-the-pmic-is-off), moved 30 Dec |
| 24 | 2a DDR3L start: +1V35 rise in at most 200 ms, CKE and clock | OPEN | Calculated 120 to 210 ms. CKE and clock cannot be probed, the memory test tells | **R9, first board**: [BRINGUP.md 11.24](../../../firmware/BRINGUP.md#1124-ddr3l-start), moved 30 Dec |
| 25 | 2a RESET of the SoC against +1V35 | not proven | Draft B26 was refused: an inference, no measurement. Measured on the first board | **R9, first board**: [BRINGUP.md 11.26](../../../firmware/BRINGUP.md#1126-reset-of-the-soc-while-1v35-is-at-its-default), accepted by the owner, not proven (30 Dec, second set, point A, Q7) |

### Second set of 30 Dec: accepted by the owner, not proven
Words of the owner: [BRIEF.md](../../BRIEF.md), "Owner decisions, 30 Dec, second set". The numbers are those of the question letters. **None of these points is a pass.** They do not block R1 to R8; a check that is red because of them stays red ([list](../../rescope/CHECKLIST.md#red-accepted-by-the-owner)). Every row that is not named here is not covered.

| Question | Point | Checklist | Step | Limit | Source of the limit |
|---|---|---|---|---|---|
| Q1 | Rise of +3V3 at the radio (`ramp-io`, `ramp-vbat`) | R9.21 | [BRINGUP.md 11.20](../../../firmware/BRINGUP.md#1120-rise-of-3v3-at-the-radio) | at least 0.040 ms, 20 of 20 plug-ins | C p83. The 20 plug-ins are our own choice |
| Q2 | Jitter of the 32 kHz clock. The sheet of Y3 gives none | R9.22 | [BRINGUP.md 11.21](../../../firmware/BRINGUP.md#1121-jitter-of-the-32768-khz-clock) | under 1 % of the period; under 1 Hz from 300 Hz to 15 kHz | C table 4; A p15. How it is measured is our reading |
| Q3 | USB at 480 Mbit/s, the impedance with assumed chip values included. **Since 1 Jan for USB2 and USB3 on J1 only**; USB0 and USB1 have point F below | R9.23 | [BRINGUP.md 11.22](../../../firmware/BRINGUP.md#1122-usb-at-high-speed) | 480M on all four ports, 10 GB each way with 0 errors | Our own choice. The eye itself (U 7.1.2.2) cannot be measured |
| Q4 | HDMI picture at 720p60 and 1080p60 | R9.26 | [BRINGUP.md 11.25](../../../firmware/BRINGUP.md#1125-hdmi-picture) | two displays, 1 hour in each mode, 0 errors in the picture | Our own choice |
| Q5 | Load step of AVCC | R9.32 | [BRINGUP.md 11.31](../../../firmware/BRINGUP.md#1131-load-step-of-avcc) | at most 30 mV peak to peak, 1.764 to 1.836 V all the time | G p9 (ripple), H p35 (range). 10 minutes and 100 steps are our own choice |
| Q6 | Copper and parts near the radio module | R9.28 | [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) | HDMI off: at least 20 Mbit/s each way in four positions at 3 m, at least -65 dBm in the best | Our own choice |
| Q7 | RESET of the SoC while +1V35 is at the default of the PMIC (`reset-dram`), row 25 | R9.27 | [BRINGUP.md 11.26](../../../firmware/BRINGUP.md#1126-reset-of-the-soc-while-1v35-is-at-its-default) | +1V35 steady at 0.80 to 1.45 V when RESET rises, 20 of 20 starts; in FEL at most 20 mA more in 10 minutes | Our own choice; the range as in 11.2 |
| Q8 | Header DP40 beside the radio module, 0.14 mm (h15f, read on 1 Jan: both bodies at their drawn size; 0.04 mm with both at their largest size) | R9.29, and a condition of the order in R9.01 | [BRINGUP.md 11.28](../../../firmware/BRINGUP.md#1128-header-beside-the-radio) | no contact, header at most 0.3 mm off the board, every board | Our own choice |
| Q9a | Start of the 24 MHz clock (`oscillator`) | none: permanent known limit | none | none | README, "Known limits at the start and when the radio restarts" |
| Q9b | Short off time of the radio (`radio-restart`) | none: permanent known limit | none | none | the same |
| Q11 | Input of U6 when a live cable is plugged in | R9.31 | [BRINGUP.md 11.30](../../../firmware/BRINGUP.md#1130-input-voltage-when-a-live-cable-is-plugged-in) | falls by at most 10 V/us, peaks at most 28 V, 10 of 10 plug-ins | E p7. The 10 plug-ins are our own choice. The advice to the user is in README, "Power" |
| Q12 | Memory timing at 480 MHz, section 9 | R9.33 | [BRINGUP.md section 5](../../../firmware/BRINGUP.md#5-dram-test) | memory test on two boards, cold and warm, 0 errors | Boards, cold and warm and 0 errors: the owner. Length of the test: our own choice |
| Q14 | Ball lands of UD1, 0.350 mm | R9.34 | the memory test of Q12, [BRINGUP.md section 5](../../../firmware/BRINGUP.md#5-dram-test) | the same: 0 errors | the same |

**Not in this set, answered on 1 Jan 2027:** question 5b (supply steps of VDD_CPU, VDD_SYS and +1V35), 13 (SD card and radio data lines), 15 (TF1 in the assembly preview), 16 (parts near the board edge), the GND vias at the DDR layer changes (row 30), the Wi-Fi loss while HDMI runs at 720p60, and the GND plane beside SD D0, SD D1 and SDIO D2 (B36 to B41). See the next table. **Found since then, decided by the coordinator on 30 Dec from public layouts of working boards, not proven on ours, in force only with the figures of the release board:** C54 is 4.1 mm from its ball instead of 3 (draft B32), and the plane beside the HDMI clock is open at its own vias for more than 0.60 mm (draft B34). Neither closes question 5b. The picture at 720p60 is Q4 of this set.

### Set of 1 Jan 2027: accepted by the owner, not proven
Words of the owner: [BRIEF.md](../../BRIEF.md), "Owner decisions, 1 Jan". The questions are those of [OWNER-LETTER-3.md](../OWNER-LETTER-3.md). **None of these points is a pass.** They do not block R1 to R8. A check that is red because of them stays red, and no limit was changed. "A bad result could cost the whole first batch."
**No more boards are ordered until the tests of A and F have passed.** The limits and the ways out stand in the steps.

| Point | What | Bound on the final board, at the rounding of the letter | Checklist | Step, stop limit and way out |
|---|---|---|---|---|
| A, Q1 | Load steps of VDD_CPU, VDD_SYS, +1V35 and +1V8 | none named | R9.24 | [BRINGUP.md 11.23](../../../firmware/BRINGUP.md#1123-ripple-of-the-soc-supplies), VDD_SYS in [11.12](../../../firmware/BRINGUP.md#1112-start-and-load-step-of-vdd_sys-with-c54) |
| A, Q3 | Hold time of the SD card and the radio bus | none named | R9.35, R9.36 | [BRINGUP.md 11.32](../../../firmware/BRINGUP.md#1132-sd-card-a-large-file) and [11.33](../../../firmware/BRINGUP.md#1133-wi-fi-transfer-over-10-minutes) |
| A, Q4 | Slots in the GND under SD D0 and D1, and the two I2C2 lines on In3 that cut one of them | ten slots per line, longest 0.43 mm, all gaps 4.94 and 5.17 mm, the other GND layer whole there, set-up at least 6.25 ns | R9.35 | [BRINGUP.md 11.32](../../../firmware/BRINGUP.md#1132-sd-card-a-large-file) |
| A, Q5 | No GND beside SDIO D2 of the radio | 6.37 mm in all, longest 1.87 mm, peak 0.30 V and up to 0.61 V with a stronger output | R9.16, R9.36 | [BRINGUP.md 11.16](../../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups): larger series resistors first, Wi-Fi off only if that does not help. Then [11.33](../../../firmware/BRINGUP.md#1133-wi-fi-transfer-over-10-minutes) |
| A, Q9 | Memory timing with an output of 50 or 55 Ohm: point D, Q12 of 30 Dec covers it | that of Q2 | R9.33 | [BRINGUP.md section 5](../../../firmware/BRINGUP.md#5-dram-test) |
| B, Q2 | GND vias beside the memory lines. No rerouting for this | 50 of 55 vias over 0.635 mm, the farthest 2.27 mm; time left at least 133 ps (write), 92 ps (read), 603 ps (commands) | R9.33 | [BRINGUP.md section 5](../../../firmware/BRINGUP.md#5-dram-test). Row 30 of [WAIVERS.md](../../WAIVERS.md) |
| C, Q6 | microSD socket C49260564 | "Confirm Parts Placement: Yes" and "Do not confirm automatically"; the owner looks at JLCPCB's picture | R9.01 | README, order step 5 |
| D, Q7 | 26 parts nearer than 2.5 mm to the edge, ANT1 at 0.30 mm | **condition of the order: JLCPCB confirms it in writing** (text A). The same for the header (text B) | R9.01 | The owner sends both texts. Another figure on the final board has to be told to him |
| E, Q8 | Wi-Fi at 720p60 on channels 7 to 10 | a stated limit | R9.28 | README: 1080p60, or a channel outside 7 to 10. [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) |
| F | USB0 and USB1 (the two USB-C sockets). Replaces Q3 of 30 Dec for these two | **condition of the order, on the final board as drawn:** both ports at most 800 ps outside 70 to 110 Ohm with 10 pF in the SoC, 0.5 pF at an open contact and the worst of three pulse shapes, and the signal margin positive | R9.23 | [BRINGUP.md 11.22](../../../firmware/BRINGUP.md#1122-usb-at-high-speed) |
| G | TYPEC2: a cable that already has power, and a static discharge on its supply pin (17 to 23 V), against the 6 V of U4. **Calculated since: 22 to 23.5 V, and 33 to 35 V for about 1 ns with assumed track inductance. With the owner, not covered.** | labels "PWR" and "USB", warning in README. The damping part is left out: no stocked resistor covers both pulses by its curve, and one that fails may go low | none | README, "Known limits of USB" |

- **The comparison is a check of its own:** `tools/rescope/owner_bounds.py` in the release run. Red if one figure is worse, missing or of another board. A worse figure is first cured; if that fails, the owner gets the figure and the question.
- **F, harsher cases that do not hold or may not hold, accepted as not proven:** 1.0 pF at the open contact, 10 % more line capacitance, the spread of production. Their figures stand in section 3, row "USB0/1 data ESD".
- **H:** after the freeze of h15g only a broken limit of JLCPCB, a wrong connection, a broken hard constraint, a required check that fails and is not accepted, or a function that is calculated not to work reopen the layout. Everything else goes to [FOR-OWNER-BEFORE-ORDER.md](../FOR-OWNER-BEFORE-ORDER.md).

### With the owner since 1 Jan 2027
**Nothing in this table is accepted.** "to be asked": the question has not gone out yet. The last column changes when it has, and when he has answered.

| What | Calculated or read | Limit | Test on the first board | State |
|---|---|---|---|---|
| Row 6 | +5V1 dips by up to 2.5 V, over 330 mV for up to 0.15 ms, when a device is plugged into a powered adapter on TYPEC2. With all six capacitors of +5V1, what CP27 keeps at 5 V, and the spread of the inputs (`startup_sim.py` of fab/droop-inputs). After the dip +5V1 overshoots, in the worst case to about 5.9 to 6.1 V, section 2c: the 6.0 V that U4, U5, U8 and U9 stand at most can be passed | Accepted on 29 Dec: 2.8 V and 30 us | [BRINGUP.md 11.35](../../../firmware/BRINGUP.md#1135-overshoot-of-5v1-when-a-device-is-plugged-in) | **to be asked** |
| TYPEC2 strike | 22 to 23.5 V, and 33 to 35 V for about 1 ns with an assumed track inductance | 6 V at U4; accepted on 1 Jan: 17 to 23 V | none | **asked, not answered** |
| VCC_IO and +3V3 | VCC_IO needs 0.2 A. It holds 0.24 A with the regulator at 300 kHz (assumed) and 0.20 A at 200 kHz. +3V3: radio 20.2 of 29.8 mV, SD card 14.9 of 62.5 mV, each alone. Both starting at the same instant (0.52 A) are not covered, 0.47 A is | Section 9, supply row | [BRINGUP.md 11.23](../../../firmware/BRINGUP.md#1123-ripple-of-the-soc-supplies) | **asked, not answered** |
| Antenna | The copper-free area is 0.5 mm less deep than Abracon's drawing. By the loop model of 6b that shifts the antenna by at most 1.9 %. A row of ground vias on three sides is "highly recommended", we have 4 vias | 4.6 x 3.5 mm (AB p2, p5). BRIEF.md, 28 Dec, decision 4: the antenna layout must pass before the order | [BRINGUP.md 11.9](../../../firmware/BRINGUP.md#119-antenna-matching-and-channel-13), then [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) | **asked, not answered** |
| Peaks, SD card | At most 0.05 V over VDD at the card, for drivers of 25 to 35 Ohm. The strength of the driver is not published | 0.3 V (SA p9, SB p3) | [BRINGUP.md 11.29](../../../firmware/BRINGUP.md#1129-sd-card-clock-at-the-card) | **asked, not answered** |
| Peaks, radio bus | CMD, D0, D1 and D3 at most 0.04 V over VDDIO. D2 was answered on 1 Jan (A, Q5) | 0.5 V (C p60) | [BRINGUP.md 11.16](../../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups) | **asked, not answered** |
| Noise of U2 at the Wi-Fi antenna line | The switch nodes of U2 run beside the Wi-Fi feed, LX3 at 0.53 mm does most of it. Our own calculation on `h15f` (`lx_coupling.py`, section 9): noise at UW1.2 of -102 to -79 dBm with edges of 1 ns, -108 to -85 with 2 ns, -116 to -93 with 5 ns. That costs 1.0 to 17 dB, 0.3 to 11 dB and 0 to 4.7 dB of sensitivity. The edges and the noise figure of 5 dB are assumed | None published | [BRINGUP.md 11.34](../../../firmware/BRINGUP.md#1134-noise-of-u2-at-the-wi-fi-antenna-line) | **asked, not answered** |
| No protection parts at the 40-pin header and J1 | No signal pin of the 40-pin header has a part against static discharge, nor have J1.15, J1.16 and J1.17: all but the console pins go straight to U1, those through 470 Ohm. The 3.3 V pins of both connectors hang on the board's own +3V3 without a switch: a short there stops the board | None of ours or published for this board | none | **to be asked** |
| U6 stays off after a voltage spike | After a spike over 5.52 to 5.89 V at TYPEC1 the board can stay off although the supply is good again, as long as that holds over 5.02 V (lowest case; 5.17 V nominal). Pulling the plug cures it. Section 3, "Coming back after that cut-off" | None published | none. [BRINGUP.md section 1](../../../firmware/BRINGUP.md#1-rail-checks-before-spl-runs) says how to tell it | **to be asked** |

Facts behind the three accepted rows of 29 Dec. The user finds them in README, "Known limits of USB".

**Row 6, a device plugged in behind an adapter that already has power on TYPEC2**
- Fails: +5V1 dips by 1.7 to 2.8 V for 11 to 30 us. USB 2.0 allows 0.33 V (U PDF p207). Simulated.
- The user notices: the HDMI picture may drop out, or a device on J1 or the header may restart. The board and the SD card go on. Plugging the device into the adapter first avoids it.
- A fix: 150 uF (C212682, 3.5 x 2.8 mm) cures it behind a cable, not for a stick plugged in directly (1.0 V for 3 to 5 us remains). At the port, plugging in at the highest load then resets the board; on +5V1, a short on J1 does so at 60 % load. It costs area at TYPEC2 or U8.

**Row 13, two USB devices at 0.5 A each on J1**
- Fails: they take 5.6 W, the budget is 2.9 W, so 2.7 W too much. U9 may also limit from 0.545 A on.
- The user notices: devices on J1 drop out or do not start. With the board busy it can reset, and a write to the SD card may be lost. One device at 0.5 A works, if nothing is on TYPEC2.
- A fix: about 0.58 A more input, so 2.85 A for the lowest U6. With its spread the highest is then 3.7 A, over a 3 A USB-C supply. So it needs USB Power Delivery with a higher voltage and a new input stage. Without a change: a hub with its own supply.

**Row 18, over-current report**
- Fails: one sentence of USB 2.0 (U PDF p201). A yes or no rule, no number.
- The user notices: at an overload the port goes dead or flickers, and Linux gives no reason.
- No full fix with this switch: its FLT pin does not report the limit, only thermal shutdown and reverse current (L table 9-1, p15). At a lasting short U4 or U9 gets hot, so a GPIO would hear of it late, and of a mild overload never. Cost: one GPIO, two tracks, the pull-up inside the SoC would do. A real report needs another switch.
- Allwinner's own USB circuit for this SoC has a current-limited switch (SY6280) without any fault line (G p13, section 1.11, printed 12).

### Waivers
Numbers 12 and 21 in [WAIVERS.md](../../WAIVERS.md), with the same columns. W-A (AVCC) and W-C (inductors) were **refused** and are fixed in hardware: U10, L2, LP1-LP3 (rows 1 and 11).

| # | Limit | Old | New | Working H616 board with the same part on the same node | Our value | Risk at bring-up |
|---|---|---|---|---|---|---|
| W-B, **accepted 28 Dec** | Level on DDC and HPD, VCC_HDMI domain | 1.8 V domain, no maximum published (H p25) | 3.4 V | R2, higher than ours: DDC to 5 V through 1.8k and 100 Ohm, HPD to 5 V through 1k. **Read from its schematic**, not measured. R1 has the same circuit but an H618 | 3.3 V through 10k; HPD 3.21 V | No HDMI detection or damaged pins. Ours gives them less voltage and less current than R2 |

TV-out (1d) is not used, and its supply is inside its limits since U10.

## 9. Signal links and supply on the 1.0 mm board
**Calculated, not measured.** For stackup JLC06101H-1080B (1.0 mm) only, on the copper of the release board h15f. Rows that name another board are history. Limits come from the standards and data sheets named. Allwinner publishes no drive strength, edge, pad capacitance or package data for these pins, so those are assumed and no row can be better than OPEN.

Board md5 `1980e4c3`.

| Link | Limit (source) | Calculated | Assumed | Basis | Result |
|---|---|---|---|---|---|
| **DRAM at 480 MHz** (DDR3-960), CL7 or CL8 with CWL6 (board h15f). Row R-DDR | Setup and hold of the memory (D). At tCK 1.875 to below 2.5 ns D allows only CL7 or CL8 with CWL6. **What the SoC itself needs is not published** | Time left for the SoC, least of setup and hold, with our settings: **write 133 ps, read 92 ps, commands 603 ps** (h14: 116, 91, 113). No setting of our firmware fails, **if its codes mean the ohms of the next column**; write fails from 50 Ohm on. Details and the reference board below | Drive of our settings: data 29 to 40 Ohm, commands 29 to 40 Ohm, SoC termination 48 to 75 Ohm (code 0x08; 36 Ohm costs up to about 30 ps on read), edge 114 or 400 ps, package, 100 ps skew between its outputs. What the codes mean in Ohm is inferred, not published. Noise of many lines switching is left out | A | Not provable. **Accepted by the owner, not proven (30 Dec, second set, point D, Q12)**. Support: the reference board, below. R9.33: memory test on two boards, cold and warm, 0 errors, BRINGUP.md section 5. **Condition before the order:** the time left is still over 0 on the release board, at the settings fixed below |
| **HDMI 720p60, 1080p60** | Eye mask TP1, HDMI 1.3a | h15f with the lands of HDMI1 and ED20 to ED27: 85 mV or more over the mask (**withdrawn 1 Jan:** 98 mV, without lands); skew in a pair at most 5.8 ps (HTX1) of 101 ps allowed at 1080p60 | Drive, edge, pad capacitance. Connector and coupling between pairs are left out | A | **Accepted by the owner, not proven (30 Dec, second set, point A, Q4)**, positive in every assumed case. R9.26, BRINGUP.md 11.25 |
| **HDMI 2160p30** | the same | h15f with the lands: -9 to +151 mV over the mask. Below 0 only without termination in the SoC | the same | A | **OPEN, not promised** |
| **HDMI 2160p60** | The 1.3a mask, used beyond its range: HDMI 2.0 text not at hand | h15f with the lands: HTX0, HTX1 and HTX2 are under the mask in every assumed case, by 17 to 187 mV; return loss 6.8 to 7.2 dB. **Withdrawn 1 Jan:** 8 to 9 mV, the tool could not show more than 9 | the same | A | **Not supported** |
| **USB 2.0 high speed, sending** | Template 1 at the connector (U 7.1.2.2) | Over the mask at worst, h15f with the lands: USB0 24 mV, USB1 32 mV, USB2 27 mV, USB3 25 mV. **`h15g_d8`, release run pending:** USB0 34 mV, USB1 38 mV, USB2 27 mV, USB3 26 mV | Edge 300 or 500 ps, SoC capacitance 1 to 10 pF | A | **Accepted by the owner, not proven (USB2, USB3: 30 Dec, second set, point A, Q3; USB0, USB1: 1 Jan, point F)**, positive in every assumed case. R9.23, BRINGUP.md 11.22 |
| **USB 2.0 high speed, receiving** | 150 mV at the ball: template 6, a recommendation (U 7.1.2.2). The compulsory template 4 applies at the connector. The squelch lifts at 100 to 150 mV | **136 to 138 mV at worst, under the 150 mV**, on all four ports; 154 to 156 mV at best. `h15g_d8`, release run pending: USB0 138, USB1 139, USB2 and USB3 136 mV at worst. Starts from the least eye of template 4, 150 mV at the connector | SoC capacitance 1 to 10 pF | A | **Under the recommended value in the worst case.** Whether the compulsory template 4 is met is **not shown**: it asks that the receiver still reads 150 mV at the connector, so the H616 would have to read what arrives of it at its ball, and Allwinner publishes no sensitivity. A chip may take a signal under 150 mV for silence, under 100 mV it must (table 7-7). **Accepted by the owner, not proven (USB2, USB3: 30 Dec, second set, point A, Q3; USB0, USB1: 1 Jan, point F)**. R9.23, BRINGUP.md 11.22 |
| **USB 2.0 high speed, impedance from the connector** | Outside 70 to 110 Ohm for at most 800 ps at once (U 7.1.6.2) | **h15f, with the lands:** with 1 pF in the SoC at most 393 ps. With 10 pF: **USB0 972 ps, USB1 867 ps**, USB2 747 ps, USB3 737 ps. **Withdrawn 1 Jan:** 781, 752, 742 and 732 ps, which left the lands of connectors and ESD parts out. ESD parts at their maximum: 0.9 pF on USB0 and USB1 (RClamp0502A), 0.8 pF on USB2 and USB3. **`h15g_d8`, 10 pF, worst of three pulse shapes, release run pending:** USB0 735 ps, USB1 762 ps, USB2 747 ps, USB3 718 ps. **USB2 goes over with the tolerances of production:** 806 ps with +10 % line capacitance, **920 ps with a pair finished at 81 Ohm**, 10 % under the 90 Ohm aimed at. JLCPCB gives +/-10 % for controlled impedance ([capabilities page](https://jlcpcb.com/capabilities/pcb-capabilities), read for [stackup/REPORT.md](../stackup/REPORT.md)). USB3 742 and 764 ps. USB0 and USB1: section 3 | SoC capacitance. The 70 to 110 Ohm and the 800 ps are compulsory; only "at most 10 pF" is a recommendation. Calculated, not proven. Left out: tolerance of copper, prepreg and etching, body of the connector | A | **OPEN until the release run: on `h15g_d8` all four are inside in the nominal case. On h15f USB0 and USB1 are outside with 10 pF, and that layout is not ordered.** Since 1 Jan (point F) both have to be at most 800 ps on the final board, with 10 pF, 0.5 pF at an open contact and the worst of three pulse shapes, or the order waits. USB2 and USB3: accepted by the owner, not proven (30 Dec, second set, point A, Q3). R9.23, BRINGUP.md 11.22 |
| **SD card, 40 MHz high speed, 3.3 V: clock at TF1.5** (U1.K1 over RS4 33 Ohm). Firmware of 30 Dec: clock at drive level 3, CMD and data at level 0. [WAIVERS.md](../../WAIVERS.md) row 39 is about the vias alone | High and low at least 7 ns, edges at most 3 ns (SA p11, SB p7). At most VDD + 0.3 V and at least -0.3 V (SA p9, SB p3) | At 45 % duty, all neighbours switching at once: **low 9.00, high 10.21 ns**, edge 1.78 ns. No overshoot without neighbours; they add at most about 0.11 V. **The firmware before, 50 MHz at level 2, missed the 7 ns:** 5.91 ns on h13, 4.90 with neighbours | Clock driver 31.5 to 65 Ohm. The user manual prints ohms for this pin, PF2 (HU p705); its section 9.6.3.4 (p694, 695) can be read as other values. Both are covered, +/-30 % is ours. Edge 0.3 to 2 ns, package, card 2 to 10 pF. The clamp diodes of the card are left out | A | Inside by calculation. First board: [BRINGUP.md 11.29](../../../firmware/BRINGUP.md#1129-sd-card-clock-at-the-card) |
| **SD card, peak voltage of CMD and data at the card** (same firmware) | At most VDD + 0.3 V and at least -0.3 V (SA p9, SB p3) | With RS10 to RS14, 120 Ohm: **nothing over VDD without neighbours, at most 0.05 V with all of them switching** (D2), with a driver of 35 or 25 Ohm, and mirrored below 0 V. At U1, when the card drives with 15 Ohm, at most 0.11 V. Without the resistors it was up to 1.29 V on an older route | Data driver 35 to 234 Ohm. **The user manual prints no ohms for these pins, only levels:** the range is carried over from PF2 and section 9.6.3.4, +/-30 % is ours. The rest as above | A | **OPEN, not provable** (drive not published). Measured on the first board, R9.30. The letter of 1 Jan names it beside Q3 as inside the limits, and it is not counted as accepted here. Inside by calculation with the resistors. First board: [BRINGUP.md 11.29](../../../firmware/BRINGUP.md#1129-sd-card-clock-at-the-card) |
| **SD card, set-up at the card** (same firmware) | At least 6 ns (SA p11, SB p7) | At least **6.25 ns** (D2) with the 120 Ohm at 3 %, all neighbours switching | The same. Output delay of U1 at its most, half a period, 12.5 ns at 40 MHz, skew 0.625 ns on top (H p42) | A | Inside by calculation, 0.25 ns left. 6.25 ns is the bound of 1 Jan (A, Q4): the final board may not have less |
| **SD card, hold at the card** (same firmware) | At least 2 ns (SA p11, SB p7) | At least **3.74 ns** (D1) with the 120 Ohm at 3 %, all neighbours switching | The same. **Starts from the typical output delay of U1, a quarter period, 6.25 ns at 40 MHz, less 0.625 ns of skew: H p42 names no minimum** | A | **Not provable. Accepted by the owner, not proven (1 Jan, point A, Q3)**, R9.35, BRINGUP.md 11.32 |
| **Radio bus, 40 MHz, 3.3 V: clock at UW1.17** (over R33 33 Ohm; same firmware) | High and low at least 7 ns, edges at most 3 ns (C p82). At most VDDIO + 0.5 V and at least -0.5 V (C p60) | At 45 % duty, all neighbours switching at once: **low 9.38, high 10.03 ns**, edge 1.55 ns. No overshoot without neighbours; they add at most about 0.07 V | Clock driver 31.5 to 65 Ohm. **The user manual prints no ohms for PG0 to PG5, only levels (HU p709 to 711):** the range is carried over from PF2 and section 9.6.3.4, +/-30 % is ours. Edge as for the card, radio 2 to 5 pF | A | Inside by calculation. First board: [BRINGUP.md 11.16](../../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups) |
| **Radio bus, peak voltage of CMD and data at UW1** (same firmware) | At most VDDIO + 0.5 V and at least -0.5 V (C p60) | With RW11 to RW15, 100 Ohm at 3 %: CMD, D0, D1 and D3 at most **0.04 V** with all neighbours switching, with a driver of 35 or 25 Ohm, and mirrored below 0 V. **D2 is apart:** up to **0.13 V, with crosstalk 0.30 V**; with a driver of 25 Ohm up to 0.44 and **0.61 V**, because its return runs partly through supply planes (section 2g). At U1, when the radio drives with 15 Ohm, at most 0.26 V (D2, limit 0.3 V). Without the resistors it was up to 1.03 V on an older route | Data driver 35 to 234 Ohm, carried over from PF2 in the same way. Case: the worse of two for the return of D2 | A | **OPEN, not provable** (drive not published). With the resistors CMD, D0, D1 and D3 are inside by calculation. **D2 is not:** inside with 35 Ohm; with 25 Ohm and all neighbours switching it is over the limit. **D2: accepted by the owner, not proven (1 Jan, point A, Q5)**, R9.16. First board: [BRINGUP.md 11.16](../../../firmware/BRINGUP.md#1116-sdio-levels-at-the-radio-without-external-pull-ups) |
| **Radio bus, set-up and hold at UW1** (same firmware) | At least 6 and 2 ns (C p82) | With the 100 Ohm at 3 %, all neighbours switching: set-up at least **7.06 ns** (D2), hold at least **3.83 ns** (D2) | Hold starts from the typical output delay of U1, a quarter period, 6.25 ns at 40 MHz, less 0.625 ns of skew: H p42 names no minimum | A | Set-up inside by calculation. **Hold not provable. Accepted by the owner, not proven (1 Jan, point A, Q3)**, R9.36, BRINGUP.md 11.33 |
| **Wi-Fi antenna** | Return loss at least 6.0 dB, 2400 to 2480 MHz (checklist R9.10) | Before tuning, h15f with the ground loop of section 6b: Abracon 4.3 dB at worst, 7.4 median; Johanson 8.1 dB. Less if the loop shifts, section 6b. **Up to h9 the loop is open and no figure applies** | Ground like the maker's; phase of the Abracon part | A | **OPEN. R9, first board** |
| **Switch nodes of U2 beside the Wi-Fi feed** | None published. For comparison: 6 dB under the receiver's own noise costs about 1 dB (ITU-R M.1739-0, written for 5 GHz), here -102 dBm in 20 MHz. Above that the loss grows fast, see the next column | Noise at UW1.2 with edges of 1 / 2 / 5 ns: -102 to -79 / -108 to -85 / -116 to -93 dBm. **That costs 1.0 to 17 / 0.3 to 11 / 0 to 4.7 dB of sensitivity** at the assumed noise figure (h8: 2.6 to 20 / 0.8 to 14 / 0.1 to 7). LX3, 0.53 mm away, makes most of it; no node comes nearer than 0.5 mm | Edges, 5 dB noise figure. Low end: electric coupling alone. High end: current of a matched line, all nodes in step, an antenna that returns 6 dB. Ringing, the fields of the coils and noise over the supply are left out | A | **OPEN, not provable.** First board: lowest signal at 1 and 54 Mbit/s (A p9: -90 and -71 dBm, +/-2 dB) with CPU and memory loaded and idle |
| **All nets beside the Wi-Fi path, UW1.2 to ANT1** | **Our own choice, no published limit found.** Design target: at most 3 dB of sensitivity lost to all sources together, middle case, HDMI on at 1080p60. Also 0.5 mm to every fast net on the same layer and ground beside the path's layer. USB1 may come to 0.2 mm: the lands of TYPEC2 are fixed and the feed runs between them and the balls of U1; the 3 dB still count it | **2.45 dB with HDMI at 1080p60, 2.2 dB with HDMI off** (ceilings 24.1 and 20.0 dB), card and radio bus counted. LX3 1.8 dB, 0.53 mm away; HTX2_P 0.4 dB, 1.05 mm; LX2 0.2 dB, 0.51 mm; USB1_DM 0.2 dB, 0.37 mm; every other net 0.1 dB or less. `h12` had 34 dB, with HTX0_P 0.141 mm away. Bluetooth uses the same path and band | Random bits, edges of 200 ps for HDMI, 2 ns for the switch nodes and, since 30 Dec, 0.8 ns for the SD and SDIO lines (third row from here), 4 pF of the coils, 5 dB noise figure. Supply noise and what the antenna picks up through the air are left out | A | **Inside our 3 dB by calculation, middle case.** Not provable: the ceiling is far over it. First board: [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) |
| **The same with a display at 720p60** | No target of our own: the 3 dB are for 1080p60. Stated as a limit in README | **7.9 dB on Wi-Fi channels 7 to 10** (ceiling 23.4 dB), of it 7.4 dB from the 33rd harmonic of the HDMI clock alone, 2450.25 MHz (h14: 10.3 dB). Channels 1 to 6 and 11 to 13 do not have it; not calculated apart on h15f, on a candidate for h14 they lost at most 2.3 dB. Channels 6 and 11 are close and not proven free | As in the row above. Channel 20 MHz wide with a sharp edge; the filter of the receiver is not modelled | A | **Over our 3 dB. Accepted by the owner as a stated limit, not proven (1 Jan, point E, Q8).** First board: [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) |
| **The same with the SD and SDIO clocks counted**, 40 MHz | The same 3 dB. **Which edge is judged is a choice of the coordinator, 30 Dec 2026:** Allwinner publishes none, our range is 0.3 to 2 ns. The 3 dB are for the middle case, so the geometric middle, 0.8 ns, is judged. The fast end, 0.3 ns, is the upper case: stated here, not judged | **Judged, 0.8 ns: 2.45 dB. Upper case, 0.3 ns: 2.76 dB.** Without these lines 2.41 dB (h14: 2.42, 2.71, 2.38). Every net counts up to 25 mm. On the older route file `v2` (MD5 9ec0caf9) 2.97 and 3.22 dB, without these lines 2.94; `h12` stays at 34 dB. **Earlier issues of this row, all 30 Dec:** 2.59, then 2.67 dB with only 2 mm counted for the other nets, and 3.10 dB with 25 mm. The coupling was too strong then: the field was calculated in a box of 2.1 mm, 8 % at 0.5 mm of gap, 17 % at 1 mm, 23 % at 2 mm, and beyond 2 mm it was extrapolated. WL_SDIO_CLK makes nearly all of it, 4.9 mm from the feed. Until 30 Dec `rf_neighbours.py` counted nothing further than 2 mm and missed it | 3.3 V swing without credit for the driver or R33; coupling calculated for parallel lines up to 25 mm, within 4.5 % of a second way without a box (`tools/test_line_coupling_6l.py`); no credit for ground between on these lines | A | **Inside 3 dB by calculation, middle case.** Not provable: the edge is not published, and with every assumption at its worst it is 24.1 dB. First board: [BRINGUP.md 11.27](../../../firmware/BRINGUP.md#1127-wi-fi-near-the-boards-own-copper) |
| **Supply at the SoC and memory** | Ripple of G p9; memory current steps of D | Capacitors at their worst, regulator loop at 300 kHz (assumed), the whole maximum of a rail as one step in 100 ns: SYS 1.6 A (up to 1.82) and memory 0.2 A (up to 0.65) are held. **Not covered: CPU 1.63 of 1.8 A** (h14 1.58). 1.8 A is the guide's figure for 1.5 GHz. No current is published for our cap of 1008 MHz; scaled with the clock it is 1.2 A, with our lower voltage as well 1.1 A. **AVCC 0.07 of 0.1 A**; the 0.1 A are the guide's total for all 1.8 V pins, AVCC's own share is not published. VCC_IO 0.24 of 0.2 A and +1V8 0.10 of 0.1 A are held. **It hangs on the assumed loop:** at 200 kHz CPU 1.39, SYS 1.44, VCC_IO 0.20, +1V8 0.08 A; at 100 kHz CPU 0.87, SYS 0.86, memory 0.31 A; at 50 kHz CPU 0.49, SYS 0.47, memory 0.17 A. A step in 10 ns at 300 kHz: CPU 0.89, SYS 0.97 A. Radio (0.32 A): 20.2 of 29.8 mV; it holds up to 0.47 A, but not radio and SD card (0.52 A) starting at the same instant. The 29.8 mV start at 3.236 V and do not hold back 30 mV for the load and line regulation of U3 (section 1d). SD card (0.2 A): 14.9 of 62.5 mV | Loop of the regulators, capacitors at the makers' typical curves | A | **OPEN**: VCC_IO, R9.24. **VDD_CPU, VDD_SYS, +1V35 and +1V8:** accepted by the owner, not proven (1 Jan, point A, Q1), R9.24, BRINGUP.md 11.23 and 11.12. **AVCC only:** accepted by the owner, not proven (30 Dec, second set, point A, Q5), R9.32, BRINGUP.md 11.31 |

**What a green pair does not say** (rea-hardware v425, `board.high_speed` and `board.ddr`). The gate judges a pair by most of its length on its main layer, so these two are green and still not right everywhere. Read on `h15g_d7` and `h15g_d9`; the release run reads the final board again:
- **USB1: its fan-outs reach 109.5 Ohm.** That is 1.13 mm of USB1_DM on F.Cu at TYPEC2, where it runs without its partner (field solution on `h15g_d9`). **That is the drawn value. With JLCPCB's 10 % it can be about 120 Ohm, over the 110 Ohm** up to which USB 2.0 7.1.6.2 sets no time limit; outside 70 to 110 Ohm it allows at most 800 ps at a time. By the gate's own formula 9.74 mm, 28 % of both halves, are outside 81 to 99 Ohm, at 99 to 104 Ohm, and 1.09 mm of USB1_DP and 2.01 mm of USB1_DM do not run as a pair. Most of the pair is at 85.8 Ohm. The time outside 70 to 110 Ohm is the USB row above, fan-outs included.
- **DDR_DQS0 is judged on 5.84 of 19.79 mm only,** on In2. 6.61 mm of DQS0_P and 7.34 mm of DQS0_N do not run as a pair. So its 94 Ohm stand for less than half of it.

**Fixed on 30 Dec: what the memory margins are judged at.** The owner accepts Q12 only if the calculated time left is still over 0 on the release board, at the shipped settings and at the assumed values of this table as they stood that day. So **nobody changes the following any more**, neither to make a margin positive nor for any other reason. Another value is a new question to the owner.

| Shipped setting (`firmware/u-boot/configs/tau-zero_defconfig`) | Value |
|---|---|
| Clock and latencies | 480 MHz, CL8, CWL6 |
| Data drive `DX_DRI` | 0x0e0e0e0e |
| Command drive `CA_DRI` | 0x0e0e |
| Termination in the SoC `DX_ODT` | 0x08080808 |
| `TPR6`, `TPR10` | 0x33808080, 0xf83438 |

| Assumed value | Taken |
|---|---|
| Drive of the SoC, data and commands | 29 to 40 Ohm |
| Termination in the SoC | 48 to 75 Ohm |
| Edge of the SoC's outputs, 0 to 100 % | 114 and 400 ps |
| Skew between the outputs of a group, package included | 100 ps |
| Drive and edge of the memory (D p19, p23) | 30.9 to 46 Ohm, 114 to 327 ps |
| Termination in the memory (its setting is 60 Ohm) | 54 to 99 Ohm |
| Capacitance at the balls | SoC 1 and 3 pF, memory 0.75 to 2.3 pF |
| Level the SoC needs when it reads | like the memory (135 mV over VREF), and 50 mV |
| Capacitance of a via | 0.5 pF |
| Path of the return current | both bounds, "capacitors" and "planes"; the lower result counts |
| Left out | noise of many lines switching at once |

Result on the release board, the lower bound: write 133 ps, read 92 ps, commands 603 ps, all over 0 (h14: 116, 91, 113). The cases outside these values that fail are named below: data drive from 50 Ohm on, and commands driven with 17 Ohm. The owner accepted "the calculated cases that fail with a too weak (60 ohm) or too strong output". On 1 Jan he confirmed that this covers 50 and 55 Ohm (point A, Q9): accepted by the owner, not proven.

Board md5 `1980e4c3`.

**The DRAM row and the reference board.** The figures of ours in this table are from h15f. Least time left, in ps, by the same script with the same assumptions. The reference is H616_DDR3 of Kononenko-K, which boots Linux at **720 MHz** [by its author's report](https://github.com/Kononenko-K/Allwinner_H616_Devboard/issues/2). No memory stress test of it is known.
The return current of a line that changes planes is bounded on two sides: only the capacitors on the board join GND and +1V35 (too bad), or the planes are joined everywhere (too good). "No eye" means that a bit does not cross its levels in time.

| Path, data byte 0 / byte 1 | Bound | Ours, 480 MHz | Reference, 480 MHz | Reference, 720 MHz, its clock |
|---|---|---|---|---|
| Write, edge 114 ps | capacitors | 133 / 205 | no eye / no eye | no eye / no eye |
| Write, edge 400 ps | capacitors | 167 / 210 | 95 / 137 | -48 / -11 |
| Write, both edges | planes | 206 / 236 | 205 / 197 | 57 / 53 |
| Read, SoC termination 48 to 75 Ohm | capacitors | 92 / 109 | -149 / 80 | -246 / -7 |
| Read, SoC termination 48 to 75 Ohm | planes | **103** / 110 | **117** / 84 | 22 / -5 |
| Commands (CS, CKE, ODT for one clock), edge 114 ps | capacitors | 635 | no eye | no eye |
| Commands, edge 400 ps | capacitors | 603 | 603 | 246 |
| Commands, both edges | planes | **604** | **642** at 31 Ohm | 297 at 31 Ohm |

- **Where ours is not better than the reference at the same clock:** byte 0 on read and the commands, in the bound with joined planes. The difference is 14 and 38 ps. Everywhere else ours is equal or better.
- **At the clock at which each board runs, ours has more time left in every line of the table.** So a board that works has less than ours by this calculation. That is support, not proof: the calculation may be too strict for both, and the DRAM of the reference is another type.
- **What would fail on ours,** in the bound with capacitors only: data drive from **50 Ohm** on with edges of 114 ps (byte 0: 231 ps too late at 50, 256 at 55 Ohm; at 60 Ohm byte 1 has no eye), and command drive of 17 Ohm with an edge of 114 ps (11 ps too late; 14 ps left at 150 ps, 47 at 200). Commands with 20 to 27 Ohm have 45 to 133 ps, with 45 to 60 Ohm 164 ps or more. With edges of 400 ps data has 130 ps or more up to 60 Ohm, and with joined planes 182 ps or more.
- The firmware set the commands to code 0x1c12 until 30 December. One of its two bytes means about 17 or 24 Ohm. It is 0x0e0e now, like the Orange Pi Zero 2 (H616, DDR3) and the reference; 0x1c12 is trial 2 in BRINGUP.md section 5.
- **The step from 45 to 50 Ohm is small, and the ohms are inferred.** At 45 Ohm write still has 131 ps left (h14 failed there). So the limit lies not far above the range that we assume for our data drive code 0x0e. The reference board runs the same code.
- **The commands stand just before such a step too:** calculated on h15f with edges of 114 ps (`ddr_noise_step.py`). With 3.4 mV more noise on all command lines at 40 Ohm the least time left falls from 635 to 396 ps (DDR_CKE), with 9.6 mV at 29 Ohm from 639 to 142 ps (DDR_CS_N). Just after the step it is still over 0; it shrinks further with more noise.
- Training of each data bit puts the strobe in the middle; how much that gives was calculated on h12 only (write 165, read 176 ps). Commands are not trained. Spare voltage is least at DM1: 43 mV at an edge of 114 ps.

Scripts: for the DRAM row and its table `ddrset.py` (sets `chosen` for write, `odt08` for read and commands) and `ddr_margins.py`, which names all settings and assumptions with the time left per group. **For the release run: `tools/rescope/ddr_gate.sh BOARD.kicad_pcb NEW_DIR`** does these runs and stops unless every judged margin is above 0; that is no proof of the memory timing. `ddr_eye.py` does the calculation, but its built-in cases, 30 and 60 Ohm, are not those of the table. Also `pair_link.py hdmi` and `usb`, `antenna_link.py`, `lx_coupling.py`, `rf_neighbours.py`, `pdn.py`, all in `tools/rescope/`. The GND via at (144.80, 110.05) that the DRAM row needs is on the board.

## 10. Bending of the 1.0 mm board
Board md5 `1980e4c3`.

**Accepted by the owner, 30 Dec: 1.0 mm (JLC06101H-1080B), including that it bends more easily than 1.6 mm.** Three conditions: README tells the user how to handle it; the spacer is checked again on the release board (checklist R6.16); every file says 1.0 mm (`tools/rescope/board_mm.py`, checklist R8.17).
The results below stay as calculated. The acceptance does not turn them into a pass.

**Our plate model, not measured.** `tools/rescope/plate.py` on the release board `h15f`, the same figures as on h4, because only the places of the connectors, the screws, U1 and UD1 enter: a plain plate of 65 x 30 mm held under the four screw heads, without parts. Strain on the surface at the lands of U1 or UD1, whichever is larger, in microstrain, from copper at half of each layer to bare laminate.

**The yardstick is weak.** sqrt(2.35 / thickness) x (1900 - 300 log10(strain rate)) comes from an excerpt of a page of HBK that names IPC/JEDEC-9704, a secondary source. We have not read the standard, and its Rev A is said to set no pass or fail values.
For 1.0 mm it gives about **1550 at 1000 microstrain/s, 1230 at 5000 and 1090 at 10 000**. Pressing by hand is taken as 1000 to 5000, assumed. For 1.6 mm: 1220, 965 and 855.

| Case | 1.6 mm | 1.0 mm | Against the yardstick, 1.0 mm | Result |
|---|---|---|---|---|
| Plug pushed in straight: HDMI1 44 N (assumed), TYPEC1 and TYPEC2 20 N | 176 at most | 404 at most | far under | **OPEN**, no published limit |
| HAT pressed on or pulled off, 52 N (40 contacts at 1.3 N), screws only | 541 to 724 | **1252 to 1889** | **about at the line to over it** | **Not allowed**: README asks for a spacer |
| The same, 80 N (2.0 N, highest figure found for a contact), screws only | 832 to 1114 | **1925 to 2906** | **over at every speed** | **Not allowed** |
| 52 N, one point held at the middle of the header (note 1) | 262 to 351 | 606 to 915 | under | **OPEN** |
| 80 N, one point held at the middle of the header (note 1) | 403 to 540 | 933 to 1408 | under at 1000/s, bare laminate over at 5000/s | **OPEN** |
| 80 N, stiff spacer under the middle 16 mm of the header (note 1) | 133 to 179 | 309 to 466 | far under. A soft spacer lies between this row and the two above | **OPEN** |
| Plug in TYPEC2 bent up or down with 0.75 Nm (USB Type-C R2.5, 3.8.1.7) | **1408 to 1886** | **3259 to 4919** | **over, and over at 1.6 mm too** | **A cost of the thinner board**: README asks to relieve the cables |
| The same at HDMI1 (moment taken from USB) | 900 to 1205 | 2083 to 3145 | over; at 1.6 mm it is at the line | the same |
| The same at TYPEC1 | 642 to 859 | 1485 to 2241 | over at 5000/s; at 1.6 mm at most at the line | the same |

- **Note 1: a loose spacer helps only when the HAT is pressed on.** For pulling it off, these rows hold only while the board is held down at the header by hand.
- The same force strains the 1.0 mm board 2.3 to 2.6 times as much. The yardstick rises by 1.27 only.
- Only bending up and down is calculated, not a sideways moment. Real corners of a BGA see more than the mean of a 1 mm cell; the parts on the board make it stiffer.
- **Spacer:** 16 x 6 mm, the middle 16 mm of the header row, from the board edge inwards. On the back of `h15f` (md5 1980e4c3), as on h12b to h14, the nearest parts are RC3 (0.70 mm), R19 (0.81), RS4 (1.12), RC5 (1.19) and CD1 (1.24). Only the header's legs are inside (`tools/rescope/spacer.py`). `h15f` passes.
