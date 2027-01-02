# Tau Zero parts audit (symbol, footprint and pin position against the maker's data sheet)

Audited head: `fab/tau-6l` at 25ec58f; J1, DP40 and 5 V net statements re-read on 20c031f. Date of the audit and of the stock figures: 2026-12-28 (UTC).
Nothing in this file is a copy of a data sheet or a drawing. Documents are cited by title, revision and page; the link table at the end gives the public URL of each. Data sheets are copyrighted and are kept out of git.
Verdict words: PASS = checked against a cited page of a maker document; FAIL = contradicts the data sheet; MATCH = value, rating and package agree with the LCSC product record of the code (public API, 2026-12-28), no maker page read; NOT VERIFIED = document missing, silent or ambiguous, so no pass is claimed.
"Position checked" means the pin was located physically (data sheet view, then rotation into the footprint frame), not by number alone. Footprints come from the schematic assignments and the libraries, not from the board file.
Stock figures come from the public LCSC product API and the public JLCPCB parts search (J = JLC assembly stock, L = LCSC stock); no login, cart or order was used.

## Summary

- New or changed on `fab/tau-6l` since the last audit: U8 TPS63802 and L3, U9 TPS22950, C45-C52, R50-R54, and changed codes for C3, CC7, CH2, CU4 (new C50, C52, C49).
- Q4 and Q5: fixed. The 6l netlist has pad 1 = S, pad 2 = G (+3V3_VCC_IO), pad 3 = D for both, which matches Rohm 2SK3018 Rev.B p1 by position. This was the only symbol-to-footprint fault found.
- The 6.3 V capacitors on 5 V nets (CU4, CC7, CH2) are replaced by 10 V CL05A106MP5NUNC. C3 is now a 16 V part. The earlier derating warning is closed for those refs.
- Open faults: none. The earlier L3 land fault is fixed in the merged footprint. Everything else is PASS or NOT VERIFIED as listed.
- HDMI1 pin function table is closed against HDMI 1.3a Table 4-3 (all 19 contacts agree with the netlist). Parts with pins or lands still NOT VERIFIED: J1 (pin-1 end; its contact side is read from the drawing, not seen on a part), DP40 (numbering), LW1, all passive lands. See "Open points".
- Changed on `fab/sch-values` (28 Dec): U10, C55-C57 and R55 new, R56 new on `fab/avcc-hold`; L2, LP1-LP3, CP1, CP6, CP9, CS3, R49 with other codes. Their rows were written by the author of the change, not by the auditor.
- Stock: two lines AT RISK (ED20-ED27 ESD, C970028; U10, C2870458) and two WATCH lines (ANT1, TF1). See the stock table.

## Errata search, 30 Dec 2026

Question: does the maker publish an errata sheet or a known fault for the part? Public pages only. "Nothing found" is not a proof that there is none.

| Part | Where looked | Result |
|---|---|---|
| U8 TPS63802 | [TI product page](https://www.ti.com/product/TPS63802), list of all 22 documents | No errata document. Data sheet Rev. D, Jan 2021 |
| U6 TPS259470A | [TI product page](https://www.ti.com/product/TPS25947), all 9 documents | No errata document. **The data sheet has a new limit**, see below |
| U7 TUSB320LI | [TI product page](https://www.ti.com/product/TUSB320LI), all 5 documents | No errata document. Data sheet Rev. D, May 2017 |
| U4, U5, U9 TPS22950 | [TI product page](https://www.ti.com/product/TPS22950), all 4 documents | No errata document. Data sheet Rev. B, Feb 2023 |
| U10 TLV76718 | [TI product page](https://www.ti.com/product/TLV767), all 5 documents | No errata document. Data sheet Rev. D, Jul 2021 |
| U1 H616 | Web search. The linux-sunxi page of the H616 refused the request (403) and was **not read** | No list published by Allwinner found. Faults handled in software show only in the Linux and U-Boot patches |
| U2 AXP313A | Web search | Nothing found |
| UW1 AP6212, CYW43438 inside | Web search; Infineon's product page was read only in part and showed no documents | Nothing found. The CYW43438 sheet says in its closing legal text that errata may exist |
| U61 W25Q128JVPIQ | Web search | Nothing from Winbond found. A forum post says that JVPIQ has quad mode on by default; not needed here |
| UD1 K4B4G1646E | Web search | Nothing found |
| U3 SY8089A, Y3 TG-3541CE | Web search | Nothing found. A distributor lists SY8089AAAC, a sister code of U3, as not recommended for new designs |

**U6, new in SLVSFC9C (Rev. C, May 2026, p. 7):** the voltage at IN may rise at most 100 V/us and fall at most 10 V/us, absolute maximum. The row stands in `docs/fab/electrical/TABLES.md`, section 3. Only the pin and land check below was made with Rev. B; by TI's own list on p. 65 the rest of Rev. C is only numbering. Calculated, not measured:

- **Plugging in a cable that is already live: the voltage rings.** It rises at most 28.6 V/us, inside. It falls at most 9.3 V/us with 0.10 ohm in the whole loop of charger and cable, but 13.2 V/us at 0.07 ohm. **Not provable**, because charger and cable are the user's.
- Pulling the plug at the most U6 lets through, 2.96 A: about 1.5 V/us. Inside.
- **A dead short at the plug itself, 20 nH assumed: about 25 V/us, over the limit.** This is a fault, not use.

## Faults and notes

| # | Ref | Severity | Finding | Evidence |
|---|---|---|---|---|
| 1 | L3 (DFE201612E-R47M=P2, C668312) | LOW, closed | Footprint pads were smaller than the recommended land; fixed. | Murata J(E)TE243A-0006B-01 p5: recommended gap 0.8, overall 2.4, height 1.8. An earlier footprint had 0.55x1.6 pads at +-0.725. `L_Murata_DFE201612E_2016` now has 0.8x1.8 pads at +-0.8 (gap 0.8, overall 2.4, height 1.8), equal to the recommendation. Rating is fine (0.47 uH, Isat 5.5 A, Itemp 4.5 A, DCR 26 mohm). |
| 2 | Q4, Q5 | CLOSED | Symbol had G on pin 1 and S on pin 2. Now S=1, G=2, D=3, confirmed in the 6l netlist. | Rohm 2SK3018 Rev.B p1; footprint `lcsc:SOT-323_L2.0-W1.3-P1.30-LS2.1-TR` is the mirror of KiCad's stock SOT-323 and follows Rohm numbering. |
| 2a | Q4, Q5 (C113315) | NOTE | Rohm marks 2SK3018T106 "Not Recommended for New Designs" (watermark across page 1 of the LCSC copy of the data sheet; text extraction does not show it. Rohm's product page was not read). Stock is 54791 at JLC today. Equivalent in the stock section. | Rohm 2SK3018 Rev.B p1, LCSC C113315. |
| 3 | U9 ILIM | NOTE | R54 1.5k sets about 0.75 A (interpolated, +-25%), ON is tied to VIN. | TPS22950 ZHCSMW7A electrical table (RILIM 1.15k to 1.0 A, 2.21k to 0.5 A). Confirm the ACC_5V load stays below this. ACC_5V feeds J1 pins 1, 12, 23 and DP40 pins 2, 4 only; BRINGUP.md gives 0.54 to 0.99 A over parts and temperature. |
| 4 | C3, C52 (C6204143) | NOTE | Murata marks the part "for only mobile devices". DC-bias curve not obtained. | Murata GRM035R61C225ME01D sheet p1, rated-value table. |
| 5 | CC7, CH2, CU4, C50 (C315248) | NOTE | 10 V part on 5 V rails: voltage margin is fine, effective capacitance at 5 V: Samsung's typical curve is in `tools/rescope/make_critical.py`. | Samsung CL05A106MP5NUNC spec sheet p1 (10 V, 0402). The old 6.3 V part lost about 76% at 5.0 V. |
| 6 | U1 | NOTE | H616 data sheet Rev 1.0 is inconsistent: Table 4-2 lists AC_VRA1 at D17, pin map Fig 7-1 shows C17. The schematic uses C17; the Kononenko H616 reference design also uses C17 and leaves D17 unconnected. | H616 data sheet Rev 1.0 p20-25, p58. |
| 7 | Cosmetic | NOTE | UW1 symbol names pins 37/38 GPIO4/GPIO3 where the data sheet says NC. D1 symbol library name differs from the part. U7 footprint is named LAI. Y3 has no MPN field. | AMPAK AP6212 spec REV 2.3. |

## Active parts, connectors, discretes, magnetics

| Refs | LCSC | MPN | Symbol / footprint | Verdict | Source (doc, rev, page) | Notes | Position checked |
|---|---|---|---|---|---|---|---|
| U1 | C5365289 | H616 | H616 / BGA-284 14.0x12.0 P0.65 | code ok (J272 L272); pins PASS 284/284; lands PASS | Allwinner H616 Datasheet Rev 1.0 Table 4-2 p20-25, power/ground p25-26, pin map Fig 7-1 p58, package p59 | DDR3 function mapping of SA*/SBG*/SCS*/SODT* names is not in the datasheet: NOT VERIFIED (net assignment only). AC_VRA1 C17 vs D17 inconsistency in the datasheet. | PASS. View: p59 TOP VIEW (A1 top-left, cols 1-21 left to right, rows A-V down; BOTTOM VIEW on the same page is mirrored 21..1). Fig 7-1 pin map is unlabelled but has the TOP VIEW orientation. Fp A1 (-6.5,-5.525), A21 (+6.5,-5.525), V1 (-6.5,+5.525). |
| U2 | C5365290 | AXP313A | AXP313A / QFN-20 3x3 P0.4 EP1.7 | PASS (J2172 L2091) | AXP313A datasheet Table 4-1 p7-8, package p29 | Pin 1 in fp is the datasheet view rotated 90 deg CCW. **Our deviation, h15g:** signal lands 0.25 mm wide instead of 0.20, because JLCPCB asks for lands of at least 0.25 mm; paste stays 0.20 wide. The sheet has an outline only, no land. Not proven by a solder test. | PASS (moderate). Pin Map p7 is unlabelled; the package marking is drawn upright so it is a top view. Pin 1 left edge top, CCW. Fp is CCW with pin 1 bottom-left = datasheet rotated 90 deg CCW, no mirror. |
| U3 | C5187495 | SY8089AAC | SY8089 / SOT-23-5 | PASS (J7714 L7470) | AN_SY8089/A Rev 0.9A p2, p9 | Divider R40 45.3k / R41 10k gives 3.32 V (Vout = 0.6 (1+R1/R2)). | PASS. "Pinout (top view)" pin 1 bottom-left, CCW. Fp pads 1-3 bottom row left to right, 4-5 top row right to left. No rotation. |
| U4, U5, U9 | C3230039 | TPS22950YBHR | TPS22950 / TI_YBH0006 | PASS (J4966 L4966) | TI TPS22950 ZHCSMW7A Table 6-1 p4, land p23-24 | Footprint is the datasheet view rotated 90 deg CCW, no mirroring. JLC may need a rotation entry. | PASS (moderate). Fig 6-1 "WCSP-6 Top View", A1 corner; fp = that view rotated 90 deg CCW, no mirror (land pattern p23-24). |
| U9 (new) | C3230039 | TPS22950YBHR | TPS22950 / TI_YBH0006 | PASS pins by name on the 6l netlist (J4966 L4966) | TI TPS22950 ZHCSMW7A (Dec 2020, rev Jun 2022) pin table p4 (ON A1, FLT A2, VIN B1, VOUT B2, GND C1, ILIM C2) | ON A1 and VIN B1 on +5V1, VOUT B2 on ACC_5V, GND C1, ILIM C2 to GND through R54 1.5k, FLT A2 unconnected. ILIM interpolated from the sheet points 1.15k to 1.0 A and 2.21k to 0.5 A (+-25%): about 0.75 A typ at 1.5k, not a tabulated value. Check that 0.75 A suits the ACC_5V load. ON tied to VIN means the switch is always on. | Same part and footprint as U4/U5, which were checked by position. |
| U6 | C3662799 | TPS259470ARPWR | TPS259470A / VQFN-10 2x2 | PASS (J13684 L13605) | TI TPS25947 ZHCSL91B Table 6-1 p4-5, land RPW0010A p69-70 | Pad deviations at most 0.03 mm (EasyEDA footprint). | PASS. Fig 6-1 RPW "Top View": 1-4 left top to bottom, 7-10 right bottom to top; fp same, no rotation. |
| U7 | C2836598 | TUSB320LIRWBR | TUSB320LI / RWB0012A | PASS (J1348 L1348) | TI TUSB320HI/LI ZHCSE04D pin table p3-4, land p36 | Footprint name says LAI (cosmetic). **Our deviation, h15g:** lands 0.25 mm wide, TI draws 0.20, because JLCPCB asks for lands of at least 0.25 mm; paste as TI draws it; mask 0.01 mm beyond the land instead of 0.02. Not proven by a solder test. | PASS. "TUSB320L Top View" pin 1 upper left, CCW; fp pin 1 (-0.65,-0.2) upper left, CCW. |
| U8 | C2845237 | TPS63802DLAR | TPS63802 / VSON-HR-10 DLA0010A | PASS (J17930 L17247) | TI TPS63802 ZHCSJ11D Table 7-1 p4, land p36 | R50 90.9k / R51 10k gives 5.05 V (VFB 0.5 V, p5). EN divider R52 27k / R53 10k gives 1.35 V at 5 V against VIH 1.2 V. | PASS. Fig 7-1 "DLA Package (Top View)" pin 1 top-left, 1-5 down the left; fp same, 6-10 bottom to top on right.  Re-read on the 6l netlist: pin 1 EN (R52/R53 divider), 2 MODE and 3 AGND to GND, 4 FB (R50 90.9k/R51 10k), 5 PG unconnected, 6 VOUT +5V1, 7 L2 and 9 L1 to L3, 8 GND, 10 VIN +5V. Same as the checked pin table. |
| U61 | C190862 | W25Q128JVPIQ | W25Q128JV / WSON-8 6x5 EP | pins PASS; lands PASS-note (J18534 L18534) | Winbond W25Q128JV Rev F s3.2-3.3 p5, package p69 | Exposed pad floating (datasheet allows). No recommended land in the datasheet, checked only against the outline. | PASS. Datasheet "Top View" (WSON 8); fp pin 1 bottom-left, CCW = datasheet rotated 90 deg CCW (fp body is portrait). |
| UD1 | C2940213 | K4B4G1646E-BYMA | K4B4G1646E / TFBGA-96 | PASS 96/96 (J1448 L1448) | Samsung K4B4G1646E Rev 1.1 Jun 2016 p6-7 | Pad 0.35 vs ball 0.5. | PASS. "Package Pinout (Top view)... see the balls through the package", A1 top-left, columns 1-9 left to right, rows A-T down. Fp A1 (-3.2,-6.0), A9 (+3.2,-6.0), T1 (-3.2,+6.0). |
| UW1 | C2798300 | AP6212 | AP6212 / AP6212_12x12 | PASS 47/47 (J681 L681) | AMPAK AP6212 spec REV 2.3 s8.1-8.2 p11-12, layout s9.2 p14 | Pins 21/23 buck nets only verifiable as "internal buck generation pin". | PASS. "TOP VIEW" pin 1 top-left, CCW 1-11 left, 12-22 bottom, 23-33 right, 34-44 top; fp pin 1 (-5.69,-4.5) top-left, CCW. |
| TYPEC1, TYPEC2 | C165948 | TYPE-C-31-M-12 | USB-C / HRO_TYPE-C-31-M-12 | PASS (J174025 L150485) | HRO drawing sheet 1/1 REV A 2020.12.08 (image-only, read visually) | Positioning hole 1.68 vs 1.64 (within tolerance). Overhang and placement not checked (stale board). | PASS. Recommended PCB layout is "COMPONENT SIDE" view. Left to right: A1/B12, A4/B9, B8, A5, B7, A6, A7, B6, A8, B5, B4/A9, B1/A12 = fp x -3.2, -2.4, -1.75, -1.25, -0.75, -0.25, +0.25, +0.75, +1.25, +1.75, +2.4, +3.2, each pad name matches. Mouth toward the PCB edge (+y in fp). |
| HDMI1 | C2682170 | A71-05H4-111N1 | HDMI / HDMI-SMD_A71 | pin functions PASS against HDMI 1.3a Table 4-3 p13 (19/19); pad-1 end from XKB drawing only; lands PASS (J7617 L7228) | XKB drawing REV A0 (lands, pad 1 end); HDMI Specification 1.3a Table 4-3 p13 (contact functions) | All 19 contacts agree with the 6l netlist (see Open points). Pad 1 at +x resolved by view reasoning (moderate confidence). **Our deviation, h15g:** signal lands 0.25 mm wide, up to h15f 0.20, drawing 0.23, because JLCPCB asks for lands of at least 0.25 mm; paste stays 0.20 wide. Not proven by a solder test. | Lands PASS (moderate): the PCB layout view shares columns with the top view above it, where PIN 1 is at the right and PIN 19 at the left; fp pad 1 at +x. Pin functions: PASS by the spec table, independent of the drawing. |
| TF1 | C49260564 | DM3AT-SF-PEJM5(21) | microSD / SD-SMD_DM3AT | PASS against the sister part | Hirose DM3 catalogue May 1 2017 p3, for DM3AT-SF-PEJM5 | Switch pad A/B assigned to fp pads by position only. Offsets to slot centreline not re-derived. | PASS. Recommended mounting pattern is a TOP VIEW with #1 rightmost; fp pad 1 at the right end. **Land and outline from C114218's drawing, sister part, photos agree by eye.** No drawing names the (21), [see below](#tf1-what-the-land-of-the-21-rests-on). |
| J1 | C5362158 | 05A20L24P | FPC 24P 0.5 | pin-1 end NOT VERIFIED; contacts at the bottom by the drawing; nets read from the 6l netlist (pins 1, 12, 23 on ACC_5V behind U9, pin 9 +3V3, pin 16 PC1 after the pin swap); lands PASS (J3387 L3380) | HanElectricity drawing A 2015/5/3 | The drawing has no pin-1 mark, so the pin-1 end cannot be verified. Contacts at the bottom, read from section A-A of the drawing: the lower spring arm, next to the board, has the raised contact points; not stated in words, not seen on a part. | NOT VERIFIED: no pin-1 mark; contact side bottom, by section A-A; fp pad 1 at x -5.75 (left) is unconfirmed. |
| DP40 | C50980 | 2x20 header | 2.54 mm 2x20 | pins NOT VERIFIED; lands PASS (J1091 L830) | BOOMELE drawing | No pin numbering on the drawing, only the usual odd/even convention. Drawing hole 1.0 vs fp drill 1.1. **Our deviation, h15g:** lands 1.77 mm instead of 1.80, pad 1 1.545 x 1.77 instead of 1.575 x 1.80. This gives the tracks beside the header the 0.10 mm to a land that JLCPCB asks for. Ring at least 0.22 mm (pad 1), 0.33 at the others. | NOT VERIFIED from the datasheet (no numbering). Secondary: Pi layout (pin 1 square pad, odd pins inner row, even pins board-edge row). Board placement (read again on d68_1_e71): rot 180 deg, pin 1 at the SD end, odd row inner, consistent with a Pi Zero turned 180 deg. |
| SW1, SW2 | C231329 | B3U-1000P | SW_Push / SW_SPST_B3U-1000P | PASS | Omron B3U catalogue A-241 p2 | Pads 0.9x1.7 at +-1.7 vs example 0.8x1.7 (outer 4.2, inner 2.6): 0.05 mm. Two-terminal, 1/2 interchangeable. | N/A: two-terminal, interchangeable. |
| ANT1 | C50311081 | AANI-CH-0070-T | ANT / ANT-SMD_4P L1.0 W0.5 | pins PASS; lands PASS | Abracon AANI-CH-0070 (LCSC copy) p3 pins, p5 land, p10 matching | Since 30 Dec 2026, for C17531353 (Johanson, no stock). 1 and 4 feed, 2 and 3 GND, numbered in the same direction as ours. Land of p5 equals ours: pads 0.25 x 0.30 mm, gaps 0.10 and 0.30 mm. **The 0.10 mm between lands 2 and 3, and 1 and 4, is the makers' drawing and exactly JLCPCB's least for a soldermask bridge** (1 oz, green; black and white need 0.13 mm), without reserve; JLCPCB lists no spacing for two pads of one net (page read 30 Dec). JLCPCB's library footprint has the same pads within 0.046 mm, **turned 180 degrees**: `jlc_angles.HALF_TURN`. Body 0.45 mm high at most. The 3.5 mm of clear ground are not met (3.0 mm), see TABLES.md section 6 | PASS for pins and land |
| XS1 | C5210655 | X201624MOB4SI | crystal / CRYSTAL-SMD_4P 2.0x1.6 | pins PASS, lands PASS (J4928 L915) | YXC YSX211SL p1 (CL options 8, 9, 12 pF or specify) | MPN decode (24 MHz, CL) not in the datasheet: NOT VERIFIED. CS1/CS2 18 pF gives 9 pF plus stray, so about 12 pF: fits a 12 pF part, not a 16 pF one. | PASS. p1 "Top View": #1 bottom-left, #2 bottom-right, #3 top-right, #4 top-left; crystal connection on #1/#3, GND on #2/#4; fp 1 (-0.7,+0.55) bottom-left, 2 bottom-right, 3 top-right, 4 top-left. |
| YW1 | C136078 | X3S026000BG1S-HU | crystal / CRYSTAL-SMD_4P 3.2x2.5 | PASS (J3038 L3035) | Harmony HSX321S spec 2016.09.29 p1 (26 MHz, CL 16 pF) | CW20/CW21 24 pF plausible. | PASS. "TOP VIEW" #1 bottom-left, CCW, crystal on 1/3, GND on 2/4; fp 1 (-1.1,+0.85) bottom-left, CCW. |
| Y3 | C1987384 | TG-3541CE | OSC_Epson_TG-3541CE | PASS (J1120 L903) | Epson TG-3541CE/CEA rev 1.0 p1, p3 | Frequency suffix KXA3 not decoded. | PASS (moderate). p3 land pattern top view, #1 bottom-left; fp 1 (-1.55,+1.0) bottom-left, 1-5 along the bottom, 6-10 back along the top. |
| Q2 | C15127 | AO3401A | PMOS / SOT-23 | PASS conditional (J1477502, base) | AOS AO3401A Rev 3.1 Dec 2023 p1 | Datasheet has no package drawing or pin numbers; numbering follows JEDEC TO-236. No land pattern, pad size not verified. | PASS. AOS p1 "Top View": D top, G bottom-left, S bottom-right. Fp pad 3 left, pad 1 (1.15,+0.95), pad 2 (1.15,-0.95); turn pad 3 to the top (90 deg CW) and pad 1 is bottom-left (G), pad 2 bottom-right (S). Symbol 1=G, 2=S: correct. |
| Q4, Q5 | C113315 | 2SK3018T106 | NMOS / SOT-323 | PASS after fix: pad 1 = S (HSCL/HSDA), pad 2 = G (+3V3_VCC_IO), pad 3 = D (HDMI_SCL/SDA) in the 6l netlist; lands PASS (J54791 L42210) | Rohm 2SK3018 Rev.B p1 | The symbol was wrong earlier (G on 1, S on 2); fixed on the merged branch. | PASS. Rohm p1 drawing (view unlabelled, read as top view): D top, G bottom-left, S bottom-right. Project footprint `lcsc:SOT-323_L2.0-W1.3-P1.30-LS2.1-TR` is the mirror of KiCad stock SOT-323 and follows Rohm numbering: pad 3 (-0.8,0), pad 1 (+0.8,-0.65), pad 2 (+0.8,+0.65); turning pad 3 to the top (90 deg clockwise) puts pad 1 bottom-right (source) and pad 2 bottom-left (gate). |
| D1, D2 | C130719, C130723 | NCD0402R1, NCD0402G1 | LED / LED 1005 | PASS (J280122, J455212) | NationStar chip LED sheet p2 | (1) is the cathode, matches the schematic. Land view is a bottom view. D2 assumed to share the drawing. | Datasheet side CLOSED, placement side needs the preview. NationStar FGH/BD-0053.01-21B p2: terminal (1) is the cathode (polarity drawing "-" on (1)); outline top view (emitting centre visible) has (1) at the left end at rotation 0; the green T cathode mark is on the underside next to (1). Lands on pad 1 (-0.37), net GND. JLC pad map (rea/tau-zero-rpi-clone.jlc-pads.json, C130719) holds the same pad 1 at (-0.37,0), so the CPL rotation is the geometric match to JLC pad numbering. |
| D17 | C22624 | B5819WS | Schottky / SOD-323 | PASS conditional (J309841) | JCET B5817WS-5819WS Rev E p1, p3 | Bar is the cathode. The datasheet has no pad numbers, so bar-to-pad mapping relies on the KiCad K=1 convention. VRRM 40 V, 1 A. | Datasheet side CLOSED: JCET B5819WS Rev E p3 top view: "+" left, "-" right, black bar at the RIGHT end at rotation 0 (cathode). Fp pad 1 (K, HDMI_CEC) is LEFT, so at rotation 0 the bar would sit on pad 2 (anode net): the part must go on rotated 180 deg from the datasheet drawing. C22624 is NOT in the project pad map, so no rotation check exists for it. Fp has no silkscreen polarity mark. Preview must settle it. |
| ED2, ED3, ED4, ED13, ED14 | C2443373 | PESD24VF1BLYL | TVS / SOD-882 | PASS (J455628) | Nexperia PESD24VF1BL 14 Feb 2014 p2, Fig 9 p10 | Bidirectional, VRWM 24 V. **Our deviation, h15g:** mask 0.02 mm beyond the land, Nexperia draws 0.05; land and paste as drawn. Not proven by a solder test. | N/A: bidirectional, two pins interchangeable. |
| ED7, ED9, ED10, ED15, ED17 | C907837 | RCLAMP0524P | TVS array / DFN2510-10 | PASS (J326134) | Tech Public RCLAMP0524P p1, p5 | Pins 3 and 8 share a centre pad. Moisture level 3. **Our deviation, h15g:** the eight outer lands 0.25 mm wide, the maker draws 0.20, because JLCPCB asks for lands of at least 0.25 mm; paste as drawn. Not proven by a solder test. | PASS. Datasheet drawing: pins 1-5 along the bottom left to right, 6-10 along the top right to left, GND centre; fp identical orientation (pin 1 (-1.0,+0.44) bottom-left). View is unlabelled but a mirror only swaps equivalent clamp channels (1<->5, 2<->4), so it cannot change function. |
| ED8, ED16 | C2905641 | AZ5825-01F | TVS / DFN1006-2 | PASS-note (J15919) | Tech Public AZ5825-01F p1, p4 | Pads smaller than suggested (overall 1.04 vs 1.30). Bidirectional. ED16 (30 Dec) on RESET, 1.8 V: stand-off 5 V, 27 pF. | N/A: bidirectional single line. |
| ED11, ED12, ED28, ED29 | C461221 | PESD5V0R1BSFYL | TVS / DFN0603-2 land | - (new 1 Jan) | Nexperia PESD5V0R1BSF 7 May 2015 p2, p4, p7, p8 | Bidirectional, V_RWM 5.0 V, 0.10 typ / 0.15 max pF. Body 0.60 x 0.30 mm. **Land of ED20-ED27, 0.25 x 0.30 at 0.40, is larger than the maker's** 0.14 x 0.24 at 0.40 (p8): our own choice, not proven by a solder test. **Paste 0.24 mm along the part and 0.27 across per land, not the land's own outline**, after Nexperia's guide for this package, AN11046 Rev. 3 p8 (0.256 square, 0.16 apart). On a stencil of 0.10 mm its area ratio is 0.635, Nexperia aims at over 0.62 (p11). JLCPCB's stencil thickness is not known to us. Angle at JLCPCB not seen yet. | N/A: bidirectional, p2: both pins are cathodes. |
| ED30 | C436349 | TPD1E05U06DPYR | TVS / X1SON DPY0002A | - (new 1 Jan) | TI SLVSBO7O p3, p7, p34 to p36 | On USB1_VBUS. V_IO 0 to 5.5 V, breakdown at least 6.5 V. Land is TI's, 0.30 x 0.50 at 0.70. Angle at JLCPCB not seen yet. | PASS. Table 4-1 p3: pin 1 I/O, pin 2 GND; pad 1 on USB1_VBUS, pad 2 on GND. |
| ED20-ED27 | C970028 (field `LCSC Part`) | TPESD0P2RF-02LS | TVS / DFN0603-2 | PASS (J154 L150) | Tech Public TPESD0P2RF-02LS p1, p4 | On HDMI TMDS lines HTX0-2 and HTXC, pin 1 signal, pin 2 GND. VRWM 5 V, Cj 0.2 typ / 0.25 max pF. Low stock, see the stock table. | N/A: bidirectional. |
| L2 (changed 28 Dec) | C24383011 | AOTA-B252010S1R5MT | inductor / tau_zero:L_Abracon_AOTA-B252010S | PASS (J856) | Abracon AOTA-B252010S data sheet | 1.5 uH, Isat 3.7 A, Irms 3.6 A, DCR 42 mohm max. Body 1.0 mm high. Pads 1.0x2.0 at +-0.9, the recommended land. | N/A: two-terminal. |
| U10 (new 28 Dec) | C2870458 | TLV76718DRVR | tau_zero:WSON-6-1EP_2x2_P0.65_TI_DRV0006A | PASS pins; lands PASS (J216) | TI TLV767 SLVSE84D, Table 5-1 and figure 5-2 (DRV, fixed), land DRV0006A | 1 OUT and 2 SNS on +1V8_AVCC, 3, 5 and pad 7 GND, 4 EN on +1V8, 6 IN on +5V. +-1 % for VIN of at least 3.0 V (ours 4.66 V at least; 16 V at most allowed), 1 mA to 1 A and -40 to 125 C. R55 alone draws the 1 mA (1.18 mA at 1.782 V), because no source says what AVCC draws at least. Body 0.8 mm high at most. Exposed pad: one paste window 1.0x1.4 (87.5 %). TI p43 draws two of 1.0x0.7 with the same area: the land check of the pipeline takes one window per pad, so they follow when it can read two (U8 pad 8 has the same open point). | Read by the author of the schematic change, and by a second reader on 28 Dec. |
| L3 | C668312 | DFE201612E-R47M=P2 | inductor / L_Murata_DFE201612E_2016 | rating PASS; lands PASS after the footprint fix (J17029 L17030) | Murata J(E)TE243A-0006B-01 p2, p5 | See fault 2. | N/A |
| LP1, LP2, LP3 (changed 28 Dec) | C5122469 | CMLO252010T1R0MTT | inductor / tau_zero:L_Cybermax_CMLO252010T | PASS (J1840) | Cybermax CMLO252010T data sheet p1 (land, body), p2 (ratings) | 1.0 uH, Isat 4.80 A max, Irms 4.10 A, DCR 25 mohm typical, 30 max. Body 1.0 mm high at most. Pads 0.9x2.1 at +-0.95: the land of the sheet (A, the gap, 1.0; B, overall, 2.8; E 2.1). | N/A |
| LW1 | C2849424 | PNLS252010-4R7M | inductor / IND-SMD_L2.5-W2.0-B | value PASS; lands NOT VERIFIED (J1957 L1950) | PNLS spec Appendix A | 4.7 uH, DCR 300 mohm, Isat 0.95 A. No recommended pattern in the document. Fp pads 1.1x2.2 at +-0.9. | N/A |
| CP26 (changed 30 Dec) | C600583 | T520B107M010ATE070 | polymer tantalum / KEMET_T490_B_3528_21_DensityB | PASS (J14630) | KEMET T2076_T52X-530, 2026-12-03: p24 ratings, p7 and p32 derating, p36 surge and reverse voltage, p37 table 2 land, p39 reflow, p40 polarity | 100 uF +/-20 %, 10 V up to 105 C, 9.0 V recommended; +5V is 5.36 V at most, 5.89 V in a fault. ESR 70 mOhm max, leakage 100 uA max, moisture level 3. Land Density B (L 1.80, S 1.12, W 2.23) equals the fp, whose name still says T490. Symbol pin 1 is "+" on +5V. **Before: C696794, T490B157M010ATE500, FAIL.** KEMET recommends at most 5.0 V on it at any temperature (T2004 p7). Its rating above 40 C is not clear: the table on p7 says 5.0 V up to 85 C, the chart beside it a line from 10 V at 40 C to 5 V at 85 C. This audit had only the T491 sheet and missed both. | Stripe is plus, the anode end (T2076 p40). Fp pad 1 (+, +5V) at x=-1.46 and the fp Fab layer draws the stripe at the left, so stripe end = pad 1. No silkscreen. Preview must show the stripe over the pad on +5V. Changed and read by the author of the schematic change; second reader: open. |
| TP1-TP16 | none | test points | TestPoint_Pad_D1.0mm | no datasheet | n/a | Plain 1.0 mm pad. | N/A |

## Passives

Pins of two-terminal parts are trivially numbered 1/2. Lands were compared only with the body size, not with a manufacturer pattern. Yageo points to a separate "Chip resistors mounting" document; Murata and Samsung give no land patterns in the sheets above.

### Capacitors

| Refs | LCSC | MPN | Value | Footprint | Code/value/rating | Lands | JLC stock | Note |
|---|---|---|---|---|---|---|---|---|
| C4,CP11,CS12,C56,C57 | C335103 | GRM035R60J475ME15D | 4.7uF | lcsc:C_0201_0603Metric_C335103 | MATCH (LCSC record: 4.7uF X5R 6.3 V) | NOT VERIFIED vs maker land pattern | 275088 | on rails below 4 V only (check the net before reuse). CS12, C56 and C57 since 30 Dec, at 1.8 V. Land against Murata GRM035R60J475ME15-01A p26, row +/-0.09: gap 0.29 (0.23 to 0.30), length 0.35 (0.25 to 0.35), width 0.40 mm (0.30 to 0.40) |
| C3, C52, C55 (changed/new) | C6204143 | GRM035R61C225ME01D | 2.2uF | lcsc:C_0201_0603Metric_C335103 | PASS: Murata GRM035R61C225ME01D sheet p1 gives 0603M (0201) 0.6x0.3x0.5 mm, X5R, DC 16 V, 2.2 uF +-20%, -55 to 85 C, "Limited application: for only mobile devices" | NOT VERIFIED vs maker land pattern (footprint shares the 4.7uF pad set, 0.35x0.4 at +-0.32) | 8574 | C3 and C52 on ACC_5V (31% of rating), C55 on +5V (up to 5.4 V, 34% of rating). DC-bias curve not in the sheet; capacitance at 5 V not quantified. The "mobile devices only" limitation is a Murata application note: flag for a product that is not mobile equipment. |
| CS5, CS7, CS22 (30 Dec) | C5140319 | GRM035C80J225ME01D | 2.2uF | lcsc:C_0201_0603Metric_C335103 | PASS: Murata product page, 30 Dec 2026: 0603M (0201) 0.6 x 0.3 mm +/-0.09, 0.5 +/-0.05 mm high, X6S, DC 6.3 V, 2.2 uF +/-20 %, -55 to 105 C, in production, for consumer and industrial equipment | Land of the GRM035: gap 0.29 (0.23 to 0.30), length 0.35 (0.25 to 0.35), width 0.40 mm (0.30 to 0.40) | 39029 can be ordered, 30 Dec | 0.93 uF left at worst at 0.95 V, TABLES.md 2g. $0.17 each. Row written by the author of the change; second reader: open |
| CD2-CD5,CP15,CW27; CS19 on the land of C85923 | C170153 | CL03A105MP3NSNC | 1uF | lcsc:C_0201_0603Metric; CS19 lcsc:C_Murata_GRM033_KE14 | MATCH (LCSC record: Capacitance=1uF; Temperature Coefficient=X5R; Tolerance=±20%; Voltage ) | NOT VERIFIED vs maker land pattern | 450195 |  |
| CP12, CS11, CS14 (30 Dec) | C2981729 | GRT033C81A105ME13D | 1uF | lcsc:C_0201_0603Metric_C335103 | PASS: Murata product page, 30 Dec 2026: 0201, 0.6 x 0.3 x 0.3 mm, each +/-0.09, X6S to 105 C, DC 10 V, +/-20 % | Murata's land for +/-0.09 mm: gap 0.29 (0.23 to 0.30), length 0.35 (0.25 to 0.35), width 0.40 mm (0.30 to 0.40) | 41881 can be ordered, 30 Dec | Was C170153, X5R to 85 C. Typically 0.47 uF left at 3.3 V at small signal, 0.28 before. Row written by the author of the change; second reader: open |
| CD16 | C85901 | GRM0335C1H2R2CA01D | 2.2pF | lcsc:C_0201_0603Metric | MATCH (LCSC record: Capacitance=2.2pF; Temperature Coefficient=C0G; Voltage Rating=50V) | NOT VERIFIED vs maker land pattern | 17906 |  |
| CE1 | C285110 | 0201B332K500NT | 3.3nF | lcsc:C_0201_0603Metric | MATCH (LCSC record: Capacitance=3.3nF; Temperature Coefficient=X7R; Tolerance=±10%; Voltag) | NOT VERIFIED vs maker land pattern | 25106 | dV/dt cap of U6, 3.3n 50 V ok |
| CP13, CS20 (new on fab/lradc-1n), CE2 (draft, 2 Jan) | C272854 | CC0201KRX7R8BB102 | 1nF | lcsc:C_0201_0603Metric | MATCH (LCSC record: Capacitance=1nF; Temperature Coefficient=X7R; Tolerance=±10%; Voltage ) | NOT VERIFIED vs maker land pattern | 155320 |  |
| CS3 (changed 28 Dec) | C190183 | CC0201KRX5R6BB104 | 100nF | lcsc:C_0201_0603Metric | MATCH (LCSC record: 100nF 10V X5R ±10% 0201) | NOT VERIFIED vs maker land pattern | 1958680 | reset delay, 1.8 V |
| CS1,CS2 | C62164 | 0201CG180J500NT | 18pF | lcsc:C_0201_0603Metric | MATCH (LCSC record: Capacitance=18pF; Temperature Coefficient=C0G; Tolerance=±5%; Voltage ) | NOT VERIFIED vs maker land pattern | 1206288 | xtal load for XS1 (YSX211SL CL options 8/9/12 pF): 9 pF + stray, fits 12 pF, actual CL of X201624MOB4SI not decoded |
| CS8 (30 Dec) | C161457 | GRM033C80J224ME90D | 220nF | lcsc:C_0201_0603Metric | PASS: Murata product page, 30 Dec 2026: 0201, 0.6 x 0.3 x 0.3 mm, each +/-0.03, X6S to 105 C, DC 6.3 V, +/-20 % | NOT VERIFIED vs maker land pattern, land as before | 14852 can be ordered, 30 Dec | Was C76932, X5R, same body. Row written by the author of the change; second reader: open |
| CS9, CS10 (30 Dec) | C2169138 | MSASL063BC6474KFNB33 | 470nF | lcsc:C_0201_0603Metric_C335103 | PASS: Taiyo Yuden product page, 30 Dec 2026: 0201, 0.6 x 0.3 x 0.3 mm, each +/-0.09, X6S to 105 C, DC 10 V, +/-10 % | Murata's land for +/-0.09 mm: gap 0.29 (0.23 to 0.30), length 0.35 (0.25 to 0.35), width 0.40 mm (0.30 to 0.40); Taiyo Yuden's own table for the series (specification MLRME220S0228, PDF p21): gap 0.20 to 0.30, length 0.20 to 0.30, width 0.25 to 0.40, so our length is 0.05 over it, judged in [02.03](../../rea/reviews/02.03/findings.md) | 38046 can be ordered, 30 Dec | Was C326573, X5R 6.3 V. Row written by the author of the change; second reader: open |
| CW20,CW21 | C541209 | CC0201JRNPO9BN240 | 24pF | lcsc:C_0201_0603Metric | MATCH (LCSC record: Capacitance=24pF; Temperature Coefficient=NP0; Tolerance=±5%; Voltage ) | NOT VERIFIED vs maker land pattern | 7262 | xtal load for YW1 (CL 16 pF per HSX321S p1): 24p+stray, plausible, not measured |
| C12,C42,CC2,CC4-CC6,CC8,CD6-CD15,CH1,CP14,CP27,CS13,CS15-CS18,CU7,CW24,CW26 | C85923 | GRM033C71C104KE14D | 100nF | lcsc:C_Murata_GRM033_KE14 | MATCH (LCSC record: Capacitance=100nF; Temperature Coefficient=X7S; Tolerance=±10%; Voltag) | NOT VERIFIED vs maker land pattern | 1405135 | 16 V ok on all nets (max 5 V) |
| C11,C16,C17,CC1,CD1,CP2-CP5,CP7,CP8,CP10,CS4,CS6,CS21 | C15525 | CL05A106MQ5NUNC | 10uF | lcsc:C_0402_1005Metric_C15525 | MATCH (LCSC record: 10uF X5R 6.3 V) | NOT VERIFIED vs maker land pattern | see stock table | rails below 4 V only |
| CC7, CH2, CU4, C50, C59 (changed/new) | C315248 | CL05A106MP5NUNC | 10uF | lcsc:C_0402_1005Metric_C15525 | PASS: Samsung CL05A106MP5NUNC spec sheet p1: 0402, X5R, 10 uF +-20%, rated 10 V, 1.0x0.5x0.5 mm (+-0.2), terminal 0.25 +-0.10 | NOT VERIFIED vs maker land pattern | 526632 | CC7, CU4, C50 on +5V1 (U8 out), CH2 on HDMI_5V, C59 on +5V at the output of U6 (30 Dec, 5.36 V at most): 50 to 54% of rating, no longer the 79% warning. The DC-bias curve is in `tools/rescope/make_critical.py` (the 6.3 V part lost about 76%). |
| C58 (new 30 Dec) | C307331 | CL05B104KB54PNC | 100nF | lcsc:C_0402_1005Metric_C15525 | MATCH (LCSC record: 100nF X7R 50 V) | Land of the 10 uF parts: 0.07 mm wider than Samsung's table for 1005 ±0.05 (CL05A106MQ5NUNC p33), gap and length inside | see stock table | TYPEC1_VBUS at the input pin of U6. TI asks for twice the input voltage (SLVSFC9C p60 to 62); the other 100 nF part is 16 V |
| CW22 | C368809 | CL05A475KP5NRNC | 4.7uF | lcsc:C_Samsung_CL05_015 | MATCH (LCSC record: Capacitance=4.7uF; Temperature Coefficient=X5R; Tolerance=±10%; Voltag) | NOT VERIFIED vs maker land pattern | 1309765 |  |
| C5,C44 | C96446 | CL10A106MA8NRNC | 10uF | lcsc:C_0603_1608Metric_C96446 | MATCH (LCSC record: Capacitance=10uF; Temperature Coefficient=X5R; Tolerance=±20%; Voltage) | NOT VERIFIED vs maker land pattern | 4838924 | 25 V on 5 V ok |
| C41,C43,C53,CW25 | C59461 | CL10A226MQ8NRNC | 22uF | lcsc:C_0603_1608Metric | MATCH (LCSC record: Capacitance=22uF; Temperature Coefficient=X5R; Tolerance=±20%; Voltage) | NOT VERIFIED vs maker land pattern | 3361570 | 6.3 V on +3V3 ok (52%), C53 on VDD_CPU |
| C54 (changed 29 Dec) | C140782 | GRM188R60J476ME15D | 47uF | lcsc:C_0603_1608Metric | PASS: Murata GRM188R60J476ME15-01A p2 (10 Jun 2026): 47 uF, X5R, 6.3 V, +-20%, 1.6 x 0.8 x 0.8 mm (+-0.2), "In production". For consumer equipment only | No recommended land in the sheet. Test board p6: gap 1.0, over all 3.0, width 1.2 mm; ours 0.65, 2.45, 0.95, as for the other 0603 | 195649 | VDD_SYS, at most 0.99 V. 40.1 uF at 0.94 V (typical curve) |
| C40,C45-C49,CP1,CP6,CP9,CW23 | C86295 | CL10A226MP8NUNE | 22uF | lcsc:C_0603_1608Metric | MATCH (LCSC record: 22uF X5R 10 V) | NOT VERIFIED vs maker land pattern | 611033 | C40, C45-C49, CP1, CP6 and CP9 are on +5V/+5V1 (50% of rating); expect heavy DC-bias loss. U8 needs CI >= 4 uF and CO >= 7 uF effective (ZHCSJ11D p5). |
| C51 | C85923 | GRM033C71C104KE14D | 100nF | lcsc:C_Murata_GRM033_KE14 | MATCH (same code as the other 100 nF) | NOT VERIFIED | see stock table | on ACC_5V next to C52: 16 V rating on 5 V is fine |

### Resistors

| Refs | LCSC | MPN | Value | Footprint | Code/value | Lands | JLC stock | Note |
|---|---|---|---|---|---|---|---|---|
| RW20 | C100162 | CR0201JH0220G | 22R | lcsc:R_0201_0603Metric | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 807 | UniOhm CR0201, uses the Yageo-named footprint (same 0201 pads) |
| R15,R32,R44,R46,R48,R49,RC1,RC3,RW21 | C106224 | RC0201FR-07100KL | 100k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 827709 |  |
| R5,R6,R19,R20,R23,R38,R39,R53,R56,RC4,RC5,RD6,RH3,RH13,RH14,RS7,RS9,RW9,RW22 | C106225 | RC0201FR-0710KL | 10k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 2347550 | R56 (100k until 29 Dec) holds EN of U10 low |
| RS10-RS14 | C295718 | RC0201FR-07120RL | 120R | lcsc:R_Yageo_RC0201 | LCSC record to be read with the stock | NOT VERIFIED vs maker land pattern | see stock table | In CMD and D0 to D3 of the SD card, 30 Dec. Row written by the author of the change |
| R33, RS4 | C295794 | RC0201FR-0733RL | 33R | lcsc:R_Yageo_RC0201 | MATCH (LCSC record, 30 Dec) | NOT VERIFIED vs maker land pattern | 374480 | R33 new on fab/ds-parts, RS4 on fab/rs4-33 (was C106226, 10R); row written by the author of the change |
| CW29 | C1329438 | LQP03HQ2N2B02D | 2.2nH | lcsc:C_0201_0603Metric | MATCH (LCSC record) | Body 0.6 x 0.3 mm, Murata sheet | 46362 | Fitted since 30 Dec 2026. A coil, in spite of its name |
| R10 | C541189 | CC0201CRNPO9BN5R1 | 5.1pF | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | Body 0.6 x 0.3 mm as the resistor, Yageo CC sheet | 12359 | A capacitor since 30 Dec 2026, in spite of its name |
| R42,RH12,RP4 | C138135 | RC0201FR-074K7L | 4.7k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 4049903 |  |
| RP3 | C138163 | RC0201FR-07200KL | 200k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 560611 |  |
| RD2,RD3 | C138165 | RC0201FR-071KL | 1k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 1401924 |  |
| RP5,RP7 | C142018 | RC0201FR-072K2L | 2.2k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 969712 |  |
| R45, R54, R55 | C155737 | RC0201FR-071K5L | 1.5k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | see stock table | R54 is the U9 ILIM resistor, see U9. R55 is the base load of U10 |
| RD1,RD5 | C155745 | RC0201FR-07240RL | 240R | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 276930 |  |
| R52,RH7,RW10 | C273283 | RC0201FR-0727KL | 27k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 61714 | R52 27k/R53 10k EN divider on +5V -> 1.35 V vs EN VIH 1.2 V (TPS63802 p5) |
| R4,RP1,RP2 | C274341 | RC0201FR-075K1L | 5.1k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 96802 |  |
| RS8 | C274346 | RC0201FR-07150KL | 150k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 42824 |  |
| RH15 | C295780 | RC0201FR-0718KL | 18k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 29878 |  |
| RH2,RH4 | C295785 | RC0201FR-071K8L | 1.8k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 6190 |  |
| RS3 | C295786 | RC0201FR-071ML | 1M | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 1821961 |  |
| R8,R9 | C295802 | RC0201FR-07470RL | 470R | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 180625 |  |
| R47,RE1 | C327390 | RC0201FR-07374KL | 374k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 7271 |  |
| R7 | C327392 | RC0201FR-072KL | 2k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 166894 |  |
| RP6 | C57784 | RC0201FR-07510RL | 510R | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 462953 |  |
| RD4,RH6,RS1,RW11-RW15 | C77623 | RC0201FR-07100RL | 100R | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 1237694 |  |
| RE2 | C851667 | RC0201DR-071K27L | 1.27k | lcsc:R_Yageo_RC0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 3929 |  |
| R41,R51 | C852211 | RT0201BRD0710KL | 10k | lcsc:R_Yageo_RT0201 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | see stock table | R51 10k thin film; second 10k code (RC0201 C106225) used elsewhere, both fine |
| R40 | C852795 | RT0402BRD0745K3L | 45.3k | lcsc:R_Yageo_RT0402 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 10632 | divider for U8 (R50 90.9k/R51 10k -> 5.05 V, VFB 0.5 V TPS63802 p5) / U3 (R40 45.3k/R41 10k -> 3.32 V, Vout=0.6(1+R1/R2) AN_SY8089/A Rev 0.9A application section) |
| R50 | C852949 | RT0402BRD0790K9L | 90.9k | lcsc:R_Yageo_RT0402 | MATCH (LCSC record) | NOT VERIFIED vs maker land pattern | 2619 | divider for U8 (R50 90.9k/R51 10k -> 5.05 V, VFB 0.5 V TPS63802 p5) / U3 (R40 45.3k/R41 10k -> 3.32 V, Vout=0.6(1+R1/R2) AN_SY8089/A Rev 0.9A application section) |

## Capacitors on 5 V nets (updated)

| Cap | Net | Part | Rating use at 5.0 V | Status |
|---|---|---|---|---|
| CU4, CC7, C50 | +5V1 (U8 output, U4/U5/U9 VIN) | CL05A106MP5NUNC 10 V | 50% (54% at 5.36 V) | PASS on voltage. Capacitance at bias: Samsung's typical curve is in `tools/rescope/make_critical.py`. |
| CH2 | HDMI_5V | same | 50% (HDMI 5.25 V max: 53%) | same |
| C3, C52 | ACC_5V (behind U9) | GRM035R61C225ME01D 16 V | 31% | PASS on voltage. Murata "mobile devices only" application limit. |
| C45-C49, CP1, CP6, CP9 | +5V, +5V1 | CL10A226MP8NUNE 10 V | 50% | U8 needs CI >= 4 uF and CO >= 7 uF effective (TPS63802 ZHCSJ11D p5); at -75% bias loss two 22 uF still give about 11 uF. |

For the previous 6.3 V CL05A106MQ5NUNC the Samsung characteristics sheet showed about -76% at 5.0 V and -78% at 5.36 V.

## Open points: what was found, what stays open, and the check that closes it

| Item | Found | Stays open | Check that closes it |
|---|---|---|---|
| HDMI1 pin function table (C2682170, XKB A71-05H4-111N1) | CLOSED. HDMI Specification Version 1.3a (HDMI Licensing, LLC), Table 4-3 "Type C Connector Pin Assignment", p13 of 156, lists the 19 contacts. All 19 agree with the 6l netlist: 1, 4, 7, 10 shields to GND; 2/3 TMDS Data2+/- to HTX2_P/N; 5/6 Data1+/- to HTX1_P/N; 8/9 Data0+/- to HTX0_P/N; 11/12 Clock+/- to HTXC_P/N; 13 DDC/CEC ground to GND; 14 CEC to HDMI_CEC; 15 SCL to HDMI_SCL; 16 SDA to HDMI_SDA; 17 Reserved unconnected; 18 +5V to HDMI_5V; 19 HPD to HDMI_HPD (pins 20-23 shell to GND). The physical pin-1 end still comes from the XKB drawing REV A0 (pin 1 at the right in its top view), not from the spec. | The spec states contact numbers, not where pin 1 sits on this part. | Pin-1 end: JLC assembly preview, or a loose-part check against the XKB drawing. |
| DP40 numbering (C50980, BOOMELE 2x20 header) | Drawing shows lands and the 1.0 mm hole only (fp drill 1.1). No search result gave a primary Raspberry Pi mechanical or numbering page; secondary sites agree on odd pins in one row, pin 1 3V3, pin 2 5V. In the 6l netlist pins 1 and 17 are +3V3, pins 2 and 4 are ACC_5V (behind U9, not +5V), pins 6, 9, 14, 20, 25, 30, 34, 39 GND; pins 8 and 10 are the UART0 console, as on a Pi: pin 8 through R8 (470R) to UART0_TX_PH0, pin 10 through R9 to UART0_RX_PH1, with TP14 and TP15 on the header side. | Primary numbering document. | The header is plain 2.54 mm, so numbering is the board's own: close by a view of the JLC assembly preview with the square pad at pin 1 and by checking +3V3 on pin 1 and ACC_5V on pin 2 against the Raspberry Pi 40-pin documentation on raspberrypi.com. |
| J1 contact side and pin-1 end (C5362158, Han 05A20L24P) | LCSC and JLC list the part as bottom contact; the Han drawing (A, 2015/5/3) shows the same in section A-A, without words, and has no pin-1 mark. Pin 24 versus pin 1 end follows the pad numbering, which is plain. | Contact side as drawn by the maker. | Measure a loose part: with the flap hinged toward the viewer, see which side the contacts are on, then continuity from pad 1 to the contact nearest the board edge. Or JLC's assembly preview showing contacts toward the interior (see below). |
| Lands without a maker's pattern | LW1 (PNLS spec has none), all passives (Yageo points to another document; Murata, Samsung give none). | Maker land for those parts. | Yageo "Chip resistors mounting", or JLC DFM report on the real files, which compares pads to the part body. |
| D1/D2, D17, CP26 polarity on the board | Data sheet side closed: D1/D2 cathode is terminal (1), D17 bar is the cathode (JCET Rev E p1, p3), CP26 stripe is the anode end (KEMET T2076 p40). None has a silkscreen polarity mark. | Whether the assembly orientation is right. | JLC's assembly preview must show: D1/D2 cathode end over pad 1 (GND), D17 bar over HDMI_CEC pad 1, CP26 stripe over the +5V pad 1. U10: pin-1 dot at the top-left pad (OUT, +1V8_AVCC) at rotation 0. |

## Stock table (collected 2026-12-28, 83 distinct LCSC codes, C140782 on 29 Dec, C307331, C295794 and the three of the antenna on 30 Dec, 248 components in the netlist without RW1-RW5, with R56, CS20, CS21, C58, C59, ED16, TP1-TP16 and the unfitted CW28)

Quantity: 5 boards plus a spare allowance chosen by this audit: +20 for 0201/0402 passives, +10 for 0603 passives, +2 for everything else. (The project's own check, `tools/check_supply.py`, uses JLC's recommended quantity; the figures here are simpler and stated so they can be replaced.) Type: JLC "basic" = no extra feeder fee, "extended" otherwise. Risk rule: AT RISK = JLC stock below 5 times the need; WATCH = JLC stock below 10 times the need, or LCSC stock below the need (JLC stock alone then carries the order).
5 lines are basic, 78 are extended. The lines changed by fab/sch-values were read again the same day. A snapshot only: stock moves in hours (TF1 C114218 fell from 1119 to 444 the same day).

| LCSC | MPN | Refs | Per board | Need (5 boards + spare) | JLC stock | LCSC stock | Type | Risk |
|---|---|---|---|---|---|---|---|---|
| C970028 | TPESD0P2RF-02LS | ED20..ED27 (8) | 8 | 42 | 154 | 150 | extended | AT RISK |
| C2870458 | TLV76718DRVR | U10 | 1 | 7 | 216 | not read | extended | AT RISK (small single stock, listed by decision) |
| C50311081 | AANI-CH-0070-T | ANT1 | 1 | 7 | 43 | not read | extended | WATCH (30 Dec; 1 Jan: 0 at 08:55, 30 can be ordered at 09:38) |
| C541189 | CC0201CRNPO9BN5R1 | R10 | 1 | 25 | 12359 | not read | extended | ok (30 Dec) |
| C1329438 | LQP03HQ2N2B02D | CW29 | 1 | 25 | 46362 | not read | extended | ok (30 Dec) |
| C49260564 | DM3AT-SF-PEJM5(21) | TF1 | 1 | 7 | 2427 (30 Dec) | not read | extended | ok, but End of Life at Hirose |
| C295794 | RC0201FR-0733RL | R33, RS4 | 2 | 30 | 374480 | 321100 | extended | ok |
| C100162 | CR0201JH0220G | RW20 | 1 | 25 | 807 | 800 | extended | ok |
| C5365289 | H616 | U1 | 1 | 7 | 272 | 272 | extended | ok |
| C2798300 | AP6212 | UW1 | 1 | 7 | 691 | 691 | extended | ok |
| C852949 | RT0402BRD0790K9L | R50 | 1 | 25 | 2619 | 2600 | extended | ok |
| C50980 | 2.54mm 2*20PStraight Pin Header | DP40 | 1 | 7 | 1091 | 830 | extended | ok |
| C851667 | RC0201DR-071K27L | RE2 | 1 | 25 | 3929 | 3900 | extended | ok |
| C1987384 | TG-3541CE 32.7680KXA3 | Y3 | 1 | 7 | 1120 | 903 | extended | ok |
| C2836598 | TUSB320LIRWBR | U7 | 1 | 7 | 1295 | 1295 | extended | ok |
| C295785 | RC0201FR-071K8L | RH2, RH4 | 2 | 30 | 5930 | 5900 | extended | ok |
| C2940213 | K4B4G1646E-BYMA | UD1 | 1 | 7 | 1448 | 1448 | extended | ok |
| C541209 | CC0201JRNPO9BN240 | CW20, CW21 | 2 | 30 | 7262 | 7200 | extended | ok |
| C327390 | RC0201FR-07374KL | R47, RE1 | 2 | 30 | 7271 | 7200 | extended | ok |
| C2849424 | PNLS252010-4R7M 4.7UH | LW1 | 1 | 7 | 1957 | 1950 | extended | ok |
| C6204143 | GRM035R61C225ME01D | C3, C52, C55 | 3 | 35 | 8574 | 4590 | extended | ok |
| C3230039 | TPS22950YBHR | U4, U5, U9 | 3 | 17 | 4966 | 4966 | extended | ok |
| C5365290 | AXP313A | U2 | 1 | 7 | 2172 | 2091 | extended | ok |
| C852795 | RT0402BRD0745K3L | R40 | 1 | 25 | 10572 | 10560 | extended | ok |
| C136078 | X3S026000BG1S-HU | YW1 | 1 | 7 | 3038 | 3035 | extended | ok |
| C5362158 | 05A20L24P | J1 | 1 | 7 | 3382 | 3380 | extended | ok |
| C5210655 | X201624MOB4SI | XS1 | 1 | 7 | 3422 | 915 | extended | ok |
| C600583 (30 Dec) | T520B107M010ATE070 | CP26 | 1 | 7 | 14630 | not read | extended | ok |
| C85901 | GRM0335C1H2R2CA01D | CD16 | 1 | 25 | 17886 | 17800 | extended | ok |
| C285110 | 0201B332K500NT | CE1 | 1 | 25 | 24906 | 24900 | extended | ok |
| C2682170 | A71-05H4-111N1 | HDMI1 | 1 | 7 | 7607 | 7228 | extended | ok |
| C5187495 | SY8089AAC | U3 | 1 | 7 | 7654 | 7480 | extended | ok |
| C852211 | RT0201BRD0710KL | R41, R51 | 2 | 30 | 33150 | 21700 | extended | ok |
| C295780 | RC0201FR-0718KL | RH15 | 1 | 25 | 29878 | 29800 | extended | ok |
| C2905641 | AZ5825-01F | ED8, ED16 | 2 | 12 | 11816 | 11800 | extended | ok |
| C274346 | RC0201FR-07150KL | RS8 | 1 | 25 | 42634 | 32500 | extended | ok |
| C273283 | RC0201FR-0727KL | R52, RH7, RW10 | 3 | 35 | 60714 | 60600 | extended | ok |
| C3662799 | TPS259470ARPWR | U6 | 1 | 7 | 13516 | 13518 | extended | ok |
| C2845237 | TPS63802DLAR | U8 | 1 | 7 | 14731 | 14735 | extended | ok |
| C231329 | B3U-1000P | SW1, SW2 | 2 | 12 | 28392 | 28395 | extended | ok |
| C668312 | DFE201612E-R47M=P2 | L3 | 1 | 7 | 16896 | 16900 | extended | ok |
| C2169138 | MSASL063BC6474KFNB33 | CS9, CS10 | 2 | 30 | 38046 can be ordered (30 Dec) | not read | extended | ok |
| C190862 | W25Q128JVPIQ | U61 | 1 | 7 | 18497 | 18497 | extended | ok |
| C274341 | RC0201FR-075K1L | R4, RP1, RP2 | 3 | 35 | 96786 | 41300 | extended | ok |
| C5122469 | CMLO252010T1R0MTT | LP1, LP2, LP3 | 3 | 17 | 1840 | not read | extended | ok |
| C461221 | PESD5V0R1BSFYL | ED11, ED12, ED28, ED29 | 4 | 28 | 436393 | 436127 | extended | ok (1 Jan 2027, 09:32) |
| C436349 | TPD1E05U06DPYR | ED30 | 1 | 5 (need; loss not read) | 162925 | 159613 | extended | ok (1 Jan 2027, 09:38) |
| C24383011 | AOTA-B252010S1R5MT | L2 | 1 | 7 | 856 | not read | extended | ok |
| C113315 | 2SK3018T106 | Q4, Q5 | 2 | 12 | 53753 | 42210 | extended | ok |
| C272854 | CC0201KRX7R8BB102 | CP13, CS20, CE2 (draft) | 3 | 30 | 154940 | 148700 | extended | ok |
| C190183 | CC0201KRX5R6BB104 | CS3 | 1 | 25 | 1958680 | not read | extended | ok |
| C295802 | RC0201FR-07470RL | R8, R9 | 2 | 30 | 180355 | 101400 | extended | ok |
| C170153 | CL03A105MP3NSNC | CD2..CW27 (7) | 7 | 55 | 446205 | 386400 | extended | ok |
| C2981729 | GRT033C81A105ME13D | CP12, CS11, CS14 | 3 | 35 | 41881 can be ordered (30 Dec) | not read | extended | ok |
| C327392 | RC0201FR-072KL | R7 | 1 | 25 | 163150 | 12100 | extended | ok |
| C85923 | GRM033C71C104KE14D | C12..CW26 (29) | 29 | 165 | 1403293 | 1304700 | extended | ok |
| C335103 | GRM035R60J475ME15D | C4, CP11, CS12, C56, C57 | 5 | 45 | 269348 | 150130 | extended | ok |
| C155745 | RC0201FR-07240RL | RD1, RD5 | 2 | 30 | 274251 | 245400 | extended | ok |
| C161457 | GRM033C80J224ME90D | CS8 | 1 | 25 | 14852 can be ordered (30 Dec) | not read | extended | ok |
| C155737 | RC0201FR-071K5L | R45, R54, R55 | 3 | 35 | 361156 | 267100 | extended | ok |
| C907837 | RCLAMP0524P | ED10..ED9 (5) | 5 | 27 | 326645 | 319720 | extended | ok |
| C315248 | CL05A106MP5NUNC | C50, C59, CC7, CH2, CU4 | 5 | 45 | 526632 | 283240 | extended | ok |
| C106224 | RC0201FR-07100KL | R15..RW21 (9) | 9 | 65 | 816743 | 493900 | extended | ok |
| C165948 | TYPE-C-31-M-12 | TYPEC1, TYPEC2 | 2 | 12 | 172584 | 150310 | extended | ok |
| C86295 | CL10A226MP8NUNE | C40..CW23 (10) | 10 | 60 | 609060 | 166290 | extended | ok |
| C2443373 | PESD24VF1BLYL | ED13..ED4 (5) | 5 | 27 | 455534 | 455520 | extended | ok |
| C106225 | RC0201FR-0710KL | R19..RW9 (19) | 19 | 115 | 2285281 | 1295400 | extended | ok |
| C57784 | RC0201FR-07510RL | RP6 | 1 | 25 | 452939 | 438000 | extended | ok |
| C138163 | RC0201FR-07200KL | RP3 | 1 | 25 | 550588 | 505200 | extended | ok |
| C142018 | RC0201FR-072K2L | RP5, RP7 | 2 | 30 | 952224 | 870100 | extended | ok |
| C5140319 | GRM035C80J225ME01D | CS5, CS7, CS22 | 3 | 35 | 39029 can be ordered (30 Dec) | not read | extended | ok |
| C295718 | RC0201FR-07120RL | RS10-RS14 | 5 | 45 | 368061 can be ordered (30 Dec) | not read | extended | ok |
| C77623 | RC0201FR-07100RL | RD4, RH6, RS1, RW11-RW15 (976188 can be ordered, 30 Dec) | 8 | 60 | 1214034 | 846800 | extended | ok |
| C130719 | NCD0402R1 | D1 | 1 | 7 | 274599 | 224100 | extended | ok |
| C138165 | RC0201FR-071KL | RD2, RD3 | 2 | 30 | 1385370 | 604200 | extended | ok |
| C62164 | 0201CG180J500NT | CS1, CS2 | 2 | 30 | 1203810 | 1010600 | extended | ok |
| C22624 | B5819WS | D17 | 1 | 7 | 305135 | 294700 | extended | ok |
| C368809 | CL05A475KP5NRNC | CW22 | 1 | 25 | 1294384 | 855900 | extended | ok |
| C307331 | CL05B104KB54PNC | C58 | 1 | 25 | 24407198 | 4641700 | basic | ok |
| C15525 | CL05A106MQ5NUNC | C11..CS6 (15) | 15 | 95 | 5652559 | 961200 | basic | ok |
| C130723 | NCD0402G1 | D2 | 1 | 7 | 455252 | 431440 | extended | ok |
| C295786 | RC0201FR-071ML | RS3 | 1 | 25 | 1819827 | 1727000 | extended | ok |
| C138135 | RC0201FR-074K7L | R42, RH12, RP4 | 3 | 35 | 3982562 | 3664400 | extended | ok |
| C140782 | GRM188R60J476ME15D | C54 | 1 | 15 | 195649 | 67075 | extended | ok |
| C59461 | CL10A226MQ8NRNC | C41, C43, C53, CW25 | 4 | 30 | 3305798 | 398580 | basic | ok |
| C96446 | CL10A106MA8NRNC | C44, C5 | 2 | 20 | 6250451 | 2578860 | basic | ok |
| C15127 | AO3401A | Q2 | 1 | 7 | 1464838 | 983320 | basic | ok |


### Lines at risk and checked equivalents (nothing is changed in the schematic)

- **ED20-ED27, ESD, C970028 TPESD0P2RF-02LS** (J154, L150, need 42): equivalent BORN BESD0P2RF-02LS, C5148486 (J2697, L2680, extended), data sheet Rev 2022-Jan-1-A pp 1-5 read: DFN0603-2L, body 0.60 x 0.30 mm (same as the original DFN0603-2), bidirectional, VRWM 5.0 V max, Cj 0.35 pF typ / 0.50 max at 0 V (original 0.2 typ / 0.25 max), clamping 18 V at 4 A. Electrically compatible on voltage; the capacitance is higher, and these sit on HDMI TMDS lines, so the 0.15 pF extra must be accepted by the designer. Pin 1/2 are interchangeable (bidirectional). The BORN sheet has no recommended land pattern, so pad compatibility rests on the same package outline. Other candidate seen, not read: Leiditech ESD0P2RF-02LS C5120676 (stock 4).
- **U10, TLV76718DRVR C2870458** (J216, need 7): enough for one order. Second source TI TLV75718PDRVR, C2861386 (J3784, extended): same package and land. Pins 2 and 5 are no-connect and there is no SNS, so our SNS on OUT and pin 5 on GND are harmless (TI TLV757P figure 4-3). It then regulates at its own OUT pin and not at C57, so the copper of +1V8_AVCC must be checked again: H20 has 2 mV. +-1 % only up to 85 C and +-1.5 % up to 125 C, which is under the 1.78 V of VCC_TV. Its input may be at most 5.5 V, against 5.36 V in our worst case, where the first part takes 16 V. Buy or reserve the first one before the order.
- **ANT1, Abracon AANI-CH-0070-T C50311081** (J43 on 30 Dec; on 1 Jan 0 at 08:55 and 30 to be ordered at 09:38; need 7): replaces Johanson 2450AT07A0100001T C17531353, which JLCPCB and LCSC no longer had on 29 and 30 Dec. Same land and pins, own matching parts. Reasons and open points: `docs/fab/electrical/CHANGES.md`. **Fallback:** AANI-CH-0070-Q-T C43716014 (37 to be ordered on 1 Jan, 09:04), same land, pins and matching, [angle not seen](jlc-orientation.md#ant1-fallback-c43716014-angle-not-seen), so the export refuses it. Sheet: https://www.lcsc.com/datasheet/C43716014.pdf.
- **Q4, Q5 2SK3018T106 C113315** (J54791, L42210): no stock risk. Equivalent with the same positions (D top, G bottom-left, S bottom-right per its Top View) is Diodes BSS138W-7-F C24553 (J319, VGS(th) 0.5 to 1.5 V); higher stock LRC LBSS138WT1G C383201 (J14619, numbering 1 G, 2 S, 3 D, position not dimensioned in its sheet). Both would work with the present symbol (S=1, G=2) only if the vendor numbering is mapped to the same positions: confirmed for BSS138W by the top-view drawing, not for LBSS138WT1G.
- **UW1, outer end of lands 1 to 11 (for checklist 02.03). A cut of 0.05 mm was planned and is refused (30 Dec, no support): the lands stay as AMPAK draws them.** AMPAK's layout (v2.3 9.2, p. 14) has the lands from 5.125 to 6.25 mm with the body edge at 6.0: a toe of 0.25 mm. IPC-7351 (February 2005), table 3-13, flat no-lead, has toes of 0.20 (least), 0.30 (median) and 0.40 mm (most). So AMPAK's own is between least and median, 0.20 mm is just the least, and 0.17 to 0.19 mm are under it. Table 3-8, terminations on the bottom only, starts at 0.15 mm. Table 3-9, castellated terminations, wants at least 0.45 mm outside the body; there AMPAK's own 0.25 mm would be too short already. AMPAK does not say which kind its terminals are (its outline on p. 13 widens at the edge, which may be castellation), so the family has to be settled for 02.03, best on the part itself. `rea/critical.json` holds the lands to AMPAK's drawing.
- **UW1 AP6212 C2798300** (J691, L691, need 7): no stock risk now. Only AP6212A (AMPAK) C5289091 is a candidate and has 0 stock; its pin-compatibility was not verified, so it is not a checked equivalent.
- **TF1 Hirose DM3AT-SF-PEJM5(21) C49260564** (J2297, 2293 orderable, 30 Dec 16:24, need 7): the chosen part, because DM3AT-SF-PEJM5 C114218 and DM3AT-SF-PEJM5(40) C597971 were both at 0 in the morning of 30 Dec, C114218 again at 16:24. Symbol, land and pins are those of C114218: **land and outline from C114218's drawing, sister part, photos agree by eye** ([what it rests on](#tf1-what-the-land-of-the-21-rests-on)). Hirose lists (21) as End of Life. Its plating may differ (tin-copper, from an informal source); JLCPCB's photo shows gold-coloured tails. **Rotation not proven:** neither JLCPCB's library nor EasyEDA has a footprint of this code, and the assembly preview shows no body. 90 on top is taken from C114218, because Hirose's tape drawing covers all suffixes. So write pin 1 and the card mouth into the order remarks. JLCPCB's BOM check of 30 Dec takes the code for 5 boards. The pads in `rea/tau-zero-rpi-clone.jlc-pads.json` are those of C114218.
- **U1 H616 C5365289** (J272, L272, need 7): single source, adequate for one order.

### TF1: what the land of the (21) rests on

No public drawing, data sheet or catalogue page that names DM3AT-SF-PEJM5(21) was found on 30 Dec 2026. LCSC and JLCPCB have no data sheet for C49260564, Hirose's site refused its page, and the DM3 catalogue names only DM3AT-SF-PEJM5. So the land and the outline are **inferred**, like the angle:

| Source | Covers | What it shows |
|---|---|---|
| Hirose EDC-325165-00-00 rev 1, sheet 1, and DM3 catalogue 2017 p3 | DM3AT-SF-PEJM5, C114218 | land and outline with dimensions. Our 14 pads are 0.00 mm off **this** land |
| Hirose ETAD-F0345 rev 4, p6 | "DM3AT-SF-PEJ* (**)", so every suffix | the same 14 pads and the outline, pads without dimensions. Read off at scale they lie within 0.03 mm (one pixel) of ours |
| Hirose EDC-325165-40-00 rev 0, sheets 1 and 2 | DM3AT-SF-PEJM5(40), C597971 | the same land, outline and tape direction. The reel holds 400 instead of 1500. So this suffix does not change the part's shape |
| JLCPCB's photos of C49260564 | the (21) itself | the same tails, legs, switch and ejector by eye, not measured |

What (21) stands for is not published there.

### TF1: refused alternative TF-111 (30 Dec 2026)

XUNPU TF-111 (C266618, 758 in stock) was checked because JLCPCB's preview shows its body, correctly seated at 90. **Refused: the height of its contact springs over our copper is not known, and it is too close to two parts.** Checked on layout h14 against XUNPU's drawing rev A. TF-013 (C444917, 174 in stock) has the same body width, 14.00 mm, and was not checked further.

| Check | Result | |
|---|---|---|
| Contact springs over the board | the drawing gives no height and marks no keep-out. An HHPD track, the GND pour and a GND via lie under the tips of springs 1 to 3, with only solder mask between | **not proven** |
| Gap to other parts, at least 0.30 mm | body 14.00 mm wide, Hirose 13.85: Q5 0.24 mm, CP26 0.26 mm (Hirose 0.31 and 0.33) | **FAIL** |
| Lands | ours fit without a change. With all tolerances added a shell leg can reach up to 0.08 mm past its land, none can miss it | PASS |
| Card position | 0.55 to 0.59 mm further along the board edge than with Hirose. Path free | PASS |
| Pin order, card switch, height, push-push, reflow 260 C | as Hirose, the switch closes to GND with a card | PASS |
| Wear | gold on the contacts 0.025 um, Hirose 0.1 um. 5000 insertions, Hirose 10,000 | weaker |

## Project BOM check

The project's export (`rea_hardware.fab`, `lcsc_of`) accepts the field names `LCSC` and `LCSC Part`. ED20-ED27 store C970028 in `LCSC Part`, so they are in the order BOM. On the earlier head the export gave 216 fitted placements and 76 codes with none blank; CW28/CW29 are DNP and TP1-16, H1-H4 are excluded by the project's rules. On fab/avcc-hold the netlist has 80 distinct codes and 230 fitted parts, before RW1-RW5 were removed.

## J1 and HDMI1 pad 1 on the board (board file may be stale)

- HDMI1: rot 180, mouth to the top edge (north). Pad 1 at x 43.9, pad 19 at x 51.1, so pad 1 is the WEST end seen from above, and the right-hand end for someone looking into the mouth from outside. This is the XKB top view (PIN 1 right, mouth down) turned 180 deg, no mirror. The body is symmetric, so the preview only shows it through "Top layer, mouth outward"; a mirrored placement would show the part upside down.
- J1: rot -90, left edge, contacts toward the board interior (east), shield tabs and cable entry toward the edge. Pad 1 at (4.15, 9.28) = NORTH end, pad 24 south. LCSC and JLC list 05A20L24P as "Bottom Contact" (JLC name: flip-top, lower contact); the Han drawing shows it in section A-A, without words. The repo documents no cable type: the sheet only says "24-Pin 0.5mm Expansion FPC" and that a reversed cable (n to 25-n) puts ACC_5V (pins 1, 12, 23) on GND pins 24, 13, 2 only. So "pin 1 meets pin 1" cannot be confirmed: a bottom-contact socket takes the cable with contacts facing the board; n to n holds only for a cable and mating board with the same contact orientation and no twist, otherwise it is n to 25-n.
- Preview must show: J1 on Top, tails (contacts) toward the interior, hinge flap open toward the left edge, and the CPL rotation that corresponds to these placements.


## Polarity by position (D1, D2, D17, CP26)

See the Position column. What the JLC preview must show: D1, D2: the cathode end (underside green T mark, the end of terminal (1)) over pad 1 whose net is GND. D17: the black bar over the pad on net HDMI_CEC (pad 1), the other end on Net-(D17-A). CP26: the stripe end over the pad on +5V (pad 1). U10: the pin-1 dot at the top-left pad (OUT, +1V8_AVCC) at rotation 0.


## Same trap elsewhere: number-to-function disagreements between check_pinmaps table, our symbol and the supplier symbol

Method: netlist pin functions (branch), `check_pinmaps.py` expectations (including `h616.map`), and every matching symbol in `hardware/lcsc.kicad_sym`, names normalised, compared pin by pin for 30 parts.
- U1 (284 balls) matches the map exactly.
- Only genuine disagreement: UD1 supplier symbol F7 DML, F8 VSSQ, F9 VDDQ against ours F7 DQL1, F8 DQL3, F9 VSSQ. Ours matches the Samsung ball table (Rev 1.1 p6); the supplier symbol is wrong there (harmless while it is not used).
- Name-only differences: U2 pin 21 EPAD/PGND, XS1 pins 2 and 4 G/GND, UW1 SDIO names, UW1 pin 8 NC vs CLK_REQ and pin 47 NC vs TP3(NC) (datasheet check showed NC), DP40 Pin_n.
- Q4 and Q5 (before the fix) were the only number-to-function conflicts between our symbol and the supplier symbol.


## J1 against the Orange Pi Zero 2W 24-pin connector

Primary: Orange Pi Zero 2W User Manual (PDF dated 2023-10-13, read from a mirror at curtocircuito.com.br, printed pp 64-65, section 3.7): the board's J1 "CON24" schematic excerpt and the expansion-board photo (Pin 1 at the right, Pin 24 at the left). Not obtained: the full Zero 2W schematic, the expansion-board schematic V1.0, the connector part number, any cable specification. Secondary: search-result summaries of the feature list.

Ours is read from the netlist of `fab/tau-6l` at 20c031f (J1 pins: 1, 12, 23 ACC_5V; 2, 7, 8, 10, 13, 19, 21, 22, 24 GND; 3 USB3_DM; 4 USB3_DP; 5 USB2_DM; 6 USB2_DP; 9 +3V3; 11 and 20 NC; 14 LRADC; 15 PC15; 16 PC16; 17 IR_RX; 18 PWRON). The later pin swap put PC1 on pin 16.

| Pin | Orange Pi | Ours | Pin | Orange Pi | Ours |
|---|---|---|---|---|---|
| 1 | GND | ACC_5V | 13 | LRADC | GND |
| 2 | USB3-DM | GND | 14 | VDD33 | LRADC |
| 3 | USB3-DP | USB3_DM | 15 | PC15 | PC15 (same) |
| 4 | USB2-DM | USB3_DP | 16 | PC16 | PC1 |
| 5 | USB2-DP | USB2_DM | 17 | PH10/IR_RX | same |
| 6 | GND | USB2_DP | 18 | PWRON | same |
| 7 | EPHY-RXN | GND | 19 | GND | same |
| 8 | EPHY-RXP | GND | 20 | TV-OUT | NC |
| 9 | VCC-5V | +3V3 | 21 | GND | same |
| 10 | EPHY-TXN | GND | 22 | LINEOUTL | GND |
| 11 | EPHY-TXP | NC | 23 | LINEOUTR | ACC_5V |
| 12 | GND | ACC_5V | 24 | GND | same |

6 of 24 pins agree (15, 17, 18, 19, 21, 24); 18 differ. Ethernet (7, 8, 10, 11), TV-OUT (20) and line audio (22, 23) are dropped; the USB pairs sit one pin later; the 5 V is on 1, 12 and 23 (ACC_5V) against Orange Pi's single 5 V on 9; +3V3 is on 9 against Orange Pi's VDD33 on 14.
Cable: the manual says only "pay attention to the forward and reverse directions of the cable and do not plug it in backwards"; no contact side or cable type is given, and the photo shows both connectors on the top side. Which cable that system uses is therefore NOT established from what I could read. With the same numbering, a straight Orange Pi expansion board on J1 would put our ACC_5V on its GND at pin 1, on its GND at 12 and on its LINEOUTR at 23, our +3V3 on its 5 V at 9, and its USB3-DM on our GND at 2. With a reversed cable (our n to its 25-n) only the GND pins 13, 19 and 24 agree, and ACC_5V meets its GND (pin 1 to 24), LRADC (12 to 13) and USB3-DM (23 to 2), while our +3V3 (9) meets its PC16.
Short circuit on J1 or DP40: the 5 V pins are ACC_5V, behind the switch U9 (TPS22950, R54 1.5 k), not the +5V rail behind the input eFuse U6. A short of an ACC_5V pin to GND is limited by U9 to 0.54 to 0.99 A over parts and temperature (0.76 A nominal, firmware/BRINGUP.md; this audit's own interpolation of the TPS22950 table gave about 0.75 A, consistent). U9 heats, shuts off thermally and retries. That is above the 0.52 A the two connectors may take together and above the 0.4 A of one J1 contact, so a short at a single pin can exceed that contact's rating until U9 limits; it is below the 1.2 A of the three J1 contacts together. U6 (about 2.6 A) matters only for a short on +5V upstream of U8 and U9, not at J1. The +3V3 pin 9 is not limited by U9 and was not analysed here (U3 supplies it).
Suggested README sentence: "J1 is not the Orange Pi Zero 2W 24-pin pinout (only pins 15, 16, 17, 18, 19, 21 and 24 match); use it only with an adapter wired to the table in firmware/BRINGUP.md. Pins 1, 12 and 23 are 5 V (ACC_5V, current-limited to about 0.5 to 1 A), so check pin 1 against the board mark before plugging in a cable of unknown contact side."
Silkscreen: a triangle at the pin 1 end of J1 with "1 5V" and "24 GND" at the other end, and the text "NOT ORANGE PI 24P".

## Not verified, and why

- U1 DDR3 function names (SA*, SBG*, SCS*, SODT*): not in the H616 data sheet.
- AXP313A pin map and H616 Fig 7-1 are unlabelled views: orientation inferred from the package drawing.
- Capacitor DC-bias curve for GRM035R61C225ME01D (C3, C52, C55, C56, C57). The typical curves of CL05A106MP5NUNC and CL10A226MP8NUNE have been read since, from Samsung's product pages: `tools/rescope/make_critical.py`, TABLES.md section 2b.
- XS1 and Y3 frequency decode. (CP26: closed 30 Dec by the change to C600583.)
- Anything about placement, overhang, keep-outs and silkscreen, which needs the board file (the repo board is behind the schematic).
- EasyEDA/JLC footprints were not compared (the EasyEDA API returned non-JSON), so no independent land comparison exists beyond maker drawings.

## Data sheet links

Public LCSC-hosted URLs, as returned by the LCSC product API on 2026-12-28. Revisions and pages are cited in the rows above. Other documents cited: Allwinner H616 Datasheet Rev 1.0; X-Powers AXP313A datasheet; Silergy AN_SY8089/A Rev 0.9A; TI TPS22950 ZHCSMW7A, TPS25947 ZHCSL91B, TUSB320 ZHCSE04D, TPS63802 ZHCSJ11D; Winbond W25Q128JV Rev F; Samsung K4B4G1646E Rev 1.1; AMPAK AP6212 REV 2.3; Orange Pi Zero 2W User Manual (2023-10-13).

| LCSC code | MPN | Maker | Datasheet (public link, not stored in this repo) |
|---|---|---|---|
| C100162 | CR0201JH0220G | LIZ Elec | https://datasheet.lcsc.com/datasheet/pdf/9e8a3de28bca79ed9edccad98b0b4a43.pdf |
| C106224 | RC0201FR-07100KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C106225 | RC0201FR-0710KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C295794 | RC0201FR-0733RL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C113315 | 2SK3018T106 | ROHM Semicon | https://datasheet.lcsc.com/datasheet/pdf/de32e43db7984a3d9a4276d0f8070a83.pdf |
| C49260564 | DM3AT-SF-PEJM5(21) (sheet of C114218) | HRS(Hirose) | https://datasheet.lcsc.com/datasheet/pdf/ed7c38214cbd45158a701879217600e9.pdf |
| C130719 | NCD0402R1 | Foshan NationStar Optoelectronics | https://datasheet.lcsc.com/datasheet/pdf/173b863487fbc96058d97a8db0e2fbb3.pdf |
| C130723 | NCD0402G1 | Foshan NationStar Optoelectronics | https://datasheet.lcsc.com/datasheet/pdf/3ef27e1d06d585dc1d40cc88a660fdcb.pdf |
| C136078 | X3S026000BG1S-HU | HELE(Harmony Elec) | https://datasheet.lcsc.com/datasheet/pdf/045f59c711764d5788645b4a51d319c1.pdf |
| C138135 | RC0201FR-074K7L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C138163 | RC0201FR-07200KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C138165 | RC0201FR-071KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C142018 | RC0201FR-072K2L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C15127 | AO3401A | Alpha & Omega Semicon | https://datasheet.lcsc.com/datasheet/pdf/fee353dd1e9e0bc90b295f14f381aa4c.pdf |
| C15525 | CL05A106MQ5NUNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/65bc266350d348ca20afaa6e412e395a.pdf |
| C155737 | RC0201FR-071K5L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C155745 | RC0201FR-07240RL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C461221 | PESD5V0R1BSFYL | Nexperia | https://www.lcsc.com/datasheet/C461221.pdf |
| C436349 | TPD1E05U06DPYR | Texas Instruments | https://www.lcsc.com/datasheet/C436349.pdf |
| C165948 | TYPE-C-31-M-12 | Korean Hroparts Elec | https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf |
| C170153 | CL03A105MP3NSNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf |
| C50311081 | AANI-CH-0070-T | Abracon | https://www.lcsc.com/datasheet/C50311081.pdf |
| C541189 | CC0201CRNPO9BN5R1 | YAGEO | https://www.lcsc.com/datasheet/C541189.pdf |
| C1329438 | LQP03HQ2N2B02D | Murata | https://www.lcsc.com/datasheet/C1329438.pdf |
| C190862 | W25Q128JVPIQ | Winbond Elec | https://datasheet.lcsc.com/datasheet/pdf/29be038ba9c4afd78f5b33186e84a099.pdf |
| C1987384 | TG-3541CE 32.7680KXA3 | Seiko Epson | https://datasheet.lcsc.com/datasheet/pdf/391c12fab7204846864d990dea0b1cdb.pdf |
| C22624 | B5819WS | Jiangsu Changjing Electronics Technology Co., Ltd. | https://datasheet.lcsc.com/datasheet/pdf/4be659a7eb08489faf3506e39e4b2342.pdf |
| C231329 | B3U-1000P | Omron Electronics | https://datasheet.lcsc.com/datasheet/pdf/5613ec928e7c35b77f993ac0df056a32.pdf |
| C2443373 | PESD24VF1BLYL | Nexperia | https://datasheet.lcsc.com/datasheet/pdf/a0a13a37652c10ad2f9b1e7a586598b3.pdf |
| C2682170 | A71-05H4-111N1 | XKB Connection | https://datasheet.lcsc.com/datasheet/pdf/bd43451fd87f09aff62eab19cf636df7.pdf |
| C272854 | CC0201KRX7R8BB102 | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/23ccee80ee542e7cf156a772bb589942.pdf |
| C273283 | RC0201FR-0727KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C274341 | RC0201FR-075K1L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C274346 | RC0201FR-07150KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C2798300 | AP6212 | AMPAK Tech | https://datasheet.lcsc.com/datasheet/pdf/69794937cdd235c4db9e8e9c630bb070.pdf |
| C2836598 | TUSB320LIRWBR | Texas Instruments | https://datasheet.lcsc.com/datasheet/pdf/fb51e25c096b7b6feefd453f72328b66.pdf |
| C2845237 | TPS63802DLAR | Texas Instruments | https://datasheet.lcsc.com/datasheet/pdf/2a27fbb45178e18f91bd01b649448a49.pdf |
| C2849424 | PNLS252010-4R7M 4.7UH | DMBJ | https://datasheet.lcsc.com/datasheet/pdf/8d2aa281a51950e122ff328a438c7e90.pdf |
| C2870458 | TLV76718DRVR | Texas Instruments | https://www.ti.com/lit/ds/symlink/tlv767.pdf |
| C285110 | 0201B332K500NT | FH (Guangdong Fenghua Advanced Tech) | https://datasheet.lcsc.com/datasheet/pdf/09fe2daf22580a99fa7fea93ccb20fb7.pdf |
| C2905641 | AZ5825-01F | TECH PUBLIC | https://datasheet.lcsc.com/datasheet/pdf/baedf84606828d05d8e1fd0dbf230451.pdf |
| C2940213 | K4B4G1646E-BYMA | Samsung | https://datasheet.lcsc.com/datasheet/pdf/93e08929cb6df02951a3e8ade9d17a70.pdf |
| C295780 | RC0201FR-0718KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C295785 | RC0201FR-071K8L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C295786 | RC0201FR-071ML | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C295802 | RC0201FR-07470RL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C307331 | CL05B104KB54PNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf |
| C315248 | CL05A106MP5NUNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/c508c8c9fb74608de8f27609d6b601ea.pdf |
| C3230039 | TPS22950YBHR | Texas Instruments | https://datasheet.lcsc.com/datasheet/pdf/eb871c8af28c95869f3839e6a7db8572.pdf |
| C2169138 | MSASL063BC6474KFNB33 | Taiyo Yuden | https://ds.yuden.co.jp/TYCOMPAS/ut/detail?pn=MSASL063BC6474KFNB33&u=M |
| C327390 | RC0201FR-07374KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C327392 | RC0201FR-072KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C335103 | GRM035R60J475ME15D | Murata Electronics | https://datasheet.lcsc.com/datasheet/pdf/2bbd713cfdb33e935ed1f757f154909b.pdf |
| C3662799 | TPS259470ARPWR | Texas Instruments | https://datasheet.lcsc.com/datasheet/pdf/dc28fcce6a78e4691de43e12b02a38e4.pdf |
| C368809 | CL05A475KP5NRNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf |
| C24383011 | AOTA-B252010S1R5MT | Abracon | https://datasheet.lcsc.com/datasheet/pdf/17672339dddf18b45034e9fe8f8b0f04.pdf |
| C5122469 | CMLO252010T1R0MTT | Cybermax | https://datasheet.lcsc.com/datasheet/pdf/3c27c8d45dfc07b15cc814a4e4d2b0e4.pdf |
| C50980 | 2.54mm 2*20PStraight Pin Header | BOOMELE(Boom Precision Elec) | https://datasheet.lcsc.com/datasheet/pdf/da58a1682b6e28e45de5939b2153e5b6.pdf |
| C5187495 | SY8089AAC | Silergy Corp | https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf |
| C5210655 | X201624MOB4SI | YXC Crystal Oscillators | https://datasheet.lcsc.com/datasheet/pdf/03f32cc3dfdcdfc9fffa8449db791193.pdf |
| C5362158 | 05A20L24P | HanElectricity | https://datasheet.lcsc.com/datasheet/pdf/22499564b16bad7b6e06b2ae47b080d4.pdf |
| C5365289 | H616 | Allwinner Tech | https://datasheet.lcsc.com/datasheet/pdf/70d494d8126b37af902c2f2e0228af6d.pdf |
| C5365290 | AXP313A | X-Powers Tech | https://datasheet.lcsc.com/datasheet/pdf/ace17b6ccf0935eec1dd20b25fd5d623.pdf |
| C541209 | CC0201JRNPO9BN240 | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/4eca2bb4b507f1633db47e922d632b95.pdf |
| C57784 | RC0201FR-07510RL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C140782 | GRM188R60J476ME15D | Murata Electronics | https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM188R60J476ME15-01A-EN_PDF_CERAMICCAPACITORSMD |
| C59461 | CL10A226MQ8NRNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf |
| C6204143 | GRM035R61C225ME01D | Murata Electronics | https://datasheet.lcsc.com/datasheet/pdf/1fe4e3f6d1dfeeb74d8dd9835f917faa.pdf |
| C62164 | 0201CG180J500NT | FH (Guangdong Fenghua Advanced Tech) | https://datasheet.lcsc.com/datasheet/pdf/09fe2daf22580a99fa7fea93ccb20fb7.pdf |
| C668312 | DFE201612E-R47M=P2 | Murata Electronics | https://datasheet.lcsc.com/datasheet/pdf/b8f89bf2cd49b99b92d10b430994df40.pdf |
| C600583 | T520B107M010ATE070 | KEMET | https://content.kemet.com/datasheets/KEM_T2076_T52X-530.pdf |
| C161457 | GRM033C80J224ME90D | Murata Electronics | https://pim.murata.com/en-global/pim/details/?partNum=GRM033C80J224ME90%23 |
| C2981729 | GRT033C81A105ME13D | Murata Electronics | https://pim.murata.com/en-global/pim/details/?partNum=GRT033C81A105ME13%23 |
| C5140319 | GRM035C80J225ME01D | Murata Electronics | https://pim.murata.com/en-global/pim/details/?partNum=GRM035C80J225ME01%23 |
| C77623 | RC0201FR-07100RL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C851667 | RC0201DR-071K27L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/b426be3ce22c6de3e0c3a2248e49159e.pdf |
| C852211 | RT0201BRD0710KL | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/46d7760c582640714d605308a25a220a.pdf |
| C852795 | RT0402BRD0745K3L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/46d7760c582640714d605308a25a220a.pdf |
| C852949 | RT0402BRD0790K9L | YAGEO | https://datasheet.lcsc.com/datasheet/pdf/46d7760c582640714d605308a25a220a.pdf |
| C85901 | GRM0335C1H2R2CA01D | Murata Electronics | https://datasheet.lcsc.com/datasheet/pdf/a4d1e2744bd5d44ba57842651a3fd598.pdf |
| C85923 | GRM033C71C104KE14D | Murata Electronics | https://datasheet.lcsc.com/datasheet/pdf/a4d1e2744bd5d44ba57842651a3fd598.pdf |
| C86295 | CL10A226MP8NUNE | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf |
| C907837 | RCLAMP0524P | TECH PUBLIC | https://datasheet.lcsc.com/datasheet/pdf/255871e3104154bf4ada2e8976236f76.pdf |
| C96446 | CL10A106MA8NRNC | Samsung Electro-Mechanics | https://datasheet.lcsc.com/datasheet/pdf/24d8eb2e4bec5cc4dad0f294a4a8fd8e.pdf |
| C970028 | TPESD0P2RF-02LS | TECH PUBLIC | https://datasheet.lcsc.com/datasheet/pdf/6e009a9dfa60e7bdcb587106b454bef3.pdf |
