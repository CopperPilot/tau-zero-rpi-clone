# Part gaps on the working H616 reference board (28 Dec 2026)

Body-to-body gaps (body plus lands) on Kononenko's H616 boards, measured by `measure_reference.py` with the same
function our own check uses (rea-hardware v409 `smd_spacing.screen`). JLCPCB's figures are "recommended minimum"
values: 1.0 mm for a chip beside a BGA or QFN, 2.0 mm for BGA to BGA.

| Package pair | JLCPCB recommends | Smallest on H616_DDR3 | Smallest on H616_LPDDR4 |
|---|---|---|---|
| Chip to BGA | 1.0 mm | 0.45 (R26-U1) | 0.45 (R26-U1) |
| Chip to QFN | 1.0 mm | 0.49 (C68-U4) | 0.49 (C68-U4) |
| BGA to BGA | 2.0 mm | 1.21 (U1-U2) | above 2.0 |

H616_DDR3 has 19 pairs under JLCPCB's table, H616_LPDDR4 has 17.

Limits of this evidence: the author reports the DDR3 board working; who assembled it and with what yield is not known.
Body sizes of the SoC, DRAM and QFNs were entered by hand (H616 14 x 12 mm, DRAM 9.1 x 13.1 mm, QFN 7 x 7 and
5 x 5 mm). Inductors, connectors, diodes and crystals were not classified, so they are not covered. No evidence was found
for QFN to QFN, BGA to QFN or SOT pairs: those keep JLCPCB's table.
