# Edge-clearance placement promoted (f9cb74f3)

The v299 edge candidate was rerouted and promoted to `hardware/tau-zero-rpi-clone.kicad_pcb`. The rerouting used
plane taps, then `join` at 0.11 mm new-copper clearance (REA v303), then `snap-vias` (v302) and `tidy`.

| | 983d1f36 (before) | f9cb74f3 (now) |
|---|---|---|
| DRC errors / opens / parity | 0 / 131 / 0 | 0 / 130 / 0 |
| ERC | 0 | 0 |
| Parts within 1 mm of the edge | 39 | 4 (U3, C40, CC7, U7) |
| SMD within 2.03 mm of a THT pad (REA gate) | 93 | 66 |
| Copper gaps < 0.105 mm (local count) | 702 | 682 |
| JLCDFM danger / warning | 798 / 829 | 820 / 833 |
| Real DRC warnings | 85 | 96 |

JLCDFM changes: pad spacing danger 55 → 76 (most items are 0 mm same-net via pads on inner layers; Gerbers carry
no nets), trace spacing 61 → 73 (capped and clustered lists), tht-to-smd 95 → 91.

Open: move the U3 buck cell and U7 inward as groups, space ED20–ED27, and plan the In4 +3V3/+3V3_VCC_IO
connections.
