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
