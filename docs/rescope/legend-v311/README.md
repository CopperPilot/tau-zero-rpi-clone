# Six-layer pin 1 artwork and drill clearance

Fabrication hold. This change applies to the DDR3 branch only. No machine data was
published. [REA v311](https://github.com/CopperPilot/rea-hardware/pull/176)
prepares the two silk plots with the 0.20 mm pad margin also applied to exterior via bores.

![ED16 and ED17 through the bare board](orientation.svg)

Four loose dots remained on the front after ED11, ED16, ED17 and Q4 moved to the rear.
A fifth marked a removed part, ED6, near the present ED24. Tracking their UUIDs back to
3e5d9c2 identifies the old locations. Move four, remove the fifth, retain U6 and Q5,
add fourteen. The [manifest](../../../rea/tau-zero-rpi-clone.legend.json) associates all twenty
dots with actual 1/A1 positions. The test rejects a wrong face, a moved anchor,
a missing or stale dot and a dot closer to another pin of the same part.
Three legend overlaps in the first placement trial excluded that trial.

## Factory feedback

The [three matched JLCDFM results](comparison.json) use machine data only, sent via the
CopperPilot MCP for engineering review. JLCPCB detected 65 × 30 mm and six layers. All
34 checks ran in each report. Counts can be capped at 50 per layer and may fluctuate.

| Review | Silk to hole, danger / warning | Silk width warnings | All danger / warning |
| --- | --- | --- | --- |
| 7db88c03 | 72 / 4 | 22 | 802 / 860 |
| 6a201764 | 0 / 0 | 6 | 730 / 839 |
| 6f723ce2 | 0 / 0 | 0 | 730 / 834 |

For the last pass, [six factory coordinates](strokes.json) matched five 0.12 mm
strokes and one 0.15 mm stroke on C41, CP26, CW23, C5 and CP1 within 0.005 mm.
Increase these six strokes to 0.17 mm. The via-in-pad warning count went 60 → 59 → 60
even though all drill and copper plots matched. No via improvement is claimed here.

Independent Gerbonara 1.6.3 plotting with 0.00005 mm arc approximation and Shapely
distance checks found 77 front and 20 rear via-to-ink gaps below 0.18 mm before and
zero after. Minimum sampled gap on both sides is 0.199976 mm. Printed area covers
each 0.30 mm board-level dot to 100.0% rounded to one decimal. The remaining eight
small ink regions below 0.005 mm² and some clipped footprint artwork still need
inspection. A standalone dot cannot establish factory rotation or component polarity.

[Package verification](package.json) reproduced 13 Gerbers and both drills, with
only the silk artwork changed from 7db88c03 after normalization. BOM and CPL are
byte identical. [KiCad 10.0.4](checks.json) found zero ERC, parity or rule errors,
105 opens and 59 hanging vias both saved and refilled. No split across 1,062
assigned pads. Next, remove disconnected fan-out remnants and reroute from the pads.
