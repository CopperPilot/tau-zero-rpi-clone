# Two header connections with a continuous CPU supply

**Engineering only · ba6206fe · 85 opens · fabrication hold.** From the
same 5e290101 board, route both I²C2 contacts of the 40-pin header.
No parts, power zones, old traces, existing vias or connector assignments
moved. [KiCad saved and refilled](checks.json) agrees on 85 opens, down
from 87, with zero other rule violations, warnings, ERC or parity findings.
The same 1,064 assigned pads form 390 groups, down from 392 without splits.

![The prior placement, a rejected power cut and retained I²C2 traces](escape.svg)

## What determines a useful route

[REA #187](https://github.com/CopperPilot/rea-hardware/pull/187) checks
each candidate against the declared changes. Reject an undeclared layer
or rip-up, any divided pad group, or a loss on protected circuits. KiCad
decides connectivity independently. A routed target must actually join.
The [trial data](trials.json) include rejected changes. No diagnostic
crossing was released.

| Board | KiCad refill opens | Result |
|---|---:|---|
| 5e290101 | 87 | Common baseline |
| ca6344da | 80 | Reject. Ten connected signals cost three CPU splits, three isolated copper warnings and 87.209 mm on the power layer. |
| 4194c3a6 | 84 | Three joins required removing 13 SPI1 MOSI items. The replacement shortens that route but takes it from two to three vias. CPU supply drop rises to 33.628 mV. |
| a436d57a | 85 | Both I²C contacts joined, widths 0.10 and 0.11 mm. |
| ba6206fe | 85 | Both contacts joined at 0.13 mm, centered on the balls and plated holes. Four 0.35/0.15 mm through vias. No prior route removed. |

Tested 90 targeted rip-up orders and 432 two-net search configurations with
the existing routes locked. The latter yielded 240 geometric proposals
on the three signal layers. The same trial on front and In2 alone yielded
none. Each search used a 900 ms bound per connection and a 20 mm proposal
limit. Only selected proposals went to KiCad. Trying to eliminate a 0.025 mm
segment hidden inside the second data via reduced clearance to SDC0_DET_N
to 0.0812 mm. Shifting one end instead failed hole clearance. Keep the
short overlap within the via land.

## Measurements and limitations

The [route comparison](scope.json) measures 13.841 mm planar on
U1.L5 to DP40.27 and 14.073 mm on U1.D5 to DP40.28. Each has two vias.
[Physical checks](header.json) include the saved-to-refill comparison
and projected reference coverage. The rear clock section is 6.021 mm
with 2.839 mm outside the nearest +3V3 fill and 1.826 mm outside the
more distant In3 ground. These include antipads. The data trace runs
on the front and In2. Treat both as low-speed open-drain bus routes.
Confirm external pull-ups, rise time under load and software assignment.
No electrical or HAT compatibility signoff is implied.

[Fine-grid supply loss](rail_after.json) at the 1 A CPU sensitivity point
increased from [33.107](rail_before.json) to 33.215 mV. SYS remains
24.347 mV and the 0.5 A radio/controller case remains 44.721 mV.
[Local power](local_screen.json), [CC shunts](cccheck.json),
[radio contacts](radio.json) and both [USB0 and USB1 orientations](usb_after.json)
pass their local checks. [USB2 and USB3 still fail](usb_before.json).
The 78 DDR and [34 decoupling](fixdec.json) findings are unchanged.

[Scratch exports](package.json) reproduce the board. The [BOM and CPL](hashes.json)
are unchanged. The [assembly and via screen](local.json) retains 25
spacing flags, 72 through-hole proximity warnings, 27 courtyard flags
and 662 through vias. [Prior pricing](../switches-v321/availability.csv)
is an unchanged estimate. JLCDFM on the preceding revision was still
processing with 30 checks unanalyzed. No online clearance is attached
to this board. Continue the review on the next integrated package.

## Next physical conflict

The [antenna projection](rfcheck.json) uses the
[Johanson 2450AT07A0100001T drawing](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3)
and the selected 5 × 3 mm window. It finds USB-C control traces, Q2 and
ground/power metal inside the window. In4 coverage is incomplete because
zone b7c65abb has no saved fill. The feed to UW1.2 is open. Preserve 3.3 V
connectivity while clearing the window. Check the ground path on every
layer. The aperture check cannot determine radiation efficiency.

Run from the project root with REA v323. Set PREVIOUS to the original
5e290101 board. The checkpoint command must still return nonzero.

```sh
python -m rea_hardware.cli route-scope "$PREVIOUS" hardware/tau-zero-rpi-clone.kicad_pcb \
  --net I2C2_SDA_PI10 --net I2C2_SCL_PI9 --layer F.Cu --layer In2.Cu --layer B.Cu --min-width-mm 0.10
python tools/rescope/checkpoint.py --baseline "$PREVIOUS"
python -m pytest -q tools/test_*_6l.py
```
