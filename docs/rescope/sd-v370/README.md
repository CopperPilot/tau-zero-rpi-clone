# SD clock source placement · fcca3a9d

**Engineering only.** The long bottom-layer dogleg between the processor
and series resistor occupied the exit needed by GPIO. Moving RS4 from
(134.500, 112.000) to (142.530, 112.375) mm, still at 90° on the rear,
lets the clock enter the original card route directly.

![Rear copper at equal scale before and after the RS4 move](sd.svg)

Of [six placements](trials.json), all left 32 opens. The shortest
34.572 mm route needed two more bends. The 34.772 mm choice replaces
13 segments (18.810 mm) with four (1.979 mm), with the same two layer
changes on the full clock path. [Scope and connectivity](scope.json)
limit the edits to RS4 and its two nets. The local 0.0923 mm PI15
to RS4.2 gap clears. No new 0.15 mm pad or via flags appeared in the
[clearance comparison](clearance.json).

| Measured on the board | [39f962d2](group_before.json) | [fcca3a9d](group_after.json) |
|---|---:|---:|
| U1.K1 to RS4.2, mm | 10.737 | 3.285 |
| U1.K1 through RS4 to TF1.5, mm | 51.602 | 34.772 |
| Estimated clock flight, ps | 301.140 | 204.369 |
| CMD relative to clock, ps | −115.354 | −18.584 |
| D0 relative to clock, ps | +5.216 | +101.987 |
| D1 relative to clock, ps | −115.154 | −18.384 |
| D2 relative to clock, ps | +16.333 | +113.103 |
| D3 relative to clock, ps | −119.585 | −22.815 |
| Group span, ps | 135.918 | 135.918 |

The worst absolute offset improves by 6.482 ps. D0 and D2 lag more.
The 35 mm clock, 120 ps absolute offset and 136 ps span are project
regression limits. Flight time excludes resistor loading, package delays,
card timing and edge reflections. Validate those before speed qualification.

## Verification and remaining risks

* [KiCad saved and refill](checks.json) have 32 opens, zero additional
  errors, zero warnings, clean parity and ERC. [100 route limits and 135
  contacts](controls_after.json) pass. All 43 six-layer tests passed.
  [DDR support](projection.json), the four rail comparisons and USB
  checks showed no additional losses. Existing DDR and USB failures remain.
* [Clean regeneration](package.json) matched all 15 normalized machine
  files plus BOM and CPL. Only the rear copper, mask, paste and legend
  plots changed, with RS4 the only placement change. No BOM or process change.
* [CopperPilot and JLCDFM](factory.json) completed all 33 checks.
  Dangers fell from 596 to 595 and warnings rose from 882 to 883.
  Only the unnamed routing check at zero-based index 11 changed
  (101 to 100 dangers, 92 to 93 warnings). Its [detail list](modal-after.json)
  is truncated. A specific factory location cannot be inferred from the total.
  All 60 and 42 visible danger sites on the two [spacing](spacing.json)
  [checks](spacing-secondary.json) remain matched within 0.025 mm.
* [Nominal drill to straight track check](drill-gap.json) still finds
  17 gaps below 0.200 mm. Resolve them and use the free corridor to join
  PI0 and PI16. Keep the fabrication hold.
