
## 2026-12-22 - Edge placement promoted (f9cb74f3)
Rerouted the v299 edge candidate (plane taps, join at 0.11 mm per REA v303, snap-vias v302, tidy) and promoted it. DRC 0 errors, 130 opens (was 131), parity 0, ERC 0. Parts within 1 mm of the edge 39 -> 4; SMD near THT 93 -> 66. JLCDFM 798/829 -> 820/833 (pad-spacing counts same-net vias). Evidence: docs/rescope/edge-v303/. REA PR #168.
