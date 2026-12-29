# DDR3L timing at 648 MHz and the byte spread

**Decision, 28 Dec 2026 (reviewer): byte 0 gets no waiver.** The working reference has 3.12 mm on that byte, so layout M goes to 3.0 mm in copper. This page shows what the memory needs. The needs of the H616 are not published, so it cannot carry a value in mm alone.

**Question:** the spread of routed length in a byte may be 1.25 mm. Layout M has 4.34 mm (byte 0) and 3.06 mm (byte 1). Does the timing cover it?

**Answer: yes, as far as published numbers go.** The spread is 24.7 ps and 17.5 ps. It costs at most 24 ps of the 198 ps that each side of a write bit has, and 25 ps of the 381 ps read window.
What the H616 itself needs of the rest is not published, so this is a budget and not a proof. **Two bits still fail another limit that stays:** DQ12 and DQ14 are 23.6 and 23.4 ps
from their strobe, 22 ps are allowed.

`python tools/rescope/ddr_timing.py` prints all numbers. Skews are from the `board.ddr` gate (rea-hardware v410) on layout k14, md5 acb6a1bd. The later k17b has the same copper on all data,
strobe, clock and command nets. They come from length, layer and via span. They are not measured, and package delays of the H616 are unknown.

## Budget

Clock 1543 ps, one bit 772 ps. Memory: Samsung K4B4G1646E Rev 1.1, 1333 bin at 1.35 V, PDF pages.

| Number | ps | Page |
|---|---|---|
| Shortest half clock, 0.43 tCK | 664 | p49 |
| Data setup / hold, with the full correction for 2 V/ns edges | 113 / 120 | p64, p65 |
| Read: last bit after the strobe / first bit that ends, 0.38 tCK | 125 / 586 | p49 |
| Command setup / hold, corrected for 2 V/ns | 160 / 195 | p55, p56 |
| Clock jitter. It also shortens the read hold time | 80 | p49, p53 note g |
| Strobe to clock, 0.25 tCK | 386 | p50 |
| 1 % error of DDR_VREF at 1 V/ns | 13.5 | our allowance |

| Path | Left without skew | Skew of our copper | Left for the H616, crosstalk and reflections |
|---|---|---|---|
| Write, byte 0, setup / hold | 205 / 198 | +4.3 / -20.4 | **201 / 178** |
| Write, byte 1, setup / hold | 205 / 198 | -6.1 / -23.6 | **205 / 175** |
| Read window, byte 0 / byte 1 | 381 | 24.7 / 23.6 | **357 / 358** |
| Commands, 1T (CS, ODT, CKE), setup / hold | 518 / 483 | +33.4 / -27.9 | **485 / 455** |
| Strobe to clock | 386 | 8.2 | **378** |

The table assumes one strobe delay for the whole byte. Our firmware trains each bit for read and write (TPR10 0xf83438). That removes the fixed part of the spread, down to the step of the H616 delay line, which is not published.

## What the 1.25 mm limit is

- 1.25 mm is about 7 ps, under 1 % of a bit. The design guide of Allwinner, which `rea/spec.yaml` cites, gives no matching length ([REPORT.md](REPORT.md)). Nobody has found another source.
- A working board with the same SoC and DDR3 has 3.12 and 6.22 mm and 43 ps, at 720 MHz, by its author's report. No memory stress test is known.
- The limit in ps is the one that says something about timing. 22 ps is 3.5 % of a bit at 1600 MT/s, a share chosen by our pipeline. Micron TN-41-13 gives no such number for our speed.

## What follows

No limit is changed.

1. **Byte 0:** at most 3.0 mm, in copper. No waiver.
2. The 22 ps to the strobe stay. DQ12 and DQ14 become about 0.3 mm longer in copper.
3. Read and write training stays on. Firmware with fixed delays from another board is not allowed.
4. **Byte 1, draft waiver, not accepted until reviewed:**

| Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|
| DDR_BYTE1 length spread (`rea/spec.yaml`, mm); the 22 ps limit to the strobe stays | 1.25 mm | the final value of the board, at most 6.22 mm | Same parameter on a working H616 + DDR3 board, Kononenko-K H616_DDR3: 6.22 mm on its worse byte, 720 MHz by its author's report ([REPORT.md](REPORT.md)). No source was found for 1.25 mm. Budget above: 24 ps of 381 | 3.06 mm on k14. **To be filled in from the final board** | The reference had no memory stress test and the timing of the H616 is not published. Start at 648 MHz, memory test warm and cold |

## Via counts, draft waiver

Layout M, state p2 of 28 Dec (stackup 1080A, 1.575 mm). The gate wants the same number of vias on every line of a byte (difference 0) and at most 1 of difference in the commands.

| Group | Ours | Working H616 + DDR3 board (Kononenko-K, read from its layout file) |
|---|---|---|
| Byte 0 | 2 on all 11 lines, difference 0 | same |
| Byte 1 | DM1 and both DQS1 lines 2, DQ8 to DQ15 none, **difference 2** | the same lines, the same numbers |
| Commands and clock | 15 lines with 2, 13 with none, **difference 2** | 14 with 2, 14 with none. Only A0 differs: none there, 2 here |

**What a via costs** on 1080A, 1.6 mm, and in every ps value of this file: F.Cu to B.Cu is 1.54 mm, 10.9 ps. **One pair is 21.8 ps.** In3 to B.Cu is 5.1 ps, a pair 10.2 ps. On the reference, a board of 0.66 mm, a pair is 8.5 ps.
Since 29 Dec the board is 1.0 mm thick (JLC06101H-1080B): F.Cu to B.Cu is 0.94 mm, by length 6.7 ps, a pair 13.3 ps. The tables of this file have to be made again on the final board.
**These delays are already in the lengths and the ps of `board.ddr`,** and so in the budget above. The reference covers the counts. It does not cover our longer barrels, but those are counted.

**What is not counted** is the extra delay from inductance and capacitance. Micron TN-41-13, "Vias", wants the same number "in most cases", otherwise the least difference. It gives 20 ps per via as the most to consider, length included.
That is up to 9.1 ps more for each of our vias, 18.2 ps for a pair:

| Line | Against | Skew in the gate | With the upper value | Left of the budget |
|---|---|---|---|---|
| DM1 | DQS1, both 2 vias | - | no change, it cancels | - |
| DQ12, the earliest bit | DQS1 | -21.8 ps, limit 22 | about -40 ps | 158 of 198 ps, write hold |
| A4, the earliest command | CK | -27.9 ps, limit 44 | about -46 ps | 437 of 483 ps, hold at 1T |

With the upper value both would be over the gate's own limits in ps. The memory's budget still holds. Training removes a fixed skew of the data, not of the commands.

| Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|
| Difference of via counts in DDR_BYTE1 | 0 | 2 | Same lines and counts on the working H616 + DDR3 board above, 720 MHz by its author's report. The 0 is TI's rule for another SoC with LPDDR4 (AM62x); Micron gives no number | 2 | Bits up to 18 ps earlier than calculated. Per-bit training stays on |
| Difference of via counts in the commands (DDR_CA) | 1 | 2 | same board. The 1 is from the same TI guide | 2 | Commands are not trained. Reflections at the vias are not simulated, and the reference had no memory stress test. Start at 648 MHz, memory test warm and cold |

**Not accepted until reviewed.** All limits in ps and the byte spread stay. The counts are to be read again from the final board.

## Open

| What | How it closes |
|---|---|
| H616 write side: skew between its outputs, jitter. H616 read side: setup and hold it needs. Step of its delay line | Not published, so **the budget above is not proven sufficient**. Memory test on the first boards at 648 MHz, warm and cold, then at a higher clock to see the margin |
| Package delays of the H616 | Not published. Training hides them for data. **Commands are not trained** |
| Crosstalk and reflections | No simulation, no drive model of the H616. The byte with vias on some bits (byte 1, 0 to 2 vias) is judged by delay only |
| Via counts in byte 1 (differ by 2, 0 allowed) and in the commands (2, 1 allowed) | Still fail in the gate, draft waiver above. The delay of their length is in the numbers, the extra delay and the reflections are not |
| Final copper | Repeat with the final board |
