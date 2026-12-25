# PWM4 escape and clearance to poured copper

**Hold fabrication.** On candidate 0b636ee5, KiCad 10.0.4 verifies
[36 unconnected items](checks.json), down from 37 on [d5329c26](../uart-v356/README.md).
Both saved and refilled states have zero other errors, zero warnings
and zero schematic parity differences. ERC is zero. One complete net
was gained. [Connectivity](scope.json) went from 342 to 341 groups on
1,064 assigned pads without splitting an existing connection.

![Three routes at the PWM4 and PI15 escape](pwm.svg)

## Which route survived

The [first short route](signals_rejected.json) reached DP40.16 from
U1.L6 in 20.392 mm. It passed [the refill DRC screen](rejected-checks.json)
but removed 0.708 mm of projected support from DDR_DQ7 and 0.165 mm
from DDR_DQ13. Its worst gap grew from 0.551 to 0.701 mm. Comparing
[intervals on each reference plane](reference_rejected.json) caught
this despite an unchanged count of 78 DDR findings.

Moving the PI15 escape via 0.030 mm opened a different corridor.
Placing the exit via farther from DQ13 left the [52 locked nets and 93
plane checks](reference_after.json) without new gaps. PWM4 uses F.Cu,
In4.Cu, then F.Cu and two 0.30/0.15 mm through vias. Its [20.565 mm
path](signals_after.json) is 0.174 mm longer. The PI15 pad-to-header
path fell from 19.391 to 19.349 mm. [Nominal trace and barrel timing](geometry_after.json)
estimates 122.75 ps for PWM4, compared with 116.59 ps on the rejected
path. These are geometry estimates. They exclude package delay and
loading. The [regression test](../../../tools/test_control_paths_6l.py)
checks the actual header face and locks PWM4 to 21 mm and PI15 to
20 mm. All [118 pad pairs and 84 length checks](controls_after.json) pass.

## Why the fill rule matters

![Actual trace and header clearances on the two inner layers](fill.svg)

The [copper measurements](fills.json) are minimum distances between
individual objects and different-net zone fills. The first reroute met
KiCad's local clearance but left nine new trace/fill pairs at about
0.0905 mm, despite a nominal 0.12 mm on the CPU zone. The BGA rule
took priority. The revision widens six In4 segments from 0.100 to
0.102 mm and raises clearance only inside the existing escape areas.

| Trial | Trace / fill below 0.10 mm | Pad / fill below 0.10 mm | Both below 0.12 mm |
|---|---:|---:|---:|
| Original PWM4 reroute after protecting DQ7 and DQ13 | 50 | 17 | 70 |
| Global In4 trace rule, discarded | 0 | 17 | 142 |
| Global trace and pad rules, discarded | 0 | 0 | 252 |
| Scoped rule | 0 | 0 | 70 |

The broader overrides narrowed clearances outside the escapes. Only
the scoped rule is retained. [One more independent refill](repeat.json)
reproduced the same PCB SHA-256 and both clearance reports. The
[non-fill screen](route-gaps.json) still finds 792 narrow segments and
79 different-net track clearances below 0.10 mm. Those are engineering
thresholds. They do not grant a process exception.

## Factory feedback

[Three authenticated JLCDFM results](factory.json) cover all 33 checks
on archives matched to the exact 15 machine files. Only DFM geometry
was submitted. The disabled fabrication release and the published
package are unchanged.

| Archive | Opens | Danger | Warning |
|---|---:|---:|---:|
| d5329c26 | 37 | 649 | 800 |
| 11cbe2fb | 36 | 664 | 810 |
| 0b636ee5 | 36 | 616 | 858 |

The change from the first routed trial to the revised board moved 42
[trace-to-surface entries](modal-after.json) and six trace-width entries
from danger to warning. Compared to the original board the net change is
33 fewer dangers and 58 more warnings. A trial of the discarded global
rule (122ce3b4) stalled at upload with no receipt or result. It was
abandoned and is excluded from these totals.

The public tool caps displayed results by layer. The [modal](modal-first.json)
and [CopperPilot detail samples](factory-details.json) help identify
the thresholds but do not give an exhaustive count. [All 60 visible
trace-spacing danger locations](spacing_after.json) match the prior
trial within 0.025 mm. The [two pad spacing dangers](pad-sites.json)
remain at ANT1. [Location coverage](details-after.json) remains incomplete.
The local 0.10 mm check passing for pads to zones does not clear the
factory's separate 150 displayed dangers for round objects against surfaces.

## Verification and remaining gates

- [CPU](refined_cpu.json), [system](refined_sys.json) and
  [3.3 V](refined_3v3.json) maximum pin loss increases were 0.4691,
  0.0114 and 0.0662 mV versus d5329c26. The comparison uses 90 and
  45 µm meshes at 85 °C, 20 µm via walls, 1 A each on CPU and system,
  and the 100 mA VCC_PG case. The CPU margin against the 0.5 mV change
  budget is just 0.031 mV. These are forward DC comparisons only.
- The [DDR screen](ddr_after.json) still has 78 findings including 75
  errors. [USB2](compare_after.json) still misses skew and branch limits
  and [USB3](usb_after.json) has two open controller pins. Thirty
  decoupling findings and 25 assembly spacing flags remain.
- [Local process checks](local.json) show 678 through vias on one span,
  up two, and [no partial bore contacts](bore335_after.json).
  The board, component locations, BOM and CPL retain the 65 × 30 mm
  outline, six layers and existing drill sizes.
- Fresh regeneration from the committed geometry reproduced all 15
  timestamp-normalized plots and drills, BOM and CPL. Forty board tests
  passed. The [assembly audit](package.json) covers 199 placements,
  50 front and 149 rear. The [archived catalog](stock.json) still has
  three LCSC shortages. Refresh stock and supplier rotations before release.
  Five-board component estimates remain $216.84 fitted and $229.29
  with allowances. No price was confirmed.
- Reproduce the two screens with [REA #223](https://github.com/CopperPilot/rea-hardware/pull/223)
  and [REA #224](https://github.com/CopperPilot/rea-hardware/pull/224).
  Run `rea-hw route-gaps hardware/tau-zero-rpi-clone.kicad_pcb --gap-mm .1 --width-mm .1 --fill-gap-mm .1`
  and repeat with `--fill-gap-mm .12`. Exit 1 is expected while findings
  remain. For `compare-references`, select the exact net names and plane
  associations in the saved comparison report.
