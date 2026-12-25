
## 2026-12-22 - Edge placement promoted (f9cb74f3)
Rerouted the v299 edge candidate (plane taps, join at 0.11 mm per REA v303, snap-vias v302, tidy) and promoted it. DRC 0 errors, 130 opens (was 131), parity 0, ERC 0. Parts within 1 mm of the edge 39 -> 4; SMD near THT 93 -> 66. JLCDFM 798/829 -> 820/833 (pad-spacing counts same-net vias). Evidence: docs/rescope/edge-v303/. REA PR #168.

## 2026-12-22 (2) - Power branches, 117 opens (4cbf8921)
REA v304-v306 (#169-#171): spacing gate orients two-pad bodies (36 -> 31 pairs; ED20-27 were false), placer keeps JLC body spacing, join --width/--via. Board: DRC 0 errors, 117 opens (was 130), parity 0, ERC 0; JLCDFM 821/848. Evidence: docs/rescope/power-branches-v306/.

## 2026-12-23 — Stored fills and HDMI protection (4756bbf7)
[Evidence](docs/rescope/hdmi-v308/README.md). Saved DRC errors 360 → 0, warnings 98 → 59, opens 117 → 105. Eight real joins and four orphan markers removed. REA v307/v308 merged. Fabrication hold.

## 2026-12-23 — Fitted pin audit and AP6212 geometry (7db88c03)
[Evidence](docs/rescope/parts-v310/README.md). Corrected 10 symbol issues and verified the 143 memory and radio pins. 105 opens, 59 dangling vias. JLCDFM 802 dangers and 860 warnings. Hold.

## 2026-12-26 — In3 low-speed channels, 22 opens (b623370f)
[Evidence](docs/rescope/in3-v398/README.md). From cbfc9b15: opens 26 → 22, DRC 0 errors and 0 warnings (saved and refilled), parity 0, no new high-speed problems, 0 plane misses, RF untouched. REA v395–v398 (#260–#263). Hold.

## 2026-12-26 (2) — DDR/DFM widening (4e700e7f)
[Evidence](docs/rescope/widen-v399/README.md). 22 opens, DRC 0/0 saved and refilled, ERC 0, parity 0. board.ddr 74 → 73, DDR length in band 23.5 → 111.7 mm, high_speed 12 → 11, ≤ 0.10 mm track length 2492 → 1096 mm. JLCDFM same-day 893/930 → 908/1068 (capped samples; annular ring 300 is a new JLC check, cbfc9b15 too). REA v399 #264. Hold.

## 2026-12-26 (3) — Wi-Fi LPO TCXO fitted (c16de468)
[Evidence](docs/rescope/lpo-tcxo/README.md). Y3 is now the Epson TG-3541CE (C1987384, ≈ ±10.4 ppm, was ±43 ppm against the AP6212's ±30 ppm), plus CW27 100 nF. 22 opens, DRC 0/0 saved and refilled, ERC 0, parity 0. Gates identical (ddr 76, high_speed 11), no rail splits or joins, RF untouched. Firmware holds WL_REG_ON low ≥ 1 s for the TCXO's start-up. Hold.

## 2026-12-26 (4) — LPO tap spacing (84fc3205, REA v400)
[Evidence](docs/rescope/lpo-tcxo/README.md#follow-up-tap-spacing-board-84fc3205-rea-v400). JLCDFM on c16de468 found 17 new Pad spacing dangers: +3V3 taps 0.05 mm apart. REA v400 (#265) keeps same-net via lands 0.15 mm apart and saves fills after plane-taps. Re-tapped: JLCDFM dangers 918 → 902 (Pad spacing 19 → 3), DRC 0/0 saved and refilled, 22 opens, ERC 0, gates identical. Hold.

## 2026-12-26 (5) — JLC 0.15 mm via option confirmed on the quote page (84fc3205)
[Evidence](docs/rescope/jlc-drill/README.md). JLC's quote page offers 0.15mm/(0.25/0.3mm) vias for this board: +$33.57, with the Kelvin test and TG155 forced. 5 bare PCBs come to $85.70 (7–8 days) with the 3313 stack and epoxy filled and capped vias. Quote only, nothing saved. R1.05 closed. The 0.07 mm inner rings in JLCDFM are that via class. Open: 90 vias within 0.10 mm of an SMD pad edge. Hold.
