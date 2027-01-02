# Start-up and faults of the 5 V tree (checklist R4.04)
Board md5 `1980e4c3`.

**Suspended 2 Jan: U6 is being recalculated with its real behaviour.** The model below treats it as a plain current limit; U6 also switches off above twice its limit. WAIVERS.md row 38 does not count until then, and every figure here that has U6 at its limit, or a short on J1, is open.

**Result: calculated, nothing is measured.** A simulation with simple models covers +5V, U8, U9 and the plug current. The rest is read from data sheets.
Normal start and full load are inside the limits **if the assumed numbers below hold**, so no row is a plain PASS. **A short on J1 or the 40-pin header can take the whole board down when it is busy.** The copper of the final layout (h15f) is in the calculation, see below. What only a board can show moved to R9 (owner, 29 Dec).

## What the simulation is

`python3 tools/rescope/startup_sim.py` runs ngspice (the library that KiCad installs). No maker's model is used: every part is a source with the numbers of its data sheet, listed with
pages in `PARTS` of that file. It covers milliseconds. It shows no ringing, no control loop stability, no heating of a switch, and nothing inside the SoC.

Assumed, not sourced: converter efficiency (90 % for U8 and U3, 80 % for the board), when the PMIC starts its rails, 2.6 A as the most that U8 delivers at 4.3 V in,
and constant-power loads. The PMIC also charges the core rails, 136 uF nominal since C54 is 47 uF and CS5, CS7 and CS22 are 2.2 uF. Calculated again with it on 30 Dec: no figure below changes. That is up to 0.03 A at the plug if they rise in 1 ms.
The rise time is not published. In 0.05 ms the start after 6 ms would take about 0.33 A and +5V would dip by 0.03 V, 0.006 V of it from the larger C54. At full load it gives 4.665 V on +5V, the separate DC budget (`load_floors.py`) 4.659 V.

## Copper of the final layout

Direct current at 85 C, from the copper of h15f (`start_copper.py`, `start_pairs.py`):

| Path | h15f | In the model |
|---|---|---|
| TYPEC1 to U6, and back in GND | 4.4 to 5.8 mOhm, and 25 mOhm assumed for the contacts: at most 31 | 36 mOhm, kept. 45 and 60 mOhm change the lowest +5V by under 0.01 V, because U6 is at its current limit then |
| U6 to U8 on +5V | 35.3 mOhm | 0 in the one-point model, 35.3 in the two-point model |
| CP26 to U8 / U3 to U8 | 8.7 / 8.2 mOhm | 0 / 0 in the one-point model, 8.7 / 0 in the two-point model |

- **One-point model:** all of +5V is one voltage. Its lowest value is 4.00 V, 0.06 V over the 3.94 V that U8 needs. **This is the figure that counts, here, in TABLES.md 2f and in WAIVERS.md row 38.**
- **Two-point model:** U6 and U2 sit on one point, U8, U3 and CP26 on the other, with 35.3 mOhm between them and the ceramics split in half. The voltage is read at U8. Its lowest value is 4.055 V, so 0.115 V are left. It is nearer to the board, but the split of the capacitors is ours. So we keep the lower figure and do not claim the 0.115 V.
- With 0.1 mOhm between the points it gives 4.005 V, as the one-point model does.
- **At 70 % efficiency, outside the sweep, the same 3840 corners:** all come up in both models. One-point: 3.90 V, under 3.94 V in 7 corners, and in one of them U8 stops for a moment after 93 %. Two-point: 4.13 V, U8 never stops after 93 %. Up to seven starts of U8 in both. More than six on the first board stay a finding (BRINGUP 11.18): they point to a low efficiency.
- The two-point model gives more at 70 % (4.13 V) than at 75 % (4.055 V). The lowest value depends on when U8 happens to start again, so a single figure of this sweep is not exact to 0.1 V. One more reason to keep the lower one and to measure.
- In steady load U8 sees less than the one-point model says: 4.62 V at the planned full load, not 4.665 V. Two limits move with it: the short on J1 at 5.1 V (below), and the 150 uF at TYPEC2 that is not fitted (TABLES.md 2c).

The table below is the one-point model unless it says otherwise.

## Results

| Case | +5V | Plug | Verdict |
|---|---|---|---|
| Start, nominal | up in 8.7 ms, then dips to 4.72 V while U8 and U3 charge their outputs | 0.14 A while +5V rises, then at the limit of U6 for 0.1 ms | inside, if 1, 2 |
| Start, fastest ramp, 5.355 V, capacitors +20 % | up in 4.9 ms, dips to 5.05 V | 0.32 A, then at the limit for 0.1 ms | inside, if 1, 2 |
| Start, slowest ramp | up in 25.9 ms, dips to 4.72 V | 0.05 A, then at the limit for 0.1 ms | inside, if 1, 2 |
| **Start, 3840 corners of the assumed numbers**, 4.845 V, lowest limit of U6: efficiency 75 % (95 % gives more), first PMIC rail after 0 to 64 ms with steps of 0.05 ms up to 1 ms and 0.02 ms from 0.3 to 0.6 ms, U8 1.7 to 4 A, load idle or half the peak, capacitors nominal or low, U8 at its highest and lowest thresholds and with a small hysteresis | from the moment +5V has passed 93 % of the plug voltage: lowest **4.00 V** with low capacitors, 4.21 V with nominal ones. U8 needs at most 3.94 V to stay on, U3 3.69 V, U10 3.3 V, the PMIC 3.0 V. **Every corner comes up**, +5V1 ends at 5.04 V | at the limit of U6 for a moment | **inside, without 1, 2, 3. 0.06 V are left, in a calculated model** ([WAIVERS.md](../../WAIVERS.md) row 38). Not at 70 % efficiency: 3.90 V, every corner still comes up (TABLES.md 2f) |
| **U8 on the ramp, before 93 %** | U8 starts already at 3.83 to 4.32 V on +5V. Charging +5V1 pulls +5V down, in the worst corners to 3.41 V; U8 then stops and starts again at its start voltage: **up to six starts in all**, in most corners two. +5V1 always reaches 5.04 V | up to the limit of U6 | allowed: TYPEC2 and HDMI are still off, U4 and U5 wait for +3V3. An accessory on J1 or the header sees its 5 V come up as often. [TABLES.md](TABLES.md) 2f, BRINGUP 11.18 |
| Start with a 100 uF, 0.52 A accessory on J1 | dips to 4.65 V, ends at 4.88 V. ACC_5V ends at 5.01 V | same as nominal | inside, if 1, 2 |
| Planned full load (5.77 W, TABLES 1c), 4.845 V at the plug, lowest limit of U6 | dips to 4.61 V, ends at 4.665 V | 2.25 A, under the 2.299 A limit | inside by 0.05 A, if 1. **It holds down to 77 % for the board as a whole; at 76 % U6 limits** |
| Each rail at its own maximum at once (8.85 W at +5V, TABLES 1c), the same plug and limit | +5V falls to 2.6 V | over 2.299 A | **U6 limits and the board restarts.** Not expected; measured in BRINGUP 11.11 |
| Device attached to TYPEC2 at 60 % / 100 % of the peak, 4.845 V | dips to 4.70 / 4.64 V. +5V1 stays over 5.0 V | under the limit | inside, if 1 |
| Short on J1, board idle | dips to 4.65 V. +5V1 is back over 4.75 V after 0.07 ms | at the limit for a moment | inside, if 1, 3 |
| Short on J1, board busy | **falls to about 3.4 V. U8 stops, TYPEC2 and HDMI lose their 5 V. +3V3 leaves regulation** | at the limit | **FAIL**, see below |
| Cable pulled, board idle / at its peak | under 3.47 V after **0.33 ms** / 0.06 ms, the lower of two models (TABLES.md 2f) | | no time to save anything |

Conditions, each an assumption: **1** the converter efficiencies above, **2** the time at which the PMIC loads +5V, **3** 2.6 A from U8 and a response of U9 within 5 us (TI, typical).

A device plugged in **behind an adapter that is already powered** pulls +5V1 down by 1.7 to 2.8 V for some 10 us: [TABLES.md](TABLES.md), section 2c.

The first 1 ms is left out of the plug current: there C5 and C58 alone (10.1 uF, before U6) charge from an ideal source.
C59 (10 uF at the output of U6) and C40 with 22 uF, both of 30 Dec, are counted: 152 uF nominal on +5V without CP26. C59 and C40 together add up to 0.03 A during the ramp and change no voltage above by more than 0.01 V. CP26 is 100 uF with at most 70 mOhm since 30 Dec ([CHANGES.md](CHANGES.md)); what that changes is there and in TABLES.md 2f.

**Short on J1 or the header.** U9 holds the short at 0.55 to 0.99 A, but U8 must refill +5V1 and feed the short at the same time, and that adds to the load on U6. In the simulation the
board survives while it takes less than:

| Source, limits | Board current before the short |
|---|---|
| 5.1 V, nominal limits | **with the copper of h15f survives at 60 % of the peak load (1.4 A), falls at 70 % (1.55 A).** One-point model: survives at 70 %, falls at 80 % (1.75 A) |
| 4.845 V, lowest limit of U6 and highest of U9 | survives at 30 % (0.8 A), falls at 40 % (1.0 A), in both models |

The limits protect the parts. They do not keep the board running. An accessory with a hard short can therefore reset a busy board, with the risk of a damaged SD card file system. This is inherent
in one 3 A input feeding everything, and a lower U9 limit would cut the 0.52 A accessory budget. **Accepted by the coordinator on 28 Dec**, because no part is overloaded. It is stated in README and BRINGUP.md.

## From the data sheets

| Fault | What the sheets say | Result |
|---|---|---|
| Short on +5V | U6 limits the current, heats up, switches off, and tries again 110 ms after it has cooled (TI TPS259470, SLVSFC9C May 2026, p11, p33, p36) | Repeats until the short is gone. Source sees at most 2.96 A |
| Short that stays on J1, DP40, TYPEC2 or HDMI | U9, U4, U5 limit after 5 us (TI TPS22950 p6). If they get hot they switch off and on again (p13) | Recovers by itself. Heat of the part and of the copper around it is not calculated |
| Short on +3V3, also at J1.9, DP40.1 or .17, which have no switch | U3 is C5187495, SY8089AAC. That is the SY8089, not the SY8089A (SY8089AAAC, p1). After soft start, when the output is under 40 %, it turns both switches off until IN or EN is recycled (p7; p4 "Short Circuit Protection Latch Off"). EN comes from VCC_IO, which stays on | **Stays off until the cable is pulled**, SW1 does not help. Wi-Fi, SD card, flash, VCC_PG and the TYPEC2 control have no supply until then. From the sheet, not tested. U3 stays the SY8089: decided 29 Dec |
| Short or overload on a PMIC rail | AXP313A switches off on undervoltage of an output (register 1DH, on by default) | **Expected: needs the cable pulled.** How it restarts is not published |
| PMIC too hot | Shutdown is off by default (register 1AH bit 1) | No protection until firmware sets it |
| Output of U8 held low | U8 has no published hiccup time at our settings. Its peak current limit is 4 to 5.75 A in boost (TI TPS63802 p6) | The model limits it to 2.6 A at the output, an estimate |

## What is missing for R4.04 before the order
| Missing | Can a calculation close it? |
|---|---|
| Start does not depend on assumed numbers | **Done 30 Dec**: 3840 corners, table above |
| Full load at 4.845 V: 77 % efficiency for PMIC and U3 together | No. X-Powers publishes no efficiency. SY8089 gives typical values only. **Moved to R9 by the owner, 29 Dec:** [BRINGUP.md 11.11](../../../firmware/BRINGUP.md#1111-input-current-5v-heat-of-u2-and-u8), at least 77 % for both and input current under 2.29 A |
| Copper of the final layout in the model | **Done 1 Jan 2027 for h15f**, section above |
| How the PMIC restarts after an undervoltage or a slow plug | No, not published. **Moved to R9 by the owner, 29 Dec:** [BRINGUP.md 11.13](../../../firmware/BRINGUP.md#1113-restart-after-a-short-loss-of-power), 60 of 60 starts after a short loss of power, each with an answer of the U-Boot console |
| Short on J1 | Decided 29 Dec: the board may reset (TABLES.md section 8 row 14) |

So no calculation is left before the order, as long as the board stays h15f. The owner accepts that a bad result of the second or fourth line could cost one board.

## Open

| What | How it closes |
|---|---|
| Order and delay of the AXP313A rails, and U2.4 (DCDC3) at first power | Not published, so nothing before the order can close it. Measure all rails at first power, [DCDC3.md](DCDC3.md) |
| +5V, +5V1 and the plug current at start, with and without 100 uF on J1 | Oscilloscope on the first board. The efficiency of the AXP313A is not published |
| Short on J1 at idle and at full load, with the SD card mounted | Test on the first board |
| Restart after an undervoltage, slow or dirty plug contact | BRINGUP.md 11.13. No published timing for the AXP313A |
| Supplies that need longer than our ramp or cut off at a short overload of 0.1 ms | Try several USB-C supplies |

## Outputs for h15f

Board SHA-256 `2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13`. Again from a checkout: `tools/rescope/release_figures.sh NEW_DIR start`, about half an hour. It runs only with the rea-hardware that `tools/release.py` pins. Each output starts with the tool commit, the rea-hardware commit, the board md5 and the command, and ends with its exit code.

| Output | Script | What |
|---|---|---|
| start_copper, start_pairs | `start_copper.py`, `start_pairs.py` | resistances |
| start_cases | `start_cases.py` | all cases, both models |
| start_limits | `start_limits.py` | short on J1 and 180 uF at TYPEC2 against the load, both models |
| start_path, start_path_70 | `start_path.py`, 36, 45, 60 mOhm | one-point model at 75 and 70 % |
| start_two, start_two_1, start_two_70 | `start_two.py`, 35.3 mOhm; 0.1 mOhm for comparison | two-point model at 75 and 70 % |
