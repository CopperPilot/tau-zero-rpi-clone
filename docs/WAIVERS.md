# Engineering limit changes
Rule: docs/BRIEF.md, "Changing an engineering limit". Nothing here covers connectivity, shorts, ERC or JLC manufacturing limits.

| # | Limit | Old | New | Source supporting the new value | Our measured value | Risk at bring-up |
|---|---|---|---|---|---|---|
| 1 | DDR command/address length spread (spec.yaml DDR_CA, mm); the 44 ps CA-to-CK limit stays in force | 2.5 mm | 10.0 mm | Same parameter on a working H616 + DDR3 board, Kononenko-K H616_DDR3: 15.26 mm (80 ps), runs at 720 MHz by its author's report ([ddr-limits](fab/ddr-limits/REPORT.md)). No source was found for 2.5 mm. JEDEC DDR3L-1333 setup/hold leaves about 1270 ps at 1T | 9.72 mm on m1/best2; board A 39.4 ps worst CA-CK on 1080A. **Re-measure both on the final board** | Command/address is not trained and the H616 package delays are unknown. The reference had no memory stress test. Start at 648 MHz, run memtester, lower the clock if it fails |

The earlier "~61 ohm DDR impedance accepted" note is **not** a waiver under this rule until its source and measurement are listed here.
