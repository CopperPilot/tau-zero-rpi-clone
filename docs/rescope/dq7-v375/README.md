# Shorten DQ7 and measure it against both strobe polarities

**55fdbedb stays on fabrication hold.** The [previous checkpoint](../led-v373/README.md)
and this [board](checks.json) both have 29 opens, zero other KiCad errors
and zero warnings as saved and after a fresh refill. ERC and parity are clean.

![Matched views of the DQ7 rear escape](dq7.svg)

## Why this path

The old rear route had a rectangular detour, four overlapping joints
with submicron endpoint differences and a 0.0975 mm neck. A first PWM1
escape would have introduced about 0.034 mm of additional projected
return gap at DQ7. This revision changes only DQ7 on B.Cu and leaves
PWM1 open for a separate trial. Both vias, In4 fill, ports and parts
stay fixed. The revised path has one tuning bend with 45° corners and
a 0.100 mm minimum width. The alternative with about 0.003 ps offset
left less than 0.100 mm clearance to DQ5. We chose a little more delay
for a wider gap.

| Measurement | 89a61ac5 | 55fdbedb |
| --- | ---: | ---: |
| Board path, mm | 16.753 | 15.749 |
| Rear part of path, mm | 12.660 | 11.656 |
| Board flight, ps | 100.423 | 94.650 |
| Flight minus mean DQS0, ps | +5.787 | +0.014 |
| DQ7 projected rear gaps, mm | 0.551002 | 0.551001 |
| Board segment pairs below 0.102 mm | 357 | 351 |
| Board segment pairs below 0.100 mm | 40 | 37 |

[Edit scope](scope.json) and [copper delta](copper.json) bound the
change. [REA v375](https://github.com/CopperPilot/rea-hardware/pull/240)
checks [52 protected nets](projection.json), including the two radial
DQ7 exits against identical reference fill. The subnanometer change
in gap length is rounding. Both voids are still present. See the
[0.102 mm](margin.json) and [0.100 mm](route-gaps.json) screens for the
actual segment pairs. These counts and the viewer rows use different
geometry and grouping.

## What still limits the byte lanes

[REA v376](https://github.com/CopperPilot/rea-hardware/pull/241)
measures all 22 named data, mask and strobe paths [before](byte-before.json)
and [after](byte-after.json). Each byte uses the mean delay of its own
two strobe polarities. The largest absolute offsets remain on DM0
and DM1 at 19.924 and 21.019 ps. The pair differences remain 0.010
and 0.181 ps. The 22 ps data and 1 ps strobe comparison limits are
engineering budgets for this experiment. Package timing, loss,
loading, crosstalk and receiver margins remain open.

[74 DDR errors remain](ddr_after.json). [Two messages changed](finding-delta.json).
DQ7 still has a nominal 61 Ω rear section and 12.742 mm across all
widths and layers outside the impedance band. The wider return-path
screen also flags 11.7 mm. [High-speed](high_speed_findings_after.json),
[route geometry](route_quality_findings_after.json), decoupling, power
and system startup remain separate gates. [The 145 contact checks](controls_after.json)
pass. No changes to the stack, drill program or assembly.

## Factory check and reproduction

CopperPilot read 33 completed JLCDFM rows for each matching engineering
archive. [Totals](factory.json) change from 590 dangers and 899 warnings
to 590 and 898. All 58 and 39 danger locations on the [first](spacing.json)
and [second](spacing-secondary.json) trace spacing rows respectively
match within 0.025 mm. [Other detail samples](modal-after.json) have
viewer limits.

The one disappearing warning was at (121.69, 110.24) mm on the
rear. [Full location comparison](via-pad-sites.json) identifies
[the same through via inside C17.2 before](bore335_before.json)
and [after](bore335_after.json). Both versions have a 0.25 mm
bore in a 0.45 mm land at (121.686, 110.238) mm on GND. Count this
as a viewer discrepancy. No physical via-in-pad improvement is claimed.
The local inventory and fill/cap qualification remain necessary.

The six-layer tests in a fresh export of be1a240 ran with
`python -m pytest -q tools/test_*_6l.py` and passed all 46 tests.
[Regeneration](package.json) matched 15 timestamp-normalized machine
files, BOM and CPL. Only [the rear copper plot](normalized-archives.json)
changed between these two archives. The manufacturing package on main
remains separate. No quote, order or manufacturing release.

Next, close the K4 to pin 32 path and repeat the [release checks](../CHECKLIST.md).
