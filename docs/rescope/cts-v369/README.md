# Bluetooth CTS and the adjacent SPI chip select

**Fabrication hold.** Board 39f962d2 has 32 opens, down from 33 on
dd2edb45. [Saved and refilled KiCad results](checks.json) agree.
ERC, parity, warnings and other DRC errors are zero. One new
0.30/0.15 mm through via takes the count to 686. No connector,
stack, part, side or board size changed.

![CTS and SPI chip select on the front and second signal layer](cts.svg)

## What connected

The [initial attempt set](trials.json) included twelve searches that
cut the CPU supply. Reject them even where the total open count
stayed constant. Moving the rear FEL probe TP1 by 0.181 mm made
room to change the Bluetooth receive escape. The UART CTS path now
leaves the radio on the front and reaches the processor through In2.
The [edit audit](scope.json) restricts changes to TP1 and 13 nets.
It checks both new contacts and every previously joined group.

[Before](limits_before.json), only the 2.855 mm path from U1.C4 to
R6.2 was joined. The [first connected version](limits_over_budget.json)
put chip select at 23.123 mm, above its existing 23 mm ceiling.
The [revised route](limits_after.json) measures 22.950 mm versus
22.985 mm originally. The two new paths measure 9.549 mm from U1.C4
to UW1.44 and 10.105 mm from R6.2 to UW1.44. The [98 explicit paths
and 133 contacts](controls_after.json) include the 10 and 11 mm
regression ceilings on these branches. These are project controls.
They do not establish receiver timing.

The [local paths](paths_after.json) include the displaced SPI and
SDIO copper. The 24 MHz input changes direction slightly, with board
flight [before](clock_before.json) and [after](clock_after.json)
unchanged at 55.166 ps to XS1.1. That leaves oscillator start and
loading unqualified. All 94 [DDR reference checks](projection.json)
on 52 nets held. The [nominal DDR screen](ddr_after.json) still
reports 74 errors. The [USB results](compare_after.json), [radio
screen](radio.json), power and startup work remain separate gates.

## Costs and limits of the change

The [CPU](refined_cpu.json) and [3.3 V](refined_3v3.json) worst
comparisons have no additional drop. [1.8 V](refined_1v8.json)
gains 0.000153 mV of worst pin drop in the 20 mA per load model.
The [system rail](refined_sys.json) gains 0.429399 mV at 1 A on
the finer grid. The largest cumulative increase is 0.440758 mV
against a 0.5 mV regression allowance. This is a DC sensitivity
to the revised clearance cuts. It leaves little room for another
cut in this area. Four alternatives to recover at most 0.025 mV
on this rail added corners and increased drop on 1.8 V.
The same 80 vias still have [drill displacement sensitivity](drill.json)
at ±0.075 mm. Neither drill registration nor solderability is signed off.

CopperPilot obtained all 33 [JLCDFM rows](factory.json). Dangers
stay at 596. Warnings rise from 880 to 882. Pad spacing gains four,
row 11 and plated-hole to trace clearance each lose one. The 60
[first](spacing.json) and 42 [second](spacing-secondary.json) trace
spacing danger sites match within 0.025 mm. The [limited detail
tables](modal-after.json) cannot establish that all other locations
are unchanged. There is no factory approval or quote.

A fresh checkout of 95819fa passed all 42 six-layer tests with
`python -m pytest -q tools/test_*_6l.py`. A fresh [package](package.json)
matched all 15 machine files after timestamp normalization and the
BOM and CPL. [Archive differences](normalized-archives.json) show the
changes from the previous board. The DFM-only archive contained the
15 plotted and drill files. Keep the published package separate.
