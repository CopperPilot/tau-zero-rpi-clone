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

## Open

| What | How it closes |
|---|---|
| H616 write side: skew between its outputs, jitter. H616 read side: setup and hold it needs. Step of its delay line | Not published, so **the budget above is not proven sufficient**. Memory test on the first boards at 648 MHz, warm and cold, then at a higher clock to see the margin |
| Package delays of the H616 | Not published. Training hides them for data. **Commands are not trained** |
| Crosstalk and reflections | No simulation, no drive model of the H616. The byte with vias on some bits (byte 1, 0 to 2 vias) is judged by delay only |
| Via counts in byte 1 (differ by 2, 0 allowed) and in the commands (2, 1 allowed) | Still fail in the gate. Their delay is in the numbers above, their reflections are not |
| Final copper | Repeat with the final board |
