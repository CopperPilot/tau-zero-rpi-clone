# USB-C host routing review

**Retain [aa7cca9](https://github.com/CopperPilot/tau-zero-rpi-clone/commit/aa7cca95d541e69a1ff0091b376e1250f4662567) for comparison.** Both trials use the same connector position, stack, width rules, protection components and 0.83 A host switch. No process change or quote. KiCad checks alone cannot qualify these paths.

## Connector escape

![Connector breakout and RF feed](usbtrial.png)

The original D+ crosses the connector corridor on B.Cu while D− uses In3. The first trial brings them together on In3 but requires an extra through via and a detour in the RF feed. The refilled board has zero opens and zero DRC errors. REA reports an acute D− bend and 38 route errors overall, up from 36. Discarded.

## Separate the controller path and the protection branches

![Copper separated by layer](usbduo.png)

The second trial routes both U1 paths on In3 and both ED12 branches on B.Cu from the connector. LINEOUTL goes around M20 to clear the D+ exit. The REXT via shifts 0.059 mm to fit the protection pair. RF stays straight. No via added. The trial retained all 327 pad-net groups and 1,064 vias. KiCad 10.0.4 reported zero ERC findings, zero schematic differences, zero opens, errors or warnings on the saved board and after a zone refill. No rules or exclusions changed. The DDR screen still has 36 findings.

| Measurement | Retained | First trial | Second trial |
|---|---:|---:|---:|
| A6 to A7 absolute skew, ps | 16.35 | 1.53 | 0.033 |
| B6 to B7 absolute skew, ps | 6.83 | 1.79 | 0.033 |
| REA coupled share outside the ball field | 6.1% | 24% | 53.1% |
| Board route errors / warnings | 36 / 11 | 38 / 10 | 34 / 12 |
| Via count | 1,064 | 1,065 | 1,064 |

Skew is the difference in modeled delays from U1 to the two data contacts in each plug orientation. The second trial gives 8.854 mm and 61.050 ps for D+ and 8.932 mm and 61.017 ps for D−. This model omits package, cable and connector delay. The coupled share includes ED12 copper. The 0.105 mm lines have parallel sections with 0.135 mm gap on In3 and 0.105 mm on B.Cu, estimated at 87.9 and 88.5 Ω respectively. The whole-layer estimator instead gives 101.3 Ω on B.Cu using a 0.425 mm representative gap. Neither model verifies impedance through the transitions.

The projected USB centerline outside adjacent filled planes increases from 2.41 to 3.86 mm across both layers. Total D+ versus D− copper mismatch grows from 1.03 to 2.91 mm. To estimate the branch to the nearer ED12 pad, take half the sum of U1-to-ED12 and contact-to-ED12 distances minus the U1-to-contact distance, using REA path lengths including vertical travel. The D+ estimate grows from 11.86 to 18.36–19.07 mm and D− from 9.35 to 15.81–16.47 mm. These are geometric estimates. Longer stubs increase reflection risk despite low endpoint skew.

The top-side strip between TYPEC2 lands ending at y 96.800 and U1 lands starting at y 97.693 has just 0.893 mm. VRA1 and RF already traverse it. Test a smaller flow-through protector beside the connector with a short ground return, then remeasure the branches and the return plane. Keep connector placement, RF clearance and assembly spacing as acceptance criteria.
