# Array drills and the DDR supply return · 43b7b684

**Engineering branch only. Fabrication hold.** The design is still open
at 79 connections. The [saved and refilled checks](checks.json) on
KiCad 10.0.4 have zero other errors, warnings or parity findings. ERC
is clean. Neither run changed any of the 384 groups of 1,064 assigned
pads. The full DDR, power, thermal, DFM, sourcing and release gates
remain open.

## Keep through drills off the array lands

![Before and after on actual F.Cu](bga.svg)

The previous board ce0853ce drilled through the K3, V19 and V21
processor lands. The [first trials](trials.json) uncovered a problem
with checking only a via center. A center outside the land still let
the edge of the drill approach to 0.0162 mm. The board now requires
0.10 mm from each **bore edge** to an array land. This is a project
reserve. Other components still use filled and capped vias.

Compare the [old](process_before.json) and [revised](process_after.json)
measurements. The minimum from bore to array land is 0.100001 mm at
UD1.C9. The same-net annular ring there is effectively tangent and
joins the same supply copper. The full drill has clearance. There is
no useful tolerance beyond the nominal 0.10 mm reserve at this site.
The routability result changes from FAIL to WARN. Routing density and
the use of four through-via sizes still draw warnings.

The saved stack passes the selected REA JLC06161H-3313 profile, with
657 through vias on one span, a minimum 0.075 mm annular ring and a
0.09 mm minimum trace. No change to the six-layer build, board outline,
memory part, ports or via families. See JLCPCB's [stack selector](https://jlcpcb.com/impedance),
[capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) and
[filled via guidance](https://jlcpcb.com/help/article/via-in-pad-pofv-guide).
The stack match alone cannot qualify each 0.15 mm drill for the order.

## Repair the reference without losing the bypass

![Same traces projected against actual saved plane fills](planes.svg)

The command paths ran past the ends of the DDR supply pour. The
original 12 mil edge screen returned the same messages across these
trials. [REA v332](https://github.com/CopperPilot/rea-hardware/pull/197)
also checks the filled polygons, merging gaps across track vertices
without masking antipads. It uses In1 and In3 GND for the internal
runs, In1 GND for front runs, and the actual In4 +1V35_VCC_DRAM
copper for rear runs. The maximum continuous gap is limited to one
DRAM pitch (0.8 mm) as an engineering screen.

Across 52 nets and 86 net/layer combinations the [initial](ddr_before.json)
96.658 mm uncovered grew to 96.882 mm after the drill relocations.
Extending both ends of the pour reduced this to [37.641 mm](ddr_after.json).
The worst run fell from 13.700 to 0.551 mm. Nine over-limit entries
fell to zero. An area projection cannot establish the impedance of an
AC return through the bypass network. The original DDR results still
include 24 plane-edge misses, five nets over the spacing allowance,
75 errors overall, one warning and two informational entries. There
is no timing signoff.

Four plane trials split CS13 from +1V8. Trial be28 kept it connected
but narrowed the local passage from 0.270 to 0.244 mm. Trial be29
preserves 0.270 mm. The [saved and refill tests](planescreen.json)
fit a moving disk through copper after removing the bores. They
require 0.25 mm here and 0.30 mm on the lower 3.3 V bypass.
The [DC comparison](rails_before.json) against the [new copper](rails_after.json)
at 85 °C and 45 µm mesh gives 36.791 → 36.786 mV at 500 mA on
3.3 V and 32.696 → 32.708 mV on the 1 A CPU case. These small changes
are within mesh sensitivity. The model omits ground drop and regulator
dynamics. See the [original solver inputs](../enable-v312/rail_study.py).

The [copper delta](copper.json) adds 1.154 mm overall. Estimated board
delay increases by 1.887 ps on A0, 0.361 ps on BA2 and 0.963 ps on
SDC0_CMD. ODT delay is unchanged. The clock and strobe pairs are
untouched. RD6 alone moved, 0.055 mm right and 0.0925 mm up on the
rear. The BOM did not change. [USB0 and USB1](compare_after.json)
retain their geometry passes. USB2 and USB3 remain open issues.

## Factory and assembly

The [four CopperPilot JLCDFM results](factory.json) each contain all
33 checks, exact file and board hashes and the row-by-row changes.
Each upload had only 13 plots and two drills. Preserve row indices
even where the site gives duplicate or empty labels.

| Board | Change | Dangers | Warnings |
|---|---|---:|---:|
| ce0853ce | Previous branch checkpoint | 695 | 795 |
| 1f6ef0ef | Bore clearance, first UD1.B2 escape | 697 | 784 |
| b9415b99 | UD1.B2 feed moved off the close approach | 693 | 789 |
| 43b7b684 | Supply plane restoration | 693 | 789 |

The intermediate board introduced two plated-hole clearance warnings
at the UD1.B2 supply branch. The final feed restores the previous count.
Compared with ce0853ce the final board trades one extra trace-spacing
warning and two warnings on an unnamed row for two fewer dangers on
that row, two fewer via-in-pad warnings, four fewer pad-spacing warnings
and three fewer negative mask expansion warnings. No row is waived.
The portal still reports 153 trace-width dangers, 88 THT-to-SMD
dangers and two soldermask bridge dangers among the remaining issues.

The [local mask screen](mask_web_after.json) is a separate check.
[Part coverage and spacing](parts.json) still include 24 pairs to
review among 178 classified bodies. The [scratch package](package.json)
has 69 BOM lines and 199 placements (55 front, 144 rear). The
[stock replay](stock.json) uses the earlier 23 December capture.
C59461 has 0 of 20 and C17531353 has 2 of 5 in the LCSC retail feed.
The $216.84 five-board parts estimate excludes PCB, assembly, setup,
attrition, tax and freight. No quote or order.

## Repeat

With REA v332 on PYTHONPATH, run from a clean archive of the branch.

- `python tools/rescope/checkpoint.py --root . --baseline <previous.kicad_pcb>`
  exits 1 while opens remain. Use the PCB at edd9b753 as the baseline.
- `python tools/rescope/supply_crossing.py` exits 0 for both crossings.
- `python -m pytest -q tools/test_process_6l.py tools/test_power_6l.py`
  exits 0 with six tests including saved and fresh DDR projections.
- `python -m pytest -q tools/test_*_6l.py` exits 0 with 27 tests.
  Clean REA package regeneration and comparison against the engineering
  export matched all 13 Gerbers and two drills after normalizing date
  metadata only. Both assembly CSVs matched byte for byte.
