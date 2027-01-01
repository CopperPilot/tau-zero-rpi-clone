# Land overlays

Written by `tools/land_overlays.py tau-zero-rpi-clone.kicad_pcb`. Do not edit. Board sha256 `2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13`.

Red: our copper from the board file. Blue: the land in the source, drawn from the numbers in `tools/land_makers.py`. No picture of a maker is copied.
Ours is moved and turned onto the maker's pin by pin name, never mirrored. All numbers in mm, seen from the top of the part.
"fits" = no edge differs by more than 0.05, or, for a package outline, the land covers the terminal, or gap, length and width lie in the range the maker gives. "accepted" = more, looked at, reason in the drawing.

| Refs | Codes | Drawing | Compared with | Source | Result | Verdict |
|---|---|---|---|---|---|---|
| C3-4 C52 C55-57 CP11-12 CS5 CS7 CS9-12 CS14 CS22 | C335103 C2169138 C2981729 C5140319 C6204143 | [C_0201_0603Metric_C335103](C_0201_0603Metric_C335103.svg) | maker's land | Murata reflow table, 0603M +/-0.09 | gap, length and width in the maker's range | fits Murata's range; CS9 and CS10: 0.05 longer than Taiyo Yuden asks, see note |
| C5 C40 C44 CP1 CP6 CP9 | C86295 C96446 | [C_0603_1608Metric_C96446](C_0603_1608Metric_C96446.svg) | maker's land | Samsung, sheet of CL05A106MQ5NUNC (C15525) PDF p32, 1608M +/-0.20 | gap, length and width in the maker's range | fits |
| C11 C16-17 C50 C58-59 CC1 CC7 CD1 CH2 CP2-5 CP7-8 CP10 CS4 CS6 CS21 CU4 | C15525 C307331 C315248 | [C_0402_1005Metric_C15525](C_0402_1005Metric_C15525.svg) | maker's land | Samsung, sheet of CL05A106MQ5NUNC (C15525) PDF p32, 1005M +/-0.20 | gap, length and width in the maker's range | fits |
| C12 C42 C51 CC2 CC4-6 CC8 CD6-15 CH1 CP14 CP27 CS13 CS15-19 CU7 CW24 CW26 | C85923 C170153 | [C_Murata_GRM033_KE14](C_Murata_GRM033_KE14.svg) | maker's land | Murata reflow table, 0603M +/-0.03 | gap, length and width in the maker's range | fits |
| C41 C43 C45-49 C53-54 CW23 CW25 | C59461 C86295 C140782 | [C_0603_1608Metric](C_0603_1608Metric.svg) | maker's land | Samsung, sheet of CL05A106MQ5NUNC (C15525) PDF p32, 1608M +/-0.20 | largest edge difference 0.075; centres within 0.020 | accepted, see note |
| D1-2 | C130719 C130723 | [LED-SMD_L1.0-W0.5_FC-F1005UGK](LED-SMD_L1.0-W0.5_FC-F1005UGK.svg) | maker's land | NationStar FC-F1005 p2 | largest edge difference 0.005; centres within 0.005 | fits |
| D17 | C22624 | [SOD-323_L1.8-W1.3-LS2.5-RD](SOD-323_L1.8-W1.3-LS2.5-RD.svg) | maker's land | JCET SOD-323 p3 | largest edge difference 0.000; centres within 0.000 | fits |
| H1-4 | - | [MountingHole_2.7mm_M2.5](MountingHole_2.7mm_M2.5.svg) | no part | no part; the Raspberry Pi Zero drawing has 2.75 holes | - | no part |
| J1 | C5362158 | [FPC-SMD_24P-P0.50_05A20L24P](FPC-SMD_24P-P0.50_05A20L24P.svg) | maker's land | HanElectricity 05A20LXX rev A | largest edge difference 0.003; centres within 0.003 | fits |
| L2 | C24383011 | [L_Abracon_AOTA-B252010S](L_Abracon_AOTA-B252010S.svg) | maker's land | Abracon AOTA-B252010S p3 | largest edge difference 0.000; centres within 0.000 | fits |
| L3 | C668312 | [L_Murata_DFE201612E_2016](L_Murata_DFE201612E_2016.svg) | package outline, no land from the maker | Murata DFE201612E p1 (outline only) | land reaches +0.100 past the terminal at its nearest edge | fits |
| Q2 | C15127 | [SOT-23_L2.9-W1.3-P1.90-LS2.4-BR](SOT-23_L2.9-W1.3-P1.90-LS2.4-BR.svg) | IPC-7351 method, no land from the maker | AO3401A: the sheet has no outline | largest edge difference 0.450; centres within 0.212 | accepted, see note |
| Q4-5 | C113315 | [SOT-323_L2.0-W1.3-P1.30-LS2.1-TR](SOT-323_L2.0-W1.3-P1.30-LS2.1-TR.svg) | library land, no land from the maker | ROHM 2SK3018 p1, UMT3 (outline only) | largest edge difference 0.300; centres within 0.200 | accepted, see note |
| R4-10 R15 R19-20 R23 R32-33 R38-39 R42 R44-49 R52-56 RC1 RC3-5 RD1-6 RE1-2 RH2-4 RH6-7 RH12-15 RP1-7 RS1 RS3-4 RS7-14 RW9-15 RW21-22 | C57784 C77623 C106224 C106225 C138135 C138163 C138165 C142018 C155737 C155745 C273283 C274341 C274346 C295718 C295780 C295785 C295786 C295794 C295802 C327390 C327392 C541189 C851667 | [R_Yageo_RC0201](R_Yageo_RC0201.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| R40 R50 | C852795 C852949 | [R_Yageo_RT0402](R_Yageo_RT0402.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| R41 R51 | C852211 | [R_Yageo_RT0201](R_Yageo_RT0201.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| U1 | C5365289 | [BGA-284_L14.0-W12.0-P0.65-TL](BGA-284_L14.0-W12.0-P0.65-TL.svg) | IPC-7351 method, no land from the maker | H616 data sheet Rev 1.0 p59 fig 7-2 (outline only); ball map p58 | largest edge difference 0.012; centres within 0.000 | fits |
| U2 | C5365290 | [QFN-20_L3.0-W3.0-P0.40-BL-EP1.7](QFN-20_L3.0-W3.0-P0.40-BL-EP1.7.svg) | IPC-7351 method, no land from the maker | AXP313A p29 fig 9-1 (outline only) | largest edge difference 0.133; centres within 0.040 | accepted, see note |
| U3 | C5187495 | [Silergy_SY8089AAC](Silergy_SY8089AAC.svg) | maker's land | SY8089 Rev 0.9A p9 | largest edge difference 0.000; centres within 0.000 | fits |
| U4-5 U9 | C3230039 | [TI_YBH0006_C02](TI_YBH0006_C02.svg) | maker's land | TPS22950 p24 YBH0006-C02, body p23 | largest edge difference 0.000; centres within 0.000 | fits |
| U6 | C3662799 | [VQFN-10_L2.0-W2.0-P0.45-TL](VQFN-10_L2.0-W2.0-P0.45-TL.svg) | maker's land | TPS25947 p73 RPW0010A, body p72 | largest edge difference 0.065; centres within 0.029 | accepted, see note |
| U7 | C2836598 | [TUSB320LAI_RWB0012A_TI](TUSB320LAI_RWB0012A_TI.svg) | maker's land | TUSB320LI p35 RWB0012A (land), p34 (outline) | largest edge difference 0.000; centres within 0.000 | fits |
| U8 | C2845237 | [VSON-HR-10_2x3_P0.5_TI_DLA0010A](VSON-HR-10_2x3_P0.5_TI_DLA0010A.svg) | maker's land | TPS63802 p36 DLA0010A, body p35 | largest edge difference 0.000; centres within 0.000 | fits |
| U10 | C2870458 | [WSON-6-1EP_2x2_P0.65_TI_DRV0006A](WSON-6-1EP_2x2_P0.65_TI_DRV0006A.svg) | maker's land | TLV767 p38 DRV0006A | largest edge difference 0.000; centres within 0.000 | fits |
| U61 | C190862 | [WSON-8_L6.0-W5.0-P1.27-BL-EP](WSON-8_L6.0-W5.0-P1.27-BL-EP.svg) | IPC-7351 method, no land from the maker | W25Q128JV PDF page 70 section 10.3, package P (outline only) | largest edge difference 0.573; centres within 0.310 | accepted, see note |
| Y3 | C1987384 | [OSC_Epson_TG-3541CE](OSC_Epson_TG-3541CE.svg) | maker's land | TG-3541CE rev 3.0 p3 | largest edge difference 0.000; centres within 0.000 | fits |
| CD2-5 CD16 CE1 CP13 CP15 CS1-3 CS8 CS20 CW20-21 CW27-29 | C62164 C85901 C161457 C170153 C190183 C272854 C285110 C541209 C1329438 | [C_0201_0603Metric](C_0201_0603Metric.svg) | maker's land | Samsung, sheet of CL05A106MQ5NUNC (C15525) PDF p32, 0603M +/-0.03. CW29: Murata LQP03HQ p9, gap 0.30, over all 0.90 | largest edge difference 0.085; centres within 0.025 | accepted, see note |
| CP26 | C600583 | [KEMET_T490_B_3528_21_DensityB](KEMET_T490_B_3528_21_DensityB.svg) | maker's land | KEMET T2076 T520 p37 table 2, case B, density B | largest edge difference 0.000; centres within 0.000 | fits |
| CW22 | C368809 | [C_Samsung_CL05_015](C_Samsung_CL05_015.svg) | maker's land | Samsung, sheet of CL05A106MQ5NUNC (C15525) PDF p32, 1005M +/-0.15 | gap, length and width in the maker's range | fits |
| DP40 | C50980 | [HDR-TH_40P-P2.54-V-M-R2-C20-S2.54](HDR-TH_40P-P2.54-V-M-R2-C20-S2.54.svg) | maker's land | Bomu 2.54-2*NP H2.54 L11.2 (holes only, no land) | largest edge difference 0.050 | fits |
| ED2-4 ED13-14 | C2443373 | [PESD24VF1BL_SOD882_Nexperia](PESD24VF1BL_SOD882_Nexperia.svg) | maker's land | Nexperia PESD24VF1BL p8 fig 9 | largest edge difference 0.000; centres within 0.000 | fits |
| ED7 ED9-10 ED15 ED17 | C907837 | [Tech_Public_RCLAMP0524P_C907837_DFN2510-10](Tech_Public_RCLAMP0524P_C907837_DFN2510-10.svg) | maker's land | Tech Public RCLAMP0524P p5 | largest edge difference 0.000; centres within 0.000 | fits |
| ED8 ED16 | C2905641 | [DFN-2L_L1.0-W0.6-P0.65-BI](DFN-2L_L1.0-W0.6-P0.65-BI.svg) | maker's land | Tech Public AZ5825-01F p4 | largest edge difference 0.130; centres within 0.080 | accepted, see note |
| ED11-12 | C117562 | [USBLC6-2P6_ST_SOT-666](USBLC6-2P6_ST_SOT-666.svg) | maker's land | Semtech RClamp0502A p7 (SOT-666) | largest edge difference 0.150; centres within 0.080 | accepted, see note |
| ED20-27 | - | [D_DFN0603-2_TPESD0P2RF](D_DFN0603-2_TPESD0P2RF.svg) | maker's land | Tech Public TPESD0P2RF-02LS p4 | largest edge difference 0.000; centres within 0.000 | fits |
| LP1-3 | C5122469 | [L_Cybermax_CMLO252010T](L_Cybermax_CMLO252010T.svg) | maker's land | Cybermax CMLO252010T p1 | largest edge difference 0.000; centres within 0.000 | fits |
| LW1 | C2849424 | [IND-SMD_L2.5-W2.0-B](IND-SMD_L2.5-W2.0-B.svg) | package outline, no land from the maker | PNLS252010 p3 (outline only) | land reaches +0.050 past the terminal at its nearest edge | fits |
| RW20 | C100162 | [R_0201_0603Metric](R_0201_0603Metric.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, as class land | largest edge difference 0.060; centres within 0.005 | accepted, see note |
| SW1-2 | C231329 | [SW_SPST_B3U-1000P](SW_SPST_B3U-1000P.svg) | maker's land | Omron B3U p A-241 | largest edge difference 0.050; centres within 0.000 | fits |
| TF1 | C49260564 | [SD-SMD_DM3AT-SF-PEJM5](SD-SMD_DM3AT-SF-PEJM5.svg) | maker's land | Hirose EDC-325165-00-00, drawing of C114218 | largest edge difference 0.000; centres within 0.000 | land taken from the sister part C114218, not proven for this version |
| TP1-16 | - | [TestPoint_Pad_D1.0mm](TestPoint_Pad_D1.0mm.svg) | no part | no part | - | no part |
| UD1 | C2940213 | [TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL](TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL.svg) | IPC-7351 method, no land from the maker | Samsung K4B4G1646E Rev 1.1 p7 (outline only) | largest edge difference 0.025; centres within 0.000 | fits |
| UW1 | C2798300 | [AP6212_12x12_P0.90_AMPAK](AP6212_12x12_P0.90_AMPAK.svg) | maker's land | AP6212 p14 (PDF page 16), body p13 | largest edge difference 0.000; centres within 0.000 | fits |
| XS1 | C5210655 | [CRYSTAL-SMD_4P-L2.0-W1.6-BL](CRYSTAL-SMD_4P-L2.0-W1.6-BL.svg) | maker's land | YXC YSX211SL p1 | largest edge difference 0.000; centres within 0.000 | fits |
| YW1 | C136078 | [CRYSTAL-SMD_4P-L3.2-W2.5-BL](CRYSTAL-SMD_4P-L3.2-W2.5-BL.svg) | maker's land | HELE X3S026000BG1S-HU p1 | largest edge difference 0.000; centres within 0.000 | fits |
| ANT1 | C50311081 | [ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T](ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T.svg) | maker's land | Abracon AANI-CH-0070 Rev A p4 (land), p3 (numbers, terminals) | largest edge difference 0.000; centres within 0.000 | fits |
| HDMI1 | C2682170 | [HDMI-SMD_A71-05H4-111N1](HDMI-SMD_A71-05H4-111N1.svg) | maker's land | XKB A71-05H4-111N1 rev A0 | largest edge difference 0.080; centres within 0.007; holes within 0.007, size +0.000 to +0.100 | accepted, see note |
| TYPEC1-2 | C165948 | [HRO_TYPE-C-31-M-12](HRO_TYPE-C-31-M-12.svg) | maker's land | HRO TYPE-C-31-M-12 rev A | largest edge difference 0.085; centres within 0.021; holes within 0.022, size +0.000 to +0.050 | accepted, see note |

## Tolerance stack

How far the land reaches past the terminal: toe = outer end, heel = inner end, side = nearest flank. Smallest value of each footprint. Negative = the terminal reaches past the land.
First number: every tolerance added in the bad direction. Second: added as IPC-7351 does, by the root of the squares. Only the second is compared with IPC's least goal, misses under 0.005 are not reported.
Overlap = the shortest length of a terminal that still lies on its land, every tolerance added.

- Part: least and largest size from the sheet named in the last column.
- Land: each edge moves in by 10 % of the narrow side, 0.025 at most. **Assumed.** JLCPCB publishes +/-20 % for the width of a track (jlcpcb.com/capabilities/pcb-capabilities), nothing for lands.
- Placement: 0.05 each way. **Assumed.** JLCPCB publishes no figure. KiCad's IPC generator also takes 0.05.
- Holes: 0.08 smaller than drawn at the most (JLCPCB, same page, +0.13 / -0.08).
- IPC's least goals are second hand: KiCad's footprint generator quotes IPC-7351B and IPC-7352 table by table. The standards were not at hand.

| Refs | Toe | Heel | Side | Overlap | Play in hole | IPC table | Against IPC's least | Size of the terminal from |
|---|---|---|---|---|---|---|---|---|
| C3-4 C52 C55-57 CP11-12 CS5 CS7 CS9-12 CS14 CS22 | +0.075 / +0.134 | -0.215 / -0.100 | -0.072 / -0.013 | 0.035 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.100 (pad 1), least +0.00 | Murata GRM035, GRT033; Taiyo Yuden MSASL063, all +/-0.09 |
| C5 C40 C44 CP1 CP6 CP9 | +0.213 / +0.280 | -0.238 / -0.040 | -0.100 / -0.033 | 0.100 | - | IPC-7351B, chip 1608 and over | BELOW IPC least, with the maker's own land: heel -0.040 (pad 1), least +0.00 | Samsung CL10, +/-0.20 |
| C11 C16-17 C50 C58-59 CC1 CC7 CD1 CH2 CP2-5 CP7-8 CP10 CS4 CS6 CS21 CU4 | +0.073 / +0.140 | -0.237 / -0.091 | -0.095 / -0.028 | 0.113 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.091 (pad 1), least +0.00 | Samsung CL05, +/-0.20 |
| C12 C42 C51 CC2 CC4-6 CC8 CD6-15 CH1 CP14 CP27 CS13 CS15-19 CU7 CW24 CW26 | +0.020 / +0.070 | -0.170 / -0.066 | -0.075 / -0.025 | 0.080 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: toe +0.070 (pad 1), least +0.10; heel -0.066 (pad 1), least +0.00 | CS19 C170153, Samsung +/-0.05 (part code S, PDF p4, and the size on its product page); Murata GRM033 +/-0.03 |
| C41 C43 C45-49 C53-54 CW23 CW25 | +0.250 / +0.317 | -0.200 / -0.003 | -0.100 / -0.033 | 0.100 | - | IPC-7351B, chip 1608 and over | at or above IPC least | Samsung CL10, +/-0.20 |
| D1-2 | -0.080 / -0.020 | -0.120 / -0.060 | -0.075 / -0.015 | 0.180 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: toe -0.020 (pad 1), least +0.10; heel -0.060 (pad 1), least +0.00 | NationStar p2 |
| D17 | -0.025 / +0.035 | +0.075 / +0.192 | +0.100 / +0.150 | 0.225 | - | IPC-7351B 3-2, gull wing | BELOW IPC least, with the maker's own land: toe +0.035 (pad 1), least +0.15; heel +0.192 (pad 1), least +0.25 | JCET p3 |
| J1 | not given | not given | -0.040 / +0.002 | not given | - | - | no published least | 05A20LXX rev A: tail 0.20 +/-0.03; the drawing does not tie the tail ends to the lands |
| L2 | -0.025 / +0.042 | -0.325 / -0.128 | -0.175 / -0.108 | 0.575 | - | - | no published least | Abracon p3 |
| L3 | +0.025 / +0.092 | -0.375 / -0.138 | -0.075 / -0.008 | 0.200 | - | - | no published least | Murata p1 |
| Q2 | +0.255 / +0.324 | -0.275 / -0.122 | -0.025 / +0.035 | 0.325 | - | IPC-7351B 3-2, gull wing | BELOW IPC least: heel -0.122 (pad 1), least +0.25 | JEDEC TO-236 AB as KiCad's generator quotes it; the AOS sheet has no outline |
| Q4-5 | +0.075 / +0.135 | +0.275 / +0.405 | +0.125 / +0.185 | 0.100 | - | IPC-7351B 3-2, gull wing | BELOW IPC least: toe +0.135 (pad 1), least +0.15 | ROHM p1; +/-0.1 is assumed, the sheet gives no tolerance |
| R4-10 R15 R19-20 R23 R32-33 R38-39 R42 R44-49 R52-56 RC1 RC3-5 RD1-6 RE1-2 RH2-4 RH6-7 RH12-15 RP1-7 RS1 RS3-4 RS7-14 RW9-15 RW21-22 | +0.110 / +0.152 | -0.140 / -0.057 | -0.040 / +0.002 | 0.060 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.057 (pad 1), least +0.00 | Yageo RC, I2 |
| R40 R50 | +0.125 / +0.185 | -0.225 / -0.095 | -0.050 / -0.000 | 0.125 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.095 (pad 1), least +0.00 | Yageo RT, I2 |
| R41 R51 | +0.110 / +0.152 | -0.140 / -0.057 | -0.040 / +0.002 | 0.060 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.057 (pad 1), least +0.00 | Yageo RT, I2 |
| U1 | land is 73 % of the ball | 51 to 102 % over all tolerances | - | - | - | IPC-7352 3-11, collapsing ball | BELOW IPC least: land 0.256, least 0.262 | H616 p59 |
| U2 | +0.122 / +0.179 | -0.147 / -0.050 | -0.095 / -0.048 | 0.302 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least: toe +0.179 (pad 1), least +0.20; heel -0.050 (pad 1), least +0.00; side -0.048 (pad 1), least -0.04 | AXP313A p29 |
| U3 | +0.025 / +0.090 | -0.125 / +0.039 | -0.050 / +0.010 | 0.300 | - | IPC-7351B 3-2, gull wing | BELOW IPC least, with the maker's own land: toe +0.090 (pad 1), least +0.15; heel +0.039 (pad 1), least +0.25 | SY8089 p9 |
| U4-5 U9 | land is 98 % of the ball | 71 to 130 % over all tolerances | - | - | - | IPC-7352 3-11, collapsing ball | at or above IPC least | TPS22950 p23 |
| U6 | +0.075 / +0.135 | -0.240 / -0.110 | -0.115 / -0.065 | 0.260 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least: toe +0.135 (pad 5), least +0.20; heel -0.110 (pad 2), least +0.00; side -0.065 (pad 5), least -0.04 | TPS25947 p72; TPS25947 p72, long leg |
| U7 | +0.105 / +0.152 | -0.195 / -0.084 | -0.095 / -0.048 | 0.200 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least, with the maker's own land: toe +0.152 (pad 1), least +0.20; heel -0.084 (pad 1), least +0.00; side -0.048 (pad 1), least -0.04 | TUSB320LI p34 |
| U8 | +0.075 / +0.135 | -0.225 / -0.095 | -0.100 / -0.050 | 0.275 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least, with the maker's own land: toe +0.135 (pad 1), least +0.20; heel -0.095 (pad 1), least +0.00; side -0.050 (pad 1), least -0.04 | TPS63802 p35 |
| U10 | +0.075 / +0.135 | -0.175 / -0.073 | -0.100 / -0.050 | 0.125 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least, with the maker's own land: toe +0.135 (pad 1), least +0.20; heel -0.073 (pad 1), least +0.00; side -0.050 (pad 1), least -0.04 | TLV767 p37 |
| U61 | +0.523 / +0.583 | -0.147 / -0.045 | -0.030 / +0.025 | 0.503 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least: heel -0.045 (pad 1), least +0.00 | W25Q128JV PDF page 70 |
| Y3 | +0.025 / +0.092 | -0.095 / -0.028 | -0.095 / -0.076 | 0.525 | - | - | no published least | TG-3541CE p3, terminal without tolerance; TG-3541CE p3 |
| CD2-5 CD16 CE1 CP13 CP15 CS1-3 CS8 CS20 CW20-21 CW27-29 | +0.150 / +0.200 | -0.140 / -0.036 | -0.050 / +0.000 | 0.100 | - | IPC-7351B, chip under 1608 | BELOW IPC least: heel -0.036 (pad 1), least +0.00 | Samsung C170153 +/-0.05 (part code S, PDF p4, and the size on its product page); the others are +/-0.03 |
| CP26 | +0.435 / +0.502 | +0.115 / +0.312 | -0.110 / -0.050 | 0.500 | - | IPC-7351B, moulded body, inward L (its heel is our outer end) | at or above IPC least | KEMET T2076 T520 dimensions, case B |
| CW22 | +0.070 / +0.135 | -0.200 / -0.061 | -0.090 / -0.025 | 0.150 | - | IPC-7351B, chip under 1608 | BELOW IPC least, with the maker's own land: heel -0.061 (pad 1), least +0.00 | Samsung CL05, +/-0.15 |
| DP40 | - | - | - | - | +0.115 | - | no published least | 0.64 square pin over its corners |
| ED2-4 ED13-14 | +0.000 / +0.046 | -0.090 / -0.009 | -0.000 / +0.046 | 0.210 | - | IPC-7351B 3-18, no-lead pull-back | at or above IPC least | PESD24VF1BL p8 |
| ED7 ED9-10 ED15 ED17 | +0.155 / +0.211 | -0.145 / -0.040 | -0.095 / -0.048 | 0.280 | - | IPC-7351B 3-15, flat no-lead | BELOW IPC least, with the maker's own land: heel -0.040 (pad 1), least +0.00; side -0.048 (pad 1), least -0.04 | RCLAMP0524P p5 |
| ED8 ED16 | -0.030 / +0.020 | -0.070 / +0.020 | -0.050 / -0.000 | 0.170 | - | IPC-7351B 3-18, no-lead pull-back | at or above IPC least | AZ5825-01F p4 |
| ED11-12 | +0.375 / +0.431 | +0.090 / +0.213 | -0.075 / -0.019 | 0.100 | - | IPC-7352 3-15, flat lead | BELOW IPC least: side -0.019 (pad 1), least +0.00 | RClamp0502A p7 |
| ED20-27 | -0.037 / +0.004 | -0.112 / -0.043 | -0.063 / -0.021 | 0.108 | - | IPC-7351B 3-18, no-lead pull-back | at or above IPC least | TPESD0P2RF p4 |
| LP1-3 | -0.025 / +0.042 | -0.325 / -0.258 | -0.125 / -0.058 | 0.575 | - | - | no published least | Cybermax p1, terminal 0.9 typical |
| LW1 | -0.025 / +0.045 | -0.175 / -0.105 | -0.150 / -0.079 | 0.675 | - | - | no published least | PNLS p3, terminal 0.85 max |
| RW20 | +0.160 / +0.202 | -0.080 / +0.003 | -0.040 / +0.002 | 0.100 | - | IPC-7351B, chip under 1608 | at or above IPC least | CR0201 sheet of C100162 |
| SW1-2 | -0.025 / +0.042 | +0.075 / +0.142 | -0.025 / +0.042 | 0.475 | - | - | no published least | Omron p A-241, +/-0.2 (general) |
| TF1 | not given | not given | -0.175 / -0.039 | not given | - | - | no published least | Hirose: tail 0.4 +/-0.05, pitch +/-0.1; the drawing does not tie the tail ends to the lands; Hirose: 0.5 +/-0.1, place +/-0.15; Hirose: 0.6 +/-0.1, place +/-0.15 |
| UD1 | land is 70 % of the ball | 55 to 89 % over all tolerances | - | - | - | IPC-7352 3-11, collapsing ball | BELOW IPC least: land 0.350, least 0.375 | Samsung p7 |
| UW1 | +0.125 / +0.185 | -0.125 / -0.065 | -0.075 / -0.056 | 0.750 | - | - | no published least | AP6212 p13, terminal without tolerance |
| XS1 | +0.025 / +0.085 | -0.175 / -0.045 | +0.025 / +0.085 | 0.600 | - | - | no published least | YSX211SL p1 |
| YW1 | +0.075 / +0.135 | +0.175 / +0.235 | +0.125 / +0.144 | 0.900 | - | - | no published least | HELE p1, terminal without tolerance |
| ANT1 | -0.075 / -0.015 | -0.175 / -0.058 | -0.100 / -0.044 | 0.025 | - | - | no published least | Abracon p3 |
| HDMI1 | -0.025 / +0.041 | not given | -0.045 / -0.029 | not given | +0.120 | - | no published least | XKB rev A0; tab thickness 11.20 - 10.85; XKB rev A0: tail ends 0.50 behind the 7.50 body, +/-0.2 (general); tail 0.15 wide without tolerance |
| TYPEC1-2 | +0.015 / +0.082 | not given | -0.050 / -0.000 | not given | +0.020 | - | no published least | HRO rev A; tab thickness 8.94 - 8.64; HRO rev A: tail ends 0.40 +/-0.10 behind the body, 1.07 from the posts; HRO rev A: two tails of 0.20 +/-0.05 on one land |

## TF1

Copper on the part's side inside the areas TF1's maker wants free of traces (TF1's own pads left out):

- via GND, 0.16 mm2
