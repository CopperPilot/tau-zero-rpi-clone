# Branch lengths of control_paths.py: a requirement for each net

Until 29 December 2026 `tools/rescope/control_paths.py` held 109 lengths of the old layout 84fc3205, rounded up. They were no requirement. This page gives each branch one, or keeps the old value where no source allows more.
**All changed values are drafts.** They take effect on the trunk only after a second agent has reviewed them and the rows at the end are accepted in [WAIVERS.md](../../WAIVERS.md).

What did not change: both ends of every branch must be joined on refilled copper, all named contacts too, and the paths still end on the front face at the header. `test_an_open_or_wandering_branch_still_fails` cuts a line and adds a stub.
What is new: **the capacitance of all copper on a net**, stubs included. The old check looked at each branch alone.

Measured on D `d68_1_e71` (5d2fd909, 12 nets open, synced with the schematic) and M `m1/work/r16a` (19 open, older schematic without the pin swap: on M "open or other pin" can be either). Bold = over the new limit.

## Sources

| Key | Requirement | Where it comes from | Copper allowed on the net |
|---|---|---|---|
| SD | 40 pF on each line. Host and board together 30 pF | SD Physical Layer v2.00, table 6-4, p121 | 30 - 5 (U1, H616 data sheet p35) - 1 (clamp, assumed) = 24 pF |
| SDIO | 40 pF on each line at 50 MHz | Infineon CYW43438 002-14796 rev O, table 42 | 40 - 5 (U1) - 5 (radio, p61) = 30 pF |
| SPI | 30 pF, the load at which the flash is specified. We run 40 MHz | Winbond W25Q128JV, AC test conditions | 30 - 5 (U1) = 25 pF |
| PAD | No limit published for U1. The same kind of pad drives 40 pF at 50 MHz, these lines run at 1.5 Mbaud or are static | as SDIO | 40 - 10 = 30 pF |
| HDR | As PAD, half of the 40 pF left to what the user connects. I2C1 with its 10k: 1000 ns allow 118 pF, so 15 pF is no strain | as SDIO; NXP UM10204 rev 7 table 11 (rise time) | 20 - 5 = 15 pF |
| PMIC | 400 kHz in SPL: rise time 300 ns. 2.2k: 300 / (0.8473 x 2.2k) = 161 pF | NXP UM10204 rev 7 table 11 | 161 - 15 = 146 pF |
| DDC | Standard mode, 1000 ns with 10k: 118 pF. This is the U1 side of Q4, not the 50 pF of the cable side | HDMI 1.4 s4.2.8 with the I2C specification | 118 - 5 - 13 (Q4, Rohm 2SK3018) = 100 pF |
| CEC | 200 pF for a device | HDMI CEC, CEC line capacitance | 200 pF, less the pins, some 10 pF |
| RST | 37.4 mm: the reset net of Kononenko's H616 board, which boots. Near the board edge and beside other lines the guide's s2.15 applies as before | measured with the same tool | none, 100 nF sits on the net |
| CLK | 7.62 mm from U1 to the series resistor | Allwinner H616 Hardware Design Guide V1.0 s2.9: 300 mil | - |
| DC | Static or open drain without a clock. The slowest edge (200k with 20 pF) is 9 us | H616 data sheet p35: 10 uA leakage, 0.3 and 0.7 x VCC_IO | none needed |
| ADC | 6 bit at up to 2 kHz: 100k with 20 pF settles in 14 us of 500 | H616 data sheet s5.6 | none needed |
| FEED | Supply end of a 10k pull-up or of a write-protect pin: 0.33 mA. One ohm of copper is 0.3 mV | Ohm's law | must be joined, by track or plane |

- Copper counts 0.2 pF per mm and 0.5 pF per via. Both are upper values: this stackup gives 0.12 to 0.16 pF/mm at 50 to 37 ohm and 0.3 to 0.4 pF for a 0.3 mm via.
- **95 mm** is no requirement. It is 65 + 30 mm, two sides of the board, and stops a detour where the sources would allow far more (30 pF is 150 mm).
- **50.8 mm** for SPI, SD and SDIO: guide s2.5, 2000 mil for eMMC, the fastest storage bus of U1. The guide gives no length for SD, SDIO or SPI, so this is the nearest value of the maker, not one for these buses.
- Reference board (Kononenko H616, boots) for PMIC I2C: 36.1 and 33.5 mm, and PC5 and PC6 straps of 10.5 and 15.4 mm. The old limits were 12, 10, 3 and 3.3 mm.
- **The guide asks more of SDIO than we check:** s2.10 wants the SDIO lines matched within 50 mil (1.27 mm). D spreads 5.1 mm among the data lines, some 35 ps of a 20 ns clock. The radio needs 6 ns setup and 2 ns hold, so 35 ps do not matter, but no waiver covers it yet.

## Changed branches (mm)

| Net | Branch | Old | New | Source | D | M |
|---|---|---|---|---|---|---|
| STATUS_LED | U1.G3 to R7.1 | 42 | 95 | DC | 42.9 | 17.4 |
| I2C0_SCL_PI5 | U1.H4 to DP40.15 | 19 | 95 | HDR | 28.4 | open or other pin |
| I2C1_SCL_PI7 | U1.G4 to DP40.5 | 33.5 | 95 | HDR | 33.6 | 15.3 |
| I2C1_SCL_PI7 | RC4.2 to DP40.5 | 32.5 | 95 | HDR | 26.9 | 4.5 |
| +3V3 | U1.D7 to R6.1 | 3.5 | joined, no length | FEED | joined | not run |
| BT_UART_RTS_N | U1.B3 to UW1.41 | 8 | 95 | PAD | 10.0 | 14.1 |
| BT_UART_RTS_N | U1.B3 to R5.2 | 7 | 95 | PAD | 17.2 | 16.1 |
| BT_UART_RTS_N | UW1.41 to R5.2 | 3 | 95 | PAD | 12.3 | 2.5 |
| WL_SDIO_D1 | U1.B5 to UW1.19 | 15 | 50.8 | SDIO | 22.3 | open or other pin |
| WL_REG_ON | U1.A2 to UW1.12 | 24 | 95 | PAD | 22.5 | 37.3 |
| SPI1_CS0_N | U1.B14 to DP40.24 | 23 | 95 | HDR | open | 70.5 |
| SPI1_CS1_N | U1.A12 to DP40.26 | 23 | 95 | HDR | 36.2 | open or other pin |
| BT_UART_RX | U1.A4 to UW1.43 | 10 | 95 | PAD | 10.4 | 17.3 |
| BT_UART_TX | U1.B4 to UW1.42 | 8 | 95 | PAD | open | 16.5 |
| BT_WAKE_AP | U1.B8 to UW1.7 | 16 | 95 | PAD | 12.3 | open or other pin |
| Net-(U1B-PC5) | U1.D3 to R19.2 | 3 | 95 | DC | 4.8 | 2.6 |
| Net-(U1B-PC6) | U1.E2 to R20.2 | 3.3 | 95 | DC | 8.4 | 2.8 |
| PMU_IRQ_N | U1.F1 to R42.1 | 5.5 | 95 | DC | 60.5 | 65.0 |
| FPC_GPIO_PC1 | U1.C2 to J1.16 | 30 | 95 | HDR | 22.3 | open or other pin |
| GPIO_PC10 | U1.F2 to DP40.31 | 16.5 | 95 | HDR | 9.7 | open or other pin |
| PWM4_PI14 | U1.L6 to DP40.16 | 21 | 95 | HDR | open | 87.5 |
| GPIO_PI16 | U1.K6 to DP40.29 | 20.5 | 95 | HDR | 12.7 | open or other pin |
| GPIO_PH4 | U1.A14 to DP40.37 | 26.5 | 95 | HDR | 21.7 | open or other pin |
| I2C2_SDA_PI10 | U1.L5 to DP40.27 | 16 | 95 | HDR | open | 33.8 |
| PWM3_PI13 | U1.E5 to DP40.32 | 21.5 | 95 | HDR | open | open or other pin |
| GPIO_PI3 | U1.E4 to DP40.40 | 25 | 95 | HDR | 27.2 | 45.0 |
| GPIO_PI1 | U1.D4 to DP40.12 | 36 | 95 | HDR | open | open or other pin |
| I2C2_SCL_PI9 | U1.D5 to DP40.28 | 17.5 | 95 | HDR | 16.3 | open or other pin |
| SPI1_MOSI | U1.B12 to DP40.19 | 27 | 95 | HDR | 35.2 | 31.7 |
| SPI0_CLK | U1.B1 to U61.6 | 16 | 50.8 | SPI | 8.7 | 45.6 |
| SPI0_MOSI | U1.C1 to U61.5 | 9.5 | 50.8 | SPI | 10.2 | 37.9 |
| SPI0_CS0_N | U1.D1 to U61.1 | 15.5 | 50.8 | SPI | 16.4 | 45.8 |
| SPI0_CS0_N | U61.1 to R38.2 | 1.6 | 50.8 | SPI | 1.9 | 1.9 |
| +3V3 | R38.1 to U61.3 | 3.8 | joined, no length | FEED | joined | not run |
| SPI0_MISO | U1.D2 to U61.2 | 21.5 | 50.8 | SPI | 16.3 | 39.3 |
| SPI0_CS0_N | U1.D1 to R38.2 | 17 | 50.8 | SPI | 18.4 | 47.7 |
| SDC0_D0 | TF1.7 to U1.J3 | 47 | 50.8 | SD | 49.0 | 33.7 |
| SDC0_D1 | TF1.8 to U1.J2 | 27 | 50.8 | SD | 36.8 | 17.4 |
| SDC0_D2 | TF1.1 to U1.L3 | 46 | 50.8 | SD | 29.7 | 33.0 |
| SDC0_D3 | TF1.2 to U1.L2 | 26 | 50.8 | SD | 33.9 | **75.0** |
| Net-(D2-A) | D2.2 to R7.2 | 6 | 95 | DC | 8.8 | 7.5 |
| BT_UART_CTS_N | U1.C4 to R6.2 | 3 | 95 | PAD | open | **100.9** |
| BT_UART_CTS_N | U1.C4 to UW1.44 | 10 | 95 | PAD | open | **97.5** |
| BT_UART_CTS_N | R6.2 to UW1.44 | 11 | 95 | PAD | 22.4 | 3.4 |
| PMU_SCK | U1.C18 to RP5.2 | 4.5 | 95 | PMIC | 4.3 | 3.0 |
| Net-(U1C-~{RESET}) | U1.A16 to RS7.2 | 4.5 | 37.4 | RST | 10.1 | 37.3 |
| HSCL | U1.F19 to Q4.1 | 18.5 | 95 | DDC | 28.5 | 24.1 |
| HSCL | U1.F19 to RH13.2 | 20.5 | 95 | DDC | **166.7** | 40.2 |
| HHPD | U1.G18 to RH15.1 | 48 | 95 | DC | 72.2 | 14.8 |
| HHPD | U1.G18 to RH3.1 | 73 | 95 | DC | 85.8 | 17.1 |
| HHPD | RH15.1 to RH3.1 | 25.5 | 95 | DC | 22.3 | 8.1 |
| HOST_ID | U7.9 to Q2.1 | 10.75 | 95 | DC | 10.7 | 26.7 |
| HOST_ID | Q2.1 to RP3.2 | 13.75 | 95 | DC | 14.1 | 2.1 |
| USB1_VBUS_EN | Q2.3 to U4.A1 | 14 | 95 | DC | 16.9 | 37.0 |
| USB1_VBUS_EN | Q2.3 to R44.1 | 14.5 | 95 | DC | 13.8 | 35.1 |
| USB1_VBUS_EN | R44.1 to U4.A1 | 1.5 | 95 | DC | 11.5 | 1.8 |
| HSCL | Q4.1 to RH13.2 | 2.4 | 95 | DDC | **138.2** | 16.1 |
| SDC0_CMD | U1.K3 to RC1.2 | 23 | 50.8 | SD | 30.8 | 20.2 |
| SDC0_CMD | U1.K3 to TF1.3 | 29 | 50.8 | SD | 40.3 | 15.1 |
| SDC0_CLK | RS4.1 to ED10.1 | 7 | 50.8 | SD | 45.8 | 25.7 |
| SDC0_CLK | ED10.1 to TF1.5 | 25 | 8 | guide s2.9: clamp at the slot. 8 mm is the widest old value of the data lines | 2.7 | 4.9 |
| SDC0_DET_N | TF1.9 to CC2.1 | 6.5 | 95 | DC | 6.5 | 9.5 |
| PWRON | U2.14 to J1.18 | 27 | 95 | DC | 23.9 | 53.2 |
| PWRON | U2.14 to ED17.1 | 16 | 95 | DC | 21.2 | 44.4 |
| PMU_SCK | U1.C18 to U2.6 | 12 | 95 | PMIC | 31.2 | 38.7 |
| PMU_SDA | U1.B18 to U2.5 | 10 | 95 | PMIC | 38.6 | 33.3 |
| PMU_SDA | U1.B18 to RP7.2 | 7 | 95 | PMIC | 10.9 | 22.7 |
| UART0_TX_PH0 | U1.D16 to R8.2 | 26 | 95 | HDR | 20.0 | **101.1** |
| Net-(DP40-Pin_8) | R8.1 to DP40.8 | 52 | 95 | HDR | 58.4 | 60.0 |
| WL_SDIO_D3 | U1.B7 to UW1.15 | 16 | 50.8 | SDIO | 25.1 | 21.7 |
| I2C0_SDA_PI6 | U1.H5 to DP40.22 | 16 | 95 | HDR | 20.0 | open or other pin |
| Net-(U1B-PG0) | U1.A6 to R33.2 | 3 | 7.62 | CLK | 4.6 | 3.1 |
| WL_SDIO_CLK | R33.1 to UW1.17 | 15 | 50.8 | SDIO | 15.7 | 38.7 |
| WL_WAKE_AP | U1.A8 to UW1.13 | 16 | 95 | PAD | 17.0 | 20.8 |
| WL_SDIO_CMD | U1.C7 to UW1.16 | 20 | 50.8 | SDIO | 25.9 | 22.2 |
| WL_SDIO_D0 | U1.C6 to UW1.18 | 20 | 50.8 | SDIO | 23.7 | 33.7 |
| WL_SDIO_D2 | U1.C5 to UW1.14 | 21 | 50.8 | SDIO | 20.0 | 25.1 |
| HCEC | U1.G17 to RH6.1 | 23 | 95 | CEC | open | 13.7 |
| PWM1_PI11 | U1.K4 to DP40.7 | 39 | 95 | HDR | 32.8 | open or other pin |
| Net-(U1C-FEL) | U1.B17 to RS9.2 | 6 | 95 | DC | open | 4.2 |
| Net-(U1C-FEL) | U1.B17 to TP1.1 | 7 | 95 | DC | open | 81.4 |
| Net-(U1C-FEL) | RS9.2 to TP1.1 | 2 | 95 | DC | open | 84.8 |
| +1V8 | RS7.1 to RP7.1 | 1.2 | joined, no length | FEED | joined | not run |
| +3V3_VCC_IO | RS9.1 to U1.E18 | 5.5 | joined, no length | FEED | joined | not run |
| +3V3_VCC_IO | RS9.1 to U2.12 | 21 | joined, no length | FEED | joined | not run |
| AP_RESET_N | U2.13 to RS1.2 | 7 | 37.4 | RST | 7.3 | 1.7 |
| Net-(U1C-~{RESET}) | RS1.1 to CS3.1 | 1 | 37.4 | RST | 28.7 | 8.6 |
| Net-(U1C-~{RESET}) | U1.A16 to RS1.1 | 9 | 37.4 | RST | 17.4 | **41.0** |
| PWRON | U2.14 to CP13.1 | 19 | 95 | DC | 18.9 | 45.7 |
| PWRON | U2.14 to CP14.1 | 21.5 | 95 | DC | 17.9 | 48.6 |
| LRADC | U1.L18 to ED17.2 | 39 | 95 | ADC | 47.4 | 61.5 |
| LRADC | U1.L18 to J1.14 | 49 | 95 | ADC | 41.1 | 60.0 |

## Branches that keep their value (mm)

Places, not lengths of a line. The sources say "close" without a number, so nothing supports a wider one. **The bold ones go to the layouts.**

| Net | Branch | Old | New | Reason | D | M |
|---|---|---|---|---|---|---|
| +3V3 | C43.1 to U1.D7 | 10 | stays 10 | guide s2.4: close to the pin, no number | **no track, plane only** | **no track, plane only** |
| USB3_DM | J1.3 to ED15.1 | 8.5 | stays 8.5 | clamp at the connector, no number | 6.0 | 6.8 |
| USB3_DP | J1.4 to ED15.2 | 8.5 | stays 8.5 | clamp at the connector, no number | 7.1 | 7.5 |
| PWRON | ED17.1 to J1.18 | 12 | stays 12 | clamp at the connector, no number | 10.6 | 11.1 |
| SDC0_D0 | TF1.7 to ED9.1 | 5 | stays 5 | guide s2.9: clamp at the slot, no number | **5.1** | 3.4 |
| SDC0_D1 | TF1.8 to ED9.2 | 7 | stays 7 | clamp at the connector, no number | 5.3 | 2.6 |
| SDC0_D2 | TF1.1 to ED9.4 | 8 | stays 8 | clamp at the connector, no number | 6.7 | **12.7** |
| SDC0_D3 | TF1.2 to ED9.5 | 6 | stays 6 | clamp at the connector, no number | 5.1 | **6.8** |
| +3V3 | TF1.4 to CC5.1 | 2.5 | stays 2.5 | old value, passes | 2.1 | open or other pin |
| GND | D2.1 to TF1.11 | 2.5 | stays 2.5 | old value, passes | 1.9 | 1.7 |
| Net-(D1-A) | D1.2 to R4.2 | 3.5 | stays 3.5 | old value, passes | 0.7 | 2.0 |
| SPI0_MISO | U61.2 to R23.2 | 2 | stays 2 | stub on a clocked line, guide s2.15: avoid stubs | **2.1** | **2.1** |
| Net-(U1A-SZQ) | U1.L15 to RD5.1 | 2.8 | stays 2.8 | old value, passes | 2.5 | open or other pin |
| Net-(U1B-PF2) | U1.K1 to RS4.2 | 3.5 | stays 3.5 | old value, passes | 2.4 | 2.0 |
| Net-(U1C-~{RESET}) | U1.A16 to CS3.1 | 8 | stays 8 | guide s2.15: reset capacitor near U1, no number | **14.2** | **38.6** |
| LRADC | ED17.2 to J1.14 | 11 | stays 11 | clamp at the connector, no number | 9.1 | 8.5 |
| EF_EN | U6.1 to RE1.1 | 9 | stays 9 | TI SLVSFC9C, layout guidelines: EN/UVLO resistors close to the pin | **17.1** | open or other pin |

## Capacitance of the copper (pF), new

| Net | Source | Limit | D | M |
|---|---|---|---|---|
| SDC0_CMD | SD | 24 | 9.1 | 6.5 |
| SDC0_D0 | SD | 24 | 12.2 | 8.4 |
| SDC0_D1 | SD | 24 | 9.2 | 6.3 |
| SDC0_D2 | SD | 24 | 8.2 | 8.3 |
| SDC0_D3 | SD | 24 | 9.6 | 18.2 |
| SDC0_CLK | SD | 24 | 11.0 | 6.6 |
| WL_SDIO_D1 | SDIO | 30 | 5.6 | open |
| WL_SDIO_D3 | SDIO | 30 | 6.4 | 5.0 |
| WL_SDIO_D2 | SDIO | 30 | 4.7 | 7.0 |
| WL_SDIO_D0 | SDIO | 30 | 5.6 | 8.8 |
| WL_SDIO_CMD | SDIO | 30 | 6.6 | 5.2 |
| WL_SDIO_CLK | SDIO | 30 | 3.3 | 9.1 |
| SPI0_CLK | SPI | 25 | 1.9 | 10.5 |
| SPI0_MOSI | SPI | 25 | 2.2 | 9.3 |
| SPI0_CS0_N | SPI | 25 | 4.4 | 10.8 |
| SPI0_MISO | SPI | 25 | 4.4 | 9.2 |
| BT_UART_RX | PAD | 30 | 2.7 | 3.8 |
| BT_UART_TX | PAD | 30 | open | 4.2 |
| BT_UART_RTS_N | PAD | 30 | 5.0 | 3.9 |
| BT_UART_CTS_N | PAD | 30 | 5.2 | 24.8 |
| WL_REG_ON | PAD | 30 | 5.2 | 8.5 |
| BT_WAKE_AP | PAD | 30 | 2.5 | open |
| WL_WAKE_AP | PAD | 30 | 3.4 | 4.9 |
| I2C0_SCL_PI5 | HDR | 15 | 7.5 | open |
| I2C0_SDA_PI6 | HDR | 15 | 4.7 | open |
| I2C1_SCL_PI7 | HDR | 15 | 13.2 | 3.7 |
| I2C2_SCL_PI9 | HDR | 15 | 3.6 | open |
| I2C2_SDA_PI10 | HDR | 15 | open | 8.4 |
| SPI1_CS0_N | HDR | 15 | open | **15.8** |
| SPI1_CS1_N | HDR | 15 | 8.0 | open |
| SPI1_MOSI | HDR | 15 | 8.4 | 7.7 |
| GPIO_PC10 | HDR | 15 | 2.2 | open |
| PWM4_PI14 | HDR | 15 | open | **21.5** |
| GPIO_PI16 | HDR | 15 | 2.7 | open |
| GPIO_PH4 | HDR | 15 | 4.7 | 9.8 |
| PWM3_PI13 | HDR | 15 | open | 2.8 |
| GPIO_PI3 | HDR | 15 | 5.8 | 9.7 |
| GPIO_PI1 | HDR | 15 | open | open |
| PWM1_PI11 | HDR | 15 | 7.3 | open |
| FPC_GPIO_PC1 | HDR | 15 | 4.5 | open |
| Net-(DP40-Pin_8) | HDR | 15 | 13.0 | 12.1 |
| UART0_TX_PH0 | HDR | 15 | 4.7 | **22.3** |
| PMU_SCK | PMIC | 146 | 7.6 | 10.9 |
| PMU_SDA | PMIC | 146 | 10.4 | 8.8 |
| HSCL | DDC | 100 | 33.9 | 6.7 |
| HCEC | CEC | 200 | open | 3.9 |

## Draft rows for WAIVERS.md

Not accepted. Numbers are given when they are accepted.

| # | Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT C1 | Static, slow and open-drain branches, keys PAD, HDR, PMIC, DDC, CEC, DC, ADC (`control_paths.OUTLINE_MM`) | 1.5 to 73 mm, lengths of 84fc3205 | 95 mm, **and new: copper on the net at most 15 to 200 pF** (`NET_PF`) | Table "Sources" | D: 138 and 167 mm to RH13, **fails**. All other routed ones pass | Slow edges. Measure PMIC I2C at 400 kHz first |
| DRAFT C2 | Reset branches (`control_paths.RESET_MM`) | 1 to 9 mm | 37.4 mm | Kononenko's H616 board boots with 37.4 mm on this net | D 7.3 to 28.7 mm. M 41.0 mm, **fails** | A false reset by noise. The capacitor keeps its 8 mm |
| DRAFT C3 | SPI NOR, SD and SDIO branches (`control_paths.STORAGE_MM`) | 1.6 to 47 mm | 50.8 mm, **and new: 24 to 30 pF** | Guide s2.5 (eMMC), SD v2.00 table 6-4, CYW43438 table 42, W25Q128JV | D 49.0 mm at most. M 75.0 mm (SDC0_D3), **fails** | Start SD at 25 MHz |
| DRAFT C4 | U1 to the series resistor of the SDIO clock (`control_paths.SERIES_MM`) | 3 mm | 7.62 mm | Guide s2.9: 300 mil | D 4.6, M 3.1 mm | Ringing on the clock. R33 can be changed |
| DRAFT C5 | Supply ends of four pull-ups and of WP of the flash (`control_paths.FEEDS`) | 1.2 to 21 mm of track | joined, by track or plane | 0.33 mA: 0.3 mV per ohm | joined on D | None |

ED10 to the SD slot became stricter, 25 to 8 mm, and needs no row.
