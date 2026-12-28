# Part gaps on the working H616 reference board (28 Dec 2026)

Body-to-body gaps (body plus lands) on Kononenko's H616 boards, measured by `measure_reference.py` with the same
function our own check uses (rea-hardware v409 `smd_spacing.screen`). JLCPCB's figures are "recommended minimum"
values: 1.0 mm for a chip beside a BGA or QFN, 2.0 mm for BGA to BGA.

| Package pair | JLCPCB recommends | Smallest on H616_DDR3 | Smallest on H616_LPDDR4 |
|---|---|---|---|
| Chip to BGA | 1.0 mm | 0.45 (R26-U1) | 0.45 (R26-U1) |
| Chip to QFN | 1.0 mm | 0.49 (C68-U4) | 0.49 (C68-U4) |
| BGA to BGA | 2.0 mm | 2.01 (U1-U2), corrected | 4.94 |

**Correction, 28 Dec:** the first version gave 1.21 mm for U1-U2 because the DRAM body was entered as 9.1 x 13.1 mm. The fitted
part is a Samsung K4B8G1646D (marking in the reference repo's `pics/2.jpg`), 7.50 x 13.30 mm (data sheet Rev 0.9, p. 8). Found by the
reviewer. The reference therefore gives **no support for anything under JLCPCB's 2.0 mm**.

The 0.49 mm chip-to-QFN gap is a capacitor on long hand-solder lands (land to land; the bodies are 0.90 mm apart). It does not cover inductors:
the closest inductor to a QFN is 0.635 mm (L1-U3 on H616_LPDDR4; 0.782 on H616_DDR3).

With the wrong DRAM size H616_DDR3 had 19 pairs under JLCPCB's table, H616_LPDDR4 has 17.

Limits of this evidence: the author reports the DDR3 board working; who assembled it and with what yield is not known.
Body sizes of the SoC, DRAM and QFNs were entered by hand (H616 14 x 12 mm, DRAM 7.5 x 13.3 mm, QFN 7 x 7 and
5 x 5 mm). Connectors, diodes and crystals are not in the table above. No evidence was found
for QFN to QFN, BGA to QFN or SOT pairs: those keep JLCPCB's table.
