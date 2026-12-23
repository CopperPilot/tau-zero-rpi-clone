# USB-C configuration channel protection

**e23e290d · engineering only · fabrication hold.** The [saved and refilled
board](checks.json) has 90 opens. Both checks report zero other errors,
warnings and schematic differences. ERC is zero. The same 1,062 assigned
pads form 395 groups with no splits. The 65 × 30 mm outline, six layers,
connector positions, drill sizes and stack are unchanged.

![CC copper and shunt paths before and after](cc.svg)

## Why change connected signals?

The old TYPEC1_CC2 ran to a shunt close to a mounting hole. Its shortest
modelled path from the connector to ED4 measured 32.48 mm, while its pull
resistor was only 3.64 mm away. The host pair ran to protection next to U7.
For ED3, KiCad reported connectivity but REA could not reconstruct the
original branch. There is no defensible old length for that path.

[REA v317](https://github.com/CopperPilot/rea-hardware/pull/182) checks
the connector, shunt, receiver and nearby ground via independently.
The [profile](../../../rea/clamps-6l.json) selects 5 mm contact to shunt
including via barrels and 1 mm from the shunt's return pad to a via
intersecting the two main planes and the rear local In4 ground pour.
These are engineering limits. No ESD immunity or surge rating is implied.

| [Controlled run](contact.json) | Change | Outcome |
|---|---|---|
| u08 · 9d72caad | Previous checkpoint | No measurable clamp path under 5 mm |
| mc2 · 71bebc2b | ED4 moved and three exposed mask areas addressed | One short signal path, original land geometry |
| n9 · eb95536c | All four CC diodes moved to the connector ends using the Nexperia pattern | All four signals within budget, three returns miss In4 |
| n10 · bb9da219 | Extend local rear ground | All four complete, ED11 orientation dot clipped |
| n11 · e23e290d | Move ED11 dot 0.22 mm left | Full dot on the plot and zero viewer silk-to-pad warnings |

The new CC traces total 42.60 mm, down from 119.45 mm, with six signal vias
in place of eleven. [Whole-board copper and CPL changes](copper.json) include
the separate VBUS and ground edits. Seven positions or rotations changed.
[USB before](usb_before.json) and [USB after](usb_after.json) have identical
results for all four data ports. USB0/1 pass the geometry comparison,
USB2/3 fail. All 78 DDR and 34 [decoupling findings](fixdec.json) remain.

## Pin, footprint and power checks

Nexperia [PESD24VF1BL table 2 and figure 9](https://datasheet.lcsc.com/datasheet/pdf/a0a13a37652c10ad2f9b1e7a586598b3.pdf#page=8)
and the [SOD882 reflow drawing](https://assets.nexperia.com/documents/package-information/SOD882.pdf#page=3)
give two cathodes and a bidirectional device. Keep K1 on the signal and K2 on
ground. On ED2, ED3, ED4, ED13 and ED14 the old 0.40 × 0.60 mm rectangular
copper on 0.60 mm centres becomes 0.40 × 0.70 mm at 0.70 mm pitch, corners
R0.05, with 0.05 mm mask expansion and separate 0.30 × 0.60 mm stencil
openings. [Source check](parts.json) includes these ten pins, the two ST
parts, Samsung and AMPAK. Together with the separate 124-part drawing
register, coverage is 133/198. The [supplier-axis comparison](pins.csv)
retains the resulting 0.05 mm changes for review. ED2 protects VBUS and
needs a separate multi-contact power review. It is outside the CC gate.

The [3.3 V copper model before](rail_before.json) and [after](rail_after.json)
use identical loads and 0.045 mm fine pitch. The module case moves from
45.926 to 45.118 mV worst drop. With another 100 mA at U1.D7 the result
moves from 61.508 to 60.498 mV. CPU and system drops at 1 A remain 33.107
and 24.347 mV. Multiple power islands remain. These comparisons omit return
and regulator impedance. [Radio signal connectivity](radio.json) still
passes the 23 selected checks without demonstrating a valid startup sequence.

## Factory comparison and cost

Five [CopperPilot MCP review uploads](factory.json) contain 13 Gerbers and
two drills each, compared byte-for-byte to the applicable temporary export.
All 33 viewer checks completed on each. Dangers fell from 731 to 720.
Trace spacing fell by one, pad spacing by six, mask bridges by one and
openings exposing trace from three to zero. Warnings rose from 783 to 792,
including six extra via-in-pad and nine extra pad-spacing warnings.
The prior trial had two additional silk-to-pad warnings. All flags remain
open until resolved. The [local screen](local.json) covers 177 devices.
SMD spacing advisories fell from 30 to 26, nearby through-hole flags rose
from 68 to 70 and four components still fail the edge clearance screen.
There are 667 through vias in four sizes on one span.

The [scratch package](package.json) matched the refill on all 13 layers
and both drills, with 60 front and 138 rear placements, 69 BOM lines and
zero placement errors. Only the C2443373 footprint name changed in the BOM.
Reapplying the [same timestamped inventory](availability.csv) to those
quantities gives a [five-board parts estimate](stock.json) of $216.77.
JLC assembly counts covered all lines, retail covered 67. C59461 had
0/20 and C17531353 had 2/5. Recheck stock and feeder attrition before
release. No process change, supplier quote or order.

## Reproduce

Run in a clean checkout with REA v317. The previous board must have its
matching project and design rules. The checkpoint and USB reports exit
1 on the open release gates. The source and shunt checks exit 0.

```sh
python tools/rescope/checkpoint.py --baseline "$PREVIOUS"
python tools/rescope/parts.py
python tools/rescope/clamps.py
python tools/rescope/usb.py
python tools/rescope/radio_connections.py hardware/tau-zero-rpi-clone.kicad_pcb
python -m pytest -q tools/test_*_6l.py
```
