# Tau Zero: a 65 × 30 mm quad-core SBC with 32-bit LPDDR4, routed by CopperPilot

**[Actual trace impedances and 720 layer orders](docs/compact-radio/checks/v251/README.md)** · REA v251 · Fabrication and assembly hold

**[H19 antenna window, RF return and JLCDFM recheck](docs/compact-radio/checks/v249/README.md)** · REA v249 · Fabrication and assembly hold

**[G20 radio regulator components, copper and residual capacitance](docs/compact-radio/checks/v248/README.md)** · REA v248 · Fabrication and assembly hold

**[F5 CYW43438 package exclusions and factory recheck](docs/compact-radio/checks/v247/README.md)** · REA v247 · Fabrication and assembly hold

**[M19 land patterns, bypass, USB shell gaps and factory results](docs/compact-radio/checks/v246/README.md)** · REA v246 · Fabrication and assembly hold

**[Previous A11 common Wi-Fi supply, sleep clock and engineering checks](docs/compact-radio/checks/v243/README.md)** · REA v243 · Fabrication and assembly hold

**[Previous D16 power copper, electrical margins and factory checks](docs/compact-radio/checks/v242/README.md)** · REA v242 · Fabrication and assembly hold

**[Voltage at the load, copper losses and cable allowance](docs/compact-radio/checks/v240/README.md)** · REA v240 · Fabrication and assembly hold

**[Previous E1 HDMI clock, reference coverage and factory checks](docs/compact-radio/checks/v239/README.md)** · REA v239 · Fabrication and assembly hold

**[Power sequencing and the Wi-Fi startup conflict](docs/compact-radio/checks/v238/README.md)** · REA v238

**[Previous P8 escape and verification](docs/compact-radio/checks/v237/README.md)** · [Previous T0 placement](docs/compact-radio/checks/v235/README.md) · Fabrication and assembly hold

**[Memory escape and parts estimate for five boards](docs/compact-radio/checks/v234/README.md)** · [Maximum package dimensions and clock clearance](docs/compact-radio/checks/v233/README.md) · Engineering trials

**[REA v232 · drill, HDMI protection and factory trials](docs/compact-radio/checks/v232/README.md)** · Engineering hold

**[Current engineering queue and power analysis](docs/compact-radio/checks/v231/README.md)** · REA v231 · Fabrication hold

**[Release checklist and measured findings](docs/compact-radio/CHECKLIST.md)** · Engineering hold · REA v230 · [Previous evidence and open risks](docs/compact-radio/checks/v230/REVIEW.md)

**Current HDI review.** [Placement and stack experiments](docs/compact-radio/HDI.md) supersede the earlier spacing counts.

**Engineering hold.** Open the [current KiCad 10 project](hardware/tau-zero-rpi-clone.kicad_pro) with its [local libraries](hardware/). The files under `fab/` belong to the [historical design](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/a1e55ef4dfc4a1b7d664b38bb2c01ec2f909c97d/hardware). Do not order them against this revision.

**Preliminary factory-tool review.** See the [JLCDFM results](docs/compact-radio/JLCDFM.md) for the corrected CPL origin, rotation trial and remaining CAM questions. The earlier outline-relative CPL is superseded.

**Prototype and production blocked.** The [memory escape review](docs/compact-radio/ESCAPE.md) shows how the Hynix package now clears the fixed GPIO header. KiCad and the local package comparison pass. Assembly spacing, signal integrity and power checks remain open. Run `python tools/check_memory_body.py` and both REA v238 reviews before considering release.

The 65 × 30 mm, ten-layer design uses 201 top-side placements, a 2.4 GHz CYW43438 radio with Bluetooth, an onboard antenna, a 2.5 A input eFuse and a default-current USB-C host with a nominal 0.83 A limit. Assembly spacing, high-speed routing, H616 timing, RF and power validation remain open. No fabrication, assembly or bring-up has taken place.

## Power

Use a USB-C supply rated 3 A that holds at least 4.845 V at the TYPEC1 plug under load. The USB host port, the FPC and the 40-pin header share **2.9 W**, 5 V and
3.3 V pins together. 1 A counts as 5.7 W on the USB port or a 5 V pin of the FPC or the header, and 4.3 W on a 3.3 V pin. A 500 mA USB device uses all of it. The board does not enforce
this: above it the input eFuse can trip and the whole board resets. The 5 V pins of the FPC and the header share a current limiter (U9) and take at most 0.52 A together, at any plug voltage.

**The board can NOT be powered through the 40-pin header.** This differs from a Raspberry Pi. The 5 V pins are outputs only. HATs that feed 5 V back (UPS, battery, PoE) are not supported: they do not start the board, and push current into its USB and HDMI supply.

**Never plug a cable, a HAT or an accessory into J1 or the header while the board has power**: the limiter is too slow for that, and USB and HDMI lose their 5 V. Table and examples: [firmware/BRINGUP.md](firmware/BRINGUP.md), "FPC connector J1". Calculated, not measured.

## Historical design and routing study

The following images, BOM, measurements and cost estimate describe the earlier two-sided design. The [current routing log](docs/compact-radio/README.md) tracks the first-order HDI revision.

![Tau Zero, 3D view](docs/images/render_iso.png)

Tau Zero is a Raspberry Pi Zero-sized single-board computer: an Allwinner H616 quad-core Cortex-A53 SoC with 1 GB of
32-bit LPDDR4 on a 65 × 30 mm, 10-layer HDI board. [CopperPilot](https://copperpilot.ai)'s agents designed it in KiCad
10, from the schematic to the last routed net. The routing of the LPDDR4 interface is the point of this repository; the
story is in the blog post
[How CopperPilot routes LPDDR4, and how it knows good routing from bad](https://copperpilot.ai/blog/lpddr4-routing-pi-zero-sized-board-ai-agent).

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
| Parts | 181 footprints, 176 placements (31 top, 145 bottom), 59 BOM lines, three direct LCSC availability exceptions |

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

## Historical limitations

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
- **Historical DRC** recorded 342 warnings including tracks not centred on vias, library footprint mismatches, 17 dangling vias,
  13 same-net vias closer than the hole-to-hole rule, 4 co-located holes (stacked blind/buried vias), 16 silk-over-copper.

## Files and revisions

| Path | What |
|---|---|
| `hardware/` | Current top-side KiCad project with all six sheets, libraries and 3D models |
| Historical `fab/tau-zero-rpi-clone-gerbers.zip` | Gerbers and drill files for all 10 layers, one drill file per blind/buried span |
| Historical `fab/tau-zero-rpi-clone-bom.csv`, `-cpl.csv` | BOM with LCSC part numbers and pick-and-place (JLCPCB format) |
| Historical `fab/tau-zero-rpi-clone.step` | 3D model of the assembled board |
| Historical `fab/QUOTE.md` | cost estimate for 5 assembled boards at JLCPCB, line by line |
| `REVIEW.md` | first external review: findings, fixes, measurements |
| Historical `fab/tau-zero-rpi-clone-schematic.pdf` | schematic as PDF |
| `docs/images/` | renders, routing pictures, charts |

## License

CERN Open Hardware Licence Version 2, Strongly Reciprocal (CERN-OHL-S-2.0). See [LICENSE](LICENSE).

Designed by CopperPilot's agents. Questions and review comments are welcome as issues.
