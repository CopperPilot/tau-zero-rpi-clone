# Re-architecture: H616 turned a quarter turn, DDR3L on the bottom (25 Dec 2026)

Branch `rearch/u1-rot-ddr-bottom`, from `rescope/6l-ddr3` at 0dc2e1a (board 84fc3205, kept as fallback with c16de468).

## Geometry check (verified)
- U1 KiCad 90 -> 0 (90 deg clockwise seen from top). HDMI balls then face east, north to south
  HTX2, HTX1, HTX0, HTXC (y 98.6 .. 100.6), and HDMI1 pads run west to east HTX2_P .. HTXC_N:
  correct lane order, no crossings.
- All 50 DDR signal balls of U1 face south (y 105.1 .. 108.4): DQ bytes to the west (centroid x 145.1),
  command/address to the east (x 152.6).

## Placement trials (fan-out U1,UD1 at 0.30/0.15 mm through vias, --vip-fallback)
| Trial | UD1 (B.Cu) | Balls with no via room (U1 / UD1) |
|---|---|---|
| P1 | stacked under U1, rot 90, 4.2 mm overlap | 19 / 21 |
| P2 | stacked, maximum separation, rot 90 | 6 / 9 |
| P3 | stacked, rot 270, x 148.3, decaps placed | 11 / 16 |
| **P4** | **beside U1 to the south-east, rot 180, (159.65, 107.3)** | **0 / 0** |

Stacking UD1 under U1 cannot work with through vias only: U1's top edge is held at y 96.85 by the
USB-C and HDMI courtyards, and UD1's bottom edge at y 113.87 by the 40-pin header pins, so the two
ball fields overlap by 2-3 rows and every via in that band lands on the other chip's pads.
P4 keeps the DRAM on the bottom (your decision) but beside U1, in the strip between U1 and the microSD
contacts (x 155.9 .. 163.4, under the free top area below HDMI1).

- U1 (148.3, 102.85) F.Cu, KiCad 0. UD1 (159.65, 107.3) B.Cu, rot 180, long axis north-south.
- DRAM decaps CD4-CD8, CD10-CD12 on top over UD1's depopulated middle columns (no vias there);
  CD1 10 uF beside it; RD6 (DDR_RST_N pull-down) south of it.
- Manhattan ball-to-ball DDR lengths: 5.7 .. 23.5 mm (mean 14.7).
- HDMI balls (NE corner of U1) to HDMI1 stay north of UD1 (y < 100.9).
- Fan-out: U1 175 vias, UD1 63 vias, no ball left without room.
- DRC of the placement: 0 errors (3 silk warnings). With the fan-out and refilled zones: 0 errors.

Renders: `p4-top.png`, `p4-bottom.png`.

## Known follow-ups
- XS1 (24 MHz crystal), flash and other U1 satellites still sit where U1 used to be: move in phase 4.
- Power distribution zones on In4 ("DDR3L distribution", "CPU distribution") are drawn for the old
  placement: redraw before routing power.

## Checkpoint 2: HDMI routed, DRAM rotated to rot 0 (board 53f1f5ff)

DRC 0 errors (refilled), ERC 0, schematic parity 0, 400 opens (everything except HDMI is unrouted by design).

**Net classes were the ~60 ohm root cause.** On JLC06161H-3313, 50 ohm needs 0.15 mm on F.Cu/B.Cu and 0.13 mm on
In2. 100 ohm differential is 0.12 / 0.15 mm. The old DDR classes were 0.12 mm (56 ohm outer) with 0.09 mm neck-downs
(61-64 ohm). The classes are now DDR single-ended 0.13 mm and pairs 0.12 / 0.15 mm; no limit changed. REA v401
(#266) now flags such classes before routing.

**HDMI gate half: PASS** (hand-drawn, `scripts/hdmi_draw.py`, view `hdmi-zoom.png`)
| Pair | P mm | N mm | skew mm | layer | Zdiff |
|---|---|---|---|---|---|
| HTX2 | 8.173 | 8.141 | 0.032 | F.Cu, 0.12 | 107 ohm |
| HTX1 | 9.444 | 9.408 | 0.036 | F.Cu, 0.12 | 107 ohm |
| HTX0 | 11.911 | 11.884 | 0.028 | F.Cu, 0.12 | 107 ohm |
| HTXC | 13.087 | 13.051 | 0.036 | F.Cu, 0.12 | 107 ohm |
Limits: skew <= 0.15 mm, 100 ohm +-10%. No vias, F.Cu over solid In1 GND.
- All eight balls exit east at a 0.325 mm pitch; the pairs are nested L-shapes into the connector pins.
- The TPESD clamps ED20-ED27 sit beside each line, with their GND pad on the connector's own GND-pin line (both
  0.4 mm pitch). A GND via fence at y 98.85 runs between the pairs. The four DRAM corner vias moved inward to keep
  the band free.

**DRAM orientation.** UD1 is now rot 0 (bytes at its south end, beside U1's south-west bytes; CA at its north end,
beside U1's CA). With rot 180, every byte crossed CA and hs-route stalled.

**DDR (in progress, not on this board).** Best automatic result so far: 34 of 49 DDR nets with 0 DRC errors.
The seal guard rolls back routes that cut off other pads. Fixes so far:
- plane taps before routing;
- every DDR ball and every U1 east-edge ball (USB, TV_OUT, HSDA, LINEOUT, REXT, SZQ) fanned out to a via;
- DDR_CTRL routed first;
- REA v402 (#267) removes the zero-length tap stubs.

Still open: B0/B1 lanes into UD1's south half (the top decap strip's tap vias fill UD1's depopulated escape
channel), and four CA balls in U1's south-east corner. Next: hand-planned byte lanes, as for HDMI.

**R40** is now 45.3k (C26980, 1%), on the schematic and the PCB: 3V3 buck 3.42 -> 3.318 V (SY8089 Vfb 0.6 V, R41 10k).
