# Land overlays

Written by `tools/land_overlays.py h12b.kicad_pcb`. Do not edit. Board sha256 `b2c2817ba8aa176b376ca67ae1e4e303f57ae19a80a5493f0d02317c9398b580`.

Red: our copper from the board file. Blue: the land in the source, drawn from the numbers in `tools/land_makers.py`. No picture of a maker is copied.
Ours is moved and turned onto the maker's pin by pin name, never mirrored. All numbers in mm, seen from the top of the part.
"fits" = no edge differs by more than 0.05, or, for a package outline, the land covers the terminal, or gap, length and width lie in the range the maker gives. "accepted" = more, looked at, reason in the drawing.

| Refs | Codes | Drawing | Compared with | Source | Result | Verdict |
|---|---|---|---|---|---|---|
| C3-4 C52 C55-57 CP11 | C335103 C6204143 | [C_0201_0603Metric_C335103](C_0201_0603Metric_C335103.svg) | maker's land | Murata reflow table, 0603M +/-0.09 | gap, length and width in the maker's range | fits |
| C5 C40 C44 CP1 CP6 CP9 | C86295 C96446 | [C_0603_1608Metric_C96446](C_0603_1608Metric_C96446.svg) | maker's land | Samsung p32, 1608M +/-0.20 | gap, length and width in the maker's range | fits |
| C11 C16-17 C50 C58-59 CC1 CC7 CD1 CH2 CP2-5 CP7-8 CP10 CS4 CS6 CS21 CU4 | C15525 C307331 C315248 | [C_0402_1005Metric_C15525](C_0402_1005Metric_C15525.svg) | maker's land | Samsung p32, 1005M +/-0.20 | gap, length and width in the maker's range | fits |
| C12 C42 C51 CC2 CC4-6 CC8 CD6-15 CH1 CP14 CP27 CS5 CS13 CS15-19 CU7 CW24 CW26 | C85923 | [C_Murata_GRM033_KE14](C_Murata_GRM033_KE14.svg) | maker's land | Murata reflow table, 0603M +/-0.03 | gap, length and width in the maker's range | fits |
| C41 C43 C45-49 C53-54 CW23 CW25 | C59461 C86295 C140782 | [C_0603_1608Metric](C_0603_1608Metric.svg) | maker's land | Samsung p32, 1608M +/-0.20 | largest edge difference 0.075; centres within 0.020 | accepted, see note |
| D1-2 | C130719 C130723 | [LED-SMD_L1.0-W0.5_FC-F1005UGK](LED-SMD_L1.0-W0.5_FC-F1005UGK.svg) | maker's land | NationStar FC-F1005 p2 | largest edge difference 0.005; centres within 0.005 | fits |
| D17 | C22624 | [SOD-323_L1.8-W1.3-LS2.5-RD](SOD-323_L1.8-W1.3-LS2.5-RD.svg) | maker's land | JCET SOD-323 p3 | largest edge difference 0.000; centres within 0.000 | fits |
| H1-4 | - | [MountingHole_2.7mm_M2.5](MountingHole_2.7mm_M2.5.svg) | no part | no part; the Raspberry Pi Zero drawing has 2.75 holes | - | no part |
| J1 | C5362158 | [FPC-SMD_24P-P0.50_05A20L24P](FPC-SMD_24P-P0.50_05A20L24P.svg) | maker's land | HanElectricity 05A20LXX rev A | largest edge difference 0.003; centres within 0.003 | fits |
| L2 | C24383011 | [L_Abracon_AOTA-B252010S](L_Abracon_AOTA-B252010S.svg) | maker's land | Abracon AOTA-B252010S p3 | largest edge difference 0.000; centres within 0.000 | fits |
| L3 | C668312 | [L_Murata_DFE201612E_2016](L_Murata_DFE201612E_2016.svg) | package outline, no land from the maker | Murata DFE201612E p1 (outline only) | land reaches +0.100 past the terminal at its nearest edge | fits |
| Q2 | C15127 | [SOT-23_L2.9-W1.3-P1.90-LS2.4-BR](SOT-23_L2.9-W1.3-P1.90-LS2.4-BR.svg) | IPC-7351 method, no land from the maker | AO3401A: the sheet has no outline | largest edge difference 0.450; centres within 0.212 | accepted, see note |
| Q4-5 | C113315 | [SOT-323_L2.0-W1.3-P1.30-LS2.1-TR](SOT-323_L2.0-W1.3-P1.30-LS2.1-TR.svg) | library land, no land from the maker | ROHM 2SK3018 p1, UMT3 (outline only) | largest edge difference 0.300; centres within 0.200 | accepted, see note |
| R4-10 R15 R19-20 R23 R32-33 R38-39 R42 R44-49 R52-56 RC1 RC3-5 RD1-6 RE1-2 RH2-4 RH6-7 RH12-15 RP1-7 RS1 RS3-4 RS7-9 RW9-10 RW21-22 | C57784 C77623 C106224 C106225 C106226 C138135 C138163 C138165 C142018 C155737 C155745 C273283 C274341 C274346 C295780 C295785 C295786 C295802 C327390 C327392 C541189 C851667 | [R_Yageo_RC0201](R_Yageo_RC0201.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| R40 R50 | C852795 C852949 | [R_Yageo_RT0402](R_Yageo_RT0402.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| R41 R51 | C852211 | [R_Yageo_RT0201](R_Yageo_RT0201.svg) | maker's land | Yageo mounting guide V.10 p4 table 1, reflow | largest edge difference 0.000; centres within 0.000 | fits |
| U1 | C5365289 | [BGA-284_L14.0-W12.0-P0.65-TL](BGA-284_L14.0-W12.0-P0.65-TL.svg) | IPC-7351 method, no land from the maker | H616 data sheet Rev 1.0 p59 fig 7-2 (outline only); ball map p58 | largest edge difference 0.013; centres within 0.000 | fits |
| U2 | C5365290 | [QFN-20_L3.0-W3.0-P0.40-BL-EP1.7](QFN-20_L3.0-W3.0-P0.40-BL-EP1.7.svg) | IPC-7351 method, no land from the maker | AXP313A p29 fig 9-1 (outline only) | largest edge difference 0.133; centres within 0.040 | accepted, see note |
| U3 | C5187495 | [Silergy_SY8089AAC](Silergy_SY8089AAC.svg) | maker's land | SY8089 Rev 0.9A p9 | largest edge difference 0.000; centres within 0.000 | fits |
| U4-5 U9 | C3230039 | [TI_YBH0006_C02](TI_YBH0006_C02.svg) | maker's land | TPS22950 p24 YBH0006-C02, body p23 | largest edge difference 0.001; centres within 0.000 | fits |
| U6 | C3662799 | [VQFN-10_L2.0-W2.0-P0.45-TL](VQFN-10_L2.0-W2.0-P0.45-TL.svg) | maker's land | TPS25947 p73 RPW0010A, body p72 | largest edge difference 0.065; centres within 0.029 | accepted, see note |
| U7 | C2836598 | [TUSB320LAI_RWB0012A_TI](TUSB320LAI_RWB0012A_TI.svg) | maker's land | TUSB320LI p35 RWB0012A (land), p34 (outline) | largest edge difference 0.000; centres within 0.000 | fits |
| U8 | C2845237 | [VSON-HR-10_2x3_P0.5_TI_DLA0010A](VSON-HR-10_2x3_P0.5_TI_DLA0010A.svg) | maker's land | TPS63802 p36 DLA0010A, body p35 | largest edge difference 0.000; centres within 0.000 | fits |
| U10 | C2870458 | [WSON-6-1EP_2x2_P0.65_TI_DRV0006A](WSON-6-1EP_2x2_P0.65_TI_DRV0006A.svg) | maker's land | TLV767 p38 DRV0006A | largest edge difference 0.000; centres within 0.000 | fits |
| U61 | C190862 | [WSON-8_L6.0-W5.0-P1.27-BL-EP](WSON-8_L6.0-W5.0-P1.27-BL-EP.svg) | IPC-7351 method, no land from the maker | W25Q128JV PDF page 70 section 10.3, package P (outline only) | largest edge difference 0.572; centres within 0.310 | accepted, see note |
| Y3 | C1987384 | [OSC_Epson_TG-3541CE](OSC_Epson_TG-3541CE.svg) | maker's land | TG-3541CE rev 3.0 p3 | largest edge difference 0.000; centres within 0.000 | fits |
| CD2-5 CD16 CE1 CP12-13 CP15 CS1-3 CS7-12 CS14 CS20 CW20-21 CW27-29 | C62164 C76932 C85901 C170153 C190183 C272854 C285110 C326573 C541209 C1329438 | [C_0201_0603Metric](C_0201_0603Metric.svg) | maker's land | Samsung p32, 0603M +/-0.03. CW29: Murata LQP03HQ p9, gap 0.30, over all 0.90 | largest edge difference 0.085; centres within 0.025 | accepted, see note |
| CP26 | C696794 | [KEMET_T490_B_3528_21_DensityB](KEMET_T490_B_3528_21_DensityB.svg) | maker's land | KEMET T2004 T490 p8 table 2, case B, density B | largest edge difference 0.000; centres within 0.000 | fits |
| CW22 | C368809 | [C_Samsung_CL05_015](C_Samsung_CL05_015.svg) | maker's land | Samsung p32, 1005M +/-0.15 | gap, length and width in the maker's range | fits |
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
| TF1 | C114218 | [SD-SMD_DM3AT-SF-PEJM5](SD-SMD_DM3AT-SF-PEJM5.svg) | maker's land | Hirose EDC-325165-00-00 | largest edge difference 0.000; centres within 0.000 | fits |
| TP1-16 | - | [TestPoint_Pad_D1.0mm](TestPoint_Pad_D1.0mm.svg) | no part | no part | - | no part |
| UD1 | C2940213 | [TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL](TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL.svg) | IPC-7351 method, no land from the maker | Samsung K4B4G1646E Rev 1.1 p7 (outline only) | largest edge difference 0.026; centres within 0.000 | fits |
| UW1 | C2798300 | [AP6212_12x12_P0.90_AMPAK](AP6212_12x12_P0.90_AMPAK.svg) | maker's land | AP6212 p14 (PDF page 16), body p13 | largest edge difference 0.001; centres within 0.000 | fits |
| XS1 | C5210655 | [CRYSTAL-SMD_4P-L2.0-W1.6-BL](CRYSTAL-SMD_4P-L2.0-W1.6-BL.svg) | maker's land | YXC YSX211SL p1 | largest edge difference 0.000; centres within 0.000 | fits |
| YW1 | C136078 | [CRYSTAL-SMD_4P-L3.2-W2.5-BL](CRYSTAL-SMD_4P-L3.2-W2.5-BL.svg) | maker's land | HELE X3S026000BG1S-HU p1 | largest edge difference 0.000; centres within 0.000 | fits |
| ANT1 | C50311081 | [ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T](ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T.svg) | maker's land | Abracon AANI-CH-0070 Rev A p4 | largest edge difference 0.000; centres within 0.000 | fits |
| HDMI1 | C2682170 | [HDMI-SMD_A71-05H4-111N1](HDMI-SMD_A71-05H4-111N1.svg) | maker's land | XKB A71-05H4-111N1 rev A0 | largest edge difference 0.080; centres within 0.007; holes within 0.007, size +0.000 to +0.100 | accepted, see note |
| TYPEC1-2 | C165948 | [HRO_TYPE-C-31-M-12](HRO_TYPE-C-31-M-12.svg) | maker's land | HRO TYPE-C-31-M-12 rev A | largest edge difference 0.085; centres within 0.021; holes within 0.022, size +0.000 to +0.050 | accepted, see note |

Copper on the part's side inside the areas TF1's maker wants free of traces (TF1's own pads left out):

- via GND, 0.16 mm2
