# Antenna window and assembly marks · 474c1338

**Fabrication hold.** ANT1 remains on top at the same board edge. Both
AP6212 and the connectors stayed fixed. The six-layer antenna window
now passes after a fresh refill. The radio channel still fails because
UW1.2 and R10.1 are disconnected.

![Board areas under and around the fixed antenna](window.svg)

## What changed

The [Johanson 2450AT07A0100001T layout, page 3](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3)
informs the board-specific 5 × 3 mm window. In the [prior
board](aperture_before.json), the two ground planes each occupied
12.7001 mm² outside the registered launch shapes. Power, vias and
copper on both faces also entered the window. The [six-layer
comparison](aperture_after.json) measures zero excess area on every
layer. The only allowed launches are the short top ground and feed
connections to the four specified antenna lands. A ground via sits
outside the window. Two former ground vias under the antenna are gone.
This checks copper geometry. Actual match, efficiency, tolerance to the
USB plug and enclosure, and Wi-Fi performance remain open.

[Q2 moved on the rear and R10 turned on the front](copper.json).
Moving Q2 initially cut through seven existing connections. Rebuilding
those restored all original pad groups. [CC1 and CC2](cccheck_before.json)
receiver distances changed from 19.135 and 22.200 mm to [19.054 and
23.020 mm](cccheck_after.json). The greatest contact-to-protection run
is still 4.789 mm, inside the 5 mm engineering screen. The additional
CC2 length is a tradeoff. USB0 and USB1 retain both orientations.
[USB2 and USB3 still fail](usb_after.json).

Clearing power from the antenna area removed an upper 3.3 V path. The
[lower path](planescreen_after.json) retains its 0.338 mm local width.
On the 45 µm grid with 85 °C copper, 100 mA to U7.12 and 200 mA to
each UW1 supply, the peak simulated supply-side drop rose from
[21.160](rail_before.json) to [36.791 mV](rail_after.json). With
another 100 mA on U1.D7 the change was 26.395 to 44.499 mV. These
are sensitivity cases. They omit return loss, transient behavior and
unconnected loads. Preserve this path and improve the feed separately.

## Package and JLCDFM

Q2 still had a drawn dot on two rejected trials. Their bottom Gerbers
retained [16.013% and 69.323%](ink.json) of the dot after masking.
The corrected position passes a 0.1 µm boundary tolerance and
retains 99.9985% in polygonal measurement. All 20 registered marks
pass with REA v325 and Gerbonara 1.5.0 or 1.6.3.

[KiCad 10.0.4](checks.json) reports ERC zero, parity zero, 85 opens
and no other errors or warnings saved or refilled. All 1,064 assigned
pads retain their original 390 groups. DDR and decoupling stay at 78
and 34 findings. [659 through vias](local.json) use four existing
sizes. There are still 25 spacing flags among 178 classified parts.
The scratch [package](package.json) matches 13 plots and two drills.
Independent regeneration from the committed project reproduced the
15 machine files apart from volatile headers and both CSVs byte for
byte. The BOM stayed identical. The CPL has two position and rotation
changes. [Archive digests](hashes.json) distinguish timestamped builds.

The quote site timed out without detecting this revision. The
standalone JLCDFM viewer accepted the 15-file board-only archive.
The viewer initially showed 30 pending rows. A refresh on the same
labeled upload yielded [33 analyzed rows](factory.json). The displayed
totals changed from 714 dangers and 775 warnings on 5e290101 to 712
and 775. This comparison includes intervening board changes. Pad
spacing lost two dangers. Warnings changed by −2 for via-in-pad, +3
for trace spacing, −1 for via-to-pad, +1 for mask exposing trace and
−1 for negative mask expansion. Display limits apply. The first
package was checked byte for byte against the supplier input and the
fresh plots against those same 15 files after stripping volatile headers.
No quote, assembly approval or release follows from this upload.

## Reproduce

Use REA v325 with the gerbers extra. The antenna command returns 1
until the entire RF path passes. The regression checks the resolved
window separately from the open feed.

```sh
python tools/rescope/antenna.py
python tools/rescope/supply_crossing.py
OPENBLAS_NUM_THREADS=1 python tools/rescope/rail_study.py
python -m pytest -q tools/test_*_6l.py
```
