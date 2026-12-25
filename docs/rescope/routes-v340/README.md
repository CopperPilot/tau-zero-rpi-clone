# Six completed signals and one partial join · bca604f4

**Fabrication hold.** The [prior board](../sites-v339/README.md) had 64
opens. The [saved board and a fresh refill](checks.json) now have 57
opens, zero other violations, zero warnings, zero schematic parity issues
and clean ERC. KiCad 10.0.4 reports 362 groups across 1,064 assigned pads,
down from 369. The board still fails connectivity, DFM and electrical review.

![Front copper at the radio and SoC](routes.svg)

## What changed

The [edit report and four pad partitions](scope.json) authorize additions
on thirteen nets, removal on just six and no new trace below 0.10 mm.
The only signal layers used are F.Cu, In2.Cu, B.Cu and In4.Cu. Separate
inspection covers the new GND pour on In4.Cu near the header. No component
moves, schematic changes, new via dimensions or stack changes.
[Net-by-net copper deltas](copper.json) include 198 added tracks and 31
added vias, 98 removed tracks and 14 removed vias. Total vias go from
649 to 666. All previously connected pads remain joined. No unplanned
pad changes appeared on refill.

| Signal | Verified endpoints | Pin path in mm | Result |
|---|---|---:|---|
| Wi-Fi D3 | U1.B7 to UW1.15, pull-up RW5.2 retained | 15.425 | Complete |
| I²C0 SDA | U1.H5 to DP40.22 | 15.399 | Complete |
| HDMI CEC | U1.G17 to RH6.1 | 22.703 | Complete to series part |
| PWM3 | U1.E5 to DP40.7 | 38.487 | Complete |
| UART0 TX | U1.D16 to R8.2 | 25.448 | Complete |
| Header TX | R8.1 to DP40.8 | 51.164 | Complete |
| FEL | RS9.2 to TP1.1 | 1.968 | Partial, U1.B17 isolated |

The [control checks](controls_after.json) now cover 57 physical pairs
and 25 explicit paths. The regression budgets for the new links round
up the measured lengths to whole millimetres. They include the used
via spans, travel to pad centres and the header barrel to F.Cu. Keep
KiCad connectivity as an independent requirement. Verify the FEL CPU
end separately when relocating the strap. Do not infer boot readiness.

## Routing trials and return paths

The [trial ledger](trials.json) separates 671 time-bounded planning
trials from 125 KiCad checks. A proposal counts only when the planner
also restores displaced nets. KiCad decides actual connectivity. The
first pass grouped 0.10 mm escape and 0.30/0.15 mm through-via trials
by routing conflicts. Two 58-open proposals shorted a neighbouring
signal. Two 59-open versions had geometry or return-path issues.
On cc4b4ead the RF feed still had ground, but its edge margin dropped
from 0.036 to 0.030 mm and the I²C2 clock had smaller conductors.
Two regression tests rejected it. Rebuilding the CEC escape and
restoring I²C2 to 0.13 mm with 0.35/0.15 mm vias recovers the
[0.036 mm margin](aperture.json). Do not use the intermediate board.

![Signal projection and the ED10 supply branch in each trial](return.svg)

An In2.Cu crossing between SPI1 MOSI and I²C0 SDA forced a layer change.
The [unshielded trial](geometry-no-pour.json) put 8.597 mm of rear
MOSI over mixed power and gaps. All twelve full pours broke the
ED10.5 supply. In the [selected geometry](geometry-after.json) 7.107 mm
of that rear trace projects over ground, 0.600 mm over 3.3 V and 0.890 mm
outside a filled zone. Check the transition again when ED10 moves.
[Before](geometry-before.json) and after, combined MOSI centreline
outside ground is 2.57 and 2.39 mm. A union of the two ground references
on In2.Cu counts coverage when either is present. Geometric coverage
cannot establish return-current density or edge fidelity.

A new 14.849 mm front section reaches Wi-Fi D3 without new vias or
added projected ground gaps. The [stack estimates](geometry-after.json)
put 0.10 mm front copper near 61 Ω. In4.Cu is a poor impedance match
and its sections on slow CEC and Bluetooth PCM need review. USB0 has
0.248 mm skew and 65.7% coupling in the [same pair screen](pair.json).
[DQS0](dqs.json) has 0.222 mm skew and 48.2% coupling. USB0/1 remain
connected, USB2 still fails geometry, USB3 is open. The [DDR screen](ddr_after.json)
still has 78 findings including 75 errors. The 32 decoupling findings
remain. These are layout screens. No vendor SI or timing signoff.

At 45 µm mesh pitch the 500 mA 3.3 V case went from
[36.828 mV](rails_before.json) to 34.635 mV without the new pour and
[35.805 mV](rails_after.json) with it. The CPU, SYS and [DRAM](vdc_after.json)
1 A sensitivities went from 26.750, 21.596 and 18.501 to 27.011,
21.736 and 19.281 mV. These are separate copper-only scenarios at 85 °C.
They omit source, ground impedance, dynamic loads and temperature rise.

## Factory feedback and reproduction

CopperPilot verified [four completed JLCDFM reports](factory.json).
Dangers and warnings went from 639/789 to 668/798. Trace spacing
on row 4 went from 72 to 70 dangers. Width went from 154 to 161.
Two other routing rows increased by 5 and 19. Row 11 reported 1,592
results with only the first 50 shown. Keep its label unresolved.
The service supplied no completed analysis for cc4b4ead.
Pad spacing still has two dangers. Via-to-pad dangers remain zero.

Locally both checkpoints contain 840 straight segments below 0.10 mm.
Among unlike nets, nominal gaps under 0.10 mm for segment pairs changed
from 67 to 56, pad to segment from 41 to 51 and via to segment from 10
to 11. Count each feature pair once on its routing layer. This screen
excludes zone edges, mask expansion, holes and process tolerance. Those
counts do not replace the factory report. [No bore crosses a land edge](bore335_after.json).
There are 27 via spacing reviews at 0.10 to below 0.15 mm and 27
[component spacing reviews](local.json). Check fill and cap eligibility.

Run with REA v341 and KiCad 10.0.4 from the Tau root.

```sh
python tools/rescope/control_paths.py
python -m pytest -q tools/test_*_6l.py
```

Use the exact net, layer, rip-up and completion lists in [scope.json](scope.json)
with REA route-scope against 16b438dc. A clean archive reproduced the
[13 Gerbers and two drills](package.json) after normalizing creation
dates. The BOM and CPL matched exactly. All 38 tests passed. The 199
parts remain 52 front and 147 back, in 69 procurement lines.
[Stock replay](stock.json) still shows two retail shortages. Estimated
parts for five boards remain $216.84 before attrition, setup, board,
assembly, taxes and freight. There is no supplier quote. No package
was promoted. Next, separate the PMU bus escape from the existing
clock and Ethernet copper, recover the FEL processor end and remove
tight clearances without splitting connected pads.
