# HDMI and the 26 opens: routing alone cannot close them (24 Dec 2026, board cbfc9b15)

The board is unchanged. This folder records why the remaining opens did not yield to the router, and what has to
move first. REA v384 ([#249](https://github.com/CopperPilot/rea-hardware/pull/249)) came out of this work.

## The 26 opens

`rea-hw why-open` on cbfc9b15 ([why_open.json](why_open.json)) puts them in three groups:

| Group | Opens | What stops them |
|---|---|---|
| HDMI TMDS (HTX0/1/2/C, P and N) | 8 | The whole U1-to-clamp run (~22 mm) is missing. Every chain ends at HDMI_CEC: "no way found (fixed copper or pads)" |
| Low-speed GPIO, UART, SPI, PCM, IR, UART0_RX | 12 | Every chain ends at UART0_TX_PH0: "no way found" |
| USB3_DM/DP, PMU_IRQ_N, EPHY (4), HSDA | 6 | Fixed power copper (+3V3_VCC_IO, +0V9_VDD_SYS) or chains through RF_LINE |

## What was tried (scratch copies only)

| Attempt | Result |
|---|---|
| `join HTX*` (keep copper, 0.11 mm and net-class clearance) | 0 of 8 routed |
| `join HTX*` with `--may-move auto`, DDR/USB/power kept | 0 of 8 after 238 s |
| FreeRouting on the 33 low-speed nets after unrouting them | 55 → 53 opens and 12 new DRC errors. FreeRouting sees 655–773 "pre-existing violations" on a board KiCad passes clean, so it cannot work around this board's copper. Discarded |
| Free In2.Cu (unroute CEC, DDC, HPD, TYPEC2 CC, audio, TV_OUT), `hs-route HTX*` | 0 of 4 pairs. The U1 side and the connector side are separate regions on the search grid |
| `fanout U1 --nets HTX*` after unrouting the blockers v384 names | 6 of 8 balls get a via. D21 and F21 are blocked by RF_LINE. `hs-route` still finds no path: the connector end is sealed |

## Why (geometry)

![corridor](corridor.png)

1. **U1 end.** The HDMI balls are the top-left corner of U1 (rows 19–21, columns C–F). Directly above them on
   F.Cu are TYPEC2's pads; the gap from those pads to U1's row 21 is about 1.1 mm, or about 0.9 mm of usable copper
   after clearances. The Wi-Fi RF line (RF50, 0.155 mm, 0.15 mm clearance) takes about 0.46 mm of it. Four TMDS
   pairs need about 2 mm. ([u1_corner.png](u1_corner.png))
2. **The RF line can't avoid the HDMI exit.** UW1.2 (133.4, 101.9) feeds ANT1 at (146.6, 91). The two USB-C
   receptacles cover the top edge from x 125 to 146 mm, so its only path is between TYPEC2 and U1, across the HDMI
   exit. HDMI and RF can cross only on different layers. ([rf_line.png](rf_line.png))
3. **Inner-row HDMI balls have no free via spots.** They are ringed by HSCL, LINEOUTL/R, TV_OUT, HCEC and HHPD
   copper, power and GND vias, and the part RS2. U1 pads are 0.256 mm, below JLC POFV's 0.35 mm minimum, so
   via-in-pad is out.
4. **DDR sits between U1 and HDMI1** (x 145–158) and fills F.Cu with length-tuned copper.
5. **Connector end.** The ESD clamps (ED20–ED26, y ≈ 98.4 mm) have a row of GND through-vias right behind them
   (y ≈ 99 mm). Every exit from the clamp row is closed on all layers. ([connector_end.png](connector_end.png))

## What has to change first (engineering options, not yet done)

- **A. Rework the U1 corner and the clamp row.** Move the RF line to In2.Cu stripline where it crosses the HDMI
  exit (two RF via transitions with ground stitching), and route the low-speed nets now there on other layers.
  Fan out all eight HDMI balls, run TMDS on In2.Cu above the DDR, and re-place the clamp GND vias to leave four
  pair gaps. Keeps placement; touches the RF channel (needs an RF re-check).
- **B. Re-place U1 and DDR.** Rotate or move U1 so its HDMI/USB corner faces HDMI1, and move the DDR out of that
  path. DDR routing would have to be redone, but it already fails R6.03 (74 errors), so this costs less than it
  sounds. This is the structurally clean option, and the biggest.

The low-speed group (12) is congestion left of U1 around UART0_TX_PH0, UW1 and J1. It needs the same kind of
area rework after the HDMI decision, because both areas share In2.Cu.

## Follow-up the same day: option A tested (scratch copies)

What worked:

- **All eight HDMI balls fanned out.** With the blocking signal nets and the RF line unrouted, 7 of 8 balls got
  dog-bone vias. Then the +3V3_VCC_IO feed on B.Cu (RP5.1 to E18's via) moved from y 97.725 to y 97.45. It ran
  over the empty row-21 sites, and with it moved, D21 got its via in empty site C21. REA v385
  ([#250](https://github.com/CopperPilot/rea-hardware/pull/250)) adds empty-site fan-out to the pipeline.
- **The clamp ground vias straightened.** Each clamp's GND via now sits straight below its GND pad at 0.3/0.15 mm.
  Before, ED21's via sat in the ED22–ED21 gap and two others were 0.45 mm. This opens a one- or two-track channel
  between most clamps.
- **USB1 cleared off In2.Cu.** The USB1 pair and VBUS ran on In2.Cu across the top of the HDMI escape, from
  TYPEC2 to U1 M19/M20. With them unrouted, each HDMI pair routes on its own as a coupled In2.Cu stripline over
  the DDR: HTX1, HTX2 and HTXC each completed alone.

What fails:

- **No two pairs fit together, in any order, as a group, or with avoid boxes.** The reason is topological. U1's
  balls run HTX2, HTX1, HTX0, HTXC west to east (columns C–F), and the connector clamps run in the same order. The
  only free channel is an arch: north out of U1, east over the DDR, then south to the clamps. An arch on one layer
  reverses lane order, so the lanes would arrive mirrored and every pair would have to cross every other.
- **The only planar fix is an S-shaped path.** It would drop south past the clamp row and enter the clamps from
  below through the new GND-via gaps. Forcing that path (avoid boxes over the west and north approaches) routes
  nothing: the south band (x 154–166, y 99–102) holds DDR CA copper on all three signal layers (DDR_ODT and DDR_A0
  on In2.Cu, address lines on F.Cu and B.Cu) and the length-matched SD bus (SDC0_D0, SDC0_D2).
- **HTX0 is also boxed in at the connector.** The +3V3_VCC_IO feed on B.Cu runs under its clamp, so there is no
  via spot next to ED26.

## Conclusion

Option A as scoped does not close HDMI. Closing it also means re-routing DDR CA copper and the SD bus south of the
connector, which makes it about as big as option B (re-place U1/DDR so lane order doesn't flip). That is a
placement decision for the owner. The board stays at cbfc9b15. The fan-out, GND-via and +3V3 moves above are
recorded here and in REA v385 for whichever option goes ahead.

## Placement study: smallest change that makes HDMI planar (24 Dec 2026)

Paper study only; the board stays at cbfc9b15.

**Turn rule.** U1's TMDS balls run HTX2, HTX1, HTX0, HTXC west to east, and the connector's pins and clamps run in the same order. The connector can only be entered from the south. A bundle keeps its order only if its right and left turns cancel.

- Today's arch (north, east, south) makes two right turns, so the order reverses. This is the failure in option A.
- A path that goes north, east, south, east, north (right, right, left, left) keeps the order. It needs an eastbound run **south** of the clamp row (y > 98.5) between x ≈ 151 and 159. Today that strip is UD1 and its fan-out.

**B-lite.** Move UD1, and the bottom-side decoupling under it, 2.4 mm south.

- Room exists: UD1's courtyard bottom is at 111.3 mm, DP40's courtyard top is at 113.8 mm, and the top side is empty between them. The bottom-side parts there (RC3, RC5, CD1, CD6, CD8, CD10) move with UD1 and stay clear of the DP40 pins.
- This opens an In2 corridor from y ≈ 97.6 to 100.4 (about 2.8 mm) above UD1. Four 100 Ω pairs need about 2.2 mm.
- The cost:
  - reroute the short U1–UD1 DDR links (2 mm fly gap, same topology);
  - keep USB1 off In2 above U1 (as in the option A test);
  - give the HDMI east leg the In2 strip under TYPEC2, between its pegs.
- U1, UW1, J1 and TF1 stay where they are, and the connectors keep their Pi Zero positions.

Full option B (rotating UD1 90°, 13.3 mm wide in the 14.8 mm between U1 and TF1, moved to the bottom of the band) frees a 7 mm corridor but changes every DDR route. B-lite is the experiment to try first.
