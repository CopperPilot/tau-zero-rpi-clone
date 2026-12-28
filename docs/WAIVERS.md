# Engineering limit changes
Rule: docs/BRIEF.md, "Changing an engineering limit". Nothing here covers connectivity, shorts, ERC or JLC manufacturing limits.

| # | Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|---|
| 1 | DDR command/address length spread (spec.yaml DDR_CA, mm); the 44 ps CA-to-CK limit stays in force | 2.5 mm | 10.0 mm | Same parameter on a working H616 + DDR3 board, Kononenko-K H616_DDR3: 15.26 mm (80 ps), runs at 720 MHz by its author's report ([ddr-limits](fab/ddr-limits/REPORT.md)). No source was found for 2.5 mm. JEDEC DDR3L-1333 setup/hold leaves about 1270 ps at 1T | 9.72 mm on m1/best2; board A 39.4 ps worst CA-CK on 1080A. **Re-measure both on the final board** | Command/address is not trained and the H616 package delays are unknown. The reference had no memory stress test. Start at 648 MHz, run memtester, lower the clock if it fails |
| 2 | DDR reference plane may be the DRAM supply (`ddr.supply_ref_ok`), not only GND | GND only | `1.0` = allowed: GND or an unbroken +1V35 plane; every other plane rule (gaps, splits, slots) unchanged | Allwinner H616 Hardware Design Guide V1.0 (2019) s2.4, PDF p16: bottom-side tracks need a complete VCC-DRAM plane next to them (read in the original by the orchestrator). Micron TN-41-13 p15 allows VSSQ or VDDQ. The working Kononenko-K board does it on the same nets | 27 Dec, m1 and d1: address/command 9.7-18.3 mm, CK 2.4/2.8, DQ0-7 9.2-14.0, DM0 7.7, DM1 10.9, DQS1 11.1/9.9 mm over +1V35. **Zero plane gaps required on the final board** | Return current crosses from the supply plane to GND through the decouplers, so these must sit at the DRAM and SoC. Micron prefers one reference per DRAM and TI (UDIMM guide) prefers GND for data; ours is mixed, like the reference board. Memory test at 648 MHz |
| 3 | Radio sleep clock WL_LPO (`tools/test_startup.py`) | under 12 mm, 2 vias, 10 pF (values of the ten-layer layout) | at most 30 pF, duty 30-70 %, swing 0.4-3.3 V. No length or via limit | Epson TG-3541CE rev 3.0 pp 3-5: output rated with 30 pF. AMPAK AP6212 v2.3 p15: duty and swing | m1/best2 31.4 mm, 4 vias, 13.45 pF, duty 39.0-61.0 %, 1.35-2.66 V. d1/best_sync 8.5 mm, 3 vias, 8.89 pF | A 31 mm track can pick up noise that moves an edge. Neither source gives a limit for that. Check Bluetooth sleep and wake-up, look at the clock at UW1.24 |
| 4 | DDR_DQ7 to DQS0 (`tools/test_dram_clock_6l.py`) | 0.5 ps (value of the ten-layer layout) | 22 ps, the budget of every other DQ | The DDR3 set of the pipeline, 3.5 % of the 625 ps bit time. Micron TN-41-13 p10 gives 1 % as a starting point and calls it arbitrary | -0.534 ps on m1/best2, -0.542 on d1/best_sync | None expected: DQ7 stays far better matched than its byte |
| 5 | Length of U1C-VRA1 and U1C-VRA2 to CS9 and CS10 (`tools/test_rf_6l.py`) | under 0.51 mm (value of the ten-layer layout) | at most 7.62 mm, and **new: at least 0.25 mm wide** | Allwinner H616 Hardware Design Guide V1.0 s2.7, PDF p18: at most 300 mil, at least 10 mil wide | m1 0.502 / 0.512 mm long, 0.125 / 0.10 mm wide: **width fails**. d1 0.371 / 0.447 mm, 0.10 / 0.13 wide: **width fails** | Audio reference noise if a longer track is used. Audio only |
| 6 | Vias of the header's ID bus, I2C2 (`tools/test_header_6l.py`) | exactly 0.35/0.15 mm | at least 0.30/0.15 mm, ring at least 0.075 mm | JLCPCB capability page: minimum via 0.15/0.25 mm. The project's own ring rule stays | d1 0.30/0.15 mm. Not routed on m1 | None beyond the other 0.30/0.15 vias of the board |
| 8 | Spread of the SD lines (`tools/test_sd_protection_6l.py`) | 136 ps between the earliest and the latest (value of the ten-layer layout) | no spread limit. Each line within 120 ps of the clock as before, and **new: D0-D3 within 12.7 mm of CLK, U1 to RS4 at most 7.62 mm** | Allwinner H616 Hardware Design Guide V1.0 s2.9, PDF p18: 500 mil and 300 mil. It has no limit between data lines | m1 spread 172 ps, D1 14.14 mm off and U1 to RS4 17.3 mm: **both new limits fail**. Old layout on the new schematic: 136.05 ps, passes | The card samples each line against the clock, so the spread does not matter by itself. Start at 25 MHz, then 50 MHz |
| 9 | Vias on a USB line (`tools/test_usb_6l.py`) | exactly 2 on USB0 and USB1 | at most 2, equal on P and N, **now on all four ports** | Allwinner H616 Hardware Design Guide V1.0 s2.6, PDF p18: at most two | m1 4/4, 4/4, 2/2, 2/2: **USB0 and USB1 fail**. d1 3/2, 3/4, 3/3, 6/4: **all fail** | None: fewer vias are better |
| 10 | Lowest +5V at the output of U6 (`supply.rail_floor_V`), with 4.845 V at the plug and the 2.9 W accessory budget | 4.75 | 4.634 | Lowest limit of the input eFuse: 2.299 A, TI TPS259470 SLVSFC9C 6.5 with RE2 1.27k. The loads left on +5V need less, table below. The voltage is our calculation from that limit (`rail_need_V` in `tools/rescope/five_volt.py`), with U8 at its highest output under load, 5.148 V | 4.661 V at that load, 4.694 V in the case "5 W at 150 mOhm". At 5.0 and 5.1 V at the plug the floor is 4.767 and 4.900 V; `tools/rescope/rail_case.py` holds the copper of a layout to all three | The budget is **not enforced by hardware**. Above it U6 reaches its limit, +5V falls, U6 switches off and tries again after about 0.11 s: the whole board resets, and a write to the SD card may be lost |
| 11 | Level on DDC and HPD at the SoC, U1.F19, G21, G18 (VCC_HDMI domain) | 1.8 V domain, no maximum published (H616 datasheet p25) | 3.4 V | R2, MangoPi MQ-Quad (H616): DDC pulled to 5 V through 1.8k and 100 Ohm, HPD from 5 V through 1k, straight to the same pins. **Read from its schematic, not measured.** Allwinner H616 Hardware Design Guide V1.0 p11: DDC and CEC have a built-in level shifter and may connect to the display directly. It does not name HPD | Calculated: DDC 3.3 V through 10k, HPD 3.21 V | No HDMI detection or damaged pins. Ours gives them less voltage and less current than R2 |

The earlier "~61 ohm DDR impedance accepted" note is **not** a waiver under this rule until its source and measurement are listed here.

## Loads left on +5V (waiver 10)
Everything else on the net is a capacitor.

| Pins | Lowest input voltage | Our load | Data sheet |
|---|---|---|---|
| U2.2, .17, .20 AXP313A | 3.0 V. Dropout of its 3.3 V LDO DLDO1 (3.40 V at +3 %): **not specified, 1.2 V available** at 4.634 V | 0.97 A in all | X-Powers AXP313A v1.0 p9 table 6-3 |
| U3.4 SY8089 | 2.7 V to run. 3.78 V to hold 3.39 V out at 2 A: 100 % duty through 110 mOhm (typical) and 83 mOhm of L2 | 0.57 A out for the board, 2 A at most | Silergy AN_SY8089/A 0.9A p4 |
| U8.10 TPS63802, enable divider R52.1 | **4.33 V**: highest EN threshold 1.13 V through R52/R53 gives 4.32 V. Once running it stays on down to 3.94 V | 0.584 A out at 4.845 V at the plug, 0.691 A at 5.1 V. At 5 V out U8 gives about 2.9 A or more from 4.3 to 5.3 V in (typical curve) | TI SLVSEU9D p6, p22 Fig 10-2 |
| ED11.5 USBLC6-2 | none, a clamp: 150 nA at 5.25 V | - | ST USBLC6-2, characteristics table |
| TP2.1 | none, a test point | - | - |
| Input current of the whole board | **4.634 V**: below it the board at its peak with HDMI and the 2.9 W budget takes more than 2.299 A | 2.27 A at 4.694 V | TI SLVSFC9C 6.5, five_volt.py |

- The pins alone would allow 4.374 V: 4.33 V at U8 plus 44 mV, which 2.299 A lose in 19.2 mOhm of copper from U6 to the PMIC, the longest branch. But less voltage takes more current: at 4.374 V it would be 2.44 A. So the eFuse sets the floor.
- **It depends on the budget, and so on the plug.** Each row keeps its rail above its own need:

| At the plug | Budget | Out of U8 | +5V needed for the eFuse | +5V at that load | Left for copper beyond the model |
|---|---|---|---|---|---|
| 4.845 V | 2.9 W | 0.584 A | 4.634 V | 4.661 V | 25 mV |
| 5.0 V | 3.2 W | 0.637 A | 4.767 V | 4.817 V | 47 mV |
| 5.1 V | 3.5 W | 0.691 A | 4.900 V | 4.916 V | 14 mV |

  0.691 A out of U8 at the lowest +5V of 4.69 V would be over the eFuse limit (2.40 A). The budget forbids it there, the board does not.
  **Copper a layout may use**, from the plug lands through U6 and back through GND, at 2.299 A, without the 25 mOhm of the plug contacts and the 45 mOhm of U6 (`rail_case.py`, and in `rea/critical-baseline.json` as `rail_case.*`):

| At the plug | To U8.10 | To U2.2, .17, .20 and U3.4 |
|---|---|---|
| 4.845 V | 72.6 mV, 31.6 mOhm | 94.2 mV, 41.0 mOhm |
| 5.0 V | 94.6 mV, 41.2 mOhm | 116.2 mV, 50.6 mOhm |
| 5.1 V, **decides** | **61.6 mV, 26.8 mOhm** | **83.2 mV, 36.2 mOhm** |

  The model already holds 11.0 mOhm from the plug to +5V and 9.8 and 19.2 mOhm to U8 and the PMIC (copper of m1/best2). What it leaves stands in the table above: 14 mV at 5.1 V, another 6 mOhm.
  U8 counts at 5.148 V, 2.0 % over nominal: 1.6 % for the reference and the divider, 0.4 % for line and load regulation. TI gives no direction for the last two. Budgets are in ampere
  at the nominal output, so a high output takes more power. With the nominal output the allowance was 95.6 and 117.2 mV, and U6 could draw 2.313 A or more with all of it used.

  **If a layout does not reach this**: the budget is the other side of the same sum. 10 mV more copper cost 0.023 W at every plug voltage, in both branches. For 91 mV to U8 and 108 mV to U2 and U3 (k13):

| At the plug | Budget now | Budget at which 91 and 108 mV pass | In steps of 0.1 W |
|---|---|---|---|
| 4.845 V | 2.9 W | 2.86 W | 2.8 W, which still is 0.5 A on TYPEC2 (2.80 W) |
| 5.0 V | 3.2 W | 3.2 W, passes as it is | 3.2 W |
| 5.1 V | 3.5 W | 3.43 W | 3.4 W |

  Not applied: the budgets stay, and k13 fails until its copper improves.

## Drafts, NOT applied
No check uses these lines. They need a decision first. Row 7 of the table above and the later draft D2 (part gaps under JLCPCB's table) were
withdrawn on 28 Dec: the reference board has 2.01 mm from SoC to DRAM, not 1.21, and JLCPCB's table holds for chips too.

No draft is open.

D1 (the case "5 W at 150 mOhm" with 4.75 V on +5V) is **withdrawn** on 28 Dec. It was about TYPEC2 and HDMI, which run from +5V1 now and keep 4.75 and 4.8 V at their own pins. What remains is no waiver but a condition: a supply that holds at least 4.845 V at the plug under load (CHANGES.md).

D4 and D5 (a lower floor for the 5 V pins of DP40, first 4.40 V, then 4.63 V) were **rejected** and removed on 28 Dec: no source sets a minimum for a header, and behind U8 and U9 the pins keep 4.75 V without a waiver.
An accepted row moves into the first table and gets a number there.
