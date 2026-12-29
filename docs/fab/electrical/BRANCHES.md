# Branch lengths of control_paths.py: a requirement for each net

Until 29 December 2026 `tools/rescope/control_paths.py` held 109 lengths of the old layout 84fc3205, rounded up. They were no requirement. This page gives each branch one, or keeps the old value where no source allows more.
**All changed values are drafts.** They take effect on the trunk only after a second agent has reviewed them and the rows at the end are accepted in [WAIVERS.md](../../WAIVERS.md).

What did not change: both ends of every branch must be joined on refilled copper, all named contacts too, and the paths still end on the front face at the header.
What is new: **the capacitance of all copper on a net**, stubs included. The old check looked at each branch alone.
New after the review of 29 December: **all track of a net together** has a limit as well (`track_totals`): 50.8 mm on a clocked net, the leg's own limit on a net with two contacts, 95 mm on the rest. The review put stubs of 60, 100 and 300 mm on five nets and the capacitance found none of them; they are tests now. New too: SDIO and SD lines against their clock, and 15 legs of header and J1 signals that no list had (`unlisted` finds the next one).
**Not checked, now or before: the order of the contacts on a net.** The tool holds the distance of a clamp, capacitor or resistor to its pin. That the line runs through it and not past it is looked at by hand.

Measured on D `d68_1_e71` (5d2fd909, 12 nets open, with the pin swap of fab/pinswap: its header legs start at the ball the swap gives the same contact) and M `m1/work/r16a` (19 open, no pin swap). Bold = over the new limit.

## Sources

| Key | Requirement | Where it comes from | Copper allowed on the net |
|---|---|---|---|
| SD | 40 pF on each line. Host and board together 30 pF | SD Physical Layer v2.00, table 6-4, p121 | 30 - 5 (U1, H616 data sheet p35) - 1 (clamp, assumed) = 24 pF |
| SDIO | 40 pF on each line at 50 MHz, 14 ns from clock to data | Infineon CYW43438 002-14796 rev O, table 42 | 40 - 5 (U1) - 5 (radio, p61) = 30 pF |
| SPI | 30 pF, the load at which the flash is specified: 6 ns from clock to output. We run 40 MHz, half a period is 12.5 ns | Winbond W25Q128JV, AC test conditions | 30 - 5 (U1) = 25 pF |
| PAD | No limit published for U1. The same kind of pad drives 40 pF at 50 MHz, these lines run at 1.5 Mbaud or are static | as SDIO | 40 - 10 = 30 pF |
| HDR | As PAD, half of the 40 pF left to what the user connects. I2C1 with its 10k: 1000 ns allow 118 pF, so 15 pF is no strain | as SDIO; NXP UM10204 rev 7 table 11 (rise time) | 20 - 5 = 15 pF |
| PMIC | 400 kHz in SPL: rise time 300 ns. 2.2k: 300 / (0.8473 x 2.2k) = 161 pF | NXP UM10204 rev 7 table 11 | 161 - 15 = 146 pF |
| DDC | Standard mode, 1000 ns with 10k: 118 pF. This is the U1 side of Q4, not the 50 pF of the cable side | HDMI 1.4 s4.2.8 with the I2C specification | 118 - 5 - 13 (Q4, Rohm 2SK3018) = 100 pF |
| CEC | 200 pF for a device | HDMI CEC, CEC line capacitance | 200 pF, less the pins, some 10 pF |
| RST | U1 to the series resistor 37.4 mm, to the pull-up 11.1, resistor to capacitor 30.8. The PMIC end keeps 7 mm: the reference has 4.2 | Kononenko's H616 board, which boots, measured with the same tool | none, 100 nF sits on the net |
| PWRON | CP13 and CP14 are the filter of the key input and keep 19 and 21.5 mm. The other contacts as DC | place, no source allows more | none needed |
| CLK | 7.62 mm from U1 to the series resistor | Allwinner H616 Hardware Design Guide V1.0 s2.9: 300 mil | - |
| DC | Static or open drain without a clock. The slowest edge (200k with 20 pF) is 9 us | H616 data sheet p35: 10 uA leakage, 0.3 and 0.7 x VCC_IO | none needed |
| ADC | 6 bit at up to 2 kHz: 100k with 20 pF settles in 14 us of 500 | H616 data sheet s5.6 | none needed |
| FEED | Supply end of a 10k pull-up or of a write-protect pin: 0.33 mA. One ohm of copper is 0.3 mV | Ohm's law | must be joined, by track or plane |

- Copper counts 0.2 pF per mm and 0.5 pF per via. Both are upper values: this stackup gives 0.12 to 0.16 pF/mm at 50 to 37 ohm and 0.3 to 0.4 pF for a 0.3 mm via.
- **95 mm** is our own cap and no requirement of a source. It is 65 + 30 mm, two sides of the board, and stops a detour where the sources would allow far more (30 pF is 150 mm).
- **50.8 mm** for SPI, SD and SDIO is our own cap too (2000 mil). What supports it is timing. H616 data sheet 1.0 s5.9.2.1, table 5-11, p42: clock track, data track and output delay of the card or radio together at most 20 ns at 50 MHz. The device takes 14 ns, 6 ns are left. 50.8 mm out, 50.8 mm back and 7.6 mm to the resistor take 0.8 ns. SPI: 6 ns of the flash and 0.7 ns of track stay under 12.5 ns.
- Reference board (Kononenko H616, boots) for PMIC I2C: 36.1 and 33.5 mm, and PC5 and PC6 straps of 10.5 and 15.4 mm. The old limits were 12, 10, 3 and 3.3 mm.
- **SDIO against its clock:** guide s2.10 asks for 50 mil (1.27 mm), without a clock rate. That stays the aim. The check allows 12.7 mm, the guide's own figure for the card (s2.9, 500 mil) on the same controller: 87 ps, a tenth of the 858 ps of input skew that table 5-11 allows at 50 MHz. The radio asks for 6 ns setup and 2 ns hold. It holds only at 50 MHz and 3.3 V: SDR50 and SDR104 stay off, see below.
- **The SD card against its clock** (review of 29 December: a missing check counts as a fail). Guide s2.9 asks for 500 mil (12.7 mm) of D0 to D3, which stays the aim. The check allows 25.4 mm, for CMD too. The clock counts from U1 through RS4 and ED10 to the slot.

### Timing of the card at 50 MHz, 3.3 V

Sources: SD Physical Layer v2.00 table 6-6, p125 and 126, High Speed (set-up 6 ns, hold 2 ns, output delay 14 ns, output hold 2.5 ns); H616 data sheet 1.0 tables 5-10 and 5-11, p42 (output delay typical 0.25 and at most 0.5 UI of 20 ns, output skew 0.625 ns, clock track plus data track plus card delay at most 20 ns, input skew 0.858 ns). Tracks 6.85 ps/mm.

| Path | Sum | Margin without tracks | D takes | Half the margin is reached at |
|---|---|---|---|---|
| Write, set-up at the card | 20 - 10 - 0.625 - 6 | 3.38 ns | 0, its lines are shorter than the clock | 246 mm longer than the clock |
| Write, hold at the card | 5 (typical) - 0.625 - 2 | 2.38 ns | 0.15 ns | 173 mm shorter. **The smallest output delay of U1 is not published**, so this row is no proof |
| Read, whole way | 20 - 14 | 6 ns | 0.68 ns | 438 mm, clock and data track together |
| **Read, skew between the lines** | 0.858 | 0.858 ns | 0.13 ns (19.3 mm between D0 and D2) | **62.6 mm between two lines, so 31.3 mm to either side of the clock** |

The last row decides. 25.4 mm (1000 mil, our round figure below 31.3) lets two lines lie 50.8 mm or 348 ps apart and leaves 59 % of it. D's 21.3 mm is therefore supported. What the card itself adds to the skew is not in its specification as a figure; the 14 ns cover it only in the whole way.

**It holds only up to 50 MHz and at 3.3 V.** `max-frequency` in both built device trees is 150 MHz, but no SD mode without a `sd-uhs-*` property runs faster than 50 MHz (Linux `sd.c`, `HIGH_SPEED_MAX_DTR`), and none is there. mmc0 has `no-1-8-v`, the lines of mmc1 hang on a fixed 3.3 V supply. `firmware/tests/check_built_limits.py` now reads this from the built trees and fails on any UHS, HS200 or 1.8 V property.

## Data and CMD against the clock (mm), new

| Line | Limit | D | M |
|---|---|---|---|
| WL_SDIO_D1 | 12.7 | 1.9 | open |
| WL_SDIO_D3 | 12.7 | 4.8 | **-20.1** |
| WL_SDIO_D2 | 12.7 | -0.3 | **-16.7** |
| WL_SDIO_D0 | 12.7 | 3.4 | -8.1 |
| WL_SDIO_CMD | 12.7 | 5.6 | **-19.5** |
| SDC0_D0 | 25.4 | -2.0 | 1.1 |
| SDC0_D1 | 25.4 | -14.1 | -15.2 |
| SDC0_D2 | 25.4 | -21.3 | 0.4 |
| SDC0_D3 | 25.4 | -17.0 | **42.4** |
| SDC0_CMD | 25.4 | -10.7 | -17.5 |

## Changed branches (mm)

| Net | Branch | Old | New | Source | D | M |
|---|---|---|---|---|---|---|
| STATUS_LED | U1.G3 to R7.1 | 42 | 95 | DC | 42.9 | 17.4 |
| I2C0_SCL_PI5 | U1.H4 to DP40.15 | 19 | 95 | HDR | 28.4 | open |
| I2C1_SCL_PI7 | U1.G4 to DP40.5 | 33.5 | 95 | HDR | 33.6 | 15.3 |
| I2C1_SCL_PI7 | RC4.2 to DP40.5 | 32.5 | 95 | HDR | 26.9 | 4.5 |
| BT_UART_RTS_N | U1.B3 to UW1.41 | 8 | 95 | PAD | 10.0 | 14.1 |
| BT_UART_RTS_N | U1.B3 to R5.2 | 7 | 95 | PAD | 17.2 | 16.1 |
| BT_UART_RTS_N | UW1.41 to R5.2 | 3 | 95 | PAD | 12.3 | 2.5 |
| BT_UART_RX | U1.A4 to UW1.43 | 10 | 95 | PAD | 10.4 | 17.3 |
| BT_UART_TX | U1.B4 to UW1.42 | 8 | 95 | PAD | open | 16.5 |
| BT_UART_CTS_N | U1.C4 to R6.2 | 3 | 95 | PAD | open | **100.9** |
| BT_UART_CTS_N | U1.C4 to UW1.44 | 10 | 95 | PAD | open | **97.5** |
| BT_UART_CTS_N | R6.2 to UW1.44 | 11 | 95 | PAD | 22.4 | 3.4 |
| WL_REG_ON | U1.A2 to UW1.12 | 24 | 95 | PAD | 22.5 | 37.3 |
| BT_WAKE_AP | U1.B8 to UW1.7 | 16 | 95 | PAD | 12.3 | open |
| WL_WAKE_AP | U1.A8 to UW1.13 | 16 | 95 | PAD | 17.0 | 20.8 |
| SPI1_CS0_N | U1.B14 to DP40.24 | 23 | 95 | HDR | open | 70.5 |
| SPI1_CS1_N | U1.A12 to DP40.26 | 23 | 95 | HDR | 36.2 | open |
| FPC_GPIO_PC16 | U1.H3 to J1.16 | 30 | 95 | HDR | 22.3 | 57.3 |
| GPIO_PI15 | U1.L4 to DP40.31 | 16.5 | 95 | HDR | 9.7 | 29.8 |
| PWM4_PI14 | U1.L6 to DP40.16 | 21 | 95 | HDR | open | 87.5 |
| GPIO_PI0 | U1.H6 to DP40.29 | 20.5 | 95 | HDR | 12.7 | 29.1 |
| GPIO_PI16 | U1.K6 to DP40.37 | 26.5 | 95 | HDR | 21.7 | open |
| I2C2_SDA_PI10 | U1.L5 to DP40.27 | 16 | 95 | HDR | open | 33.8 |
| PWM1_PI11 | U1.K4 to DP40.32 | 21.5 | 95 | HDR | open | open |
| GPIO_PI3 | U1.E4 to DP40.40 | 25 | 95 | HDR | 27.2 | 45.0 |
| GPIO_PI1 | U1.D4 to DP40.12 | 36 | 95 | HDR | open | open |
| I2C2_SCL_PI9 | U1.D5 to DP40.28 | 17.5 | 95 | HDR | 16.3 | open |
| SPI1_MOSI | U1.B12 to DP40.19 | 27 | 95 | HDR | 35.2 | 31.7 |
| PWM3_PI13 | U1.E5 to DP40.7 | 39 | 95 | HDR | 32.8 | 12.0 |
| I2C0_SDA_PI6 | U1.H5 to DP40.22 | 16 | 95 | HDR | 20.0 | open |
| Net-(U1B-PC5) | U1.D3 to R19.2 | 3 | 95 | DC | 4.8 | 2.6 |
| Net-(U1B-PC6) | U1.E2 to R20.2 | 3.3 | 95 | DC | 8.4 | 2.8 |
| PMU_IRQ_N | U1.F1 to R42.1 | 5.5 | 95 | DC | 60.5 | 65.0 |
| Net-(D2-A) | D2.2 to R7.2 | 6 | 95 | DC | 8.8 | 7.5 |
| PMU_SCK | U1.C18 to RP5.2 | 4.5 | 95 | PMIC | 4.3 | 3.0 |
| PMU_SCK | U1.C18 to U2.6 | 12 | 95 | PMIC | 31.2 | 38.7 |
| PMU_SDA | U1.B18 to U2.5 | 10 | 95 | PMIC | 38.6 | 33.3 |
| PMU_SDA | U1.B18 to RP7.2 | 7 | 95 | PMIC | 10.9 | 22.7 |
| HSCL | U1.F19 to Q4.1 | 18.5 | 95 | DDC | 28.5 | 24.1 |
| HSCL | U1.F19 to RH13.2 | 20.5 | 95 | DDC | **166.7** | 40.2 |
| HSCL | Q4.1 to RH13.2 | 2.4 | 95 | DDC | **138.2** | 16.1 |
| HHPD | U1.G18 to RH15.1 | 48 | 95 | DC | 72.2 | 14.8 |
| HHPD | U1.G18 to RH3.1 | 73 | 95 | DC | 85.8 | 17.1 |
| HHPD | RH15.1 to RH3.1 | 25.5 | 95 | DC | 22.3 | 8.1 |
| HCEC | U1.G17 to RH6.1 | 23 | 95 | CEC | open | 13.7 |
| HOST_ID | U7.9 to Q2.1 | 10.75 | 95 | DC | 10.7 | 26.7 |
| HOST_ID | Q2.1 to RP3.2 | 13.75 | 95 | DC | 14.1 | 2.1 |
| USB1_VBUS_EN | Q2.3 to U4.A1 | 14 | 95 | DC | 16.9 | 37.0 |
| USB1_VBUS_EN | Q2.3 to R44.1 | 14.5 | 95 | DC | 13.8 | 35.1 |
| USB1_VBUS_EN | R44.1 to U4.A1 | 1.5 | 95 | DC | 11.5 | 1.8 |
| SDC0_DET_N | TF1.9 to CC2.1 | 6.5 | 95 | DC | 6.5 | 9.5 |
| PWRON | U2.14 to J1.18 | 27 | 95 | DC | 23.9 | 53.2 |
| PWRON | U2.14 to ED17.1 | 16 | 95 | DC | 21.2 | 44.4 |
| UART0_TX_PH0 | U1.D16 to R8.2 | 26 | 95 | HDR | 20.0 | **101.1** |
| Net-(DP40-Pin_8) | R8.1 to DP40.8 | 52 | 95 | HDR | 58.4 | 60.0 |
| Net-(U1C-FEL) | U1.B17 to RS9.2 | 6 | 95 | DC | open | 4.2 |
| Net-(U1C-FEL) | U1.B17 to TP1.1 | 7 | 95 | DC | open | 81.4 |
| Net-(U1C-FEL) | RS9.2 to TP1.1 | 2 | 95 | DC | open | 84.8 |
| I2C1_SDA_PI8 | U1.E6 to DP40.3 | none | 95 | HDR | 50.1 | open |
| I2C1_SDA_PI8 | U1.E6 to RC5.2 | none | 95 | HDR | 25.0 | open |
| UART0_RX_PH1 | U1.D15 to R9.2 | none | 95 | HDR | 40.6 | open |
| Net-(DP40-Pin_10) | R9.1 to DP40.10 | none | 95 | HDR | 45.5 | 57.3 |
| UART5_TX_PH2 | U1.B15 to DP40.11 | none | 95 | HDR | 53.2 | open |
| UART5_RX_PH3 | U1.C15 to DP40.13 | none | 95 | HDR | open | 49.1 |
| GPIO_PH4 | U1.A14 to DP40.18 | none | 95 | HDR | 13.2 | 40.3 |
| SPI1_MISO | U1.C13 to DP40.21 | none | 95 | HDR | open | 68.7 |
| SPI1_CLK | U1.C14 to DP40.23 | none | 95 | HDR | 27.8 | open |
| PWM2_PI12 | U1.K5 to DP40.33 | none | 95 | HDR | 32.2 | open |
| GPIO_PI2 | U1.G6 to DP40.35 | none | 95 | HDR | 21.4 | open |
| GPIO_PC12 | U1.G2 to DP40.36 | none | 95 | HDR | 18.5 | 40.0 |
| GPIO_PI4 | U1.G5 to DP40.38 | none | 95 | HDR | 30.9 | 40.4 |
| FPC_GPIO_PC15 | U1.H2 to J1.15 | none | 95 | HDR | 45.1 | 49.8 |
| PH10_IR_RX | U1.B13 to J1.17 | none | 95 | HDR | 27.5 | open |
| Net-(U1C-~{RESET}) | RS1.1 to CS3.1 | 1 | 30.8 | RST | 28.7 | 8.6 |
| Net-(U1C-~{RESET}) | U1.A16 to RS1.1 | 9 | 37.4 | RST | 17.4 | **41.0** |
| Net-(U1C-~{RESET}) | U1.A16 to RS7.2 | 4.5 | 11.1 | RST | 10.1 | **37.3** |
| SPI0_CLK | U1.B1 to U61.6 | 16 | 50.8 | SPI | 8.7 | 45.6 |
| SPI0_MOSI | U1.C1 to U61.5 | 9.5 | 50.8 | SPI | 10.2 | 37.9 |
| SPI0_CS0_N | U1.D1 to U61.1 | 15.5 | 50.8 | SPI | 16.4 | 45.8 |
| SPI0_MISO | U1.D2 to U61.2 | 21.5 | 50.8 | SPI | 16.3 | 39.3 |
| SPI0_CS0_N | U1.D1 to R38.2 | 17 | 50.8 | SPI | 18.4 | 47.7 |
| SPI0_CS0_N | U61.1 to R38.2 | 1.6 | 50.8 | SPI | 1.9 | 1.9 |
| SDC0_D0 | TF1.7 to U1.J3 | 47 | 50.8 | SD | 49.0 | 33.7 |
| SDC0_D1 | TF1.8 to U1.J2 | 27 | 50.8 | SD | 36.8 | 17.4 |
| SDC0_D2 | TF1.1 to U1.L3 | 46 | 50.8 | SD | 29.7 | 33.0 |
| SDC0_D3 | TF1.2 to U1.L2 | 26 | 50.8 | SD | 33.9 | **75.0** |
| SDC0_CMD | U1.K3 to TF1.3 | 29 | 50.8 | SD | 40.3 | 15.1 |
| SDC0_CMD | U1.K3 to RC1.2 | 23 | 50.8 | SD | 30.8 | 20.2 |
| SDC0_CLK | RS4.1 to ED10.1 | 7 | 50.8 | SD | 45.8 | 25.7 |
| WL_SDIO_D1 | U1.B5 to UW1.19 | 15 | 50.8 | SDIO | 22.3 | open |
| WL_SDIO_D3 | U1.B7 to UW1.15 | 16 | 50.8 | SDIO | 25.1 | 21.7 |
| WL_SDIO_D2 | U1.C5 to UW1.14 | 21 | 50.8 | SDIO | 20.0 | 25.1 |
| WL_SDIO_D0 | U1.C6 to UW1.18 | 20 | 50.8 | SDIO | 23.7 | 33.7 |
| WL_SDIO_CMD | U1.C7 to UW1.16 | 20 | 50.8 | SDIO | 25.9 | 22.2 |
| WL_SDIO_CLK | R33.1 to UW1.17 | 15 | 50.8 | SDIO | 15.7 | 38.7 |
| Net-(U1B-PG0) | U1.A6 to R33.2 | 3 | 7.62 | CLK | 4.6 | 3.1 |
| SDC0_CLK | ED10.1 to TF1.5 | 25 | 8 | guide s2.9: clamp at the slot. 8 mm is the widest old value of the data lines | 2.7 | 4.9 |
| LRADC | U1.L18 to ED17.2 | 39 | 95 | ADC | 47.4 | 61.5 |
| LRADC | U1.L18 to J1.14 | 49 | 95 | ADC | 41.1 | 60.0 |
| +3V3 | U1.D7 to R6.1 | 3.5 | joined, no length | FEED | joined | joined |
| +3V3 | R38.1 to U61.3 | 3.8 | joined, no length | FEED | joined | joined |
| +1V8 | RS7.1 to RP7.1 | 1.2 | joined, no length | FEED | joined | joined |
| +3V3_VCC_IO | RS9.1 to U1.E18 | 5.5 | joined, no length | FEED | joined | joined |
| +3V3_VCC_IO | RS9.1 to U2.12 | 21 | joined, no length | FEED | joined | joined |

## Branches that keep their value (mm)

Places, not lengths of a line. The sources say "close" without a number, so nothing supports a wider one. **The bold ones go to the layouts.**

| Net | Branch | Old | New | Reason | D | M |
|---|---|---|---|---|---|---|
| AP_RESET_N | U2.13 to RS1.2 | 7 | stays 7 | RST: the reference has 4.2 | **7.3** | 1.7 |
| +3V3 | C43.1 to U1.D7 | 10 | stays 10 | guide s2.4: close to the pin, no number | **no track, plane only** | **no track, plane only** |
| USB3_DM | J1.3 to ED15.1 | 8.5 | stays 8.5 | clamp at the connector, no number | 6.0 | 6.8 |
| USB3_DP | J1.4 to ED15.2 | 8.5 | stays 8.5 | clamp at the connector, no number | 7.1 | 7.5 |
| PWRON | ED17.1 to J1.18 | 12 | stays 12 | clamp at the connector, no number | 10.6 | 11.1 |
| SDC0_D0 | TF1.7 to ED9.1 | 5 | stays 5 | guide s2.9: clamp at the slot, no number | **5.1** | 3.4 |
| SDC0_D1 | TF1.8 to ED9.2 | 7 | stays 7 | clamp at the connector, no number | 5.3 | 2.6 |
| SDC0_D2 | TF1.1 to ED9.4 | 8 | stays 8 | clamp at the connector, no number | 6.7 | **12.7** |
| SDC0_D3 | TF1.2 to ED9.5 | 6 | stays 6 | clamp at the connector, no number | 5.1 | **6.8** |
| +3V3 | TF1.4 to CC5.1 | 2.5 | stays 2.5 | old value, passes | 2.1 | open |
| GND | D2.1 to TF1.11 | 2.5 | stays 2.5 | old value, passes | 1.9 | 1.7 |
| Net-(D1-A) | D1.2 to R4.2 | 3.5 | stays 3.5 | old value, passes | 0.7 | 2.0 |
| PWRON | U2.14 to CP13.1 | 19 | stays 19 | PWRON: filter of the key input, a place | 18.9 | **45.7** |
| PWRON | U2.14 to CP14.1 | 21.5 | stays 21.5 | PWRON: filter of the key input, a place | 17.9 | **48.6** |
| SPI0_MISO | U61.2 to R23.2 | 2 | stays 2 | stub on a clocked line, guide s2.15: avoid stubs | **2.1** | **2.1** |
| Net-(U1A-SZQ) | U1.L15 to RD5.1 | 2.8 | stays 2.8 | old value, passes | 2.5 | open |
| Net-(U1B-PF2) | U1.K1 to RS4.2 | 3.5 | stays 3.5 | old value, passes | 2.4 | 2.0 |
| Net-(U1C-~{RESET}) | U1.A16 to CS3.1 | 8 | stays 8 | guide s2.15: reset capacitor near U1, no number | **14.2** | **38.6** |
| LRADC | ED17.2 to J1.14 | 11 | stays 11 | clamp at the connector, no number | 9.1 | 8.5 |
| EF_EN | U6.1 to RE1.1 | 9 | stays 9 | TI SLVSFC9C, layout guidelines: EN/UVLO resistors close to the pin | **17.1** | open |

## Capacitance of the copper (pF), new

| Net | Source | Limit | D | M |
|---|---|---|---|---|
| SDC0_CMD | SD | 24 | 9.1 | 6.5 |
| SDC0_D0 | SD | 24 | 12.2 | 8.4 |
| SDC0_D1 | SD | 24 | 9.2 | 6.3 |
| SDC0_D2 | SD | 24 | 8.2 | 8.3 |
| SDC0_D3 | SD | 24 | 9.6 | 18.2 |
| SDC0_CLK | SD | 24 | 11.0 | 6.6 |
| WL_SDIO_D1 | SDIO | 30 | 5.5 | open |
| WL_SDIO_D3 | SDIO | 30 | 6.4 | 5.0 |
| WL_SDIO_D2 | SDIO | 30 | 4.7 | 7.0 |
| WL_SDIO_D0 | SDIO | 30 | 5.6 | 8.8 |
| WL_SDIO_CMD | SDIO | 30 | 6.6 | 5.2 |
| WL_SDIO_CLK | SDIO | 30 | 3.3 | 9.1 |
| SPI0_CLK | SPI | 25 | 1.9 | 10.5 |
| SPI0_MOSI | SPI | 25 | 2.2 | 9.3 |
| SPI0_CS0_N | SPI | 25 | 4.4 | 10.8 |
| SPI0_MISO | SPI | 25 | 4.4 | 9.2 |
| BT_UART_RX | PAD | 30 | 2.8 | 3.9 |
| BT_UART_TX | PAD | 30 | open | 4.2 |
| BT_UART_RTS_N | PAD | 30 | 5.0 | 4.0 |
| BT_UART_CTS_N | PAD | 30 | 5.2 | 24.8 |
| WL_REG_ON | PAD | 30 | 5.2 | 8.4 |
| BT_WAKE_AP | PAD | 30 | 2.5 | open |
| WL_WAKE_AP | PAD | 30 | 3.4 | 4.9 |
| I2C1_SDA_PI8 | HDR | 15 | 11.4 | open |
| I2C1_SCL_PI7 | HDR | 15 | 13.2 | 3.7 |
| PWM3_PI13 (D: PWM1_PI11) | HDR | 15 | 7.3 | 2.8 |
| Net-(DP40-Pin_8) | HDR | 15 | 13.0 | 12.1 |
| Net-(DP40-Pin_10) | HDR | 15 | 12.6 | 12.8 |
| UART5_TX_PH2 | HDR | 15 | 11.0 | open |
| GPIO_PI1 | HDR | 15 | open | open |
| UART5_RX_PH3 | HDR | 15 | open | 11.9 |
| I2C0_SCL_PI5 | HDR | 15 | 7.5 | open |
| PWM4_PI14 | HDR | 15 | open | **21.4** |
| GPIO_PH4 (D: GPIO_PC14) | HDR | 15 | 2.6 | 9.8 |
| SPI1_MOSI | HDR | 15 | 8.4 | 7.7 |
| SPI1_MISO | HDR | 15 | open | **15.1** |
| I2C0_SDA_PI6 | HDR | 15 | 4.7 | open |
| SPI1_CLK | HDR | 15 | 6.4 | open |
| SPI1_CS0_N | HDR | 15 | open | **15.8** |
| SPI1_CS1_N | HDR | 15 | 8.0 | open |
| I2C2_SDA_PI10 | HDR | 15 | open | 8.4 |
| I2C2_SCL_PI9 | HDR | 15 | 3.6 | open |
| GPIO_PI0 (D: GPIO_PI16) | HDR | 15 | 2.8 | 6.5 |
| GPIO_PI15 (D: GPIO_PC10) | HDR | 15 | 2.1 | 7.3 |
| PWM1_PI11 (D: PWM3_PI13) | HDR | 15 | open | open |
| PWM2_PI12 | HDR | 15 | 7.3 | open |
| GPIO_PI2 | HDR | 15 | 4.9 | open |
| GPIO_PC12 | HDR | 15 | 3.9 | 9.2 |
| GPIO_PI16 (D: GPIO_PH4) | HDR | 15 | 4.7 | open |
| GPIO_PI4 | HDR | 15 | 6.8 | 9.0 |
| GPIO_PI3 | HDR | 15 | 5.8 | 9.7 |
| FPC_GPIO_PC15 | HDR | 15 | 10.4 | 11.1 |
| FPC_GPIO_PC16 (D: FPC_GPIO_PC1) | HDR | 15 | 4.5 | 13.4 |
| PH10_IR_RX | HDR | 15 | 6.9 | open |
| UART0_TX_PH0 | HDR | 15 | 4.7 | **22.3** |
| UART0_RX_PH1 | HDR | 15 | 10.5 | open |
| PMU_SCK | PMIC | 146 | 7.6 | 10.9 |
| PMU_SDA | PMIC | 146 | 10.4 | 8.8 |
| HSCL | DDC | 100 | 33.9 | 6.7 |
| HCEC | CEC | 200 | open | 3.9 |

## All track of a net together (mm), new

Clocked nets, and every other net over its limit on one of the boards. Bold = over.

| Net | Limit | D | M |
|---|---|---|---|
| HSCL | 95 | **136.9** | 21.1 |
| UART0_TX_PH0 | 95 | 18.5 | **96.4** |
| SPI0_CLK | 50.8 | 7.2 | 42.6 |
| SPI0_MOSI | 50.8 | 8.7 | 36.4 |
| SPI0_CS0_N | 50.8 | 16.9 | 41.5 |
| SPI0_MISO | 50.8 | 17.0 | 38.6 |
| SDC0_D0 | 50.8 | 48.3 | 29.5 |
| SDC0_D1 | 50.8 | 36.1 | 13.9 |
| SDC0_D2 | 50.8 | 33.4 | 31.7 |
| SDC0_D3 | 50.8 | 32.9 | **66.2** |
| SDC0_CMD | 50.8 | 35.4 | 22.4 |
| SDC0_CLK | 50.8 | 42.6 | 22.9 |
| WL_SDIO_D1 | 50.8 | 17.8 | open |
| WL_SDIO_D3 | 50.8 | 22.0 | 20.2 |
| WL_SDIO_D2 | 50.8 | 18.4 | 22.4 |
| WL_SDIO_D0 | 50.8 | 20.6 | 28.9 |
| WL_SDIO_CMD | 50.8 | 23.1 | 20.8 |
| WL_SDIO_CLK | 50.8 | 14.1 | 35.7 |
| EF_EN | 9 | **15.5** | 7.5 |

## Draft rows for WAIVERS.md

Not accepted. Numbers are given when they are accepted.

| # | Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|---|
| DRAFT C1 | Static, slow and open-drain branches, keys PAD, HDR, PMIC, DDC, CEC, DC, ADC (`control_paths.OUTLINE_MM`) | 1.5 to 73 mm, lengths of 84fc3205 | **95 mm, our own cap, from no source**, and new: copper on the net at most 15 to 200 pF (`NET_PF`), all track of a net at most 95 mm | The pF of the table "Sources" are the support, not the 95 mm | D: 138 and 167 mm to RH13, 137 mm on HSCL, **fails**. M: UART0_TX 101 and 96 mm, BT_UART_CTS_N 101 and 98 mm, four nets over 15 pF, **fails** | Slow edges. Measure PMIC I2C at 400 kHz first |
| DRAFT C2 | Reset branches U1 to RS1, U1 to RS7, RS1 to CS3 | 9, 4.5 and 1 mm | 37.4, 11.1 and 30.8 mm. U2 to RS1 stays 7 mm | Kononenko's H616 board boots with these three lengths | D 17.4, 10.1 and 28.7 mm, pass; U2 to RS1 7.3 mm, **fails**. M 41.0 and 37.3 mm, **fails** | A false reset by noise. The capacitor keeps its 8 mm to U1 |
| DRAFT C3 | SPI NOR, SD and SDIO branches (`control_paths.STORAGE_MM`) | 1.6 to 47 mm | 50.8 mm, our own cap, and new: all track of the net at most 50.8 mm, 24 to 30 pF | H616 data sheet table 5-11 with the 14 ns of card and radio; W25Q128JV, 6 ns at 30 pF; SD v2.00 table 6-4, CYW43438 table 42 | D 49.0 mm, sum 48.3 mm at most. M 75.0 mm, sum 66.2 mm (SDC0_D3), **fails** | Start SD at 25 MHz |
| DRAFT C4 | U1 to the series resistor of the SDIO clock (`control_paths.SERIES_MM`) | 3 mm | 7.62 mm | Guide s2.9: 300 mil | D 4.6, M 3.1 mm | Ringing on the clock. R33 can be changed |
| DRAFT C5 | Supply ends of four pull-ups and of WP of the flash (`control_paths.FEEDS`) | 1.2 to 21 mm of track | joined, by track or plane | 0.33 mA: 0.3 mV per ohm | joined on D | None |
| DRAFT C6 | SDIO data and CMD against the clock (`control_paths.SDIO_OFF_MM`), H616 guide s2.10 | 1.27 mm asked by the guide, not checked and not recorded before | 12.7 mm, only at 50 MHz and 3.3 V. 1.27 mm stays the aim | Guide s2.9 (500 mil, same controller); H616 data sheet table 5-11: 858 ps of skew, 12.7 mm are 87 ps | D 5.6 mm at most. M 20.1 mm, **fails** | Wi-Fi errors. Lower the SDIO clock |
| DRAFT C7 | SD card data and CMD against the clock (`control_paths.CARD_OFF_MM`), H616 guide s2.9 | 12.7 mm asked by the guide for D0 to D3, not checked before | 25.4 mm, only up to 50 MHz and 3.3 V. 12.7 mm stays the aim | Section "Timing of the card": half the input skew of table 5-11 is 31.3 mm to either side | D 21.3 mm at most (D2); the newer D `work/e76` 9.7 mm, inside the guide's figure, so this row can go if the final board keeps it. M 42.4 mm (D3), **fails** | Read errors. Lower the clock with `max-frequency` |

ED10 to the SD slot became stricter, 25 to 8 mm, and needs no row.
