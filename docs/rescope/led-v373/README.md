# Route the status LED around TF1 and measure supply loss

**89a61ac5 is on fabrication hold.** [The previous board](../gaps-v372/README.md)
had 30 opens. [The new board](checks.json) has 29 as saved and after
a fresh refill. Both give zero other KiCad errors, warnings and parity
differences. ERC is clean. The six-layer stack, holes in the connector
patterns, component selection and placements are unchanged.

![Status LED escape and the socket approach](led.svg)

## From U1.G3 to R7

- [Checking the previous board against the new contacts](controls-old-plan.json)
  finds the missing drive leg. The first route crossed two of TF1's
  front restrictions. [REA v373](https://github.com/CopperPilot/rea-hardware/pull/238)
  catches [both crossings](rejected-scope.json). The retained route
  returns to B.Cu ahead of the socket. [Edit audit](scope.json) verifies
  36 segments and five via positions against seven keepouts. One pair
  of pad groups joined, with no splits.
- [Copper](copper.json) adds four 0.30/0.15 mm through vias and moves one
  existing via. STATUS_LED has 37.107 mm planar length and 41.617 mm
  including transitions. R7.2 to D2.2 is 5.592 mm. All [145 pad checks
  and 109 length checks](controls_after.json) pass, up from
  [138 and 103](controls_before.json). The C43.1 to U1.D7 path grows
  from 8.366 to 9.672 mm.
- A 0.18 mm 3.3 V detour exceeded the 0.5 mV change budget. A 0.21 mm
  alternative exceeded the cumulative budget. At 0.225 mm one GPIO_PI1
  hole clearance fell to 0.1995 mm. The retained 0.240 mm In4 connection
  between existing vias keeps the 0.200 mm nominal floor. On the fine
  0.045 mm mesh at 85 °C copper with 20 µm barrel walls, largest
  [3.3 V](refined_3v3.json) penalty is 0.123 mV at U1.D7 under the 0.6 A
  case, 0.375 mV cumulative. The 1 A [CPU](refined_cpu.json) sensitivity
  worsens by up to 0.409 mV, still 0.039 mV better than the fixed anchor.
  [System](refined_sys.json) and [1.8 V](refined_1v8.json) remain inside
  both limits. These steady loads exclude switching and heat transfer.
- [Nominal drill gaps](drill-gap.json) below 0.200 mm stay at zero.
  [Below 0.201 mm](sensitivity-drill.json) the count falls from 164
  to 161. [Via checks](bore335_after.json) count 693 through vias
  and 142 distinct contained bore contacts, no partial contacts.
  This leaves registration, fill and cap qualification open.
  [DDR](ddr_after.json) retains 74 errors and 37.430 mm summed projected
  return gaps. [Projection](projection.json) checks 52 nets. Other
  screens still flag 12 high-speed, 32 geometry and 30 decoupling issues.

## Factory evidence

CopperPilot read [both JLCDFM results](factory.json) on the matching
engineering archives. All 15 machine files per upload matched before
timestamp normalization. All 33 rows completed on both boards.

| Check | 852423ab dangers / warnings | 89a61ac5 dangers / warnings |
| --- | ---: | ---: |
| All rows | 594 / 885 | 590 / 899 |
| Trace spacing, index 4 | 60 / 67 | 58 / 69 |
| Trace spacing, index 5 | 39 / 6 | 39 / 6 |
| Unnamed, index 11 | 102 / 91 | 100 / 94 |
| Pad spacing, index 12 | 2 / 217 | 2 / 225 |
| Plated hole to trace, index 14 | 0 / 182 | 0 / 183 |

[Site matching](spacing.json) finds two removed In2 danger locations
at (141.51, 110.61) and (143.88, 112.68) mm and no added ones in row 4.
[Row 5](spacing-secondary.json) retains the same 39 sites.
[Pad spacing](pad-warning-sample.json) has coordinates for 110 of 225
warnings. The partial sample cannot isolate all eight added warnings.
[Detail limits](modal-after.json) still apply even with every row processed.

## Rejected next route

![Modeled CPU supply loss before and after PWM2](power.svg)

PWM2 to header pin 33 would cut the open count to 28. The
[attempt](rejected-pwm2.json) cut into the In4 CPU feed. With 1 A
shared equally among seven balls, the [largest penalty](rejected-delta.json)
was 5.229 mV at U1.L8, more than ten times the 0.5 mV change budget.
[REA v374](https://github.com/CopperPilot/rea-hardware/pull/239) maps
sheet loss from [24.445 mW](loss-map.json) to [29.419 mW](rejected-map.json)
at 0.09 mm mesh, 0.20 mm bins, 85 °C copper and 20 µm walls. This
rejects the proposed crossing. It gives no junction temperature.

All 45 six-layer tests passed. [Regeneration](package.json) matched
15 timestamp-normalized machine files, BOM and CPL. [Between revisions](normalized-archives.json)
six copper plots, both silks and plated drills changed. The released
files stay separate. Next, test a rear PWM1 escape at K4 and preserve SD
lengths. [Release checklist](../CHECKLIST.md) remains open. No quote or order.
