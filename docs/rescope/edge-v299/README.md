# Parts at the board edge (21 Dec 2026)

![before and candidate](edge-v299.png)

The owner reviewed board 983d1f36 and found passives between the 40-pin header and the bottom edge. Measured:
39 populated parts not meant for the edge have their courtyard or pads within 1 mm of the edge. The
closest is 0.25 mm. 25 of them sit in the strip under the header; the rest are along the top edge beside
USB-C, HDMI and the buck. Copper-to-edge DRC (≥ 0.2 mm) passed and no gate compared parts with the edge.

JLCPCB assembly terms (updated 2026-12-08): component bodies must be ≥ 2.5 mm from the edge, or the board needs
≥ 5 mm edge rails. Tau's connectors are on the edge by design, so it is assembled as a railed panel. Rails don't
protect against depanelling stress, so REA now keeps every non-edge part 1 mm inside the edge.
JLCDFM "tht to smd" (danger under 2.03 mm) flags 95 SMD pads near through-hole pads. The worst are 0201s
0.13 mm from the header pins.

## Pipeline fixes (rea-hardware, merged)

| PR | Change |
|---|---|
| v298 #164 | Silk plotted 0.2 mm clear of pads: JLCDFM silk-to-pad 100 → 0 danger, totals 900/881 → 798/829 |
| v299 #165 | `board.edge_clearance` gate (FAIL on 983d1f36: 39 parts); `smd_spacing` checks 177 parts (was 56) |
| v300 #166 | `move-part --flip`, placer 2.03 mm THT-to-SMD keep-out, `board.tht_smd` gate (93 parts vs JLCDFM 95) |
| v301 #167 | Placer keeps hole clearance (NPTH), net-class clearance and a courtyard gap |

## Candidate board (`candidate.kicad_pcb`, 58441be7): not yet the main board

| | 983d1f36 | candidate |
|---|---|---|
| Parts within 1 mm of edge | 39 | 4 (U3 buck, C40, CC7, U7) |
| SMD within 2.03 mm of THT | 93 | 66 (before reroute) |
| DRC errors / opens | 0 / 131 | 0 / 179 |
| Schematic parity | 0 | 0 |

35 parts moved; 29 flipped to the bottom, clear of the header pins. D1 (status LED) stays on top. The moves cleared
the parts' old copper (192 opens); `route --nets` on the 39 affected nets closed 13 (179). The main board
stays 983d1f36 until the candidate is back to ≤ 131 opens.

## Next

1. Reroute the 48 opens the moves added (bottom-side 0201s need vias to their nets).
2. Move the U3 buck cell (U3, C40, CC7, L2, R39-R41, R46, U5) and U7 with its ESD/pull-ups inward as groups.
3. Separate ESD diodes ED20-ED27, 0.00-0.02 mm apart (JLC recommends 0.15 mm).
