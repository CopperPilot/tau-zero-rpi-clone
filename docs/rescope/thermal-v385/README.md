# Still-air thermal estimate (R7.01), 24 Dec 2026

Board unchanged: cbfc9b15. This is a first-order estimate built on assumptions, not a simulation or a measurement. Model: [estimate.py](estimate.py). Output: [estimate.json](estimate.json).

## Model

- One lumped board: SoC junction → board through θJB; board → air from both faces (65 × 30 mm, 39 cm²) by natural convection plus radiation, h = 10 / 15 / 20 W/m²K.
- Copper spreading: JLC 6L (1 oz outer, 0.5 oz inner, solid GND on In1 and In3). The fin efficiency over 20 mm is 0.9, so the board runs close to one temperature. θBA ≈ **19 °C/W** nominal, 14–29 °C/W across the range.
- θJB for the 14 × 14 mm TFBGA284: 6 / 8 / 12 °C/W. These are typical package values. The H616 thermal data could not be obtained: the linux-sunxi copy of the datasheet returned an error page, and the user manual has no thermal section.
- Power: idle 0.75 W, typical 1.75 W, full load 3.5 W. Full load is 2.5 W SoC, 0.3 W DDR, 0.35 W PMIC loss and 0.35 W Wi-Fi TX. **These are assumptions; measure them at bring-up.**
- Limits: mainline `sun50i-h616.dtsi` CPU passive trips at 60 / 70 °C, critical at 110 °C. K4B4G1646E Tcase is 85 °C, or 95 °C with double refresh.

## Result (nominal, with best to worst in brackets)

| Load | Ambient | Board | SoC Tj |
|---|---|---|---|
| Idle 0.75 W | 25 °C | 39 °C | 43 (39–52) °C |
| Typical 1.75 W | 25 °C | 58 °C | 68 (58–88) °C |
| Typical 1.75 W | 40 °C | 73 °C | 83 (73–103) °C |
| Full 3.5 W | 25 °C | 92 °C | 112 (92–152) °C |
| Full 3.5 W | 40 °C | 107 °C | 127 (107–167) °C |

## Conclusions

1. Idle and typical loads at room temperature stay below the 110 °C critical trip. Typical load already reaches the 60 / 70 °C passive trips, so the CPU will throttle a little.
2. **Sustained full load is not possible in still air.** Without a heatsink, the board itself would sit above the DRAM's 85 °C Tcase. Mainline throttling (60 / 70 °C trips) is what keeps the board safe. This is the same class of behaviour as other Pi Zero-size H616 boards. No copper change on a 65 × 30 mm board removes it, because the limit is surface area to air.
3. Software requirements for bring-up: keep the mainline CPU trips and cooling maps; add the DDR and GPU zones to the cooling policy; consider capping the CPU OPP (for example 1.2 GHz) for an enclosure build.
4. Product requirement: for sustained loads, put a stick-on heatsink on U1 (top side is clear of tall parts) or a thermal pad to a case. A 14 × 14 × 6 mm heatsink roughly halves the SoC-to-air resistance. This is not a PCB change.
5. The PMIC (≈ 0.35 W loss) and Wi-Fi module sit on the same board, so the board-temperature rows already include them.

## Still open

- Measured power per rail and an IR camera image at bring-up (R9).
- The real H616 θJB/θJC, if Allwinner publishes it.
- A 2D spreading model once the placement is final (after the HDMI decision), to find local hot spots between U1 and UD1.

Fabrication hold.
