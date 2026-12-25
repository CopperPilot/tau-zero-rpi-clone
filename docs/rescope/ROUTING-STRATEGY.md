# High-speed routing strategy (6-layer, DDR3L)

## How others do it

- Kononenko-K H616 DDR3 (4 layers, built, boots Linux): the DRAM sits vertical beside the SoC with data at one end and CA at the other, the same as Tau. 31 of the DRAM nets use two vias and cross on B.Cu. Measured with our crossing metric, that board needs 9 crossing-free layers; Tau's placement needs 7. Its ball order is no easier than ours, and it routes with vias and order.
- Allwinner's guide says to copy its DRAM template. That isn't public, so we route from its rules: 50/100 Ω, a 2W/4W gap, ≤ 2 vias, GND under top traces and VCC-DRAM under bottom traces.

## Command/address (the hard group)

The H616's DDR3 CA balls sit in the U1 corner, rows N–V and columns 13–21, up to six rings deep. Half of them land on UD1's far columns (1–3). The U1 corner has roughly as many exits as nets: about 9 on F.Cu from rows U/V, and one per column line on each inner layer. Routing order decides whether it closes:

1. Finish every BGA fan-out before any bottom part is packed (`park.py` → `rea-hw fanout` → `pack_bottom.py`).
2. Force vias (`--surface-rings 0`) on CA balls deeper than rows U/V at U1, and on far-column balls at UD1. A ball counted as a surface ring only because it sits on the SoC's top edge must not escape into the HDMI corridor.
3. Route U1's outer rows on F.Cu first, then the deep and far nets on In2/B.Cu, then rip-up and retry (`negotiate.py`). A finish that keeps failing means a capacity limit: change placement, not order.
4. Placement v3 widened the U1–UD1 channel from 3.45 to 5.2 mm (power-switch column moved to the bottom). That room is also where the CA and byte-lane length tuning goes.

## HDMI

The four pairs run from U1's top-left balls to HDMI1, through the flow-through ESD row ED20–27. The ESD row leaves about 1.4 mm above UD1. The bus turns three times, so pair order (lanes) has to stay consistent at both ends; a greedy router reverses it at one end. Pairs run on In2 (stripline, GND both sides) under TYPEC2 and approach the pads from under the ESD row. Keep U1's CA corner clear of HDMI copper.

## Length tuning (boot-critical)

REA v255 `board.ddr` enforces DDR3 matching (Micron TN-41-13 method, H616 guide geometry), and `rea-hw tune` measures with the same rules. Release requires:

- DQ/DM within ±22 ps of their DQS
- CA/CTL within ±44 ps of CK
- P/N skew ≤ 2 ps
- ≤ 2 vias per net, via counts equal within a byte

HDMI: intra-pair ≤ 10 mil, pair to pair ≤ 100 mil (H616 guide). USB: intra-pair per the spec group.

Tuning runs only after every net is routed and must leave DRC clean.
