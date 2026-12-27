# M1 notes (mirror-B placement)
Stage 1: scripts/stage1_fit.py. Mirror axis x' = 300.80 - x (U1 at x 157.75), dy 0.6-0.8. Only DDR_A3/DDR_A5 F/B corner traces touch TYPEC2's rear slot (x 143.39-144.45, y to 96.44).
Final: x' = 300.80 - x, y' = y + 0.80 (U1 at 157.75, 105.12 on B). Rebuild: place_m.py A work/m1 -> hdmi_draw.py work/m1 work/m2 -> drc.sh -> gate.sh.
Stack roles mirrored: F sig | In1 power (+ GND patch over HDMI/NE corner) | In2 GND | In3 sig | In4 GND | B sig. In2/In3 layer types swapped on the board;
rea/spec.yaml ddr_fill.planes must be mirrored too (best/spec-mirrored-planes.yaml), else the gate reads 9 extra findings.
TYPEC2 slot corner: DDR_A3/A5/A7/A9/A13/A10 clipped to x+y >= 240.81..242.23; A3 lane raised to y 95.27; a few A13/A7 pieces 0.10-0.13 -> 0.0975 mm.
Capacity: straight cuts (capacity.py) do NOT discriminate (board A reads 11-20 %); corridor.py (max-flow through the channel) and escape_flow.py (joint escape) do.
escape_flow 0.325 mm grid, 3 signal layers: A 67/85, M 87/87 before HDMI copper, 79/79 after (3 M and 5 A nets have no sink defined and are left out). 0.1625 mm grid: M 78/79 with HDMI copper drawn.
Flow is single-commodity: nets are interchangeable, so it is an upper bound, not a routing proof. Power copper is not in it.
KiCad's DRC report stops at 499 unconnected; pcbnew counts 505.
HDMI (pad to pad, mm): C 14.26/14.23, D2 13.39/13.39, D0 9.54/9.46, D1 6.71/6.69. D1_N has 4 small loops, D2_N one 1 mm loop. ED20-27 GND lands not tied yet.
Heights from the STEP models: AP6212 1.51, H616 1.25, DRAM 1.11, LW1 1.0 (spec.yaml bottom limit 2.0).
Decouplers that landed far from U1: CP5 CP7 CP8 CS4 CS6 CS7 (y 112-113, x 156-166).
