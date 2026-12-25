# Wi-Fi LPO: Epson TG-3541CE TCXO fitted (board c16de468, 26 Dec 2026)

The old Y3 (SX1M32.768KM10F30TNN) totals ±43 ppm. The AP6212 needs ±30 ppm on its 32.768 kHz LPO (see
[boot-v385](../boot-v385/README.md)). This change fits the part chosen there: Epson TG-3541CE 32.7680KXA3
(LCSC C1987384, ≈ ±10.4 ppm), plus a 100 nF decoupler, CW27. Everything else comes from 4e700e7f.

## Pin audit (Epson TG-3541CE datasheet, 10-pad 3.2 × 2.5 mm)

| Pad | Function | Net on the board |
|---|---|---|
| 1 | OE (high = output on) | +3V3 (always on) |
| 2 | VCC | +3V3, CW27 100 nF at about 1 mm |
| 3 | TEST (tie to VCC) | +3V3 |
| 4 | OUT, CMOS 32.768 kHz | WL_LPO_OSC → RW9/RW10 divider → WL_LPO (AP6212 VDDIO level, as before) |
| 5, 7, 8 | TEST (tie to GND) | GND |
| 9 | GND | GND |
| 6, 10 | NC | no connect |

The schematic symbol keeps the old symbol's pin positions (OE, GND, OUT, VCC), so no wire moved. Its TEST pins
are hidden and stacked on VCC/GND. Netlist and PCB pads match: ERC 0/0, schematic parity 0.

## Wi-Fi sequencing

OE is tied high, so the TCXO runs as soon as +3V3 is up, before the SoC drives WL_REG_ON/BT_REG_ON. The
TG-3541CE start-up time is up to 1 s (3 s worst case), so firmware keeps WL_REG_ON low ≥ 1 s after +3V3
(boot-v385, device-tree `post-power-on-delay-ms`). There's no board-side gate on this.

## Layout

- Y3 moved 8.8 mm on B.Cu, to (118.84, 112.76). It needed REA `move-part`: nothing fits at the old spot.
  CW27 is at (118.04, 110.56).
- REA `plane-taps` (+3V3, GND) placed 9 vias. `join` routed WL_LPO_OSC; `tidy` removed 2 stubs.
- Silk: the LCSC/MPN fields are hidden (board convention). I removed the EasyEDA pin-1 dot that sat on pad 1,
  and shortened the outline segment over CW27, in the board and in `lcsc.pretty`, so there's no library mismatch.
- RF_LINE / antenna tracks are identical to 4e700e7f (18 items).

## Checks

| Check | 4e700e7f | c16de468 |
|---|---|---|
| DRC saved / refilled ([json](drc-refill.json)) | 0 err, 0 warn | 0 err, 0 warn |
| Opens | 22 | 22 (same nets, no LPO) |
| Schematic parity | 0 | 0 |
| ERC ([json](erc.json)) | 0 / 0 | 0 / 0 |
| `board.ddr` / `board.high_speed` findings | 76 / 11 | 76 / 11 (identical sets) |
| Rail islands, Y3/CW27 excluded (saved, refill) | — | 0 splits, 0 joins, 0 net changes |
| BOM | — | Y3 → C1987384; CW27 → C85923 (with the 100 nF line) |
| CPL | — | Y3 (118.843, −112.760) bottom, CW27 (118.043, −110.560) bottom |

The 76 `board.ddr` findings are from the gate on current REA main; 4e700e7f gives the same 76.

## Pipeline gap

REA has no part-swap command. The swap was done by hand with scripts: symbol (keeping the pin anchors), footprint
(keeping the path and side) and nets, and the footprint's own silk needed cleaning after placement. That's a
candidate `swap-part` tool. The fabrication hold stays.

## Follow-up: tap spacing (board 84fc3205, REA v400)

JLCDFM on c16de468 ([json](jlcdfm-c16de468.json)) gave 918 dangers / 1070 warnings; 4e700e7f gave 908 / 1068. The
whole change was "Pad spacing", with dangers 2 → 19. They came from three +3V3 taps by Y3 pads 1/2 and CW27 pad 1,
0.45 mm vias 0.05 mm apart edge to edge. KiCad has no same-net rule for them. REA v400 (#265) keeps same-net via
lands 0.15 mm apart and saves fills after `plane-taps`. Those taps and the pad-3 tap were removed, then
`plane-taps --nets '+3V3'` re-run: 4 placed, 0 refused.

| Check | c16de468 | 84fc3205 |
|---|---|---|
| Same-net via pairs < 0.10 mm land gap | 3 | 0 |
| DRC saved / refilled ([json](drc-refill-84fc3205.json)) | 0 / 0 | 0 / 0 |
| Opens / parity / ERC | 22 / 0 / 0 | 22 / 0 / 0 |
| `board.ddr` / `board.high_speed` | 76 / 11 | 76 / 11 |
| Rail islands (saved) | — | 0 splits, 0 joins |
| RF tracks | — | identical |
| JLCDFM danger / warning ([json](jlcdfm-84fc3205.json)) | 918 / 1070 | **902** / 1084 |
| JLCDFM Pad spacing danger | 19 | 3 |

The warning total rises by 14 because the 16 Pad spacing pairs moved from danger to the 0.10–0.15 mm warning band.
The other 17 checks are unchanged. JLCDFM totals are capped samples, so the per-check counts are what to compare.
