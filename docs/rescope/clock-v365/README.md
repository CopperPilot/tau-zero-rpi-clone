# DDR3L clock and the command bus

**Fabrication hold.** The six-layer engineering checkpoint c30870c8
has [33 unconnected items](checks.json) as saved and after a fresh
refill. KiCad 10.0.4 reports zero other errors, warnings, parity
issues and ERC findings. No copper outside the two clock traces on
In2 changed. The [scope report](scope.json) records the locks,
unchanged vias, no splits and the preserved connections.

![Three clock trials on the same scale](clock.svg)

## Which measurement to use

[REA v364](https://github.com/CopperPilot/rea-hardware/pull/229)
identified the controller behind the RD4/CD16 loads across CK, and
checked the VREF divider separately. The estimated 0.503 mm CK skew
was a real board-level length mismatch. The first CA comparison
reported 13 misses. An independent pin trace caught a 0.36345 mm
difference on **each** clock leg, because bends inside the via
radius were reached early. [v366](https://github.com/CopperPilot/rea-hardware/pull/231)
uses physical lands and a consistent dielectric model for via delay.
It gives **11** CA misses on the exact same parent copper.

Use the v366 results below for both boards. The [trial file](clock.json)
keeps the original estimates alongside the v366 measurements. In
[the old](paths-before.json) and [new](paths-after.json) v365 pin
runs, dielectric thickness included inner copper in the denominator.
[These updated parent paths](terminals-before.json) and
[candidate paths](terminals-after.json) match the final DDR gate on
all six clock and strobe legs.

| U1 to UD1 | 1ba619f2 | c30870c8 |
|---|---:|---:|
| T14 to J7, CK positive | 11.6970 mm / 78.430 ps | 15.0193 mm / 102.010 ps |
| U14 to K7, CK negative | 12.2004 mm / 82.722 ps | 14.9450 mm / 102.201 ps |
| Absolute skew | 0.5034 mm / 4.292 ps | 0.0743 mm / 0.192 ps |
| CA outside ±44 ps of clock mean | 11 | 0 |
| In2 parallel fraction | 63.1% | 78.2% |
| Main In2 differential estimate | 109.7 Ω | 100.0 Ω |
| DDR errors | 87 | 75 |
| High-speed errors | 13 | 12 |
| Route quality errors / warnings | 15 / 18 | 15 / 17 |

The slowest CA path, A2, reaches 40.183 ps after CK. The remaining
3.817 ps belongs to the project screening model. The 2 ps clock
and 44 ps CA comparisons use the selected DDR3 profile. The 0.1 mm
pair length target is a separate project gate. None includes package
delays, loading, termination response, losses, skew from manufacturing
variation or a receiver eye. M7 on the fitted 4 Gb part is internally
unconnected. The A15 trace is included as a routing reservation.

## Why these turns

The initial tall U cleared timing but triggered two isolated-turn
errors. A shallower paired shape kept both memory exits bent inside
their ground clearance. The final revision moved the last bends away
from the holes. [REA v365](https://github.com/CopperPilot/rea-hardware/pull/230)
checks the two new via-to-via paths, with other DDR routes locked.
Each early trial had four regressing plane projections. The
[final comparison](projection.json) has none in 93 projections
over 52 nets. Each leg still crosses about 0.551 mm of openings per
neighbouring plane on In2. This measures centreline support only.

Parallel fraction is summed overlapping length on both tracks divided
by their combined planar length on In2. It counts parallel straight
sections within 0.005 sine of alignment and 0.09–0.24 mm edge gaps.
The usual revised section is 0.115 mm wide with 0.120 mm separation.
The wider 0.178 mm gap at the upper turn estimates about 104.3 Ω.
Each leg still uses two existing through vias. The [copper inventory](copper.json)
includes shunt branches. Do not use total copper for matching.

## Factory and release checks

The [two JLCDFM analyses](factory.json) finished all 33 checks.
The parent has 614 dangers and 880 warnings. The candidate has
**615 dangers and 880 warnings**. Only In2 differs in the
[normalized 15-file comparison](normalized-archives.json). The
[first spacing row](spacing.json) retained all 60 locations.
[The second](spacing-secondary.json) gained one rear-layer reading
at (151.14, 100.26) mm. Both uploads contain the same back copper.
The two A15 segments at x = 151.045792 and 151.243292 mm are
0.100 mm wide, leaving **0.0975 mm** between them. The displayed
value rounds to 0.10 mm. This is a pre-existing tight gap. Keep
it open along with the other ten A15 locations. The reason for the
count difference is unconfirmed. Rows 6, 11 and 13 have limited
modal detail. [The capture](modal-after.json) is incomplete even
though the summary finished. No supplier exception is assumed.

All 15 machine files matched a second clean export after timestamp
normalization. BOM and CPL matched. Both uploaded archives matched
the corresponding machine files before normalization. The [package](package.json)
has 69 BOM lines and 199 placements. No BOM, placement or process
change was made. [Point-in-time catalog evidence](stock.json)
still has three LCSC shortfalls. No new quote, order or release.
The 0.075 mm radial [registration sensitivity](drill.json) still
flags 80 bores. [25 assembly pairs](local.json), the pin and land
coverage gaps, USB2, USB3, HDMI, power, thermal and RF validation
remain open. [The 3.3 V](refined_3v3.json), [CPU](refined_cpu.json)
and [system](refined_sys.json) comparisons have zero incremental
drop at the modelled loads. These screens do not establish startup
or thermal performance.

Repeat on the branch with REA v366 or newer. Run the offline
board.ddr, board.high_speed and board.route_quality gates, and
`python -m pytest -q tools/test_*_6l.py`. The clock regression
checks both physical CK paths and all 25 CA reservations. Check the
[remaining work](../CHECKLIST.md) before any manufacturing handoff.

The v366 board run passed all 41 six-layer tests with the new
regression in a clean copy. The [scope](scope.json) and
[normalized comparison](normalized-archives.json) refer to the
copper commit 0e941f0 on the six-layer branch.
