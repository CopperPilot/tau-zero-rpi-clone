# USB0 to USB3: copper and receive margin

**DRAFT, NOT SIGNED.** Author: a85. Lines marked **h13** are filled on the final commit. Calculated, not measured. U = USB 2.0 specification, T = TUSB320 sheet, G = H616 design guide.

## The four ports, settled

| Port | Where | Protection | Role |
|---|---|---|---|
| USB0 | TYPEC1 | PESD5V0R1BSF (C461221) on each line, at most 0.15 pF | Device: power input, FEL recovery |
| USB1 | TYPEC2 | PESD5V0R1BSF (C461221) on each line, at most 0.15 pF; TPD1E05U06 on VBUS | Host, VBUS through U4 |
| USB2 | J1 pins 5, 6 | at most 0.8 pF | Host over the flat cable |
| USB3 | J1 pins 3, 4 | at most 0.8 pF | Host over the flat cable |

Both rows of contacts of each Type-C connector are tied together, so either plug direction uses the same pair and one short stub. The cable and board behind J1 are not part of the calculation.

## Receive margin: under the recommended value

At the ball of U1, starting from the least eye that the compulsory template 4 allows at the connector (150 mV). Board h7, cores set to 0.3 mm (TABLES.md section 9).

| | Limit | Worst case | Best case |
|---|---|---|---|
| All four ports | 150 mV, template 6, **a recommendation** (U 7.1.2.2) | **136 to 138 mV, 12 to 14 mV short** | 154 to 156 mV |

- **This is a shortfall and stays one.** It is not waived by this file.
- **What turns it:** the capacitance of the SoC pins, not published, swept from 1 to 10 pF. 10 pF gives the worst case.
- The squelch of a receiver lifts at 100 to 150 mV. In the worst case the signal is inside that band, so a receiver may drop it and still follow the standard.
- It needs a weak signal at the connector and a large pin capacitance at the same time. A device with a normal level has more.
- The compulsory template applies at the connector and is not touched by our copper.

## The other results, board h7

| Check | Limit | Worst case in the sweep |
|---|---|---|
| Sending, over template 1 at the connector | 0 mV, compulsory | USB0 29, USB1 35, USB2 30, USB3 29 mV |
| Impedance outside 70 to 110 Ohm at once | 800 ps, compulsory (U 7.1.6.2) | USB0 771, USB1 752, USB2 742, USB3 732 ps, with 10 pF in the SoC. With 1 pF at most 254 ps |

Assumed: edges of 300 or 500 ps, 1 to 10 pF in the SoC. USB0 has only 29 ps left at 10 pF.
These are figures of board h7, with a linear edge only. For h15g the impedance row stands in `docs/fab/electrical/TABLES.md` section 3: calculated with assumed values, not proven.

## To fill in from the final copper

| | USB0 | USB1 | USB2 | USB3 |
|---|---|---|---|---|
| **h13** Length P / N, difference, mm | | | | |
| **h13** Vias per line | | | | |
| **h13** Copper not over GND, mm | | | | |
| **h13** Impedance of the pair, Ohm (target 90) | | | | |
| **h13** Sending over the template, mV | | | | |
| **h13** Receiving, worst and best, mV | | | | |
| **h13** Time outside 70 to 110 Ohm, ps | | | | |

- **h13** Board, MD5 and SHA-256: ____________
- **h13** Distance of USB1 to the Wi-Fi feed (0.2 mm allowed, with the 3 dB of `sensitivity.md` still counted): ____________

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
