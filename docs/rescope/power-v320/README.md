# Input current limit, RTC supply and host controller

**Fabrication hold · e10d3553**. [KiCad 10.0.4](checks.json) reports 87 opens,
down from 90, with zero other errors, warnings, parity differences or ERC
violations on the saved and refilled design. The same 1,062 assigned pads
form 392 groups, down from 395, with no splits. Only the engineering branch
uses this copper. The published manufacturing package stays frozen.

![Input fuse, RTC and host controller routes before and after](power.svg)

## What changed

Four requested pairs failed on [the previous board](power_before.json).
Two were part of one disconnected RTC island. [The revised board](power_after.json)
passes all 19 physical pairs and all seven explicit route checks. It fails
three switch layout checks. See the [placement and copper differences](copper.json).

| Path | Earlier failure | New geometry and measured result |
|---|---|---|
| U6.9 to RE2.1 | Programming resistor disconnected from the eFuse | RE2 moved to the rear of U6. The 1.044 mm planar trace plus one barrel gives 2.547 mm. The ground path is 2.557 mm. ILIM is complete. |
| U2.7 to CP11.1 and RP6.1 | Both passive terminals shared an isolated piece of copper | One transition to the rear and a small RP6 shift complete the RTC net. The two paths measure 5.458 and 5.428 mm including the barrel. |
| U7.12 to CU7.1 | No supply at the 100 nF local capacitor from U7 | Controller moved inward, capacitor directly behind it. Supply and return measure 2.071 and 2.454 mm. The +3V3 rail still has four groups. |

No change to the external connectors, 65 × 30 mm outline, six layers, stack
or four through-via sizes. The board gained two vias and 3.48 mm of trace.
The 1.33 kΩ resistor gives a nominal **2.507 A** eFuse limit under the
[profile](../../../rea/protection-6l.json), with a modeled interval of
2.183–2.845 A. This calculation does not validate turn-on, overcurrent
duration or the loaded board's supply margin.

## USB-C and assembly

The [TI TUSB320LAI drawing](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=36)
shows 0.70 × 0.20 mm lands on pins 1, 2, 7 and 8 and a 0.67 × 0.20 mm
stencil on those leads on page 37. The earlier lands were 0.505 mm long.
Use R0.05 corners, non-mask-defined lands and 0.02 mm mask expansion per
side, an engineering selection inside the 0.05 mm drawing maximum.
The generic [placement screen](pins.csv) retains its U7 review flag
for the 0.10 mm difference from the supplier library. Check the orientation
in the assembler preview before release.

All 12 controller functions and positions match the [independent register](parts.json).
The ten dedicated tables cover 177 pins. The overlapping [shared comparison](shared.csv)
must be counted separately. The two drawing registers together cover 134 of
198 fitted references. The controller is strapped for DFP operation, with
PORT pulled up, EN_N low, ADDR open and pins 6 to 8 unused. Verify the
supply ramp, enable timing and attach/detach behavior separately.

[Both CC paths per connector](contacts.json) retain the short clamp paths
and nearby grounded returns. The two longer host contact-to-controller
paths grow by 0.62 and 0.41 mm. Compare [USB before](usb_before.json)
and [after](usb_after.json). USB0 and USB1 still pass the modeled screen.
USB2 still exceeds branch and skew budgets. USB3 is open. Memory and
[decoupling](fixdec.json) results did not change at 78 and 34 findings.
The [23 radio checks](radio.json) only cover connectivity.

## Factory feedback

CopperPilot ran the existing authenticated JLCDFM session with machine plots
only. Each [33-row record](factory.json) identifies the input board and ZIP
by SHA-256. The archive contains the 13 Gerbers and two drills from the
[verified scratch package](package.json). All 198 placements were exported,
59 top and 139 bottom. There is no factory clearance.

| Board MD5 prefix | Dangers | Warnings | Decision |
|---|---:|---:|---|
| e23e290d | 720 | 792 | Common start |
| 1ac18a8b | 724 | 797 | Reject. [Selected viewer details](trial_locations.json) show 0.07 mm to exposed trace and two 0.05 mm via separations at U7. |
| e83602ae | 720 | 789 | Reworked escapes, moved U7 inward and changed mask expansion from 0.03 to 0.02 mm. Only 92.7% of the pin-one dot survived the plot. |
| e10d3553 | 720 | 789 | Adjusted U7, CU7, host ID and the dot. Full dot visible. Orientation check passed. |

Relative to the start, four pad spacing and one mask bridge warning cleared.
One via-in-pad and one mask-opening warning were added. The [local screen](local.json)
has 25 body spacing flags across 177 classified parts, down from 26.
RP3 and RP4 are 0.259 mm from U7 against 1 mm guidance. The through-hole
proximity count rose from 70 to 72. Three nonconnector edge flags remain.
TYPEC1 needs a panel solution. Registration, paste and solderability remain open.

[Fine-grid supply loss](rail_after.json) under the stated 0.5 A test loads
is 44.973 mV versus [45.118 mV](rail_before.json) on the previous board.
At an extra 100 mA drawn through U1.D7 it reaches 60.342 mV. The copper
model excludes ground and regulator loss. The 1 A SYS and CPU cases remain
24.347 and 33.107 mV. These are sensitivity points, without thermal signoff.

The unchanged BOM reuses the [timestamped stock captures](availability.csv)
and [five-board estimate](stock.json). JLC had nominal quantity on 69 of
69 lines. LCSC had 67, with C59461 at 0 of 20 and C17531353 at 2 of 5.
Parts alone total $216.77 before attrition, fees, PCBs, assembly and delivery.
No supplier quote or inventory reservation exists.

## Remaining switch work

U4 and U5 programming traces measure 4.032 and 6.337 mm with two vias
each. Their design budgets are 1.1 mm with no vias. C40 is 24.576 mm from
U4.B1 against 2.5 mm. Preserve the converter input bypass and give the
host switch its own nearby capacitor. The [layout check](power_after.json)
requires all three fixes regardless of DC model availability.

With REA v320 on PYTHONPATH, run the following in the repository root.
The local power, USB and checkpoint commands return nonzero while open.
The tests track component contracts and accepted improvements.

```sh
python tools/rescope/local_power.py
python tools/rescope/parts.py
python tools/rescope/clamps.py
python tools/rescope/usb.py
python tools/rescope/checkpoint.py --baseline "$PREVIOUS"
python -m pytest -q tools/test_*_6l.py
```
