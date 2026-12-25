# Low-current power branches and smaller opens (4cbf8921)

| | f9cb74f3 | 4cbf8921 |
|---|---|---|
| DRC errors / opens / parity | 0 / 130 / 0 | 0 / 117 / 0 |
| ERC | 0 | 0 |
| +3V3_VCC_IO islands | 13 | 6 |
| JLCDFM danger / warning | 820 / 833 | 821 / 848 |
| Real DRC warnings | 96 | 98 |
| board.smd_spacing pairs | 36 | 31 (REA v304: ED20-ED27 were a gate error) |

How: `join` on the "routes now" nets, a chained join pass (2 closed of 18 tried; stopped), then
`join --nets '+3V3_VCC_IO,+3V3' --keep-copper --width 0.15 --via 0.4/0.2` (REA v306). That last step joined 7
low-current loads at 0.15 mm: Q4/Q5 gates, RH14/RH7/R39/R42 pull-ups and the U5 (TI load switch) enable. The
main VCC_IO island was already whole, so no supply path runs on a narrow track. Net-(U1C-REXT) closed at the board
clearance (0.09 mm), not at the 0.11 mm DFM floor.

Still open on the rails: +3V3 (C12, CU7, R4, R5, R6, RC1, U1.D7, RW4/RW5) and +3V3_VCC_IO (RC3, RH13, RP7, RS7,
RS9). No route found at 0.12 mm either.
