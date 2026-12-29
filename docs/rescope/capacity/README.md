# Routing capacity of the two base layouts, 29 December

Analysis only, no board was changed. Boards: M = the base s11 of 04:51 (n6w plus all power routed, md5 6221cedad4f1f100839ac90bdfcbc23b), D = `base_d13` (fcb5ec99dc54eb1a1ddde51e1770d0a1).
Script: `capacity.py` beside this file; the runs and inputs are in `cap/`. The copper, clearances and keep-outs come from the routers' own input files, so the counts use the same rules as the routers.
Rules: track 0.10 mm, gap 0.09 mm (pitch 0.19 mm), via 0.30/0.15 mm on all layers, 0.20 mm from a via hole to copper of another net. This last rule decides: a track centre stays 0.325 mm from a via centre.

## 1. Answer

**No cut is full. The highest value is 26 % (M) and 17 % (D), against the 85 % asked for.** The boards do not stall because too few tracks fit. They stall because open pins get walled in.
- Best solutions looked at: M `s11a` 20 open, D `n15_s1` 17 open. In 35 of the 37 cases at least one end of the net is closed in: it reaches 0.1 to 14 mm2 of free copper and has almost no legal via place. The exceptions are M `BT_WAKE_AP` and D `SPI1_MISO`: both ends are open, the search had not joined them.
- The other end normally reaches 970 to 2060 mm2.
- With the fan-out locked first (M `s9a`, 28 open) the wall only moves outwards: the SoC ends then reach 1 to 32 mm2 just outside the ball field, again without a via place.
- "Every ball can escape" is true for the balls alone. It leaves out the resistor row between SoC and header, and says nothing about the order in which the lines arrive outside.

## 2. Cuts

Tracks that fit after the fixed copper, all four signal layers (F, In2, In3, B). "Must cross" = nets with separate pieces on both sides. "Used" = crossings in the solutions above.

| Cut | M fit | M must cross | M used | D fit | D must cross | D used |
|---|---|---|---|---|---|---|
| U1 ball field edge | 530 | 54 (10 %) | 51 | 645 | 57 (9 %) | 51 |
| ring 0.5 mm outside U1 | 531 | 67 (13 %) | 53 | 529 | 69 (13 %) | 61 |
| ring 1.0 mm outside U1 | 638 | 67 (11 %) | 59 | 622 | 71 (11 %) | 67 |
| ring 2.0 mm outside U1 | 663 | 69 (10 %) | 72 | 630 | 69 (11 %) | 60 |
| ring 3.0 mm outside U1 | 643 | 67 (10 %) | 68 | 621 | 64 (10 %) | 63 |
| ring 0.6 mm outside UW1 (radio) | 766 | 20 (3 %) | 46 | 638 | 25 (4 %) | 60 |
| ring 2.0 mm outside UW1 (radio) | 665 | 25 (4 %) | 53 | 656 | 28 (4 %) | 68 |
| ring 1.6 mm outside J1 | 542 | 5 (1 %) | 5 | 522 | 6 (1 %) | 10 |
| ring 0.9 mm outside the header | 1227 | 28 (2 %) | 87 | 1222 | 28 (2 %) | 101 |
| ring 0.6 mm outside UD1 (DRAM) | 365 | 0 (0 %) | 18 | 411 | 2 (0 %) | 22 |
| whole board, SoC to header, y = 112.2 | 1003 | 44 (4 %) | 56 | 987 | 37 (4 %) | 60 |
| whole board, SoC to header, y = 113.2 | 1056 | 34 (3 %) | 55 | 912 | 32 (4 %) | 55 |
| whole board, SoC to header, y = 114.1 | 1184 | 30 (3 %) | 48 | 1088 | 29 (3 %) | 44 |
| whole board, connectors to SoC, y = 97.2 | 571 | 12 (2 %) | 23 | 595 | 11 (2 %) | 20 |
| whole board, x = 130 | 366 | 18 (5 %) | 20 | 370 | 28 (8 %) | 40 |
| whole board, x = 140 | 393 | 26 (7 %) | 32 | 273 | 30 (11 %) | 38 |
| whole board, x = 150 | 178 | 34 (19 %) | 29 | 206 | 27 (13 %) | 24 |
| whole board, x = 160 | 256 | 41 (16 %) | 33 | 360 | 19 (5 %) | 24 |
| SoC to radio | 431 | 29 (7 %) | 58 | 417 | 43 (10 %) | 54 |

By side of the SoC (fit / must cross):

| Ring | M N | M E | M S | M W | D N | D E | D S | D W |
|---|---|---|---|---|---|---|---|---|
| 0.5 mm | 62 / 6 | 199 / 15 | 179 / 22 | 91 / 24 | 47 / 6 | 119 / 13 | 181 / 19 | 182 / 31 |
| 1.0 mm | 116 / 5 | 225 / 16 | 183 / 22 | 114 / 24 | 88 / 5 | 126 / 14 | 188 / 19 | 220 / 33 |
| 2.0 mm | 88 / 6 | 252 / 27 | 208 / 10 | 115 / 26 | 61 / 3 | 146 / 17 | 209 / 15 | 214 / 34 |
| 3.0 mm | 76 / 6 | 306 / 25 | 114 / 9 | 147 / 27 | 83 / 2 | 171 / 18 | 110 / 14 | 257 / 30 |

Vias as blockage on all layers: the 307 signal vias of the M solution take the ring at 0.5 mm from 531 to 433 tracks, all solved nets take it to 342. D: 529, 489, 350.
Counts are upper estimates: a short free piece counts as one track, and a side gets a net by the straight line to its nearest target.

**Max-flow** (separate paths from the U1 balls to a ring 4 mm outside, a via takes one place on all layers, but does not push its neighbours away):

| Layers open | M, of 63 balls | D, of 61 balls |
|---|---|---|
| F and B | 22 | 29 |
| F, B and one inner layer | 56 to 58 | 49 to 50 |
| F, B, In2, In3 (today) | 59 | 56 |
| the same and In4 | 60 | not calculated (In4 of D is the power plane) |

- One inner layer is necessary, the second adds 1 to 7 balls, a third adds 1. The rest are balls whose narrow exits miss the 0.217 mm raster of this model, so they are no proof of a closed ball. They are D HSDA, HHPD, HCEC, PMU_SCK, WL_SDIO_D0 and M HHPD, HCEC, PMU_SCK, UART0_RX. D's own fan-out also leaves HHPD and PMU_SCK closed in run g4: the corner G18/C18 is D's one real local bottleneck.

## 3. Inner layers

Areas in mm2. "Needed" = within 0.4 mm of a DDR, HDMI, USB or RF line on the neighbouring layer. "More tracks" = extra tracks at the ring 1 mm outside U1 / at the cuts x = 130, 140, 150, 160.

| Layer | What stands on it | Needed as reference | Not needed | More tracks |
|---|---|---|---|---|
| M In1 | +3V3 668, 5 V and VBUS 291, DRAM 272, CPU/SYS 59, GND 51 | 179 | +3V3 668 by reference; see DC below | 114 / 75, 23, 7, 51 if +3V3 goes |
| M In2 | GND 1645 (open to signals at 2.5 times the cost) | 184 | 1476 | already counted in section 2 |
| M In3 | signals 43, 5 V lanes 20, 1.8 V 7, 3.3 V 5 | none | already the main signal layer | no power on In2/In3: 14 |
| M In4 | GND 1645, closed to signals | 258 (DDR on B) | 1412 | 134 / 118, 116, 30, 98 |
| D In1 | GND 1646, VBUS 29, closed to signals | 273 (DDR on F) | 1402 | 103 / 107, 80, 32, 105 |
| D In2 | +3V3 72, signals 47, VBUS and 5 V 11 | none | already the main signal layer | no power on In2/In3: 1 (58 on the south side at 2 mm: 43) |
| D In3 | GND 1670 (open at 2.5 times the cost) | 215 | 1475 | already counted in section 2 |
| D In4 | +3V3 610, DRAM 300, 5 V 243, CPU/SYS 163, GND 25 | 177 | +3V3 606 by reference; see DC below | 46 / 24, 26, 24, 23 beside the pours |

DC: what the pours have left (agents' notes, not calculated again here).
- D: VDD_CPU 0.9 mV, AVCC 0.5 to 1.1 mV, U8 input 7.8 mV. None of these may shrink. Only the +3V3 pour on In2 has room: radio supply 32 mV left after it, 43 mV short before it, so about 40 % of its gain is spare.
- M: the +5V path has 41 mV left (p6), CPU and SYS were solved with their full pours. A smaller +3V3 or ACC_5V pour needs a new DC run first.
- The 5 V lanes on In2/In3 cost 0 to 5 tracks at the rings, so moving them gains nothing that matters.

## 4. Why the search stalls

1. **The negotiation never settles on the full board.** M's full runs stopped after 10 to 29 rounds with 58 to 117 nets still sharing copper (s4a: 12 rounds, 89 nets). A round takes 30 to 60 s. The short fan-out runs settle in 50 to 100 rounds. What is reported as "18 to 25 open" is what the repair step saves from an unfinished negotiation.
2. **The 0.04 mm grid wastes room.** A pitch of 0.193 mm becomes 0.20, and 0.328 mm beside a via becomes 0.36.
   A grid of 0.065 mm (a tenth of the ball pitch) laid on the ball rows gives 0.195 and exactly 0.325 mm with 2.6 times fewer cells.
3. **Two fan-out vias at the ball pitch form a wall on every layer**: 0.65 mm = 2 x 0.325 mm leaves no room for a 0.10 mm track with any margin, and 0.01 mm for one of 0.09 mm.
4. **The lines cross.** M has 124 and D 111 straight-line crossings among the nets from SoC to header, and the solved nets use 4.5 (M) and 3.4 (D) vias each. Every via takes 0.33 mm2 from all four layers.

Router trials on copies, one seed each, cold start. A difference of 2 to 3 nets is noise. No board, no DRC:

| Trial (M base s11) | Negotiation | Open nets |
|---|---|---|
| grid 0.04 mm as today | 354 s, 18 rounds | 32 |
| grid 0.05 mm on the ball rows | 330 s, 20 rounds | 26 |
| grid 0.05 mm, without ten pull resistors in the row y 112 to 113.7 | 338 s, 23 rounds | 24 |
| grid 0.065 mm on the ball rows | 661 s, 45 rounds | 26, two of them pads the grid cannot reach |
| grid 0.065 mm, In4 also open (2.5 times the cost) | 340 s, 22 rounds | 28, two of them pads the grid cannot reach; 174 mm of track on In4 |

The run with 45 rounds went from 78 to about 61 nets in conflict and stayed there from round 25 on. **More time alone is therefore not shown to solve it.**

## 5. Levers, best first

"Tracks" = gain at the ring 1 mm outside U1 (M 638, D 622 today). Since no cut is tight, a gain in tracks alone closes no net. The last column says what it does to the walled-in pins.

| # | Lever | Tracks | Cost and risk | Effect on the open nets |
|---|---|---|---|---|
| 1 | Fan-out with more pins and with an order: add the resistor row and the radio pads to the 66 to 73 balls, choose exit side and layer by the target, run out to about 3 mm (the lines now end walled in 0 to 2 mm outside the field) | 0 | router work only, no electrical risk | aims at the cause of 35 of 37 open nets; not tried |
| 2 | Move or drop the pull resistors between SoC and header on M: RW1 to RW5 (SDIO), R5, R6, R32, RW21, R15 | not measured | RW1 to RW5: the mainline device tree already switches on the SoC pull-ups on PG0 to PG5; check their value against the AP6212 data sheet before dropping them. R15 and RW21 hold the radio off at power-up and R32 is a pull-down: only move these, for example to the radio | 8 of the 23 open nets in s10a and 4 of the 20 in s11a are walled in at this row (those 4 at their ball too). Trial 24 instead of 26 open: within the noise |
| 3 | Router grid 0.05 or 0.065 mm laid on the ball rows | up to 3 % per lane, 10 % beside vias | none for the board; at 0.065 mm two pads need a hand lead | 26 instead of 32 open at equal time, one seed |
| 4 | Nets that are optional (section 6) | 9 to 12 nets fewer | functions lost, see there | takes away 3 open nets on M, 2 on D |
| 5 | 0.09 mm tracks for low-speed nets round the SoC | M +40, D +35 | the project already allows 0.09 mm there, and it is JLC's minimum; lower yield margin. Between two vias at the ball pitch the play is only 0.01 mm | opens a lane between two vias, on the 0.0325 mm grid only; not tried to the end |
| 6 | Low-speed lines on the second ground layer (M In4, D In1), outside 0.4 mm of DDR, HDMI, USB and RF lines | M +134, D +103 | cuts the second solid ground plane: return paths, plane checks and heat have to be run again; keep whole under DDR, radio and the converters | max-flow: 1 ball more. Trial: 28 open, no gain, at half the time of the run it is compared with |
| 7 | Fewer vias: one layer for each group, F and B only for short ends | 98 tracks are lost to signal vias at the 0.5 mm ring (M) | router setting | 4.5 vias a net on M, 3.4 on D |
| 8 | Swap the nine plain GPIO pins of the header | 0 | schematic, device tree, README | crossings M 124 to 108, D 111 to 88; D's three pin trials gave 21, 17, 17 open against 19: no clear gain |
| 9 | Rails off In2/In3, narrower 5 V lanes | M +14, D +1 | DC margins of D are 0.9 mV and less | none expected |

## 6. Optional nets

The routers still have to join 88 (M) and 98 (D) signal nets. M's notes speak of 119; I did not trace the difference. Not needed by a definition-of-done item, a header function or a boot path:

| Nets | Used for | What it costs to drop them |
|---|---|---|
| `FPC_GPIO_PC15`, `FPC_GPIO_PC16`, `PH10_IR_RX`, `LRADC` | extra signals on J1 (pins 14 to 17) | J1 keeps USB3, power and PWRON. README, device tree (IR) and the interface list R3.01 change. Owner should agree, the brief asks for a working FPC |
| `AP_WAKE_BT`, `BT_WAKE_AP`, `WL_WAKE_AP` | sleep signals of the radio | device tree uses all three; more power in standby; check that the drivers work without them |
| `HDMI_CEC`, `HCEC` | remote control over HDMI | HDMI picture and sound do not need it; device tree and kernel option |
| `SDC0_DET_N` | card detection | the driver can poll |
| `STATUS_LED`, `Net-(D2-A)` | green LED | README, bring-up steps |

- Keep: `PMU_IRQ_N`, the UART0 console, FEL, reset, PWRON, SDIO, `BT_UART_CTS_N`/`RTS_N` (flow control), and the SPI flash (a boot path in the README; the brief does not ask for it, 4 nets and U61 if the owner gives it up).
- `GPIO_PI0` to `PI4`, `PI15`, `PI16`, `PC12` and `PH4` are the plain I/O pins of the header. Six of them are open on M s11a. A Pi header has a signal at these places, so leaving any out is an owner decision.

## 7. Is the placement routable at all?

- **Nothing here proves that it is not.** Every necessary condition I could test holds: all cuts under 26 %, max-flow at least 59 of 63 and 56 of 61 balls on a raster that is too coarse for the rest.
- A fractional routing (nets may split, vias take 0.156 mm2 on each layer) fits: the fullest 2 mm cell reaches 89 % on M and 51 % on D. With 1 mm cells it is 88 % and 103 %. The 103 % is one cell on B beside the PMIC U2 of D, at (133.5, 101.5), and is within the error of the cell model.
- It is no proof that a complete routing exists either. The order of the lines and the via walls are not in these models, and no run has closed everything.
- So the evidence speaks for changing the search and the row of resistors before the placement.
