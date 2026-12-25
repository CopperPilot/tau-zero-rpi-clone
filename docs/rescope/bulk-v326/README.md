# Polarized input capacitor and HDMI routing · 36cf0076

**Engineering draft, fabrication on hold.** The fitted CP26 part is a
KEMET T490B157M010ATE500. Its imported symbol was described as
unpolarized. The positive net already reached pad 1. The schematic
now shows the positive terminal explicitly and the assembly drawing
and plotted dot identify the same end. No part substitution.

![Actual top layout around CP26 and the shell](capacitor.svg)

## Evidence

[KEMET T490 pages 5–8](https://content.kemet.com/datasheets/KEM_T2004_T490.pdf#page=8)
identifies 150 µF, 10 V, case B, the positive stripe and Table 2 land
dimensions. The nominal reflow pattern has 1.80 × 2.23 mm lands on
2.92 mm centers, a 1.12 mm gap and a 5.22 × 3.50 mm courtyard.
The former 1.506 × 2.376 mm lands left 2.214 mm between them.
The new [pin and land checks](parts.json) bind the symbol, board,
supplier code and footprint. They bring dedicated checks to 198 pins
on 15 devices, alongside the shared checks. Combined registered land
coverage reaches 136 of 199. CP26 remains outside the simplified
body-spacing classes. Check actual package tolerances, inrush, surge,
ripple and thermal derating before release.

A 0.125 mm shift alone shorted the negative pad to the HDMI supply.
A trial of the new lands further south overlapped CC1 and TF1
courtyards. The accepted route takes 0.25 mm HDMI power copper around
the ground pad and keeps the CEC trace between the two lands.
[Changed copper and placements](copper.json) show +0.277 mm on
HDMI power and +0.074 mm on CEC with no change to layer or via count.
CP26 still assembles on top at 180°.

## Independent mask and supplier checks

[Measured mask clearance](web.json) to HDMI1.20 rises from 0.0575 to
0.5583 mm. Both lands carry ground. This pair was missed by electrical
clearance and did not appear in the six viewer markers. It still falls
inside the broader 2.03 mm through-hole assembly review band.
[REA v326](https://github.com/CopperPilot/rea-hardware/pull/191) checks
the actual negative mask exposures against the selected
[JLCPCB 1 oz green process](https://jlcpcb.com/capabilities/pcb-capabilities).
Among 720 front and 417 rear openings, gaps below 0.10 mm fall from
[three](mask_before.json) to [two](mask_after.json). Both USB-C
connectors have a measured 0.099976 mm web. These tiny differences
warrant checking the nominal HRO lands. They are not evidence of a
short. The new gate remains red.

[Standalone JLCDFM](factory.json) checked the 15-file engineering
archive. All 33 rows returned, 712 to 711 dangers and 775 to 774
warnings. Via-in-pad warnings fell by two. One pad-spacing danger
became a warning in the totals. The soldermask bridge row remains
six dangers and 17 warnings. Counts can be display-limited. No quote,
panel, POFV, placement or assembly approval.

[KiCad 10.0.4](checks.json) still has 85 opens. Both runs report
zero additional violations, warnings and parity issues. ERC is zero.
All 390 groups are unchanged across 1,064 assigned pads. The
[package comparison](package.json) matched 13 Gerbers and two drills
and all 21 marked disks. A clean checkout reproduced the 15 machine
files ignoring volatile headers, BOM and CPL byte for byte and passed
21 rescope tests. [USB](compare.json) still fails 2 and 3, DDR has
78 findings and decoupling has 34. The [radio feed](aperture.json)
remains open. The [point-in-time sourcing screen](stock.json) still
fails two retail lines, with no price change in the five-board parts
estimate. Manufacturing files remain separate.

From the project root with KiCad 10.0.4 and REA v326 with the gerbers
extra, run the following checks. Generate a package only in a scratch
copy. The mask gate returns findings on this revision.

```sh
python tools/rescope/parts.py
python -m pytest -q tools/test_*_6l.py
```
