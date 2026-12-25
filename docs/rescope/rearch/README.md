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
