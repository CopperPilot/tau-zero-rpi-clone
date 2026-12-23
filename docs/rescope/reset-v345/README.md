# Reset and recovery access · d61d97ee

**Fabrication hold.** The [saved and refilled board](checks.json)
has 49 opens, down from 52 on [da7c93e6](../sd-v343/README.md).
Both runs report zero warnings, zero other rule errors, matching
schematics and 354 connected groups across 1,064 assigned pads. ERC is
zero. The outline, connectors, six-layer stack and through-via sizes
are unchanged.

![Actual reset and recovery copper including the first joined layout](reset.svg)

## Escape the PMIC and preserve the USB pair

A filled through via under U2.13 reaches RS1.2 in 6.756 mm.
RS1 moved next to CS3. Moving both USB0 conductors together on In2.Cu
by 0.165 mm exposed a 0.164 mm gap in the negative leg's reference.
Moving them 0.200 mm instead preserved the 0.066 mm maximum gap.
[Coupled fraction](compare_after.json) went from 0.775 to 0.777
with about 0.002 ps skew in the board model. [The reset join](reset-checks.json)
left 51 opens. Those measurements cover the routed board, with no claim
about the reset waveform, high-speed eye or startup.

## Keep recovery off the memory supply plane

Of 372 bounded trials, 63 found paths and all used In4.Cu. One
[49-open trial](refinement-rejected.json) cut into a DRAM supply path.
At 1 A its worst modeled drop went from 20.423 to 28.412 mV. All 23
loads missed the 0.5 mV regression budget. We discarded that copper.

The [rear escape](strap-checks.json) adjusted the UART0 transmit via,
shared an adjacent ground escape, moved RS9 and TP1 and made room at
the SDC0 command bend. The [supply drop](refinement-strap.json)
returned to 20.406 mV. The factory viewer still flagged the new route.
[Factory locations](row11.json) show four old and five new detections
in the unnamed routing row between da7c93e6 and c9d0da2d.

![Actual copper with the shared and separate I/O paths](feeds.svg)

Rotating RS7 and moving the two nearby vias gave RS7 and RS9 separate
I/O supply taps. The [final paths](controls_after.json) measure 1.102 mm
from RS7.1 to RP7.1, 5.256 mm from RS9.1 to U1.E18 and 20.880 mm
from RS9.1 to U2.12. KiCad also checks the cross-plane connection.
The [scope comparison](scope.json) confirms AP_RESET_N, +3V3_VCC_IO
and the FEL recovery net joined without splitting previous connections.

| Board path | Before, mm | Rear escape, mm | Final, mm |
| --- | ---: | ---: | ---: |
| U1.A16 to RS1.1 | 5.869 | 8.207 | 6.831 |
| U1.A16 to CS3.1 | — | 7.314 | 5.938 |
| RS1.1 to CS3.1 | 7.659 | 0.893 | 0.893 |
| U1.B17 to RS9.2 | open | — | 5.347 |
| U1.B17 to TP1.1 | open | — | 6.229 |

[REA v345](https://github.com/CopperPilot/rea-hardware/pull/210)
compares the same [load distribution](loads.json) at 0.090 and 0.045 mm
mesh pitch, 85 °C copper and 20 µm via walls. At the finer pitch the
[final memory rail](refinement-after.json) reaches 20.678 mV, up 0.256 mV
from the reset-only board. These are sensitivity estimates using 1 A
spread equally across 23 loads. They omit the return path, component
impedances, transients and regulator response.

## Manufacturing feedback and verification

| Engineering upload | Opens | JLCDFM dangers | Warnings | Unnamed routing row |
| --- | ---: | ---: | ---: | ---: |
| da7c93e6 | 52 | 667 | 786 | 107 |
| c9d0da2d | 49 | 667 | 787 | 108 |
| d61d97ee | 49 | 662 | 789 | 105 |

[All 33 rows](factory.json) finished on the final engineering upload.
Trace spacing dangers fell from 69 to 67 in the last step and the
mask-opening-to-trace row added one warning. Two pad spacing dangers
and two mask bridge dangers remain. [Three unnamed checks](modal-after.json)
have truncated detail coverage. Their counts cannot be used as a
full coordinate list. [Matching displayed locations](row11-final.json)
within 0.025 mm on the same layer with the same measured value and object
types left 5 earlier and 2 later reports unmatched between c9d0da2d
and d61d97ee. Capped layer tables can change which features are visible.
The [local 0.10 mm screen](route-gaps.json)
fell from 914 to 909 findings with none introduced, leaving 799 widths
and 110 gaps. Its thresholds and counting method differ from the viewer.

The [via audit](bore335_after.json) shows zero partially crossing bores.
There are 665 through vias and 141 distinct contained pad contacts plus
four repeat labels. Fill and cap acceptance is open. There are still
26 assembly pairs to review, 75 [DDR errors](ddr_after.json), a USB2
branch and skew failure and an incomplete USB3 route. No BOM or process
change is assumed. There is no supplier quotation or release approval.

- Run `python tools/rescope/control_paths.py` for the 78 contact checks
  and 45 explicit board paths. The distances above are regression
  measurements. No reset ramp or strap sampling time was inferred.
- Run `rea-hw compare-rail BASE TRIAL --net +1V35_VCC_DRAM --source LP3.2
  --loads loads.json --pitch-mm .09 --copper-c 85 --wall-um 20
  --tolerance-mv .5 --max-mesh-shift-mv .5` against the reset-only board.
- A clean archive of 7e08e30 passed 40 tests with
  `python -m pytest -q tools/test_*_6l.py`.
  Fresh [package](package.json) generation reproduced 15 machine
  files after timestamp normalization and both assembly CSVs byte for
  byte. Only the two drills and 13 plots were used for online DFM.
  The published manufacturing package remains separate.
