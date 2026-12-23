# U1 VCC_PG supply, enable and Bluetooth signals

**125ba5bc • engineering checkpoint • fabrication hold.**
[Saved and refilled KiCad 10.0.4](checks.json) each show 105 → 98 opens,
59 → 0 warnings, zero rule errors and zero parity discrepancies. ERC returned
zero. The 1,062 assigned pads form 403 groups, down from 410 with no splits.
[Machine outputs](package.json) replot correctly. The BOM is byte identical.
Only C12 moved in the 198-placement CPL. No release files changed.

![Real tracks, pads and vias around U1.D7, before and after](feeds.svg)

## Route planning

The original 33 U1 pads had 51 idle dogbones. Running
[REA v312](https://github.com/CopperPilot/rea-hardware/pull/177)
`rea-hw tidy <pcb> --release-escapes <comma-separated pad keys>` with
[these keys](escapes.json) returned 0, matching the manual trial byte for
byte. That operation retained 105 opens and reduced dangling vias to eight.
A second, board-specific trim removed the other unproductive branches,
including an unused 30.13 mm PMU_SCK branch, an unused SPI0_MISO branch,
the former PMU_IRQ_N escape and redundant ground copper. No joins at this step.

[Feasibility probes](search.json) used the same 163 island pairs independently,
on F, In2 and B, 0.025 mm grid, 3.5 mm search margin, at most 550,000 cells and
1.1 seconds per option with a 100 second aggregate stop. Track/clearance options
ranged from 0.13/0.11 to 0.10/0.09 mm for signals, 0.15/0.11 to 0.12/0.10 for rails.
Straight and diagonal expansion with bend and through-via costs found 38 → 80 → 96
candidate paths. Eleven, nine and ten last attempts respectively exhausted a limit.
Those trials shared no new copper. Their count cannot predict simultaneous routing.

[Applied copper](copper.json) joins four separate +3V3 groups to L2.2 and
completes WL_REG_ON, BT_WAKE_AP and BT_PCM_CLK. Through vias dropped from 719
to 665. The first attempt moved the nearest GND return for C12 from 1.03 mm to
1.11 mm. Placing C12 under D7 instead gave a 0.60 mm GND connection and 0.40 mm
to the supply via. The latter reaches the ball over 0.46 mm of front copper.
The [decoupling check](fixdec.json) falls from 36 to 34 findings. Its 0.70 mm
direct plane requirement still fails on C12. The chosen feed contacts a track
that leads to C43, 7.18 mm to the nearest qualifying plane via by direct distance.

Run `python tools/rescope/radio_connections.py hardware/tau-zero-rpi-clone.kicad_pcb`.
The [parent](mark3-radio.json) returned 1, the [candidate](cap2-radio.json)
returned 0 on 23 checks. They require physical continuity to both supplies, the
LPO divider, reset/enable pulls, wake pins and PCM clock in stable saved and
refilled copper. Oscillator tolerance, jitter, duty, rail ramps and enable
delays remain unqualified. The SDIO and UART interfaces are incomplete.

## Power comparison

[DC sweep](rail_study.py), executed with the three experiment directories as
arguments and a board named `final.pcb` in each. Positive current is drawn at the
load. These are terminal drops from the inductor, at 85 °C copper, 20 µm hole
plating, 0.09 and 0.045 mm meshes. The 3.3 V diagnostic models the connected
island. It assumes 100 mA at U7.12 and 200 mA each at UW1.9 and UW1.22 plus the
stated D7 current. The D7 values bound sensitivity to assumed loads. Open pins
on other components, ground bounce, transient response, assembly variations and
regulator tolerance still require separate analysis.

| Fine mesh, mV | [Parent](rail_mark3.json) | [F.Cu selected](rail_cap2.json) | [In4 rejected](rail_cap3.json) |
| --- | ---: | ---: | ---: |
| 3.3 V module case, worst | 46.898 | 46.901 | 46.901 |
| D7 at 10 mA | open | 47.886 | 47.993 |
| D7 at 50 mA | open | 54.482 | 55.018 |
| D7 at 100 mA | open | 62.726 | 63.798 |
| SYS at 1 A | 24.328 | 24.347 | 27.050 |
| CPU at 1 A | 36.124 | 33.107 | 33.107 |
| 1.8 V at 20 mA per U1 ball | 21.865 | 21.865 | 21.865 |

The shorter 0.20 mm In4 route also reached 98 opens and zero KiCad rule errors.
It cut into the SYS plane and produced more drop. Keep the 6.73 mm, 0.16 mm
front path. The 78 DDR findings did not change. [DQS0](dqs.json),
[USB0](pair.json) and [ground projection](planes.json) are stable to 0.001 mm.
USB0 still has 4.386 mm mismatch. Local continuity does not qualify signal integrity.

## Factory and local checks

[Matched CopperPilot JLCDFM feedback](factory.json) on the 15 machine files
went from 730/834 to 728/775 dangers/warnings. A duplicate unconnected-via row
with 50 warnings disappeared. The remaining row reports zero warnings and zero
good entries. KiCad independently identifies zero dangling vias. The single
through-hole-to-trace danger at (137.73, 110.93) is gone. All three legend
categories remain clear. Preserve repeated and unlabeled rows in the report.
The factory may cap results. The displayed counts are unsuitable for inferring
a per-defect improvement across all rules.

[Assembly checks](local.json) retain 30 close pairs across 177 classified SMD
packages including UW1, 66 through-hole adjacencies, four part edge flags and
30 courtyard advisories. Confirm the part-specific spacing and factory review.
The next routing targets are flash, SD and the connector escapes. The bill of
materials did not change. The prior estimate remains separate from a quote.

Reproduce KiCad with `python tools/rescope/checkpoint.py --baseline <parent.kicad_pcb>`.
It returns 1 while any open remains. The independent package gate passed on a
scratch export. The scoped regression command `python -m pytest -q tools/test_*_6l.py`
returned 0 with eight passes. No claim of a full legacy HDI suite pass.
