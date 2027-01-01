# Risk register: accepted limits, owner decisions, open points

**DRAFT, NOT SIGNED.** Author: the author of the electrical tables. The board to be ordered is h15f. Lines marked **h13** are still to be filled for it.

State of 30 Dec 2026, branch `fab/evidence` 71a6249. Details: [WAIVERS.md](../../docs/WAIVERS.md) for the accepted limits, [BRIEF.md](../../docs/BRIEF.md) for the words of the owner, `docs/rescope/FINDINGS.md` for every finding of a release run. "11.x" is a step of [BRINGUP.md](../../firmware/BRINGUP.md).

## The risks that can cost a board or the promise of a function

| Risk | State | Seen first in |
|---|---|---|
| U2 comes up with a voltage or an order that harms U1 or the memory | Accepted by the owner, 28 Dec | 11.2, before anything else, one board only |
| Voltage spikes over 6 V at U8 | Waivers 19, 20. On h12 only 0.06 V are left at worst, and the simple model does not prove even that | 11.1, before U8 is loaded |
| Memory errors: the drive of U1 is not published | Accepted by the owner, not proven; the margins must be over 0 on the release board. DDR geometry: normal rules | Section 5, 11.14 |
| A display feeds AVCC while the board is off | Moved to R9, 30 Dec | 11.19 |
| U1 leaves reset before its memory supply has its final value | Accepted by the owner, not proven | 11.26 |
| U1 or the memory gets too hot at full load | Accepted: it slows down, a heatsink is advised | 11.7 |
| Overload or a short at J1 or the header resets the board; the SD card can lose data | Accepted, 28 Dec | 11.11 |
| Weak Wi-Fi: antenna match, noise of HDMI and U2 | Match moved to R9; noise open | 11.9, 11.27 |
| Header and radio module touch | Accepted by the owner, not proven; condition of the order | 11.28, before power |

## Accepted limits: all 25 rows of WAIVERS.md

Row 7 was withdrawn. "None" means that WAIVERS.md expects none.

| Row | Limit now | Risk at bring-up | Check |
|---|---|---|---|
| 1 | DDR command spread 10.0 mm, 44 ps to the clock stay | These lines are not trained | 11.14 |
| 2 | DDR tracks may run over +1V35 instead of GND | More noise when many lines switch | 11.14 |
| 3 | Radio sleep clock: 30 pF, duty and swing, no length limit | Noise on a long track moves an edge | 11.21 |
| 4 | DQ7 to its strobe 22 ps | None | 11.14 |
| 5 | Audio reference tracks 7.62 mm, at least 0.25 mm wide | Audio noise; no audio output is wired | none |
| 6 | Vias of the ID bus 0.30/0.15 mm | None | none |
| 8 | No spread limit for the SD lines, 120 ps to the clock | None by itself. Start at 25 MHz | section 4 |
| 9 | At most 2 vias on a USB line | None | 11.22 |
| 10 | +5V may fall to 4.634 V with 2.9 W of accessories | **No hardware enforces the budget.** Above it the board resets | 11.11 |
| 11 | Feedback track of U8 1.65 mm | Pick-up of switching noise | 11.1 |
| 12 | 3.4 V on DDC and HPD at U1 | No HDMI detection, or damaged pins | 11.25 |
| 13, 14, 15, 22, 23, 24 | Tracks at the current limit pins of U4, U5, U9 1.40 mm | None | 11.11 |
| 16, 17, 18 | Ground tracks of U4, U9 1.55 mm, of U5 1.95 mm | A little more inductance | section 8, 11.11 |
| 19, 20 | Capacitors of U8 2.00 mm away | **Spikes that can damage U8** | 11.1 |
| 21 | 3.40 V on CEC at U1 | Damaged CEC pin, or no remote control. The picture does not need it | 11.25 |

## Decisions of the owner

| Day | Decision | What it can cost |
|---|---|---|
| 28 Dec | Eight part distances (rows 13 to 20) | See rows 19, 20 |
| 28 Dec | No Pi Zero case fit; own pin order on J1; no supply through the header | A wrong cable or an Orange Pi adapter puts 5 V on the wrong pin. Marked on the board and in README |
| 28 Dec | Slowing down when hot is fine | Less speed; a shutdown in warm air |
| 28 Dec | Ten rows are measured on the first board | One board, for the voltages of U2. Crystal 3 ppm short, channel 13 perhaps off |
| 29 Dec | Dip of the USB supply by at most 2.8 V for 30 us behind an adapter | HDMI picture drops out, a device restarts |
| 29 Dec | No two USB devices of 0.5 A on J1; no overload report to Linux | Devices drop out, Linux gives no reason |
| 29 Dec | VCC_IO with VCC_PLL, efficiency, restart after undervoltage: first board | One board |
| 29 Dec | Automatic start: first board | A touch of TP13 at each plug-in |
| 30 Dec | DDR3L start and AVCC off: first board | One board |
| 30 Dec | 1.0 mm board, with three conditions | Bends more easily. README says how to hold it |
| 30 Dec, second set | Q1 to Q8, Q11, Q14 to the first board; Q9a, Q9b permanent known limits | The first boards |
| 30 Dec, second set | Q12, memory timing without a proof | The whole first batch |

## Open points

**Accepted by the owner, not proven** (30 Dec, second set, points A and B; none of them is a pass):

| Point | Risk | Step |
|---|---|---|
| Rise of +3V3 at the radio | Radio does not start reliably | 11.20 |
| Jitter of the 32 kHz clock | Bluetooth sleep fails | 11.21 |
| USB at 480 Mbit/s: 136 to 138 mV against 150 mV recommended | Errors with long cables | 11.22 |
| HDMI: the driver of U1 is not published | 1080p60 not promised | 11.25 |
| Load step on AVCC: 0.074 A held, 0.1 A in the guide for all 1.8 V pins together | Noise on the analog supply | 11.31 |
| Copper and parts near the radio module, no published keep-out | Short range | 11.27 |
| Reset against the memory supply | U1 does not start, or ages | 11.26 |
| Header to radio module, 0.14 mm as drawn. Leaning towards the module about 0.01 mm at nominal sizes, contact in the worst case. JLCPCB's confirmation is a condition of the order | Header has to be eased | 11.28 |
| Input of U6 when a live cable with less than about 0.09 ohm in its loop is plugged in: falls faster than 10 V/us, no part on an existing land cures it. README says how to plug in | U6 damaged | 11.30 |
| Ball lands of UD1, 0.350 mm | Memory errors | section 5 |

**Accepted by the owner, not proven, point D:** the memory timing. It could cost the whole first batch. Condition: margins over 0 on the release board at the settings fixed in TABLES.md section 9. Test: BRINGUP section 5 on two boards, cold and warm.

**Accepted by the owner as permanent known limits, point C, in README:** the steps oscillator and radio-restart.

**Accepted by the owner, not proven, 1 Jan 2027** (points A to G, table "Set of 1 Jan 2027" in TABLES.md section 8): supply steps of four rails, hold time of SD card and radio, GND beside SD D0, D1 and SDIO D2, GND vias beside the memory lines, memory output of 50 and 55 Ohm, TF1, parts near the board edge, 720p60, TYPEC2's supply pin. A bad result could cost the whole first batch. `tools/rescope/owner_bounds.py` holds the final board to the figures of the letter.

**Question to the owner, open:** the dip of +5V1 in row 6 of TABLES.md section 8, calculated 31.2 us, accepted were 30 us.

**Accepted by the coordinator on 30 and 31 Dec, in force since 1 Jan 2027 in [WAIVERS.md](../../docs/WAIVERS.md) with the figures of `h15f` (md5 1980e4c3):** the DDR rows B1, B2, B4 to B8, B19 and B20 (27 to 29, 31 to 37), SD clock (B22, 39), CS19 and CS13 (B28, B29: 40, 41), space round DDR_VREF (42 to 47), USB3 ground (B15, 49), C54 (B32, 50), CS8 (B33, 51), HDMI clock at its vias (B34, 52). B21 is withdrawn, B23 fell away: the SDIO clock of `h15f` passes its check. Each row names its support in WAIVERS.md: working boards, a guide or standard, or a calculation. None is proven on ours.

**Refused, so the limit stays:** B9, B10, B12, B13, B14, B17b, B17c, B25, B26.

**Stay red:** the points above, listed by name in [CHECKLIST.md](../../docs/rescope/CHECKLIST.md#red-accepted-by-the-owner), and the 12 steps moved to R9 ([power-sequence.md](power-sequence.md)). A move to R9 turns no gate green.

**Engineering choice of the coordinator, accepted by the owner, not proven (30 Dec, second set, point A, Q14). No rule limit exists:** the ball lands of UD1 stay at 0.350 mm. That is 30 % under the 0.50 mm ball; IPC-7352's least is 25 %, 0.375 mm (second hand). Samsung gives no land. The nearest board that works has 0.356 mm, so it does not cover ours. Risk: weaker joints under the memory, seen as memory errors, BRINGUP section 5 (`rea/reviews/02.03/findings.md`).

**Known disagreements in the specification (01.03)**

| Subject | Holds | Still found in old text |
|---|---|---|
| Copper | Six layers, JLC06101H-1080B, 1.0 mm | Ten layers in `docs/compact-radio/` and in the package in `fab/`. **Do not order from that package**, it is made again on the final commit |
| Chip | H616. H618 boards support, they prove nothing | - |
| Memory | 512 MB DDR3L, one chip | - |
| Radio | AP6212, Wi-Fi 2.4 GHz only, and Bluetooth | CYW43438 on page 2 of the schematic, being corrected |
| J1 | Own pin order | "Orange Pi" only as a warning |

## To fill in

- Board: fab/release d4f81c73 (1 Jan 2027), MD5 1980e4c392baadc932a66b8b8d022273, SHA-256 2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13.
- **h13** Measured value of each row of WAIVERS.md on this board, inside or not: ____________
- **h13** Extra spike at U8, input and output, and the room left (rows 19, 20): ____________
- **h13** Draft rows accepted since, by whom, with the measured value: ____________
- **h13** Answers of the owner to the open questions, with the day: ____________
- **h13** Every finding left in the release run that no row above covers: ____________

## What this does not show

- How likely a risk is. No board of this design exists.
- Supply, price and assembly risks: `sourcing.md`, `assembly.md`, `fabrication.md`.
- That the list is complete. It holds what the checks and the readings of the data sheets found.
