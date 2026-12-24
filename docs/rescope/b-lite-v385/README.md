# B-lite trial: DRAM 2 mm south (24 Dec 2026)

Scratch only; the board stays at cbfc9b15. This tests the [placement study](../hdmi-v384/README.md#placement-study-smallest-change-that-makes-hdmi-planar-24-dec-2026).

## Steps and results

| Step | Result |
|---|---|
| Unroute DDR, SD and five low-speed nets; move UD1 with its 15 bottom-side parts and local copper **2.0 mm** south ([move.py](scripts/move.py)) | 2.4 mm put copper on DP40 pins 13/15/17. 2.0 mm clears the UD1 top-row vias from y 98.3 to 100.3. |
| Remove the 14 boundary vias and tracks that collided; nudge CD10 0.9 mm north ([clean.py](scripts/clean.py)) | **0 DRC errors**, 122 unconnected |
| `hs-route --group DDR` | 48 of 49 in 260 s. DQ8 boxed in; after rerouting both byte lanes, **49 of 49**. **0 errors, 69 unconnected** (was 122). |
| HDMI recipe from option A (unroute blockers, fan out HTX, move the +3V3 feed) | DDR had taken the freed strip ([plot](ddr_took_corridor.png)), so only HTX1 routed |
| DDR again with the HDMI strip reserved (`--avoid`) | 39 of 49: eight CA nets and two DQ lost their path |
| HDMI first, DDR unrouted | Clamps sealed from the south by the GND via row and 0.4 mm connector legs |
| Six clamps (HTX1/0/C) 0.6 mm south, GND via row replaced by an F.Cu strip with end vias ([clamps.py](scripts/clamps.py), [gndstrip.py](scripts/gndstrip.py)) | HTX1 + HTX0 route in lane order ([plot](htx1_htx0.png)) |
| All eight clamps moved; pair orders searched (6 orders by hand, 24 in `hs-route`) | Best **3 of 4** ([plot](three_pairs.png)): HTX1, HTX0, HTXC. HTX2_P (U1.C19) is sealed by its own partner's escape in every order. |

## What it shows

1. Moving the DRAM 2 mm is cheap. DDR reroutes completely with `hs-route` on the moved board, at 0 DRC errors.
2. The connector end of HDMI needs a local change in either option: the clamp GND via row and the 0.4 mm connector-to-clamp legs block any approach from the south. Moving the clamps 0.6 mm south with a GND strip fixes that.
3. The U1 end is the real limit. The eight TMDS balls (C19–F21, 0.65 mm pitch) have no escape on two layers that lets four pairs leave in order: HTX2_P sits inside the cluster. With DDR unrouted the router gets 3 of 4 pairs, using detours and In2 copper over UD1 that DDR then cannot use. 4 of 4 with DDR has not been shown.
4. REA change tried and **not merged**: a pair-order search in `hs-route` ([diff](rea-order-search-not-merged.diff)). Same result as the current failures-first retry (3/4 and 2/4 on the two clamp layouts) at 8× the run time.

## Next, for the owner's decision

- B-lite + hand-placed escape of the eight TMDS balls (HTX2 out on B.Cu or In4 first), then HDMI, then DDR around it. This is the smallest change still open.
- Full B: rotate UD1 90° to free a 7 mm corridor.

Fabrication hold.

## Follow-up: what sealed HTX2 (24 Dec)

- The [U1 corner on all layers](u1_corner_layers.png) shows a single In2 track, **USB0_DM**, at y ≈ 99.1 across the TMDS fan-out from x 135 to 142. The option A recipe unrouted USB0_DP but not its partner. With USB0_DM unrouted, HTX2 routes when it goes first.
- HTX2 on B.Cu does not help: it failed the same way before USB0_DM was found.
- Four orders on the corrected board: 2, 2, 2 and **3 of 4**. In the best order (HTX1, HTXC, HTX0, then HTX2) HTX1 takes the In2 via sites beside HTX2's legs at the connector ([plot](connector_end_order_v.png)). The autorouted pairs also loop past the connector and run over UD1, so even 4 of 4 from this router would not be usable copper.

Conclusion: the TMDS bundle needs hand-placed geometry. Fix the escape vias of the eight balls and one In2 lane per pair, in order, from U1 to the moved clamps, then let DDR and the low-speed nets route around it. Fabrication hold.

## Room for the east leg north of U1 (24 Dec)

Measured on the scratch board at the TYPEC2 rear shield slot (pad 4, 143.92 / 95.39, 1.06 × 2.1 mm). This is the narrowest point of the leg from the U1 TMDS balls toward the clamps.

| Layer | Bounded by | Free | Pairs (0.1/0.15/0.1, 0.09 mm apart) |
|---|---|---|---|
| F.Cu | TYPEC2 SMD pads (bottom edge ≈ 96.7) / U1 row-21 pads (top ≈ 97.69) | 0.99 mm | 2 at the bare minimum (needs 0.97) |
| In2.Cu | slot pad (bottom 96.44) / U1 top-row vias (top ≈ 97.35) | 0.91 mm | 1 |
| In4.Cu | split power pours | — | 0 without cutting the planes |
| B.Cu | bottom-side parts under U1's north edge | — | 0 |

North of the slot, between it and the front slots (y 92.1–94.3), there is 2.2 mm. That is enough for four pairs, but it runs 1–3 mm from ANT1 (146.3–146.6, 90.5–91.2) and through the RF feed area, so it is not usable.

**Result:** B-lite fixes the turn order and the DRAM side, but at most 2–3 pairs can leave U1's north edge at minimum spacing. Four in-order TMDS pairs do not fit this exit. Closing HDMI needs one of:
- (a) a second exit for two pairs through U1's own ball field on In2 (single traces per channel, decoupled pairs for about 4 mm);
- (b) full option B, re-placing U1/UD1 so the TMDS corner faces the connector without TYPEC2 above it;
- (c) moving TYPEC2's rear slots (a different USB-C part) to widen the In2 strip.

Fabrication hold.

## Option (c): a USB-C part that widens the In2 strip (24 Dec)

TYPEC2 is the HRO TYPE-C-31-M-12 (C165948). It has four THT shell legs; the rear pair (0.65 × 1.7 mm slots) sits 4.18 mm behind the front pair.

Two common JLC-stocked alternatives have the same leg pattern (front slots 0.65 × 1.4 mm, rear slots 0.65 × 1.7 mm, 4.17–4.18 mm apart, 5.78 mm across, recommended layout per their drawings):
- [SHOU HAN TYPE-C 16PIN 2MD(073), C2765186](https://jlcpcb.com/partdetail/C2765186)
- [SHOU HAN TYPE-C16PIN, C393939](https://www.lcsc.com/datasheet/lcsc_datasheet_1912111437_SHOU-HAN-TYPE-C16PIN_C393939.pdf)

That spacing is common to the 16-pin top-mount family, so a like-for-like swap does not move the rear slot. Option (c) therefore means a different mounting style:
- a short-body part (rear legs and pads move about 0.8 mm toward the edge, so the In2 strip grows from 0.91 to about 1.7 mm, about two more pairs); or
- a sink (mid-mount) part, which needs a board cutout at the edge.

Either changes the TYPEC2 footprint and must keep the Pi Zero port position. Not chosen; listed for the owner's decision. Fabrication hold.

## Split exit trials with REA v386 (24 Dec)

REA v386 (rea-hardware #251) lets an `--avoid` region name its layers. Every trial starts from the B-lite scratch
board (UD1 2 mm south, clamps moved, GND strip, DDR unrouted) with HTX1 unrouted. The trials run on scratch only; the
real board is unchanged. Scratch boards are copied to `/media/NG/hs-routing-2026-12-04/b-lite-scratch/`.

| order (layers) | regions | result |
|---|---|---|
| HTX1 (F.Cu only), then HTX2 | none | HTX1 fails at ED20.1 (v385) |
| HTX1 (F+In2), then HTX2 | `134,95.6,143,97.45@In2.Cu` | HTX1 2/2, then HTX2 sealed at HDMI1.3 |
| HTX2, HTX1, HTX0, HTXC | none | 2/4; HTX1 loops through the DDR field on In2 (`S2.png`) |
| HTX0, HTXC, HTX2, HTX1 | DDR field `143.5,99.6,160,113@In2.Cu\|F.Cu` | 2/4: HTX0 on F.Cu and HTX2 on In2 go east in the corridor B-lite freed (`T1.png`) |
| HTXC first | same | HTXC 2/2, then 0 of the other three |

Finding: the corridor north of U1 holds one pair per signal layer, so two pairs. The other two must leave U1 through
its ball field on In2 (the "split exit" as chosen). So far they have no room, because the corridor pairs pass over the
north edge of the field where they would come out. Next: reserve the field-threading pairs' path first (route HTX1 and
HTXC as single traces through the field, then HTX0 and HTX2 in the corridor), or move the corridor pairs' entry west
of x 138.

## Lane assignment (24 Dec, REA v386/v387)

**Why the router stops at 2 pairs.** At U1, the pairs leave west to east in the order HTX2 (column C), HTX1 (D),
HTX0 (E), HTXC (F). The path runs north, then east, then south into the clamps, and those two right turns reverse the
order. (Correction, 24 Dec evening: HDMI1's pins run HTX2, HTX1, HTX0, HTXC west to east, the same order as U1. The
reversal is real only for a bundle that reaches the clamps from the north. The four-pair layout below comes in from
the south and keeps the order.) Two pairs can share a layer only if
the reversal leaves them in the connector's order, and only {HTX2, HTX1} and {HTX2, HTX0} pass. HTXC is compatible
with no other pair. So no two-layer split of the four pairs can work. It takes three layers (or a lane passing under
the other pairs' clamp ends).

**Capacity at TYPEC2's rear slot (x 143.9):** F.Cu takes 2 pairs and In2 takes 1. That gives this assignment:

| pair | layer | why |
|---|---|---|
| HTX2, HTX1 | F.Cu (In2 only at the ends) | the only compatible F.Cu pair; C19 and the ED20 clamp need In2 to escape |
| HTX0 | In2 stripline | the In2 corridor holds one pair |
| HTXC | B.Cu, over In4 | the TMDS clock runs at a tenth of the data rate, so it is the best pair for the weaker reference |

For HTXC to reach B.Cu, a 10-segment +1V8 / REXT B.Cu stub beside the HDMI corner was ripped up; it has to be
rejoined. The lanes were enforced with per-layer regions (REA v386), and v387 (#252) stops the search placing vias
inside those regions.

| trial | result |
|---|---|
| Y1: HTXC B, HTX0 In2, then HTX2/HTX1 F only | HTXC + HTX0 route (`Y1z.png`); HTX2/HTX1 sealed at their ends on F.Cu |
| A3: HTX2, HTX1 F+In2 first | HTX2 + HTX1 route |
| B1: A3 + rip + HTXC B.Cu | 3 of 4; HTX0 boxed in because HTX2/HTX1 took In2 (`B1z.png`) |
| C1–C4 (v386) / E1–E4 (v387), lane regions | 1, 2, 2, 3 → 3, 3, 3, 2 of 4 (`E1.png`) |

**Not promoted.** The 3-of-4 results detour over UD1 (HTX0 on In2 at y ≈ 100.7, HTXC on F.Cu south of the clamps),
which is the DRAM's space. The next step is to draw the lanes directly, using the assignment above:
1. HTX2 + HTX1 on F.Cu hugging TYPEC2's pad edge (centres at y ≈ 96.70 / 96.95 and 97.20 / 97.45).
2. HTX0 on the In2 corridor.
3. HTXC dropping to B.Cu at its fan-out vias.

Move the two dog-bone vias in the F.Cu corridor (HTXC_N at 140.45, 97.50 and the one at 143.6, 97.6). Then reroute
DDR and confirm it still routes 49/49.

## Four of four, then DDR 49/49 around it (24 Dec, REA v388/v389)

**Connector end rebuilt** ([connector.py](scripts/connector.py)). Clamps ED20–ED27 move to B.Cu under the pins. Each
pin drops through a via, staggered in two rows at y 97.85 / 98.35 because a 0.4 mm row breaks the 0.2 mm hole rules,
with a GND via at every GND pin and a B.Cu GND strip at y 99.55. Pairs now arrive from the south: HTX2 and HTX1 on
F.Cu, HTX0 and HTXC on In2, each pair in the connector's order.

**Escape and lanes** ([escapes.py](scripts/escapes.py), [cleanup.py](scripts/cleanup.py), HTXC by
`rea-hw bundle-trial` with [htxc.json](scripts/htxc.json), REA v388 #253):

| pair | U1 escape | corridor north of U1 | into HDMI1 |
|---|---|---|---|
| HTX2, HTX1 | C/D balls north on F.Cu (HTX2_P from In2 via 138.3, 97.15) | F.Cu y 96.71 / 96.96 / 97.21 / 97.46 | 45° drop at x 151.5, east at y 98.70–99.45, north into the vias |
| HTX0 | E balls to In2 | In2 y 96.95 / 97.20 | 45° drop at x 151, In2 y 98.70 / 98.95 |
| HTXC | F balls to B.Cu | B.Cu y 96.95 / 97.20, jog north of RD6 | vias at (150.30, 98.25) / (150.70, 98.90), In2 y 99.45 / 99.20 |

Result on scratch ([H4.png](H4.png)): **all 8 HTX nets connected, 0 HTX DRC errors**. Intra-pair skew is 1.0–1.7 mm,
about 11 ps or 0.016 UI at 1.485 Gb/s, against an HDMI budget of 0.15 UI. The L21 GND via moved off the ball to M21:
the first try had put a through via in a 0.256 mm BGA pad, and JLC POFV needs pads of at least 0.35 mm.

**DDR around it.** With HDMI fixed, `hs-route --group DDR` gave 44/49. The CA nets in U1's two outer rows had
escaped north on F.Cu, and that corridor is now HDMI's. The fix:
1. Fan out every CA ball first.
2. Reassign five interstitial via sites so the row-21 balls P21, T21 and U21 get one ([sites.py](scripts/sites.py)).
   No site is free otherwise, and via-in-pad is out for the same POFV reason.
3. Allow In4 for CA and DQS0. In4 is already a mixed layer here, with about 100 mm of +5V, LRADC, PWM and buck LX.
4. Route DQS1 → BYTE1 → BYTE0, then DQS0.

**DDR 49/49 + HDMI 8/8** ([M1.png](M1.png); HDMI and DDR in red). 158 mm of DDR now runs on In4 over In3 GND. After
`plane-taps` and `join` (19 power joins → 0), the board has 0 shorts or clearance errors from this work.

The cost, measured with the [rail-v291](../rail-v291/README.md) method (1 A equal split): +1V35 worst DC drop 20.4 →
34.7 mV, at UD1.N9. That is 2.6 % of 1.35 V, inside DDR3L's ±5 %. The causes are UD1 sitting 2 mm farther away and
the In4 slots. It still needs work before promotion.

**Open: TYPEC2 is boxed in.** The F.Cu lanes run 0.09 mm under TYPEC2's pad row, so the USB1, CC1 and VBUS pads
lost their south exits. DRC could not see this because those nets were open at the time. REA v389 (#254) now refuses
a bundle that does this: replaying the HTX2/HTX1 lanes on the pre-HDMI board rolls back with joint escape 56 → 49
pads, naming TYPEC2.A7 and ED12.1. On the board, D+, CC1, CC2 and VBUS can escape north under the connector body,
as on the main board. USB1_DM (A7) has no legal 0.3 mm spot there: an In2 +3V3_VCC_IO feed diagonal crosses
(139.34, 95.1), 0.12 mm too close. The plan:
1. Move that feed.
2. A7/B7 vias at y 95.15, joined on In4. Join ED12.1/.6 on B.Cu through ED12's centre gap.
3. D+ vias north of the pads, joined to ED12.3/.4 on B.Cu.
4. Run both lines south on In4 along U1's K/L column lines (0.125 mm from the field vias) to U1's vias at
   (145.004, 98.146) / (144.354, 99.446).

**Still to do on this scratch line:** USB0/USB3 (the same In4 crossing), HDMI DDC/CEC/HPD, SD, audio, TV_OUT and the
remaining low-speed nets (about 100 opens). Then refill, ERC, parity and a JLCDFM run. Promote only if it beats
cbfc9b15. Fabrication hold.

## TYPEC2 unblocked, USB0/USB1 routed, bulk join to 60 opens (25 Dec, REA v390-v392)

Scratch board, not promoted: `/media/NG/hs-routing-2026-12-04/b-lite-scratch/usb-bulk61/` (61 opens) and `/dev/shm/perm/usb-60.kicad_pcb` (60). Starting point: HDMI 4/4 + DDR 49/49 + power joins. Real board unchanged: cbfc9b15, 26 opens.

**TYPEC2 escapes.** [scripts/typec2.py](scripts/typec2.py) removes the In2 +3V3_VCC_IO diagonal, the GND via at 140.15,95.135 and a +1V8 In2 stub. It then places USB1 D- vias north of A7/B7, joined on In4, and an ED12 D- row on B.Cu east to a via at (144.75, 96.35); D+ goes from B6/A6 to ED12.3/.4 on B.Cu. [scripts/typec2fix.py](scripts/typec2fix.py) clears that via's conflicts (+1V8 via 145.04,96.04 and the GND tap 144.19,97.87). DDR_A7 was re-routed off the USB1_DP site, and a +1V8 via and a duplicate +1V35 via were removed.
- USB1: `hs-route --nets 'USB1_D*' --layers F.Cu,In2.Cu,In4.Cu,B.Cu` routed both nets, 0 DRC errors ([U1usb.png](U1usb.png)).
- USB0: the pair route failed (sealed by +5V/GND/PWRON/TYPEC1_CC1). `join` DP first, then DM on all four layers, closed it: 23.3/22.3 mm, about 1 mm skew, fine for USB 2.0.
- USB3 (U1 L19/L20 to the 24-pin FPC J1) is still open: blocked by HTX0 on In2 and by the WL_XTAL_OUT/EPHY/UART0 corridor.

**Bulk join of the low-speed nets.** `join --nets '*' --keep-nets 'HTX*,DDR_*,USB0*,USB1*,HSDA,HSCL,+*,GND'`:

| Layers | Result |
|---|---|
| F, In2, In4, B | 92 -> 64 opens, rejected after 13 min: In4 tracks split the +0V9_VDD_CPU, +1V35 and +3V3 pours, even with power copper locked |
| F, In2, B | **92 -> 61, kept** (0 errors, no splits) |
| F, In2, B with `--may-move auto` | 61 -> 60 in 52 min (exhausted) |

In4 is not a signal layer on this board. Under U1 it is fully poured: +0V9_VDD_CPU, +0V9_VDD_SYS, +1V35 over the DDR, and the +3V3 flood. The +0V9_VDD_CPU path from the PMIC inductor LP2 to the U1 core balls is also fragile on the surface: four signal vias together in the west ball field (BT_PCM_DOUT, PWM3, I2C1_SDA, GPIO_PI2) cut LP2 off.

**Remaining 60 opens** ([O60.png](O60.png)):
- SD south-east (~16)
- West, U1 to FPC/audio: LINEOUT L/R, TV_OUT, LRADC, EPHY, USB3
- North: TYPEC2 CC1/CC2, HDMI DDC/CEC/HPD
- South: header GPIO/SPI/UART/PWM

**SD is a capacity block, not a router problem.** The real board ran SD east on In2 (D0-D3, CMD) under the old DDR position. In B-lite that In2 corridor carries the re-routed DDR.
- SD join on all four layers: pathfinder 9 -> 2 joins, but the stitch repair put 8 blind vias on power nets (REA bug, fixed in v392).
- Rerun on v392: through via, 0 errors, 60 -> 57, but the +0V9_VDD_CPU pour split.
- With In4 kept out of both core pours (`--avoid ...@In4.Cu`, REA v391): SD routes completely (5 -> 0 joins), but crossing the DDR area on In4 splits +1V35_VCC_DRAM into 3 pieces and +0V9_VDD_SYS into 2. Rejected.

Options for the next session:
- **a)** Redraw the In4 power split so the +1V35 pour wraps around an SD channel (south edge, y 113-115). This also gives a chance to fix the +1V35 drop (34.7 mV).
- **b)** Run SD on B.Cu around UD1, moving bottom decouplers.
- **c)** Change the stackup to F / GND / sig / sig / GND / B with power as surface pours. This is a full re-route.

Option a is the smallest step. The B-lite move is not yet better than cbfc9b15 (26 opens), so the real board stays.

REA this stretch:
- v390 (#255): `hs-route` rolls back a pair that seals open pads' escapes. On hdmi-pre it names USB3/HSDA/TV_OUT/LINEOUTR/EPHY_RXN.
- v391 (#256): `join --avoid x,y,x,y@layer` crashed.
- v392 (#257): `stitch` placed blind vias on a through-only board.

LPO: the TG-3541CE footprint (`lcsc:OSC-SMD_10P-L3.2-W2.5-BL-1`) imports with `rea-hw lcsc-part C1987384`, and its pins match the boot-v385 table. The swap goes in with the placement work.

Fabrication hold.

### SD follow-up: 58 opens (25 Dec, REA v393)

- REA v393 (#258): an `@In4.Cu` avoid box no longer exempts a net because of its F.Cu pads. Before this, SDC0_CMD crossed the +1V35 pour on In4 despite the box. With the box enforced, SD routes nothing on F/In2/B (20 -> 20 joins). This confirms the corridor finding above.
- `why-open`: every SD net is held up by low-speed header nets that were routed first (I2C1_SDA_PI8, I2C0_SCL_PI5, GPIO_PI2, I2C0_SDA_PI6). After ripping those four and routing SD first, SDC0_CLK, CMD and D0 close: **60 -> 58 opens, 0 errors** (`b-lite-scratch/usb-bulk61/usb-58.kicad_pcb`). D1-D3, DET_N and the four ripped nets do not come back with `--may-move auto` (15 -> 15 joins).
- Per-net transplant from cbfc9b15 (replace a net's copper with the real board's, keep only when DRC errors stay 0 and opens drop): 0 of 30 nets kept; every one collides (1-47 errors). The scratch routing has diverged too far for reuse.
- Automatic routing has stalled at 58. What remains is hand surgery, cluster by cluster, or the In4 split redraw (option a) to make room for SD.

### Automatic routing exhausted at 58 opens (25-26 Dec, REA v394)

- Pour keep-out channel on In4 along the south edge (rule area `sd_channel_in4`, x 145-162.5, y 113.35-114.2; in `/dev/shm/ch`): no rail splits once ED10.5 (+3V3) is re-joined, and the board stays at 58 opens. SD still cannot use it: 15 via barrels (GND stitching, +1V35, +3V3, PWM4, SDC0_CMD) sit at every height in the 0.85 mm channel.
- Per-net `join --may-move auto` over all 43 open signal nets (4 min cap each): **0 of 43 closed**.
- TYPEC2 CC1/CC2 with USB1_VBUS and GND movable: the CC pads are sealed. TYPEC2.A5 reaches 542 grid cells (vs ~600 000), ED14 reaches 859. The USB1 escapes plus the HDMI lanes enclose that corner.
- REA v394 (#259): `join` now salvages a run that split a pour instead of discarding it (the In4 bulk join here: kept, 92 -> 85, previously rejected outright).

**Verdict.** B-lite + split exit closes HDMI 4/4 and DDR 49/49, but leaves 58 opens: SD, the TYPEC2 corner (CC, DDC/CEC/HPD), the west FPC/audio group and header GPIOs. Every automatic tool now gains nothing. The real board cbfc9b15 (26 opens, 8 of them HDMI) is still better. Getting B-lite below 26 needs either a re-plan of the TYPEC2 corner and SD exit by hand (many hours, uncertain), a bigger re-placement (full option B), or a stackup with four signal layers. This choice goes back to the owner.
