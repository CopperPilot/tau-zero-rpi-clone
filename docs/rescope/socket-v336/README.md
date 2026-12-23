# microSD socket and LED audit · 140c0dc9

**Hold fabrication.** From [f63c51ef](../pmic-v335/README.md) to this board,
[KiCad 10.0.4](checks.json) still reports 64 unconnected items and zero
other DRC errors, warnings, ERC or parity issues. Saved and refilled copper
agree on all 1,064 assigned pads in 369 groups. No group splits or new joins.

![Socket drawing mapped to the two layouts](socket.svg)

## Audit and correction

[Hirose EDC-325165-00-00, rev 1, sheet 1](https://s3.amazonaws.com/snapeda/datasheet/DM3AT-SF-PEJM5_Hirose.pdf#page=1)
note 3 marks five top-side regions for the DM3AT-SF-PEJM5.
Using terminal 1 and the inner edge of the contact row as drawing origins,
the board coordinates in millimetres are (165.24 + y, 103.30 − x).
All 14 centres register. The [C114218 guide](https://datasheet.lcsc.com/datasheet/pdf/ed7c38214cbd45158a701879217600e9.pdf?productCode=C114218#page=3)
also covers the switch. Contact 9 (B) closes to grounded 11 (A) on insertion.
The main pad 13 rectangle omits the small adjoining chamfered toe in the
drawing. Review that difference and the suggested 0.12 mm stencil with assembly.

The [prior geometry](socket_before.json) placed HHPD, a +5V trace and via,
a +3V3 via and the edge of R7.2 in contact with the restricted regions.
Five native rule areas now prevent top traces, vias and pours.
[REA #201](https://github.com/CopperPilot/rea-hardware/pull/201)
checks all top copper including pads. The two 0.75 mm shared borders with
TF1.10 are dimensioned. Loss of a border or any area overlap fails.
The [other copper](socket_after.json) clears by at least 0.20 mm.

[Red NCD0402R1](https://datasheet.lcsc.com/datasheet/pdf/173b863487fbc96058d97a8db0e2fbb3.pdf?productCode=C130719#page=2)
and [green NCD0402G1](https://datasheet.lcsc.com/datasheet/pdf/3ef27e1d06d585dc1d40cc88a660fdcb.pdf?productCode=C130723#page=2)
use ground on cathode 1 and drive on anode 2. The 0.35 × 0.50 mm lands
are centred at ±0.37 mm versus ±0.375 mm nominal, with gap and span
0.01 mm smaller inside the drawing allowances. [Independent checks](parts.json)
cover 256 pins across 24 references plus [427 shared checks](shared.csv).
Drawing coverage after deduplication reaches 145/199. The maximum-body
spacing screen falls from 27 to 26 flags with 182 classified references.
The remaining 17, including TF1, still need mechanical clearance checks.

## Measured tradeoffs

* [Edits](copper.json) move C3, CC5, CC6 and R7. They replace 24.587 mm
  and 21 segments with 26.219 mm and 19 segments. Seven vias replace seven.
  [Partial bore contacts](bore335_after.json) fall from 32 to 31 and fully
  contained contacts from 128 to 124. Filled and capped through vias remain required.
* TF1.4 gets a [2.104 mm direct supply connection](local336_after.json)
  to CC5.1, previously dependent on zone copper. CC5 return access drops
  from 0.76 to 0.45 mm. Decoupling findings drop from 33 to 32. CC6 recedes
  from 32.4 to 33.1 mm from U1.D7. The [3.3 V forward calculation](rails_after.json)
  at 500 mA changes from 36.908 to 36.930 mV at 85 °C, 20 µm barrel wall
  and 0.045 mm mesh. This omits return and transient impedances.
* D2.1 reaches grounded TF1.11 in 1.925 mm without the old bore in the land.
  D2.2 to R7.2 grows from [1.610 mm](local336_before.json) to 5.592 mm
  using the rear. Trial tf11 had 0.946 mm but kept the close top placement.
  [47 contact checks and 18 explicit routes](controls_after.json) pass.
  The status source U1.G3 remains isolated. Locked FPC_GPIO_PC16, I2C1_SCL_PI7,
  I2C0_SCL_PI5 and 3.3 V block local access. [Twenty-four bounded searches](trials.json)
  on 0.0125–0.025 mm grids did not route it. Earlier variants shorted
  CC6 to +5V or CC5 to HHPD. Other ground escapes failed clearance.
* [DDR](ddr_after.json) still has 78 findings including 75 errors and
  a 0.551 mm longest projected reference gap. [USB](compare_after.json)
  ports 0 and 1 pass the route screen. Port 2 has 2.424 mm skew and
  a 10.632 mm protection branch. Port 3 is open. These are geometry
  screens. Electrical qualification and [radio](radio.json) validation remain open.

## Engineering package and factory feedback

The [clean rebuild](package.json) matches 13 plots and two drills after
date normalization, plus byte-identical BOM and placement outputs on
regeneration. All 36 six-layer tests passed. Compared with the prior board
the 69-line BOM stays fixed and four placements change. Check all 52 front
and 147 rear placements with the factory, including C3 and R7 offsets.
The [stock replay](availability.csv) is the 23 Dec snapshot. The five-unit
parts estimate is $216.84 before attrition, assembly, boards, freight and
tax. C59461 and C17531353 fall short at LCSC retail. No supplier quote.

[Authenticated JLCDFM](factory.json) completed 33 rows on the exact
engineering plots and drills. Only the THT to SMD row changes. Two alerts
move from danger to warning, taking 693/780 to 691/782. The [viewer detail](details.json)
shows 2.03/3.05 mm thresholds and caps at 50 per side. The independent
[all-pairs screen](tht333_after.json) goes from 250 to 248 below 2.03 mm
and 560 to 544 below 3.05 mm. Pad spacing separately uses 0.10/0.15 mm.
The detail export returns 44 danger examples against 46 in the summary,
including six examples each on two layers with counts of four and ten.
Correlate round flashes against actual via lands before interpreting them.
Also shorten the SD protection routes and finish the remaining connections.
No manufacturing package was promoted.
