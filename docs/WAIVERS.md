# Engineering limit changes
Rule: docs/BRIEF.md, "Changing an engineering limit". Nothing here covers connectivity, shorts, ERC or JLC manufacturing limits.
How a row takes effect: `limits.waived()` in `tools/rescope/limits.py` is the only reader of this table. `limits.py` holds the values in the profile to it, `tools/rescope/answers.py` the findings of the gates. The limits in `rea/spec.yaml` and the pipeline stay strict. A row counts only with "<number> ACCEPTED", one limit name in backticks and its value.

| # | Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|---|
| 1 ACCEPTED | DDR command/address length spread (`groups.DDR_CA.tolerance_mm`, spec.yaml DDR_CA, mm); the 44 ps CA-to-CK limit stays in force | 2.5 mm | `10.0` mm | Same parameter on a working H616 + DDR3 board, Kononenko-K H616_DDR3: 15.26 mm (80 ps), runs at 720 MHz by its author's report ([ddr-limits](fab/ddr-limits/REPORT.md)). No source was found for 2.5 mm. JEDEC DDR3L-1333 setup/hold leaves about 1270 ps at 1T | 9.72 mm on m1/best2; board A 39.4 ps worst CA-CK on 1080A. **Re-measure both on the final board** | Command/address is not trained and the H616 package delays are unknown. The reference had no memory stress test. Start at 648 MHz, run memtester, lower the clock if it fails |
| 2 ACCEPTED | DDR reference plane may be the DRAM supply (`ddr.supply_ref_ok`), not only GND | GND only | `1.0` = allowed: GND or an unbroken +1V35 plane; every other plane rule (gaps, splits, slots) unchanged | Allwinner H616 Hardware Design Guide V1.0 (2019) s2.4, PDF p16: bottom-side tracks need a complete VCC-DRAM plane next to them (read in the original by the orchestrator). Micron TN-41-13 p15 allows VSSQ or VDDQ. The working Kononenko-K board does it on the same nets | 27 Dec, m1 and d1: address/command 9.7-18.3 mm, CK 2.4/2.8, DQ0-7 9.2-14.0, DM0 7.7, DM1 10.9, DQS1 11.1/9.9 mm over +1V35. **Zero plane gaps required on the final board** | Return current crosses from the supply plane to GND through the decouplers, so these must sit at the DRAM and SoC. Micron prefers one reference per DRAM and TI (UDIMM guide) prefers GND for data; ours is mixed, like the reference board. Memory test at 648 MHz |
| 3 ACCEPTED | Radio sleep clock WL_LPO (`tools/test_startup.py`) | under 12 mm, 2 vias, 10 pF (values of the ten-layer layout) | at most 30 pF, duty 30-70 %, swing 0.4-3.3 V. No length or via limit | Epson TG-3541CE rev 3.0 pp 3-5: output rated with 30 pF. AMPAK AP6212 v2.3 p15: duty and swing | m1/best2 31.4 mm, 4 vias, 13.45 pF, duty 39.0-61.0 %, 1.35-2.66 V. d1/best_sync 8.5 mm, 3 vias, 8.89 pF | A 31 mm track can pick up noise that moves an edge. Neither source gives a limit for that. Check Bluetooth sleep and wake-up, look at the clock at UW1.24 |
| 4 ACCEPTED | DDR_DQ7 to DQS0 (`tools/test_dram_clock_6l.py`) | 0.5 ps (value of the ten-layer layout) | 22 ps, the budget of every other DQ | The DDR3 set of the pipeline, 3.5 % of the 625 ps bit time. Micron TN-41-13 p10 gives 1 % as a starting point and calls it arbitrary | -0.534 ps on m1/best2, -0.542 on d1/best_sync | None expected: DQ7 stays far better matched than its byte |
| 5 ACCEPTED | Length of U1C-VRA1 and U1C-VRA2 to CS9 and CS10 (`tools/test_rf_6l.py`) | under 0.51 mm (value of the ten-layer layout) | at most 7.62 mm, and **new: at least 0.25 mm wide** | Allwinner H616 Hardware Design Guide V1.0 s2.7, PDF p18: at most 300 mil, at least 10 mil wide | m1 0.502 / 0.512 mm long, 0.125 / 0.10 mm wide: **width fails**. d1 0.371 / 0.447 mm, 0.10 / 0.13 wide: **width fails** | Audio reference noise if a longer track is used. Audio only |
| 6 ACCEPTED | Vias of the header's ID bus, I2C2 (`tools/test_header_6l.py`) | exactly 0.35/0.15 mm | at least 0.30/0.15 mm, ring at least 0.075 mm | JLCPCB capability page: minimum via 0.15/0.25 mm. The project's own ring rule stays | d1 0.30/0.15 mm. Not routed on m1 | None beyond the other 0.30/0.15 vias of the board |
| 8 ACCEPTED | Spread of the SD lines (`tools/test_sd_protection_6l.py`) | 136 ps between the earliest and the latest (value of the ten-layer layout) | no spread limit. Each line within 120 ps of the clock as before, and **new: D0-D3 within 12.7 mm of CLK, U1 to RS4 at most 7.62 mm** | Allwinner H616 Hardware Design Guide V1.0 s2.9, PDF p18: 500 mil and 300 mil. It has no limit between data lines | m1 spread 172 ps, D1 14.14 mm off and U1 to RS4 17.3 mm: **both new limits fail**. Old layout on the new schematic: 136.05 ps, passes | The card samples each line against the clock, so the spread does not matter by itself. Start at 25 MHz, then 50 MHz |
| 9 ACCEPTED | Vias on a USB line (`tools/test_usb_6l.py`) | exactly 2 on USB0 and USB1 | at most 2, equal on P and N, **now on all four ports** | Allwinner H616 Hardware Design Guide V1.0 s2.6, PDF p18: at most two | m1 4/4, 4/4, 2/2, 2/2: **USB0 and USB1 fail**. d1 3/2, 3/4, 3/3, 6/4: **all fail** | None: fewer vias are better |
| 10 ACCEPTED | Lowest +5V at the output of U6 (`supply.rail_floor_V`), with 4.845 V at the plug and the 2.9 W accessory budget | 4.75 | 4.634 | Lowest limit of the input eFuse: 2.299 A, TI TPS259470 SLVSFC9C 6.5 with RE2 1.27k. The loads left on +5V need less, table below. The voltage is our calculation from that limit (`rail_need_V` in `tools/rescope/five_volt.py`), with U8 at its highest output under load, 5.148 V | 4.661 V at that load, 4.694 V in the case "5 W at 150 mOhm". At 5.0 and 5.1 V at the plug the floor is 4.767 and 4.900 V; `tools/rescope/rail_case.py` holds the copper of a layout to all three | The budget is **not enforced by hardware**. Above it U6 reaches its limit, +5V falls, U6 switches off and tries again after about 0.11 s: the whole board resets, and a write to the SD card may be lost |
| 11 ACCEPTED | Track from U8.4 (FB) to R50.2, the upper feedback resistor (`local_routes.U8.4-R50.2.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 1.65 | TI TPS63802 SLVSEU9D (ZHCSJ11D, Jan 2021) 12.2 Fig 12-1 p28, a layout shown by the maker of this part: FB pin to R1 (our R50, VOUT to FB) 3.4 mm straight and about 4.3 mm of track (raster 391 px at 200 ppi, scale from the 0.5 mm pad pitch of the figure, +-0.1 mm). 12.1 p28 gives no number. 1.65 mm is less than half of it | Shortest possible with JLCPCB's 1.0 mm gap from a QFN body: 1.6 mm. **The routed length goes in this cell when the layout is final.** **Condition:** the FB track keeps at least 0.8 mm to the copper of L1 and L2 (`tools/rescope/fb_clearance.py`, `rea/fb-clearance-6l.json`, value from the same figure: the L pad row is 0.81 mm from the FB pad there); no other route limit moves | FB sees 9.0 k (90.9 k with 10 k); 0.15 mm more track than the old limit; the risk is pick-up from the switching nodes, which the 0.8 mm check bounds. |
| 12 ACCEPTED | Level on DDC and HPD at the SoC, U1.F19, G21, G18 (VCC_HDMI domain) | 1.8 V domain, no maximum published (H616 datasheet p25) | 3.4 V | R2, MangoPi MQ-Quad (H616): DDC pulled to 5 V through 1.8k and 100 Ohm, HPD from 5 V through 1k, straight to the same pins. **Read from its schematic, not measured.** Allwinner H616 Hardware Design Guide V1.0 p11: DDC and CEC have a built-in level shifter and may connect to the display directly. It does not name HPD | Calculated: DDC 3.3 V through 10k, HPD 3.21 V | No HDMI detection or damaged pins. Ours gives them less voltage and less current than R2 |
| 13 ACCEPTED | Track from the ILIM ball of U4 to R45 (`local_routes.U4.C2-R45.1.max_mm`, in rea/local-routes-6l.json) | 1.1 mm | 1.40 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. TI TPS22950EVM guide SLVUBZ1 (Dec 2020) Fig 3-1 and 4-1, p2: its ILIM net runs 8.2 mm to the jumper pad JP3.1 and 13.1 mm to R2. Shortest possible with the 1.0 mm gap: 1.33 to 1.36 mm | **The routed length goes in here when the layout is final.** | The track sets a DC current limit. At 1.4 mm it has at most 0.19 pF, 0.29 ns with 1.5 k, against the 5 us of the limiter. None expected |
| 14 ACCEPTED | Track from the ILIM ball of U5 to RH12 (`local_routes.U5.C2-RH12.1.max_mm`, in rea/local-routes-6l.json) | 1.1 mm | 1.40 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. TI TPS22950EVM guide SLVUBZ1 (Dec 2020) Fig 3-1 and 4-1, p2: its ILIM net runs 8.2 mm to the jumper pad JP3.1 and 13.1 mm to R2. Shortest possible with the 1.0 mm gap: 1.33 to 1.36 mm | **The routed length goes in here when the layout is final.** | The track sets a DC current limit. At 1.4 mm it has at most 0.19 pF, 0.9 ns with the 4.7 k of RH12, against the 5 us of the limiter. None expected |
| 15 ACCEPTED | Track from the ILIM ball of U9 to R54 (`local_routes.U9.C2-R54.1.max_mm`, in rea/local-routes-6l.json) | 1.1 mm | 1.40 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. TI TPS22950EVM guide SLVUBZ1 (Dec 2020) Fig 3-1 and 4-1, p2: its ILIM net runs 8.2 mm to the jumper pad JP3.1 and 13.1 mm to R2. Shortest possible with the 1.0 mm gap: 1.33 to 1.36 mm | **The routed length goes in here when the layout is final.** | The track sets a DC current limit. At 1.4 mm it has at most 0.19 pF, 0.29 ns with 1.5 k, against the 5 us of the limiter. None expected |
| 16 ACCEPTED | Ground track from U4 to its input capacitor (`local_routes.U4.C1-CU4.2.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 1.55 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. The same TI board, SLVUBZ1; its length of this connection was not measured, so the row rests on the decision and the 1.0 mm gap | **The routed length goes in here when the layout is final.** | Slightly more inductance in the ground return of the 10 uF input capacitor. Check: load test of U4, BRINGUP.md section 8 |
| 17 ACCEPTED | Ground track from U9 to its input capacitor (`local_routes.U9.C1-C50.2.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 1.55 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. The same TI board, SLVUBZ1; its length of this connection was not measured, so the row rests on the decision and the 1.0 mm gap | **The routed length goes in here when the layout is final.** | Slightly more inductance in the ground return of the 10 uF input capacitor. Check: voltage at J1 under load, BRINGUP.md section 11.11 |
| 18 ACCEPTED | Ground track from U5 to the resistor of its current limit (`local_routes.U5.C1-RH12.2.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 1.95 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. The same TI board, SLVUBZ1; its length of this connection was not measured, so the row rests on the decision and the 1.0 mm gap | **The routed length goes in here when the layout is final.** | The track is in series with 4.7 k and carries under 1 mA. None expected |
| 19 ACCEPTED | Track from U8 pin 10 to the input capacitor C45 (`local_routes.U8.10-C45.1.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 2.00 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. TI TPS63802EVM guide SLVUBH9B Fig 2 p4: 1.55 mm; data sheet SLVSEU9D 12.2 Fig 12-1 p28: 1.59 mm. Shortest possible with the 1.0 mm gap: 1.975 mm. **Condition:** copper at least 0.8 mm wide from C45 to U8, narrower only as far as the U8 pad requires, and ground vias at U8 pin 8, C45 and C46 (`tools/rescope/u8_capacitors.py`, run by `tools/release.py`) | **The routed length goes in here when the layout is final.** | Input spike. Compared with TI's figure up to 0.27 V more spike at the highest current limit, with 0.8 mm copper, calculated for an assumed 1 ns edge. Over 6 V U8 can be damaged. Measure it: BRINGUP.md section 11.1 |
| 20 ACCEPTED | Track from U8 pin 6 to the output capacitor C46 (`local_routes.U8.6-C46.1.max_mm`, in rea/local-routes-6l.json) | 1.5 mm | 2.00 | Owner decision 1 of 28 Dec ([BRIEF.md](BRIEF.md)): TI's evaluation board and JLCPCB's 1.0 mm between the chip body and a part count as support for this row only. TI TPS63802EVM guide SLVUBH9B Fig 2 p4: 1.71 mm; data sheet SLVSEU9D 12.2 Fig 12-1 p28: 1.73 mm. Shortest possible with the 1.0 mm gap: 1.975 mm. **Condition:** copper at least 0.8 mm wide from C46 to U8, narrower only as far as the U8 pad requires, and ground vias at U8 pin 8, C45 and C46 (`tools/rescope/u8_capacitors.py`, run by `tools/release.py`) | **The routed length goes in here when the layout is final.** | Output spike. Compared with TI's figure up to 0.17 V more spike at the highest current limit, with 0.8 mm copper, calculated for an assumed 1 ns edge. Over 6 V U8 can be damaged. Measure it: BRINGUP.md section 11.1 |

Rows 13 to 20 loosen these eight `local_routes` limits and nothing else. `protection.switches.U4.max_track_mm`, `U5` and `U9` stay at 1.1 mm although they judge the same tracks as rows 13 to 15, so
these tracks fail there until the owner says that this limit follows: it is an open question to the owner.

The earlier "~61 ohm DDR impedance accepted" note is **not** a waiver under this rule until its source and measurement are listed here.

## Loads left on +5V (waiver 10)
Everything else on the net is a capacitor.

| Pins | Lowest input voltage | Our load | Data sheet |
|---|---|---|---|
| U2.2, .17, .20 AXP313A | 3.0 V. Dropout of its 3.3 V LDO DLDO1 (3.40 V at +3 %): **not specified, 1.2 V available** at 4.634 V | 0.97 A in all | X-Powers AXP313A v1.0 p9 table 6-3 |
| U3.4 SY8089 | 2.7 V to run. 3.69 V to hold 3.39 V out at 2 A: 100 % duty through 110 mOhm (typical) and 42 mOhm of L2 | 0.57 A out for the board, 2 A at most | Silergy AN_SY8089/A 0.9A p4 |
| U10.6 TLV76718 | 3.0 V for +/-1 %, 2.5 V to run | 0.013 A planned, 0.1 A at most | TI TLV767 SLVSE84D 6.3 and 6.5 |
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

## What the 1.975 mm of C45 and C46 cost (waivers 19 and 20)
Calculated, nothing is measured. TI's figures are cited, not copied. They were measured as printed (raster 391 px at 200 ppi, +-0.08 mm, scale from the 0.5 mm pad pitch); TI's text (12.1 p28) gives no number.

| | Input, C45 to pin 10 (+5V) | Output, C46 to pin 6 (+5V1) |
|---|---|---|
| Further away than in TI's figure | 0.385 mm | 0.245 mm |
| Extra loop inductance over the ground plane 0.0764 mm below, copper 0.8 mm / 0.3 mm wide | 0.05 / 0.12 nH | 0.03 / 0.08 nH |
| Extra spike at 1.4 A, the normal peak | 0.07 / 0.17 V | 0.04 / 0.11 V |
| Extra spike at 5.75 A, the highest limit of the part (p6) | 0.27 / 0.71 V | 0.17 / 0.45 V |
| Highest DC voltage, and room to the absolute maximum of 6 V (p5) | 5.36 V, 0.64 V | 5.204 V, 0.80 V |

- **The spikes assume a current edge of 1 ns. TI publishes no edge time**, and the inductance is L = u0 x height / width, for a flat strip. The table shows only what the longer distance adds. The spike that TI's own layout has comes on top and is not known.
- With 0.8 mm copper the extra spike stays inside the room, even at the current limit. With 0.3 mm copper it does not at the input. That is the reason for the condition in both rows.
- A 100 nF 0402 in front would sit at about 1.86 mm, also behind JLCPCB's 1.0 mm: 0.12 mm nearer. That gains little.

## Drafts, NOT applied
No check uses these lines. They need a decision first. Row 7 of the table above and the later draft D2 (part gaps under JLCPCB's table) were
withdrawn on 28 Dec: the reference board has 2.01 mm from SoC to DRAM, not 1.21, and JLCPCB's table holds for chips too.
D6 (current limit tracks of U4, U5, U9) and D7 (capacitors of U8) became rows 13 to 15, 19 and 20 by the owner's decision of 28 Dec.

D1 (the case "5 W at 150 mOhm" with 4.75 V on +5V) is **withdrawn** on 28 Dec. It was about TYPEC2 and HDMI, which run from +5V1 now and keep 4.75 and 4.8 V at their own pins. What remains is no waiver but a condition: a supply that holds at least 4.845 V at the plug under load (CHANGES.md).

D4 and D5 (a lower floor for the 5 V pins of DP40, first 4.40 V, then 4.63 V) were **rejected** and removed on 28 Dec: no source sets a minimum for a header, and behind U8 and U9 the pins keep 4.75 V without a waiver.
An accepted row moves into the first table and gets a number there.

Two drafts of 29 Dec, for decision. No check reads them.

| # | Limit | Old | New | Source supporting the new value | Our value | Risk at bring-up |
|---|---|---|---|---|---|---|
| D8 DRAFT | Start of VCC_IO against VCC_PLL | "at the same time", no tolerance (H616 datasheet p55, guide p10) | At most 64 ms apart, either one first | R3, Yuzuki Chameleon: VCC_IO from DLDO1 and VCC_PLL from ALDO1 of an AXP313A, as ours, nothing between. Its schematic says H616, upstream's device tree H618. R2, MangoPi MQ-Quad (H616, runs in a review): VCC_IO from an SY8008 enabled by the 5 V input, VCC_PLL from ALDO1, so VCC_IO first. **Both read from schematics, no time was measured on either.** The factory order of our lot may differ from theirs | 0, 1 or 2 start steps of 2 to 32 ms (AXP313A v1.0 p18). Read on the first board, BRINGUP.md 11.2 | Leakage from 3.3 V into the 1.8 V rail, the reason that Allwinner gives. Outside the SoC at most 0.81 mA; R2 has over 5 mA from its 5 V DDC pull-ups. Inside the SoC not published |
| D9 DRAFT | Level on CEC at the SoC, U1.G17 (VCC_HDMI domain) | 1.8 V domain, no maximum published (H616 datasheet p25) | 3.40 V | R2, MangoPi MQ-Quad (H616): 3.3 V, diode D1, 27k R45 to the CEC contact, 100 Ohm R63 to G17, with VCC_HDMI on 1.8 V. **Read from its schematic, sheets 1 and 3, not measured.** Allwinner H616 Hardware Design Guide V1.0 p11, 1.8: the I2C and CEC pins of HDMI have a built-in level shifter and may connect to the display directly | Calculated: at most 3.399 V (VCC_IO at +3 %) through D17 and RH7 27k, then RH6 100 Ohm. Same parts and values as R2 | A damaged CEC pin, or no remote control over HDMI. The picture does not need CEC. 27k holds the current of our side under 0.13 mA. A display may pull CEC up itself |

Nine more drafts, B1 to B9 (DDR spacing, GND vias, detours, spreads, via counts, capacitor vias), are in [COMMON_ROWS.md](fab/COMMON_ROWS.md) with their measurements and the reviewer's verdicts.
