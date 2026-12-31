# Test pads

Written by `tools/rescope/test_pads.py --write docs/fab`, do not edit. Checklist item R5.06.

Board md5 `1980e4c3`.

**The names TP1 to TP16 are not printed on the board.** Find a pad by the pictures and its position, and check it with a meter before you touch it with a wire.
A wrong pad on GND can damage the board.

Along and away are mm from the corner between TYPEC1 and J1: along the USB edge, then away from it. They hold for both faces. KiCad is the position in the board file.

**If the board does not start:** with a wire, touch **TP13** (back, KiCad 125.92, 108.97) to the GND pad **TP10** (back, KiCad 122.91, 101.35, 8.2 mm away) for about 1 s, then let go. Never for 6 s or more. They are red and black in the picture of the back.

![Back of the board](test-pads-back.svg)

![Front of the board](test-pads-front.svg)

| Pad | Net | Face | Along | Away | KiCad x, y | Nearest GND test pad on that face | Nearest pad of another net, gap |
|---|---|---|---|---|---|---|---|
| TP1 | Net-(U1C-FEL), FEL | back | 20.7 | 14.2 | 136.69, 104.22 | TP11, 13.9 mm | RS3.2 (/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/DXOUT), 0.65 mm |
| TP2 | +5V | back | 15.0 | 3.2 | 130.96, 93.17 | TP10, 11.5 mm | TYPEC1.3 (GND), 0.63 mm |
| TP3 | +3V3 | front | 47.3 | 9.2 | 163.35, 99.20 | TP16, 13.6 mm | HDMI1.10 (GND), 1.18 mm |
| TP4 | +3V3_VCC_IO | back | 55.3 | 8.1 | 171.30, 98.10 | TP12, 15.8 mm | R52.2 (Net-(U8-EN)), 1.10 mm |
| TP5 | +1V8 | front | 31.9 | 3.5 | 147.90, 93.52 | TP16, 24.6 mm | R49.2 (GND), 1.14 mm |
| TP6 | +1V35_VCC_DRAM | front | 44.9 | 18.2 | 160.90, 108.25 | TP16, 5.1 mm | TP15.1 (Net-(DP40-Pin_10)), 1.34 mm |
| TP7 | +0V9_VDD_CPU | back | 9.2 | 3.4 | 125.20, 93.40 | TP10, 8.3 mm | C5.1 (/Dual USB-C Power and Data, Status LEDs/TYPEC1_VBUS), 0.98 mm |
| TP8 | +0V9_VDD_SYS | back | 5.5 | 6.6 | 121.50, 96.60 | TP10, 5.0 mm | TYPEC1.1 (GND), 0.41 mm |
| TP9 | DDR_VREF | back | 44.8 | 13.4 | 160.84, 103.40 | TP11, 10.9 mm | RD2.1 (+1V35_VCC_DRAM), 0.69 mm |
| **TP10** | GND | back | 6.9 | 11.3 | 122.91, 101.35 | TP11, 27.3 mm | RW20.1 (/Wi-Fi BT AP6212/WL_XTAL_X2), 0.66 mm |
| TP11 | GND | back | 34.2 | 11.0 | 150.19, 101.01 | TP12, 10.4 mm | CD11.1 (+1V35_VCC_DRAM), 0.80 mm |
| TP12 | GND | back | 40.4 | 2.7 | 156.43, 92.68 | TP11, 10.4 mm | CU7.1 (+3V3), 1.05 mm |
| **TP13** | PWRON | back | 9.9 | 19.0 | 125.92, 108.97 | TP10, 8.2 mm | RW11.2 (WL_SDIO_D0), 0.67 mm |
| TP14 | Net-(DP40-Pin_8), UART0 TX | back | 49.0 | 23.2 | 165.01, 113.16 | TP11, 19.2 mm | DP40.7 (PWM1_PI11), 0.66 mm |
| TP15 | Net-(DP40-Pin_10), UART0 RX | front | 45.3 | 20.6 | 161.27, 110.56 | TP16, 2.9 mm | RS10.2 (SDC0_D0), 0.93 mm |
| TP16 | GND | front | 47.2 | 22.8 | 163.19, 112.76 | none | TF1.9 (SDC0_DET_N), 0.47 mm |
