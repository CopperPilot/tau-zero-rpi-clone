# Hard constraints and Raspberry Pi Zero positions

Written by `tools/hard_constraints.py`, do not edit. Checklist item R6.13.

Coordinates in mm from the corner at the top left, with the USB and HDMI edge at the top and the header at the bottom. The Pi Zero
drawing is turned by 180 degrees to match. A connector position is the centre of its opening.

Movement is counted from the board of tag `fallback-84fc3205`. It is pass or fail, limit 3 mm. The offset from the Pi Zero is a separate row, for information.
The final board has the footprint `MountingHole_2.7mm_M2.5`. A board with 3.0 mm holes is an old state and fails.

## Layout M (n6q, unrouted base)

Board file md5 `43105dfd08774550d4dac99af6bbfc58`.

| Item | Limit or Pi Zero value | Board | Result |
|---|---|---|---|
| Outline | 65 x 30 mm | 65.000 x 30.000 mm | PASS |
| Outline shape | corners R 3.0, no cut-out, 1942.3 mm2 | 1942.2 mm2, 0 cut-outs | PASS |
| Copper layers | 6 | 6 enabled, 6 in the stackup | PASS |
| Through vias only | 0 blind, buried or micro | 460 vias, 0 blind, buried or micro, 0 not from F.Cu to B.Cu | PASS |
| Vias with one size on all layers | all | 0 with their own size per layer | PASS |
| Via size | at least 0.30 mm, drill 0.15 mm, ring 0.075 mm | smallest 0.30/0.15 mm, 0 below | PASS |
| Part holes | drill at least 0.15 mm | 62, 0 below | PASS |
| Mounting hole centres | 3.5 mm from both edges, 58 x 23 mm apart [Z] | 4 holes, largest offset 0.00 mm | PASS |
| Mounting hole diameter | 2.7 mm, approved by the owner; Pi Zero 2.75 +/-0.05 mm [Z] | 2.70 mm (-0.05 mm) | PASS |
| 40-pin header | centre 32.50, 26.50, pin 1 at 56.63, 25.23 [Z, 2W] | centre 32.50, 26.49, pin 1 at 56.63, 25.22, largest pin offset 0.01 mm | PASS |
| Face of the header | F.Cu | F.Cu | PASS |
| HDMI1, mini-HDMI: movement along the edge | at most 3 mm from 47.50 (x, fallback-84fc3205) | 47.50, moved +0.00 mm | PASS |
| HDMI1, mini-HDMI: offset from the Pi Zero | 52.60 = 65 - 12.4 [Z] | 47.50, -5.10 mm | for information |
| TYPEC2, USB (Pi: OTG): movement along the edge | at most 3 mm from 23.59 (x, fallback-84fc3205) | 23.59, moved +0.00 mm | PASS |
| TYPEC2, USB (Pi: OTG): offset from the Pi Zero | 23.60 = 65 - 41.4 [Z] | 23.59, -0.01 mm | for information |
| TYPEC1, USB (Pi: power): movement along the edge | at most 3 mm from 11.40 (x, fallback-84fc3205) | 11.09, moved -0.31 mm | PASS |
| TYPEC1, USB (Pi: power): offset from the Pi Zero | 11.00 = 65 - 54 [Z] | 11.09, +0.09 mm | for information |
| TF1, microSD slot: movement along the edge | at most 3 mm from 16.50 (y, fallback-84fc3205) | 16.50, moved +0.00 mm | PASS |
| TF1, microSD slot: offset from the Pi Zero | 16.90 = 16.9 [Z] | 16.50, -0.40 mm | for information |
| J1, ribbon connector (Pi: camera): movement along the edge | at most 3 mm from 15.00 (y, fallback-84fc3205) | 15.00, moved +0.00 mm | PASS |
| J1, ribbon connector (Pi: camera): offset from the Pi Zero | 15.00 = 15 [W] | 15.00, +0.00 mm | for information |

For information: a standard Raspberry Pi Zero case does not fit: the HDMI opening is 5.10 mm off. A fit is not required, and mini-HDMI stays where it is (owner decision 2, docs/BRIEF.md, 28 Dec).

## Layout D (base_d10, unrouted base)

Board file md5 `4f5d94f464965ca0bbbfa458ae841cae`.

| Item | Limit or Pi Zero value | Board | Result |
|---|---|---|---|
| Outline | 65 x 30 mm | 65.000 x 30.000 mm | PASS |
| Outline shape | corners R 3.0, no cut-out, 1942.3 mm2 | 1942.2 mm2, 0 cut-outs | PASS |
| Copper layers | 6 | 6 enabled, 6 in the stackup | PASS |
| Through vias only | 0 blind, buried or micro | 563 vias, 0 blind, buried or micro, 0 not from F.Cu to B.Cu | PASS |
| Vias with one size on all layers | all | 0 with their own size per layer | PASS |
| Via size | at least 0.30 mm, drill 0.15 mm, ring 0.075 mm | smallest 0.30/0.15 mm, 0 below | PASS |
| Part holes | drill at least 0.15 mm | 62, 0 below | PASS |
| Mounting hole centres | 3.5 mm from both edges, 58 x 23 mm apart [Z] | 4 holes, largest offset 0.00 mm | PASS |
| Mounting hole diameter | 2.7 mm, approved by the owner; Pi Zero 2.75 +/-0.05 mm [Z] | 2.70 mm (-0.05 mm) | PASS |
| 40-pin header | centre 32.50, 26.50, pin 1 at 56.63, 25.23 [Z, 2W] | centre 32.50, 26.49, pin 1 at 56.63, 25.22, largest pin offset 0.01 mm | PASS |
| Face of the header | F.Cu | F.Cu | PASS |
| HDMI1, mini-HDMI: movement along the edge | at most 3 mm from 47.50 (x, fallback-84fc3205) | 47.50, moved +0.00 mm | PASS |
| HDMI1, mini-HDMI: offset from the Pi Zero | 52.60 = 65 - 12.4 [Z] | 47.50, -5.10 mm | for information |
| TYPEC2, USB (Pi: OTG): movement along the edge | at most 3 mm from 23.59 (x, fallback-84fc3205) | 23.59, moved +0.00 mm | PASS |
| TYPEC2, USB (Pi: OTG): offset from the Pi Zero | 23.60 = 65 - 41.4 [Z] | 23.59, -0.01 mm | for information |
| TYPEC1, USB (Pi: power): movement along the edge | at most 3 mm from 11.40 (x, fallback-84fc3205) | 11.09, moved -0.31 mm | PASS |
| TYPEC1, USB (Pi: power): offset from the Pi Zero | 11.00 = 65 - 54 [Z] | 11.09, +0.09 mm | for information |
| TF1, microSD slot: movement along the edge | at most 3 mm from 16.50 (y, fallback-84fc3205) | 16.50, moved +0.00 mm | PASS |
| TF1, microSD slot: offset from the Pi Zero | 16.90 = 16.9 [Z] | 16.50, -0.40 mm | for information |
| J1, ribbon connector (Pi: camera): movement along the edge | at most 3 mm from 15.00 (y, fallback-84fc3205) | 15.00, moved +0.00 mm | PASS |
| J1, ribbon connector (Pi: camera): offset from the Pi Zero | 15.00 = 15 [W] | 15.00, +0.00 mm | for information |

For information: a standard Raspberry Pi Zero case does not fit: the HDMI opening is 5.10 mm off. A fit is not required, and mini-HDMI stays where it is (owner decision 2, docs/BRIEF.md, 28 Dec).

## Sources

- [Z] Raspberry Pi Zero, drawing RPI-ZERO-V1_2, 23/09/2015, https://datasheets.raspberrypi.com/rpizero/raspberry-pi-zero-mechanical-drawing.pdf
- [W] Raspberry Pi Zero W, https://datasheets.raspberrypi.com/rpizero/raspberry-pi-zero-w-mechanical-drawing.pdf
- [2W] Raspberry Pi Zero 2 W, https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf
- microSD slot centre: Hirose DM3 series 2017.1 p3, 7.35 mm from the right side of the shell. The other openings are at the centre of their lands.
- Via sizes: JLCPCB capability page, option accepted in docs/BRIEF.md. The Pi Zero drawing gives no tolerance for the connectors.
