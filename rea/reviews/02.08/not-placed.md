# 02.08 What is on the board and not in the BOM

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
Positions: board h14 (md5 43e7134c), KiCad mm, the same as on h12b.

| Item | What | Placed? | Position (x / y, side) |
|---|---|---|---|
| TP1 | pad 1.0 mm, FEL, reached with a probe from the back | no, on purpose | 136.695 / 104.22 back |
| TP2 | +5V | no | 130.955 / 93.175 back |
| TP3 | +3V3 | no | 163.35 / 99.2 front |
| TP4 | +3V3_VCC_IO | no | 171.3 / 98.1 back |
| TP5 | +1V8 | no | 147.9 / 93.52 front |
| TP6 | +1V35 | no | 160.9 / 108.25 front |
| TP7 | 0V9_CPU | no | 125.196 / 93.4 back |
| TP8 | 0V9_SYS | no | 121.5 / 96.6 back |
| TP9 | DDR_VREF | no | 160.9 / 103.4 back |
| TP10, TP11, TP12 | GND | no | 122.91 / 101.35, 150.189 / 101.011, 156.43 / 92.68, all back |
| TP13 | PWRON | no | 125.918 / 108.75 back |
| TP14, TP15, TP16 | UART0 TX, RX, GND | no | 165.01 / 113.16 back; 161.27 / 110.56 and 163.19 / 112.76 front |
| H1, H2, H3, H4 | hole 2.7 mm, not plated, no net, for M2.5 | no part | 119.5 / 93.5, 177.5 / 93.5, 119.5 / 116.5, 177.5 / 116.5 |
| CW28 | empty land of the antenna matching (0201). A coil there is not allowed, BRINGUP 11.9 | no, marked "do not populate" | 145.22 / 93.6 front |
| Fiducials | **none on the board.** JLCPCB has to put them on the rails | - | - |
| Tooling holes | none on the board | - | - |

DP40 is in the BOM and is fitted after reflow; it is not on this list.

## Screws

| Hole | Nearest land or body, both faces | Free radius needed for the 5.0 mm head | Track under the head, only mask between |
|---|---|---|---|
| H1 | TYPEC1.1, back, 3.01 mm | 2.5 mm | **+3V3 via, both faces, 2.41 mm from the centre** |
| H2 | ED8, back, 2.95 mm | 2.5 mm | **HSDA track, front, 2.35 mm** |
| H3 | Y3.7, back, 2.96 mm | 2.5 mm | none |
| H4 | C4.2, back, 3.05 mm | 2.5 mm | **Net-(D2-A) track, back, 2.14 mm** |

Source: `tools/mechanical_check.py` on h14 (md5 43e7134c), the same as on h12b. docs/fab/mechanical.md is written again when h14 comes into hardware/. The holes are not plated and carry no net, so a screw is not tied to GND by the board. A screw head that cuts through the mask can touch a signal or +3V3. Which holes are concerned changes with every layout, so README and docs/fab/mechanical.md ask for insulating washers or plastic screws at **all four holes, both faces**.

## Points for the reader

- TP1 has no "exclude from BOM" flag in the schematic, the other test pads do. Our export leaves it out by its name and library, so nothing wrong is ordered.
- The BOM of the release has to hold every other part. `python tools/hard_constraints.py`, `python tools/mechanical_check.py` and the BOM check of `tools/release.py` show it on the final board.
