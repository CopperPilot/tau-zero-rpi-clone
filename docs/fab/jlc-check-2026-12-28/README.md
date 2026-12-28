# First JLCPCB check of the new layout (28 Dec 2026)

A trial on an unfinished board: layout M, `m1/best2`, md5 2f6325ec, 35 open connections, old schematic. It is not the final DFM run and
not the final quote. Uploaded with the CopperPilot `jlcpcb-order` skill. Nothing was saved to the cart, which was empty before and after.

## Quote page: our process options combine
Detected "6 layer board of 30x65mm". Five bare boards, 7-8 days, before shipping, no assembly ([options](quote-options.json), [screenshot](quote-options.png)):

| Item | USD |
|---|---|
| Base price, 6 layers | 32.00 |
| Stackup JLC06161H-1080A | 99.73 |
| Impedance control ±10 % (±5 ohm up to 50 ohm) | 33.08 |
| 0.15 mm hole, 0.25/0.30 mm via | 33.57 |
| 4-wire Kelvin test (added automatically with 0.15 mm holes) | 16.67 |
| ENIG 1 u", with area surcharge | 16.86 |
| TG155 material (added automatically with 0.15 mm holes) | 3.36 |
| Production file confirmation, edge rounding | 1.15 |
| Filled and capped vias | 0.00 |
| **Total** | **236.42** |

- This settles the open question whether the 0.15 mm hole can be ordered with impedance control: the page accepts both together.
- With these options the page shows the product as "Advanced PCB/PCBA". It was not tested which option causes that.
- The page says the 1080A stackup is 1.5384 mm thick (±10 %), not 1.6 mm.
- Impedance control needs a table in the Gerber zip: signal layer, reference layer, type, width and spacing, target, and position. `tools/rescope/impedance_table.py` writes it from the finished board (`--zip` adds it to the Gerber zip) and refuses a board with an open connection on a controlled net. JLCPCB has not seen or confirmed its format yet.

## JLCDFM: 857 danger, 865 warning ([summary](jlcdfm-summary.json))
JLCDFM lists at most 50 results per layer and check, and its thresholds are stricter than JLC's capability page, so totals of two boards cannot be compared.

| Check | Lowest value shown | Meaning |
|---|---|---|
| Annular ring | 0.07 on vias | our 0.075 mm ring of the 0.15/0.30 via, a size JLC sells |
| Annular ring | 0.02, 0.04, 0.05 | tool reads vias that sit in small SMD pads as pad holes. To confirm on the final board |
| Trace width, spacing | 0.09, 0.10 | JLC multilayer minimum is 0.09 |
| Pad spacing | 0.01 (GND vias at CS1), 0.03 (TYPEC1 shell), 0.07 (via rows at LP2) | same-net copper almost touching. **Fix** |
| Via to pad | 0 | vias partly in pads of CP5, CP7, CP8, CS4, U5, ED13. **Centre them in the pad (filled and capped) or move them clear** |
| Mask opening to trace | 0.01 to 0.07 | CW20, CW25, C11, ED13, ED14, TYPEC1. **Check the net, then fix** |
