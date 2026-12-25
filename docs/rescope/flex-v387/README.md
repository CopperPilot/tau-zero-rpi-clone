# Connect the LRADC flex branch and widen its new copper

**Fabrication hold on cbfc9b15.** Compared with [db985286](../pwm1-v384/README.md), the saved board and an
independent refill each go from 27 to 26 opens. [ERC, parity, warnings and other errors](checks.json) remain zero.

## LRADC and the eFuse enable

LRADC now joins U1.L18, the ED17.2 clamp and the J1.14 flex contact. EF_EN joins U6.1 and RE1.1. All
[157 contact and 121 path checks](controls_after.json) pass, including seven new branch-length budgets:

| Path | Board length, mm | Project limit, mm |
| --- | ---: | ---: |
| U1.L18 to ED17.2, LRADC | 38.208 | 39 |
| U1.L18 to J1.14, LRADC | 48.027 | 49 |
| ED17.2 to J1.14, LRADC | 10.772 | 11 |
| U6.1 to RE1.1, EF_EN | 8.596 | 9 |
| U1.J21 to J1.20, video | 44.878 | 46.5 |
| U1.J21 to ED18.1, video | 50.084 | 52 |
| ED18.1 to J1.20, video | 8.440 | 8.5 |

## Trace width

The new route put 40 segments at 0.10 mm, and JLCDFM trace-width dangers went 161 → 181 (board 47490168).
[REA v383](https://github.com/CopperPilot/rea-hardware/pull/248) `widen` raised 25 of them where the wider copper
still keeps 0.11 mm from other nets: 20 at 0.13 mm and 5 at 0.11 mm. KiCad DRC put back the rest. Zones were
refilled and saved.

| [JLCDFM](factory.json) | Danger | Warning |
| --- | ---: | ---: |
| db985286 (previous checkpoint) | 585 | 919 |
| 47490168 (LRADC added) | 605 | 948 |
| cbfc9b15 (widened) | 593 | 950 |

Between 47490168 and cbfc9b15, only the trace-width row changed (181 → 169 danger). The remaining +8 danger against
db985286 is trace width on the 15 segments that could not widen. The other increases from 47490168 are warnings:
pad spacing (+12) and plated-through-hole-to-trace clearance (+11).

## Still open

26 opens, including the two USB3 controller pins, USB2 skew, the U1-to-clamp HDMI legs and the rail work in the
[checklist](../CHECKLIST.md).
