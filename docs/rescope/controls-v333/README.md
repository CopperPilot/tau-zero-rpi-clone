# Six-layer control paths · fb17f815

**Engineering branch only. Keep fabrication on hold.** Against 43b7b684
at 8ceee8dc, [KiCad 10.0.4](checks.json) goes from 79 to **66 opens**
on both the saved and freshly refilled board. Both have zero other rule
errors, warnings or parity findings. Schematic ERC is zero. All 1,064
assigned pads retain their nets. The number of connected groups falls
from 384 to 371 with no previous group split.

## What connected

Six nets finished. The 3.3 V rail went from four islands to one.
SPI0_MISO, the D1 anode, SZQ, PMU_SCK and SDC0_CMD each went from
two to one. Three more improved but remain open. The VCC_IO rail
still needs RS9 and RP7. BT_UART_CTS_N needs UW1.44 and HSCL
needs U1.F19. The PMIC data line, flash clock and flash MOSI remain
open. Neither boot nor the radio is qualified.

![Calibration resistor and through via](szq.svg)

RD5 was 10.50 mm away in projection. Moving it behind L15 and using
one through via gives 2.377 mm including the barrel. The layout
reassigns a former ground site. Two other ground vias are removed.
K14 and K15 now reach ground through adjacent escapes. Their
connectivity survives refill, but this does not establish transient ground
impedance. The alternate sz2 placement lost the local bore margin
and sz3 violated clearance. The [trial history](trials.json) also records
two silk warnings on pu2 and the rejected pu6 clearance trial.

Compare [before](controls_before.json) and [after](controls_after.json)
for 34 required physical contacts including 11 explicit path budgets.
The baseline missed 13 contacts. On [18415eae](pu9_controls.json)
all contacts joined but the route extractor could not follow an offset
trace overlap at CC2. The final T-junction makes the card-detect path
explicit at 5.863 mm. All 34 contacts now pass. The limits are layout
regressions specific to this board.

[Pad-to-pad measurements](pinpath_after.json) include the barrel and
nominal geometric flight times. The card command path stays 27.765 mm
and the MISO receiver path stays 21.007 mm. The D1 route displaces
one SD clock section, increasing K1–RS4.2 by 0.264 mm or 1.52 ps.
[Whole-net totals](sdsection_after.json) include branches. Never treat
a branch total as a receiver flight time. No package delay, loading,
training margin or eye compliance is inferred.

## Assembly feedback

![Header clearance on successive routing experiments](rc3.svg)

The [local screen](https://github.com/CopperPilot/rea-hardware/pull/198)
reports all external plated-land and SMD pad approaches by face. The
[baseline](tht333_before.json) had 253 pairs below 2.03 mm on 69
parts. The [first placement](pu5_tht333.json) had 257 on 71 parts.
Moving RC3, RP5, R42 and RH13 brought this to [251 on 68](tht333_after.json).
All ten moved parts clear that threshold. The smallest of their gaps
is now 2.0875 mm from RH13 to HDMI1. The body spacing screen falls
from 24 to 22 flags on 178 classified parts. Another 21 remain unclassified.

[CopperPilot and JLCDFM](factory.json) ran all 33 checks on each
of four Gerber and drill archives. The portal's displayed THT dangers
went 88 → 92 → 88 → 88. The portal groups and truncates results.
Its counters and the physical local inventory are different measurements.
Total displayed dangers and warnings went 693/789 → 696/782 →
692/786 → 692/786. An unnamed row exchanged one danger for one
warning. The exposed trace count fell by three and one missing PTH
warning disappeared. There are still two mask bridge dangers despite
the [local mask-web pass](mask_web_after.json). No check was waived.

## Scope of verification

- [Copper and placement diff](copper.json) adds 30.691 mm and removes
  26.130 mm. Three vias added and three removed leave 657 through
  vias on the same span. The stack, mechanical interfaces and BOM
  are unchanged. RD5 moves to the back. Its side assignment was
  updated in the drawing register after the archive regression caught
  the mismatch. There are 54 top and 145 bottom placements.
- The 6L process check passes. Closest array bore edge is 0.100001 mm
  from UD1.C9. The [DDR fill](ddr_after.json) result stays at 0.551 mm
  worst projected gap. All 78 DDR entries including 75 errors remain,
  as do 34 decoupling findings. [USB0 and USB1](compare_after.json)
  pass the geometric screen, USB2 fails and USB3 is open.
- [Supply crossings](planescreen.json), [radio contacts](radio.json)
  and [antenna aperture](aperture.json) pass. The [DC estimates](rails_after.json)
  use the same [mesh assumptions](../process-v332/README.md). At
  0.045 mm resolution the 500 mA case drops 36.79 mV and the 1 A
  CPU case drops 32.81 mV. No ground or dynamic regulator response
  is included. Power-up timing, thermal and RF performance remain open.
- [17 fitted parts](parts.json) match 230 dedicated pin assignments
  plus [427 shared pins](shared.csv). The drawing register covers 138
  placements. The [stock snapshot](availability.csv) is replayed from
  23 December at 05:14 UTC. Nominal JLC quantities cover 69/69 lines,
  retail LCSC 67/69. C59461 has 0/20, C17531353 has 2/5. The five-board
  parts estimate is $216.84 before attrition, PCB, assembly, taxes and
  shipping. There is no supplier quote.

From an archive of this branch with REA v333 on PYTHONPATH,
`python tools/rescope/control_paths.py` and
`python -m pytest -q tools/test_*_6l.py` pass (29 tests).
Fresh [review exports](package.json) matched 13 Gerbers and two
drills after normalizing dates only, and both assembly CSVs byte for
byte. The published package remains separate. Repeat at final release.
