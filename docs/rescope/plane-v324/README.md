# A second 3.3 V path across the GPIO header

**Engineering only · 38c18f79 · fabrication hold.** A through via on
DP40 pin 10 blocked the fill between header pins 15 and 16. KiCad still
saw a single connection from L2 to UW1 around the other edge of the
board. Clearing that edge for ANT1 then isolated the module supply.
The fixed pins and antenna stay in place.

![Actual In4 fills and through holes](crossing.svg)

## What changed

Move the 0.40/0.20 mm UART via from (155.47, 116.685) to (156.12,
116.67) mm. The [replacement](copper.json) uses the same two signal
layers with 0.11 mm instead of 0.10 mm width. Routed length goes from
10.7505 to 10.7790 mm. Remove unused zone b7c65abb on In4, which
declared +3V3_VCC_IO but had no saved polygons. In an isolated removal
all 398 filled polygons on the 38 remaining zones matched after refill.
No change to the 65 × 30 mm outline, layer count, drill set, parts or
placement. No added process charge assumed. No quote.

[REA v324](https://github.com/CopperPilot/rea-hardware/pull/189) tests
the local fill between (152.31, 116.49) and (157.39, 116.49) mm on
In4. The engineering minimum of 0.30 mm is twice the minimum fill width
of this zone. Both endpoints were in copper before the fix. The local
[geometric check](path.json) failed on ba6206fe and measured a 0.338 mm
path after the change, both saved and freshly refilled. A path outside
the window cannot satisfy this check.

## Independent DC comparison

[Baseline](rail_before.json) and [trial](rail_after.json) use the same
85 °C copper model, 20 µm via plating assumption, 100 mA at U7.12 and
200 mA each at UW1.9 and UW1.22. Added load at U1.D7 is a sensitivity
sweep. None of the loads is a vendor rating. Values are maximum source
to loaded pad drops in mV at 45 µm pitch.

| Added U1.D7 load | ba6206fe | 38c18f79 |
|---|---:|---:|
| 0 mA | 44.721 | 21.160 |
| 10 mA | 45.779 | 21.581 |
| 50 mA | 52.049 | 23.264 |
| 100 mA | 60.040 | 26.395 |

At 90 µm pitch the 0 mA case gives 44.373 and 21.068 mV. The 1 A SYS
and CPU tests remain at 24.347 and 33.215 mV at 45 µm. The solver
excludes the ground return, regulator, connector and transient responses.
RC1.1, R4.1 and R6.1 are still isolated. Do not count them as supplied.
A [separate clearance trial](trials.json) took 3.3 V drop back up to
36.791 mV at 500 mA. It kept the lower path intact. The RF feed and
window are pending on this checkpoint.

## Verification and remaining risk

[KiCad 10.0.4](checks.json) reports 85 opens, no other violations, zero
ERC and zero parity findings before and after refill. No change across
1,064 assigned pads and 390 groups. DDR and decoupling remain at 78
and 34 findings. [USB](usb_after.json) still fails channels 2 and 3.
The [scratch package comparison](package.json) matched 13 Gerbers and
two drills. [BOM and CPL hashes](hashes.json) stayed identical.
Neither the published package nor the six-layer draft is released.

[JLCDFM snapshots](factory.json) match the labeled 15-file archives
byte for byte against each earlier temporary package. The stalled
5e290101 viewer showed all 30 checks pending for 1,524 s. Refreshing
only the matching viewer recovered 33 analyzed rows. Dangers fell from
720 on e10d3553 to 714 on 5e290101. Warnings fell from 789 to 775.
Pad spacing lost four dangers and eleven warnings, via-to-pad lost two
dangers. One trace spacing row and soldermask bridge each added one
warning. Blank and repeated check rows remain separate. These counts
apply to those earlier boards. JLC did not initially detect 38c18f79,
so it receives no factory pass.

Reproduce with KiCad 10.0.4 and REA v324 from the root of this revision.

```sh
python tools/rescope/supply_crossing.py
OPENBLAS_NUM_THREADS=1 python tools/rescope/rail_study.py
python -m pytest -q tools/test_*_6l.py
```
