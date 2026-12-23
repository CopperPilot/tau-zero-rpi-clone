# Both USB-C routes measured on six layers

**9d72caad · engineering checkpoint · fabrication hold.** KiCad 10.0.4
[checks](checks.json) agree on disk and after refill. Opens fell from 98 to 90.
ERC, parity, other DRC errors and warnings are zero. USB1 D+ and D− each went
from five physical groups to one. Of 1,062 assigned pads, no earlier connection
split. Both Type-C ports pass the local geometric screens. Two FPC USB ports,
DFM, power and other release checks still fail.

## One via per leg at each end

![Measured copper for USB0 before and after](usb0.svg)

The former USB0 launch sent the two reversible contacts through different
barrels. That produced a worst-case 4.997 mm mismatch and a 3.699 mm branch.
The new pads share a central transition on each signal. A small length correction
near the launch matches the longer D+ escape at U1. The longest branch is
1.875 mm. The weaker leg's coupled share fell from 89.4% to 77.5% as the
two signals separate around the clamp. This remains above the local 50%
screen. Worst skew is 0.00024 mm and 0.0017 ps in the ideal path model.
These digits describe the model's comparison, well below process precision.

![USB1 alternatives using actual rear and internal copper](usb1.svg)

USB1 started open. The first complete experiment had three vias per leg,
5.225 mm skew, a 3.14 mm branch and 44.6% coupling. Even with the revised
[TECH PUBLIC pattern](https://datasheet.lcsc.com/datasheet/pdf/fc4eb899b8e4021ee1843f8c3ea5a928.pdf#page=4)
the second trial had a 2.53 mm branch. The 1.25 mm row offset plus the
0.814 mm In2-to-rear barrel exceeds the 2 mm target for that topology.
Using the same ST part as USB0 gives two vias per leg, 0.0376 mm and
0.329 ps worst skew, 1.805 mm maximum branch and 53.7% coupling.
The first compact route passed lengths with a 79.65 Ω section. A 0.115 mm
width at 0.26 mm pitch brought that modeled section to 89.5 Ω. Three mesh
resolutions gave 89.30 to 89.69 Ω. The 0.14 mm trial stayed out.

[Before](before.json) · [After](after.json) · [Rejected and intermediate trials](trials.json)
· [Copper and placement deltas](copper.json)

The solver identifies mutually parallel sections under ideal reference planes.
USB0 has 9.715 mm modeled at 87.42–92.87 Ω. USB1 has 3.372 mm at 89.50 Ω.
Roughly 13.77 and 8.05–8.08 mm per leg respectively remain outside this
calculation, including fanout and branches. The figures use total segment
lengths. They exclude package, barrel, connector and discontinuity models.
With local In4 GND under the rear stubs, the longest gap in adjacent ground
away from 0.3 mm via exits is 0.067 mm or less. Ground vias touching the
required filled layers are within 0.920 and 0.622 mm respectively. These
are local screens. Full-channel return currents, eye margins and ESD
immunity need independent evidence.

## Clamp, component checks and package

[ST DS4260 Rev 7](https://www.st.com/resource/en/datasheet/usblc6-2.pdf#page=15)
defines the SOT-666 land pattern. ED11 and ED12 now use ST USBLC6-2P6
(C15999) and the project library. Land size is 0.99 × 0.30 mm with row
centres 1.61 mm apart. Channel 1 on pins 1 and 6 carries D− and channel 2
on 3 and 4 carries D+. Pin 2 is ground. Pin 5 retains +5V on the device
port and switched USB1_VBUS on the host. The input VBUS has its own ED2.
Transient behavior and power-off backfeed remain to be checked.

[All twelve pin functions and lands](parts.json) agree with the independent
register and KiCad. The [specified signal exchanges](permutation.json) keep
the physical UUIDs and require the same signals on their new pins in both
baseline comparisons. Refill stability always compares without a remap.
[Supplier axis screen](pins.csv) finds the same 0° and 180° rotations as
the CPL, with 0.085 mm row shifts versus the stock pattern. Check these
placements in the JLC assembly preview. [Shared pin checks](shared.csv)
cover another 427 entries. Independent land coverage is 128 of 198.

The [engineering package](package.json) has 13 matching Gerbers and two
matching drills, 69 BOM lines, 63 front and 135 rear placements. Only
ED11, ED12, R45, RE1 and RP2 changed placement records. The six-layer stack,
outline, connector locations and through-only process are unchanged. Vias
rose from 665 to 671. No release archive changed.

[Nominal inventory](availability.csv) covers 69/69 assembly quantities and
67/69 retail quantities for five boards. C59461 has 0/20 at LCSC and
C17531353 has 2/5. [Sourcing fails](stock.json). Fitted parts at quantity
tiers cost an estimated $216.77 for five, up $1.1895. This excludes spares,
minimum orders, PCB, assembly, tax and shipping. No supplier quote or reservation.

## Remaining regressions and limits

[CopperPilot viewer reports](factory.json) cover the same 15 machine files
per board as the local packages. 33 checks ran for each. The two-port board
has 731 danger findings and 783 warnings versus 728 and 775. The intermediate
USB1 board had 730 and 785. The final difference includes one extra trace
spacing danger, three extra dangers in an unnamed inner-layer row and one
fewer danger in a pad-to-line row. Four fewer pad-spacing warnings do not
clear the remaining flags. Keep each unnamed or repeated row in display order.
The earlier incomplete response showed 30 unanalyzed checks. That response
is excluded. The viewer feedback does not constitute engineering approval.

[Local screening](local.json) still finds 30 spacing advisories on 177
classified parts. The 2.03 mm through-hole proximity screen rose from 66 to
68 parts (RE1 and R45 near TYPEC2). Four edge locations still fail. Review
CC protection placement, bare-pad bridges and exposed copper first.
USB2 skew is 2.42 mm with a 10.63 mm protection branch. USB3 is open.

DDR and decoupling findings are unchanged at 78 and [34](fixdec.json).
[Radio checks](radio.json) still pass their 23 connections. Sequencing
is separate. With the [same copper-only loads](../enable-v312/rail_study.py)
on a 45 µm grid at 85 °C, the 3.3 V module case fell from 46.901 to
45.926 mV and the added 100 mA PG case from 62.726 to 61.508 mV. CPU and
SYS at 1 A remain 33.107 and 24.347 mV. [Previous](rail_before.json) and
[current](rail_after.json) runs exclude ground return and regulator response.
The 3.3 V net still has multiple islands.

## Reproduce with REA v316

Run in a clean engineering checkout. Supply the previous board next to its
project and rules. Commands that see open gates deliberately return nonzero.

```sh
python tools/rescope/checkpoint.py --baseline "$PREVIOUS" --permutation docs/rescope/usb-v315/permutation.json
python tools/rescope/parts.py
python tools/rescope/usb.py
python tools/rescope/radio_connections.py hardware/tau-zero-rpi-clone.kicad_pcb
python -m pytest -q tools/test_*_6l.py
```
