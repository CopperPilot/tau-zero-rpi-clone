# HDMI CEC bias and assembly orientation · 49ca7956

**Engineering only. Fabrication remains on hold.** Compared with
fb17f815 at 28f4cac8, [KiCad 10.0.4](checks.json) now reports **65
opens** on the saved and freshly refilled board. Both have zero other
errors, warnings and parity findings. Schematic ERC is clean. The 1,064
assigned pads form 370 groups with no previous contact split. Only the
D17 anode net finished. HCEC from RH6 to U1.G17 remains open.

![HDMI control bias before and after](cec.svg)

## Diode and resistor

The old placement left D17 well away from RH7, separated by the
card socket and adjacent signals. A route without moving either
component required 23.624 mm and three vias in the trial. It was
discarded. Both now sit on the rear near the CEC takeoff. D17.2
reaches RH7.1 in 1.480 mm on one face. RH7.2 joins the I/O supply.
The cathode goes to HDMI1.14. Its [path](cecpath_after.json) from the
connector drops from [15.086 mm](cecpath_before.json) to 5.224 mm,
including traversed barrels. The paths to ED7.4 and RH6.2 stay at
21.840 mm and 21.655 mm. This is a routing result only. No CEC
voltage, rise time or protocol test is implied.

The [CJ B5819WS sheet](https://datasheet.lcsc.com/datasheet/pdf/4be659a7eb08489faf3506e39e4b2342.pdf?productCode=C22624#page=3)
shows the cathode stripe and a suggested 0.70 mm square pattern
on 2.15 mm centers. The [original footprint](pu10_reg334.json)
used 1.00 × 0.70 mm lands on 2.34 mm centers. The [first reroute](ce1_reg334.json)
kept those lands. The package check also [caught a stale top mark](ce1_failmark.json).
The final board and footprint use the suggested pattern. The
rear mark identifies the cathode in both KiCad and the plotted legend.
[Pin, land and spacing checks](parts.json) now cover 232 dedicated
pins on 18 parts and 139 registered land placements including shared
checks. D17 uses its maximum body dimensions and the SOT screening
class as a leaded-part proxy. On equal coverage of 179 components,
23 close pairs fall to 22. The former D17–RH3 gap was 0.106 mm.
Twenty bodies remain outside this screen.

[The copper comparison](copper.json) removes 29.481 mm and adds
17.348 mm. Through vias fall from 657 to 656. Two placements changed.
The BOM did not. The [plated-land inventory](tht333_after.json) has
250 pairs below 2.03 mm on 67 parts, down one pair and one part.
[CopperPilot JLCDFM](factory.json) evaluated all 33 rows on the original,
the first move and the drawing correction. The displayed 692 dangers
and 786 warnings did not change. The original and regenerated 15
machine files were checked allowing date metadata only.

## Placement correspondence and release limits

[REA v334](https://github.com/CopperPilot/rea-hardware/pull/199)
checks a local Y reflection before rotation for explicit rear placements.
[Coverage](angle_map_delta.json) grows from ten to 64 placements
including 42 rear and 712 numbered pads total. Both assembly CSVs
are identical before and after enabling the extra checks. The [independent
comparison](pins.csv) finds D17 at the correct zero-degree axis but
reports a 0.095 mm center offset from the EasyEDA pads. The drawing
supersedes that pad pitch. D17 remains outside the automatic supplier
angle match and needs review on JLC's preview. There are 53 top and
146 bottom placements.

[DDR](ddr_after.json) still has 75 errors and 78 entries overall.
The worst projected gap is 0.551 mm. All 34 decoupling findings remain.
USB0 and USB1 [pass the geometric screen](compare_after.json), USB2
fails and USB3 remains open. Radio contacts, window, DC estimates
and power crossings were rerun. They do not sign off timing, temperature
or antenna performance. The [05:14 UTC stock snapshot](availability.csv)
has the same nominal coverage of 69 JLC and 67 retail lines out of 69.
Five sets of parts are estimated at $216.84, before attrition and
manufacturing costs. There is no supplier quote.

With REA v334 on PYTHONPATH, run
`python -m pytest -q tools/test_*_6l.py`. All 32 tests passed from a
clean archive including the new CEC and orientation checks. The
[package check](package.json) also passed on the fresh export. The
13 Gerbers and two drills matched after date normalization, both CSVs
byte for byte. This covers export fidelity while the board still has
opens. The published manufacturing package is unchanged.
