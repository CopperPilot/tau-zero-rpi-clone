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

## DDR gate, 25 Dec (evening): placement P4 fails command/address

Scratch boards: `/media/NG/hs-routing-2026-12-04/rearch-scratch/rc/` (s6-esc = start, DRC 0, 381 opens).

Changes made before routing (all DRC 0):
- Strip decaps CD2/4/5/6/7/8/10/11/12 moved onto UD1's existing outer-column +1V35/GND via pairs; the 24 vias in
  UD1's depopulated middle channel are gone (`scripts/chanfree.py`).
- RD6 (RST_N pull-down) moved to B.Cu just north of UD1, tied to balls T2/T1 (`scripts/rd6.py`); its old F.Cu
  trace ran diagonally over UD1 through the byte lanes.
- Open escapes that the seal guard protected were connected outside the DDR field: DDR_RST_N, REXT, TV_OUT, +1V8,
  USB3_DP/DM (USB3 needs its pair width and skew redone in phase 4).

| Run | Bytes (22) | CA+CK+CTRL (27) |
|---|---|---|
| all groups, one run (CA routed first) | 6 | 14 kept |
| bytes first, In2 only | 8 | - |
| bytes first, all layers | 20 | 2 |
| bytes first, kept off the CA area | 18 | 10 |
| CA first, kept out of the byte corridor | - | 14 |

Command/address alone, with no bytes on the board, does not route. The H616 and DRAM CA ball orders do not match:
181 of 378 CA pairs cross as straight lines (B.Cu rot 0). The other orientations: B.Cu rot 180 gives 112, top
rot 0 gives 157, top rot 180 gives 233. An annealed split over three layers still leaves 29 same-layer crossings.

The pin mapping is verified: all 50 H616-to-DRAM connections (DQ and CA, including the scrambled SA* names)
are identical to Kononenko's H616_DDR3 board (CERN-OHL-P, 4 layers, through vias 0.35/0.15). The only
differences are his rank-2 signals SCS1/SODT1/SCKE1 to DRAM NC balls L1/J1/J9. So the standard DDR3 PHY
table applies.

Both chips on top (Kononenko's arrangement, DRAM on U1's DDR side) does not fit. The DRAM would sit south of U1
and needs U1 moved about 5.2 mm north. The top band between the fixed TYPEC2 (ends x 144.9) and HDMI1 (starts
x 157.1) is 12.2 mm, and U1 is 14.9 mm. A top-side DRAM east of U1 would have about 8.4 mm before TF1, for a
9 mm part.

Placements tried: P1-P3 (DRAM stacked under U1: fan-out blocked by the 40-pin header pins and overlapping
ball fields), P4 (beside U1 on B.Cu: CA unroutable as above), and both-on-top (does not fit). This meets
the goal's three-placement stop rule.

Follow-up (option A probe, same night): USB1/USB2 escapes (U1.M19/M20/K20) also sealed by CA and were joined outside
the DDR field first (s16-usb, 369 opens, DRC 0). CA routed by destination side, east columns first (13 nets: 8 kept),
then west columns (14 nets: 1 kept). The U1-UD1 strip has to carry the 27 CA nets plus the USB1/2/3 escapes, and
no automatic order gets past about 10-19 CA nets. Option A is now hand routing only.

## Custom CA map in U-Boot (26 Dec): tried on scratch, does not pass

**What the H616 driver allows.** In mainline U-Boot `arch/arm/mach-sunxi/dram_sun50i_h616.c`, `mctl_phy_init()`
writes the 27-byte `phy_init[]` to PHY registers 0xc0 + 4*i. Kconfig offers only `DRAM_SUNXI_PHY_ADDR_MAP_0`
(H313/H616/H618/A133) and `_1` (H700). Decoding map 0 (DDR3) against our verified wiring shows a full crossbar:
physical CA pin i carries logical signal `phy_init[i]`. Fourteen checks agree, for example SA0 (i=0) -> 0x07 = A7,
SA1 -> 0x0b = A11, SA4 -> 0x0d = A13, SA10 -> 0x03 = A3, SA13 -> 0x0c = A12, SA15 -> 0x06 = A6, SA16 -> 0x0f = A15.
The decode also pins SACT=22, SBA1=19, SCS0=23, SODT0=24 and SCS1=25. The logical codes it gives: A0-A15 =
0-15, WE=16, BA1=19, BA2=20, CAS=21, RAS=22.
- Safely remappable: A0-A15, BA1, BA2, RAS, CAS, WE over the 21 balls SA0-6, SA8-16, SACT, SBA1, SCS0, SODT0,
  SCS1.
- Kept fixed: BA0 (SBG0) and CS/ODT (SBG1/SODT1), whose PHY index the decode cannot pin down, plus CK, CKE and
  RST, which are not in the table.
- Cost: a U-Boot patch with a board-specific table, and Allwinner/vendor boot0 images could no longer bring up
  the DRAM.

**Trial.** `ca-remap/opt.py` annealed the 21-signal assignment from 171 straight-line crossings (including
crossings with the fixed signals) and 172 mm to 58 crossings and 166 mm (`assign.json`). `apply.py` re-netted the
U1 balls and their escape copper on scratch board s16-usb, giving r0-remap (DRC 0, 369 opens).

| CA run (26 nets) | original map | remapped |
|---|---|---|
| kept out of the byte corridor | 14 | 13 |
| south side open (bytes not routed) | 19 | 19 |

The DDR gate does not pass with the remap. Its limit is escape capacity, not crossings: about 27 nets must leave
U1's south-east CA rows and enter UD1's CA half, one track per channel between through vias on F/In2/B. The channel
demand is the same for any ball-to-signal assignment; a remap only removes crossings. The plot shows CA alone
filling the corridor south of U1 and winding through UD1's byte half. The schematic is unchanged, and no U-Boot
table check was added, because the remap was not adopted.

## P5: DRAM on the bottom under the microSD socket (MangoPi MQ-Quad style), 26 Dec 2026

Scratch only (`/media/NG/hs-routing-2026-12-04/rearch-scratch/rd`); the real board is unchanged.

- UD1 on B.Cu, rot 0, at (170.4, 105.5), 10.6 mm from the east edge instead of 9 mm: at 9 mm its vias land in TF1's
  `cross` rule area (F.Cu: no vias, tracks or fill); at 170.4 the DRAM's empty middle columns sit under that strip.
- U1 moved 3 mm east, along with its bottom-side parts. HDMI1 at the Pi Zero position (12.4 mm from the edge) runs into the bottom-side buck
  (U3/L2, C40/C41, RH2/3/14, ED8, RC4), so HDMI1 stays where it is; the DDR result doesn't depend on it.
- Decoupling, SD and misc parts moved by a placer (`p5/place.py`), DDR fan-out on both chips, plane taps: DRC 0.
- Yuzuki Chameleon (CERN-OHL-S) was used as a reference only: 6 layers with signals on all four inner layers. Our
  JLC06161H stackup has three layers fit for controlled-impedance signals (F, In2, B).

| run | routed |
|---|---|
| all DDR groups together, seal guard on | 37 nets rolled back (seals of SD escapes + DRC) |
| all DDR groups together, seal guard off, no verify | 28 / 48 (byte 0: 0/9 + DQS0, CA: 10 failed) |
| bytes first, then CA (separate runs) | byte0 5/11, byte1 8/10, CK+CA 9/26 |

Why: with U1 turned a quarter turn (HDMI balls east), all 50 DDR balls face south (y 105-108.4), bytes at the west
end. The DRAM is 12-25 mm east under TF1. Every DDR net has to go south and then east through the 4.5 mm strip
between U1's last row (y 109.2) and the GPIO header (y 113.85). It shares that strip with the SD and USB escapes.
Byte 0 sits innermost at both chips (inside byte 1 on U1, in rows E-H of UD1), and fails even on an empty field.
Images: `p5/rd2-{F,In2,B}.Cu.png`.

## P6: H616 back at KiCad 90, DRAM still under the microSD socket, 26 Dec 2026

Scratch only (`rearch-scratch/re`); the real board is unchanged.

- U1 and its 19 bottom-side parts turned back to KiCad 90 about U1's centre (`p6/p6.py`): the DDR balls face east
  toward UD1 (DQ x 153.6-156.8 / y 106.1-109.3, CA y 96.3-101.5), and the HDMI balls face north in lane order HTX2,
  HTX1, HTX0, HTXC from west to east (the same order as HDMI1's pads). CS12 moved off U1's corner. DRC 0.
- UD1 rotation by straight-line crossings (`p6/ud1cross.py`): rot 0 has 238 crossings, all inside a group (no
  byte line crosses a CA line); rot 270 has 347, rot 90 has 558, rot 180 has 899. Kept rot 0.
- Fan-out: U1 175 vias, UD1 63 vias, no ball blocked. The two UD1 vias in TF1's `long` keep-out were removed and
  re-linked on B.Cu. 205 plane taps. DRC 0.

| run (v404 unless noted) | DDR nets connected | notes |
|---|---|---|
| DDR only, `--no-verify` | 40 / 49 | 10 DRC clearances (DQS0 via pair, CK/CA near HDMI1) |
| DDR only, v403, `--no-verify` | 41 / 49 | 24 `items_not_allowed` in TF1 keep-outs: fixed in REA v404 |
| SD + USB + DDR together, `--no-verify` | about 30 / 49 | 46 nets routed, 21 failed (19 DDR, SD D0/D2, USB3), 4 DRC |
| SD + USB + DDR together, verified | 11 kept | 35 rolled back (26 for sealing open escapes) |
| SD + USB joined first, then DDR | 3 | SD took the channel |

Where it jams: the SD support parts ED9, ED10, RC1, RC3 and CC2 sit on B.Cu at x 165.15, y 101.5-109.3. That is
the only way into UD1's west columns on B.Cu (F.Cu there is walled off by TF1's contacts at x 164.64). The SD lines
run from U1's south-centre balls to those parts and to TF1, so they cross the whole DDR fan on In2 and B.Cu
(`p6/rf9-B.Cu.png`, `p6/sdusb.png`). With SD left out, DDR alone reaches 40/49.
Images: `p6/rf6-*.png` (DDR only), `p6/rf9-*.png` (all together).

### P6b: SD parts on top, DDR alone (26 Dec, scratch)

ED9, ED10, RC1, RC3 and CC2 moved to the top side between U1 and TF1's contacts (ED9/ED10 at x 162.9, y 109.4 / 106.3;
DRC 0); nothing else moved. That frees B.Cu at UD1's west entry.

| run | DDR nets (of 49) | DRC errors |
|---|---|---|
| DDR group, REA v404 | 44 | 9 (3 = neck-down outside `neck_UD1`, fixed in REA v405) |
| DDR group, REA v405 | 41 | 0 |
| with SD lane + HDMI corridor reserved on F/In2 | 36 | 3 |
| the 13 failed nets first, then the group | 32 | |
| rip-up loop (router's fence diagnosis: unroute 3 fencers, route net, reroute fencers) | no gain | the fencers never come back |
| nets to UD1's east columns first / west columns first | 35 / 36 | (each half alone: 23/24 and 26/26) |
| west nets on B+F, east nets on In2+F | 27 / 29 | |

What blocks the last nets: 24 of the 49 nets end on UD1's east ball columns (x 172.0-173.6). On F.Cu they are barred
by the microSD keep-out strip over UD1's empty middle (`cross`), so they reach those balls through the 2.8 mm middle
channel on In2/B, or round the ends of UD1. The other 25 end on the west columns, and every one of them crosses
x 164.6-166.6 on In2/B (TF1's contacts wall off F.Cu there). Each half routes alone (23/24, 26/26); together they
need the same In2/B crossing, and with DDR 3W spacing and the 2-via budget per byte net the sequential router fills
it in an order that blocks the other half. Images: `p6/rh1-{F,In2,B}.Cu.png` (41/49, 0 DRC).

### P6c: DQ swaps within bytes, then CA remap (27 Dec, scratch)

Driver check (U-Boot `drivers/ram/sunxi/dram_sun50i_h616.c`): read calibration uses the DRAM's MPR pattern (on
every DQ), read/write training and per-bit deskew run per physical PHY bit, and there is no DQ map register, so a
swap within a byte is invisible to them. Write leveling is reported only on DDR3's prime DQs (DQ0 lower, DQ8
upper), so those two stay in place; DQS and DM are untouched.

| step | ordering measure | DDR alone (of 49) |
|---|---|---|
| none (v405) | straight-line crossings 238 (bytes 58) | 41, DRC 0 |
| 1a: DQ swaps chosen for fewest crossings (`swaps/dq-swaps-crossings.json`) | 221 (bytes 41; within byte 19 to 9 and 25 to 13) | 39 |
| 1b: DQ swaps chosen for gap order (`swaps/dq-swaps-order.json`) | 225 (bytes 45) | 41 |
| 2: + CA remap through U-Boot (21 signals, `swaps/ca-remap-assign.json`) | CA 174 to 47 | 35 |
| 2, bytes routed before CA | | 39 (remap) / 37 (no remap) |

WE_N, BA2, A9 and A10 fail in every run without the remap. With it, CA routes almost entirely (BA0 and ODT, which
the crossbar cannot move, fail) but its straighter routes fill UD1's surroundings down to row H on In2 and F.Cu
(`p6/rx1-ca.png`), and byte 0 then has no way in. Neither step reaches 49/49. The schematic, U-Boot and the real
board are unchanged.
