# SD command and HDMI clock ground returns

**Fabrication hold.** 2bab3290 → 17e4e5b6. [Trial evidence](record.json),
[package validation](package.json) and [via-to-land inventory](sites.csv).

![RC1 geometry, both faces superimposed](rc1.svg)

An initial search within 1 mm of the isolated transitions missed a useful
shared site. Expanding to 1.4 mm around RC1 found (153.680, 118.925).
The wider trial adds three 0.30/0.15 mm through ground vias. All
signal tracks, existing vias, component locations and design rules stay
unchanged. Centre distances to nearest ground via in mm follow.

| Transition | Before | After |
|---|---:|---:|
| SD command at 152.730,119.375 | 5.982 | 1.051 |
| SD command at 153.755,118.325 | 5.198 | 0.605 |
| SD command at 150.830,113.975 | 1.265 | 0.539 |
| HDMI control clock at 165.885,98.344 | 1.847 | 0.538 |

The other four transitions are unchanged. No suitable new site within
1.4 mm was found near U1 (143.355,109.575) with this grid and fill
filter. Maximum SD distance is now 1.367 mm. Track length outside
adjacent ground fills remains 8.418 mm on SD and 14.342 mm on HDMI SCL.
This measures geometry only. Verify return currents, timing and signal
integrity before release.

## Why the other trials failed

All three rejected trials preserved 174 opens, yet the first saved
refill assigned one intended ground via to +3V3 or +3V3_VCC_IO and
produced a new dangling via. The selected sites retained GND and
intersected both In1 and In3 ground fills after fresh refill and replot.
Use REA via-spots with --require-fill In1.Cu --require-fill In3.Cu and
--pad-gap 0.13 for screening. Always verify intended nets against the
first saved result. The v278 package gate checks subsequent changes
between the saved board and a fresh refill.

## Local verification

Saved and refilled checks each returned 174 opens, 156 warnings,
zero DRC errors and zero parity issues. ERC zero. All 1,062 pads
retained their 479 groups. All 79 DDR messages remained unchanged.
Independent 1 A equal-share supply screens at 85 °C with 20 µm plating
and 0.09 mm mesh remained 28.061 mV CPU, 10.231 mV SYS and 24.026 mV
DRAM. These do not bound transient or ground voltage.

Fresh replot matched 13 Gerbers and two drill files. Drill hits increased
from 716 to 719. The 170 possible via-in-pad sites did not change. BOM
and placement exports were byte-identical. No process change, quote,
assembly upload or order. The published manufacturing package is untouched.

## Process and power checks

CopperPilot's 17e4e5b6 upload detected 30 × 65 mm and six layers. The
default web estimate was $32.10 for five bare boards with assembly off,
before shipping. It selected no specific stackup, OSP and a minimum drill
setting of 0.30 mm. The actual board uses 0.15 mm drills and the intended
JLC06161H-3313 stack. Exclude this default estimate from the design cost.
There is no confirmed quote.

The [refilled rail audit](islands.json) found 18 disconnected pad groups
on +3V3_VCC_IO, 15 on +5V, 13 on +3V3 and 10 on +1V8. These four rails
account for 52 opens. U6.6 and U2.2, U2.17 and U2.20 are each alone on
+5V. U2.12 is isolated from the SoC I/O supply. Next join the input
power path and its local bypass network, then verify source-to-load
connectivity and voltage drop. Keep LX1/LX2 and electrical signoff open.

## Supplier feedback

Both 2bab3290 and 91e25465 completed 34 checks with matching viewer
labels. Danger counts stayed at 859. Warnings rose from 785 to 793,
all eight in pad spacing. Two new via pairs had edge gaps near 0.142 mm.
Moving the two ground vias 0.05 mm outward on 17e4e5b6 increased those
gaps to about 0.189 and 0.188 mm. This is a hypothesis for the extra
warnings. Twice a loading overlay intercepted the DFM button until the
10 s click timeout. Login remained active. Retry the final archive and
locate flagged items before claiming supplier improvement.
