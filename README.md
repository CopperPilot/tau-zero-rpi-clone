# Tau Zero: a 65 × 30 mm quad-core SBC with 32-bit LPDDR4, routed by CopperPilot

![Tau Zero, 3D view](docs/images/render_iso.png)

Tau Zero is a Raspberry Pi Zero-sized single-board computer: an Allwinner H616 quad-core Cortex-A53 SoC with 1 GB of
32-bit LPDDR4 on a 65 × 30 mm, 10-layer HDI board. [CopperPilot](https://copperpilot.ai)'s agents designed it in KiCad
10, from the schematic to the last routed net. The routing of the LPDDR4 interface is the point of this repository; the
story is in the blog post
[How CopperPilot routes LPDDR4, and how it knows good routing from bad](https://copperpilot.ai/blog/lpddr4-routing-pi-zero-sized-board-ai-agent).

**Status: designed, not built; under revision after review.** KiCad DRC reports 0 unconnected items and 0 errors on the
board as saved, and ERC reports 0 errors. A first external review found real problems (too many via types, DDR pairs
without impedance control or length matching, decoupling); they are answered, with measurements, in
[REVIEW.md](REVIEW.md), and a re-route is in progress. The board has not been fabricated, assembled or powered on (see
[What is not done](#what-is-not-done)).

## What is on the board

| | |
|---|---|
| SoC | Allwinner H616, quad-core Cortex-A53 (TFBGA-284, 0.65 mm pitch; pin-compatible with H618) |
| Memory | 1 GB LPDDR4, 32-bit (SK hynix H9HCNNN8KUMLHR-NME, FBGA-200, LCSC C2912103) |
| Power | X-Powers AXP313A PMIC, SY8089 3.3 V buck |
| Boot | 16 MB SPI NOR (Winbond W25Q128JV) and microSD |
| Wireless | AP6256 Wi-Fi 5 + Bluetooth 5.0 module, U.FL antenna connector |
| I/O | mini-HDMI, two USB-C, 40-pin GPIO header, 24-pin expansion FPC |
| Board | 65 × 30 mm, 10 copper layers, 1.6 mm, parts on both sides |
| Parts | 181 footprints, 176 placements (31 top, 145 bottom), 59 BOM lines, every one an in-stock LCSC part |

![Top](docs/images/render_top.png)
![Bottom](docs/images/render_bottom.png)

## The LPDDR4 routing

All 61 DDR nets (four byte lanes of DQ/DM/DQS, the CK pair and the command/address/control group) are routed, together
with the HDMI and USB pairs and the rest of the board.

![Before and after](docs/images/ddr_before_after.jpg)

Left: the same placement routed by FreeRouting on 6 layers; 24 of the 61 DDR nets were connected. Right: this board.

How the layers are used:

| Layer | Role |
|---|---|
| F.Cu | dog-bone fan-out under the SoC and the DRAM, short escapes |
| In1, In4, In8 | solid GND reference planes |
| In2 | DDR byte 3 and part of byte 0 |
| In3 | DDR bytes 0 and 2 |
| In5 | split power planes (1.1 V DRAM, 0.9 V core, 0.9 V system, 3.3 V) |
| In6 | DDR byte 2 and byte 3 breakout |
| In7 | DDR command/address bus with the CK pair coupled in the middle |
| B.Cu | DDR byte 1, decoupling |

![Stackup](docs/images/stackup.png)

Vias: 895 in total; 544 through, 319 blind (F.Cu–In1/In2/In3, In6/In7/In8–B.Cu), 32 buried (In3–In6), 78 inside SMD
pads (to be filled and capped). A blind or buried via blocks only the layers it crosses, which is what freed the
channels under the two BGAs.

Per-layer pictures of the DDR groups are in [`docs/images/`](docs/images/) (`layer_*.jpg`).

## How the routing was judged

CopperPilot's route-quality check measures what DDR routing should look like, with thresholds calibrated on open-source
DDR boards that route well:

- each byte lane runs as a ribbon on one layer (at least 70% of its copper outside the ball field);
- every net in a lane takes the same number of vias, and no more than its ends need;
- differential pairs stay on one layer and side by side (each half beside its partner for at least half its length);
- no copper at angles other than 0/45/90° (at most 2% of a net), no loops or detours (a warning above 1.6× the
  shortest octilinear path, an error above 2.5×);
- at most two width changes along a net: neck down inside the ball field, widen once at its edge;
- length matched with tidy meanders in a tuning zone, against the SoC vendor's delay limits.

On this board the check still reports 39 findings (it reported 52 on the FreeRouting board, where only 24 DDR nets were
routed at all): some lanes have less than 70% of their copper on their main layer (byte 0 is split between In2 and In3,
byte 2 between In3 and In6), a few nets take more vias than their ends need, and 15 nets are longer than 1.6× their
shortest path (2 of them above 2.5×). They are listed by `rea-hw route-quality`.

## What is not done

See [REVIEW.md](REVIEW.md) for the review findings and the re-route's progress.

- **Not built.** No board has been fabricated, assembled or powered on.
- **No length tuning yet.** The DDR nets are routed but not length-matched: DQ-to-DQS and CA-to-CK mismatches are
  several millimetres, far outside the LPDDR4 delay limits. Tuning is the next step.
- **HDI fab.** The board needs stacked blind and buried vias (3+N+3-style HDI) and filled, capped via-in-pad. Not every
  low-cost fab offers this; it costs noticeably more than a through-via 10-layer board. Estimated cost at JLCPCB:
  [fab/QUOTE.md](fab/QUOTE.md).
- **Impedance and decoupling.** DDR pairs are at the default width (98 to 109 ohm differential) and several decoupling
  capacitors are too far from their balls; both are fixed in the re-route (see [REVIEW.md](REVIEW.md)).
- **Silkscreen.** Reference designators are hidden on this dense board; use the BOM and placement file for assembly.
- **Software.** No device tree or bring-up has been done. The H616/H618 is supported by mainline U-Boot and Linux.
- **DRC warnings** (not errors) remain: tracks not centred on vias, library footprint mismatches, 17 dangling vias,
  13 same-net vias closer than the hole-to-hole rule, 4 co-located holes (stacked blind/buried vias), 16 silk-over-copper.

## Files

| Path | What |
|---|---|
| `hardware/` | KiCad 10 project: schematic (6 sheets), PCB, symbol/footprint libraries and 3D models |
| `fab/tau-zero-rpi-clone-gerbers.zip` | Gerbers and drill files for all 10 layers, one drill file per blind/buried span |
| `fab/tau-zero-rpi-clone-bom.csv`, `-cpl.csv` | BOM with LCSC part numbers and pick-and-place (JLCPCB format) |
| `fab/tau-zero-rpi-clone.step` | 3D model of the assembled board |
| `fab/QUOTE.md` | cost estimate for 5 assembled boards at JLCPCB, line by line |
| `REVIEW.md` | first external review: findings, fixes, measurements |
| `fab/tau-zero-rpi-clone-schematic.pdf` | schematic as PDF |
| `docs/images/` | renders, routing pictures, charts |

## License

CERN Open Hardware Licence Version 2, Strongly Reciprocal (CERN-OHL-S-2.0). See [LICENSE](LICENSE).

Designed by CopperPilot's agents. Questions and review comments are welcome as issues.
