# USB0 to USB3: copper and receive margin

**DRAFT, NOT SIGNED.** Author: a85. Lines marked **h15f** are from the release board, MD5 1980e4c3. Calculated, not measured. U = USB 2.0 specification, T = TUSB320 sheet, G = H616 design guide.

## The four ports, settled

| Port | Where | Protection | Role |
|---|---|---|---|
| USB0 | TYPEC1 | PESD5V0R1BSF (C461221) on each line, at most 0.15 pF | Device: power input, FEL recovery |
| USB1 | TYPEC2 | PESD5V0R1BSF (C461221) on each line, at most 0.15 pF; TPD1E05U06 on VBUS | Host, VBUS through U4 |
| USB2 | J1 pins 5, 6 | at most 0.8 pF | Host over the flat cable |
| USB3 | J1 pins 3, 4 | at most 0.8 pF | Host over the flat cable |

Both rows of contacts of each Type-C connector are tied together, so either plug direction uses the same pair and one short stub. The cable and board behind J1 are not part of the calculation.

## Receive margin: under the recommended value

At the ball of U1, starting from the least eye that the compulsory template 4 allows at the connector (150 mV). Board h15f (TABLES.md section 9).

| | Limit | Worst case | Best case |
|---|---|---|---|
| All four ports | 150 mV, template 6, **a recommendation** (U 7.1.2.2) | **136 to 138 mV, 12 to 14 mV short** | 154 to 156 mV |

- **This is a shortfall and stays one.** It is not waived by this file.
- **What turns it:** the capacitance of the SoC pins, not published, swept from 1 to 10 pF. 10 pF gives the worst case.
- The squelch of a receiver lifts at 100 to 150 mV. In the worst case the signal is inside that band, so a receiver may drop it and still follow the standard.
- It needs a weak signal at the connector and a large pin capacitance at the same time. A device with a normal level has more.
- The compulsory template applies at the connector and is not touched by our copper.

## The other results, board h15f

| Check | Limit | Worst case in the sweep |
|---|---|---|
| Sending, over template 1 at the connector | 0 mV, compulsory | USB0 24, USB1 32, USB2 27, USB3 25 mV |
| Impedance outside 70 to 110 Ohm at once | 800 ps, compulsory (U 7.1.6.2) | **USB0 972, USB1 867 ps: outside.** USB2 747, USB3 737 ps, with 10 pF in the SoC. With 1 pF at most 393 ps |

Assumed: edges of 300 or 500 ps, 1 to 10 pF in the SoC, 0.5 pF for an open contact of a Type-C connector, ESD parts at their maximum. The lands of connectors and ESD parts are in it. Left out: tolerance of copper, prepreg and etching, body of the connector.
These are figures of h15f with its old ESD arrays and a linear edge only. For h15g the impedance row stands in `docs/fab/electrical/TABLES.md` section 3: calculated with assumed values, not proven.

**Withdrawn 1 Jan:** 781, 752, 742 and 732 ps, at most 264 ps, and 29, 36, 30 and 29 mV. They left the lands out. "19 ps left on USB0" is wrong: the limit is broken by 172 ps on USB0 and 67 ps on USB1, if the SoC has 10 pF.

## Copper of the release board

| | USB0 | USB1 | USB2 | USB3 |
|---|---|---|---|---|
| **h15f** Length P / N, both plug directions, mm (`usb.py`) | 23.08 / 22.88, 23.40 / 23.39 | 15.18 / 15.12, 17.29 / 17.37 | 31.95 / 31.71 | 33.69 / 33.60 |
| **h15f** Difference, at most, mm | 0.20 | 0.09 | 0.24 | 0.09 |
| **h15f** Vias per line | 2 | 2 | 2 | 2 |
| **h15f** Copper without GND on a neighbour layer, P / N, mm, short pieces at pads and vias added up | 1.5 / 1.8 | 2.2 / 1.5 | 0.4 / 0.4 | 0.5 / 0.4 |
| **h15f** Impedance seen from the connector, 1 pF in the SoC, Ohm (target 90). The low end is the protection part and the pins | 63 to 91 | 60 to 91 | 69 to 91 | 73 to 91 |
| **h15f** Sending over the template, mV | 24 | 32 | 27 | 25 |
| **h15f** Receiving, worst and best, mV | 137, 155 | 138, 155 | 136, 154 | 136, 154 |
| **h15f** Time outside 70 to 110 Ohm with 10 pF, ps, lands included | **972** | **867** | 747 | 737 |

- **h15f** Board: MD5 1980e4c392baadc932a66b8b8d022273, SHA-256 2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13
- **h15f** Distance of USB1 to the Wi-Fi feed: 0.374 mm (0.2 mm allowed, and its 0.2 dB are counted in the 3 dB of `sensitivity.md`)

## Type-C behaviour, settled

| Case | Expected | Source |
|---|---|---|
| TYPEC1 to a source, either direction | 5.1k on each CC, board is the sink | `TYPEC1.A5`, `.B5`, RP1, RP2 |
| TYPEC2 with nothing, or with an empty cable | VBUS 0 V, U4 off | U7 ID to Q2 to U4, R44 |
| TYPEC2 with a device, either direction | ID goes low, 5 V on VBUS, 500 mA advertised. U4 gives at least 0.545 A | T p5, p11 |
| Device pulled out | U4 off. How VBUS is discharged is **open**: the sheet of U4 contradicts itself. Resistance measured in BRINGUP 11.4 | TABLES.md section 3 |
| Power fed into TYPEC2 | Reaches +5V1, not +5V | TABLES.md section 3 |

## First board

BRINGUP.md section 8: both ports, both plug directions, `lsusb`. The test at 480 Mbit/s with 10 GB per port, a 2 m and a 0.5 m cable is step 11.22. Its pass: 480M on all four ports, equal checksums, 0 errors in `dmesg`. Its stop: an error with the 0.5 m cable. The eye at a ball of U1 cannot be measured, so the error count stands for the 136 to 138 mV.
