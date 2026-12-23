# A1 front escape and length tuning

**Fabrication hold.** The [saved and refilled board](checks.json)
dd2edb45 has 33 opens, zero other KiCad errors, zero warnings, zero
schematic parity differences and clean ERC. All 42 board tests passed.
The board and the replot retain the six-layer stack, every other route,
all placements and the 685 through vias.

![A1 from R15 to P7 on both boards](a1.svg)

## Selecting the path

The original path detoured around the processor balls, then reversed
repeatedly next to the DRAM. [Twenty trials](trials.json) started from
dfcab2de. Reshaping only the middle left a narrow turn next to the
processor. The first complete replacement (jc3680) came within 0.0812 mm
of a ball. Moving the first turn east fixed KiCad clearance, but jd3680
created three 0.09875 mm gaps against BA1. Moving the final approach
18 µm north and reshaping the two escapes (je3682) removed those three
without changing BA1. [REA verified](scope.json) that the edit only
changes DDR_A1 on F.Cu and that its endpoints stay connected.

| Measurement | [Before](geometry-before.json) | [Selected](geometry-after.json) |
|---|---:|---:|
| Front segments | 78 | 36 |
| Front copper length | 21.736 mm | 17.523 mm |
| Copper length outside 45–55 Ω on A1 | 21.736 mm | 5.977 mm |
| Estimated A1 flight relative to CK | +23.016 ps | −0.152 ps |
| Track area without projected ground | 0 mm² | 0 mm² |
| Board segments below 0.100 mm width | 792 | 782 |
| Board length in close same-net pairs | 37.026 mm | 32.292 mm |
| JLCDFM dangers / warnings | 604 / 880 | 596 / 880 |

The 0.149 mm section contributes 11.546 mm at a nominal 50.01 Ω. The
0.100 and 0.120 mm escapes still estimate 60.88 and 56.05 Ω.
[REA v368](https://github.com/CopperPilot/rea-hardware/pull/233)
counts those widths even though the dominant section is in band.
The 42 single-ended DDR nets now have 680.918 mm outside the band,
down from 696.678 mm. The [parent](ddr_before.json) and
[candidate](ddr_after.json) each have 74 DDR errors. The earlier
dominant-width screen would have reported a drop from 73 to 72.
These are nominal board geometry estimates. Package delays,
loading, reference impedance and timing at the receivers remain open.
There are no new losses on [93 reference projections](projection.json)
for 51 unchanged DDR nets. [USB](compare_after.json), power,
radio, timing and factory gates still need work.

## Factory evidence

Only the [front Gerber](normalized-archives.json) changed. The clean
rebuild matched 15 machine files after date normalization, plus the
[BOM and placements](package.json). CopperPilot read all 33 [JLCDFM
checks](factory.json). All 60 [first-row sites](spacing.json)
matched. The [second trace-spacing row](spacing-secondary.json)
fell from 50 to 42. All eight former sites [map to the old
A1 turns](mapping.json) at approximately 0.0975 mm. No new danger
location appeared in either row. [Three other tables](modal-after.json)
still limit the visible detail. This checkpoint does not clear DFM
or provide a quote. Manufacturing files remain separate.
