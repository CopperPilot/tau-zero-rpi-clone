# D16 · USB and HDMI power distribution

**Engineering candidate only, 19 December 2026 IST. Keep fabrication and assembly on hold.** The estimated USB voltage reaches 4.758 V at 500 mA with exactly 5.000 V at the inlet. This leaves just 7.8 mV, or about 4.2 mΩ at 1.86 A, for any additional shared loss. A real cable, connectors, a hot switch or a low supply can consume that entire allowance. Neither USB compliance nor the power budget has passed.

## Controlled trials

[E1](../v240/README.md) and D16 have identical pads, footprints, 3,849 track segments and 1,066 vias. The board gains [19 local copper zones](zones.json). They reinforce the input, switched 5 V, USB host output and radio supply. Bottom copper carries current. All 201 placements stay on top. The outline, stack, drill diameters, assembly parts and [parts estimate](../v234/README.md) are unchanged. No new process fee is assumed. There is no factory quote.

|Simultaneous load, 85 °C copper, 20 µm barrels|E1|D9|D16|
|---|---:|---:|---:|
|USB above 4.75 V|−81.88 mV|+25.03 mV|+7.81 mV|
|HDMI above 4.80 V|−24.17 mV|+34.73 mV|+31.92 mV|
|Radio F7 above 3.20 V at low divider corner|−31.93 mV|−31.93 mV|−24.29 mV|
|Local pour clearance findings|0|15|0|

[Wider copper on D9](phy-D9.json) reduces resistance but approaches DDR and other signals too closely. REA v241 checks the actual filled copper against an engineering guard of three trace widths on the same layer and 0.10 mm projected clearance on adjacent signal layers. [D9](D9-local.json) fails. [D16](D16-local.json) trims the fills, trading 17.22 mV of USB margin for clearance. A separate experiment on a radio rail variant broke the DRAM connection to U1.L13. Its repair displaced over 5 mm of 1.1 V plane under each HDMI clock leg. Neither experiment entered this board.

![Actual copper before and after broad reinforcement](D9-bus.png)

![Actual geometry after trimming local copper around critical signals](D16-trim.png)

The [pair measurements](D16-pairs.json) and [40 projections onto In5](D16-in5.json) reproduce E1. Ground projections on 78 named nets remain unchanged. USB0DM has the longest uncovered interval at 0.0823 mm after the via allowance. These geometric checks cannot establish impedance or eye margin.

## Electrical limits

Use the [same device drops, allocations, reference conditions and exclusions as E1](../v240/README.md). Combined loss across 12 modeled conductors falls from 291.13 to 202.03 mW. The USB breakdown is 6.20 mV inlet, 53.76 mV switched bus, 56.66 mV output and 1.87 mV return, plus 123.70 mV assumed across switches. At low divider reference B7 also misses the RF target by 20.11 mV. The [finer mesh](phy-D16-0.6.json) gives +6.56 mV USB at the design point and −6.04 mV at 105 °C with 15 µm walls. CPU allocations also fail in that sensitivity case. See the [coarser repeat](phy-D16-1.4.json).

The 3.3 V patch initially raised ten new decoupling flags. REA v242 follows the pad to its via and requires an actual outgoing path on routed rails. All ten have that path. 63 of 76 screened pads have a verified feed. The other 13 remain open for engineering review. This test does not measure transient loop inductance.

## Independent checks and hold

* KiCad 10.0.4 [saved and refilled evidence](../../../../rea/evidence/ki242) has zero ERC, DRC, parity, warnings and opens with unchanged settings. The 27 zones have 33 contours in both states. All 231 track and via groups reach a pad.
* The isolated [package comparison](package.json) passed. [Hashes](export-sha256.json) identify the engineering plots. Seventeen Gerbers and three drill outputs agree with the fresh export. The 21 ZIP members match the loose files. The published manufacturing package remains separate.
* [JLCDFM engineering upload](factory-D16.json) matched 201 placements to 73 BOM groups. It reports the same 20 component collision pairs as E1, 35 component edge dangers and zero component spacing dangers. Trace spacing has 30 dangers, 119 warnings and 111 good instances, one fewer good instance than E1. Trace width and pad spacing still report 430 and 43 dangers respectively. Factory counts reflect the viewer's interpretation. Detail lists can truncate at 50. This does not resolve the drill mapping, via-in-pad, solderability, placement or land reviews.
* [Prototype](prototype.json) has 207 errors, including 59 missing checklist records. [Production](critical.json) has 246 errors, including 66 missing records. Only checklist 01.05 is reviewed. A missing record and a confirmed defect are different findings.

Run with REA v242 and KiCad 10. Use `python tools/check_kicad.py`, `python tools/board_current.py --verify`, `python tools/board_current.py --replay --sweep --scale 0.6`, `python -m pytest -q tools/test*.py` and both modes of `tools/check_design.py`. Re-export only to a fresh outside directory via `tools/review_package.py`. The next experiments address the radio sequence and voltage tolerance, switch and input margins, and the remaining assembly and electrical risks in the [checklist](../../CHECKLIST.md).
