# T0 working board · fabrication and assembly hold

The current KiCad hardware is T0. Do not use the historical fabrication files for it. The outline, connectors, four mounting holes, H616, Hynix memory, 201 top placements, layer count, via families and bill of parts remain fixed. All five child sheets now reference the three part-specific capacitor patterns for the 25 affected placements.

## Why T0

![The old endpoint sits near the perimeter. T0 keeps the terminal and via drill inside their respective pads.](contact.png)

The earlier [R3 experiment](../v234/README.md) corrected body spacing at the expense of copper margin. Requiring the whole HDMI neighborhood to move rigidly caused a CD12 and R45 courtyard violation. The [new plan](T0.plan.json) targets the 16 individual contact lands. [REA v235](https://github.com/CopperPilot/rea-hardware/pull/100) protects the actual termination or drill edge. A 35 µm inset bend on ED23 continues to an 80 µm inset termination.

| From the same ZA board | [R3 replay](R3-replay.json) | [T0 replay](T0-trial.json) |
|---|---:|---:|
| Minimum HDMI protection trace endpoint inset | 0.0025 mm | 0.070 mm |
| Minimum HDMI protection ground drill inset | 0.018 mm | 0.070 mm |
| HTX2 estimated differential impedance | 105.32 Ω | 104.91 Ω |
| HTX2 negative leg near its mate outside the field | 89.3% | 89.8% |
| HTX2 negative leg unsupported over In1 | 0.0055 mm | 0.0055 mm |
| Total routed segment length | 5,972.259 mm | 5,971.680 mm |
| Complete multi-pad nets | 231 | 231 |
| Vias | 1,066 | 1,066 |

T0 includes the [clock and flash changes](../v233/README.md), capacitor lands and clamp placement from [v232](../v232/README.md), and the [memory movement](../v234/memory.png). Relative to D, maximum-body gaps below 0.20 mm fall from ten to zero for the 21 declared bodies. This narrow margin excludes placement tolerances. SMD land edges crossed by drills fall from 49 to 41. The DQS3 negative outer segment retains 0.551 mm of uncovered projection and its coverage fraction decreased. The TI CS0 benchmark still flags 12.8 mm. This is a comparative heuristic. H616 timing and the actual return path remain unqualified.

The [T0 run](T0-trial.json) took 48.38 seconds with a 120 second budget. Starting at ZA, two independently generated boards matched SHA-256 31d8c521a89932acd8ee9408cd7cce2f188a64614a103508d2d086635670e306. To rebuild from D, extract git archive 48ea282 hardware into a fresh directory. Pass that directory as the third argument to tools/trial_lands.py after NEW_N and N. Follow the [ZA instructions](../v234/README.md) and substitute the T0 plan and a new destination in the fit_trial command.

## Independent verification

* [KiCad evidence](../../../../rea/evidence/ki235/) includes all-sheet ERC and DRC with parity, both saved and refilled, at every severity. No violations, opens, disabled checks or exclusions. The in-memory zone comparison matched ten contours in eight zones and all 231 connected groups spanning 4,919 tracks and vias. No padless group. KiCad 10.0.4 Python emits enum initialization diagnostics on import. Both the CLI and in-memory checks completed.
* [Prototype](prototype.json) has 183 errors including 59 missing checklist reviews. [Production](critical.json) has 222 including 66 missing reviews. Only 01.05 was accepted on this board. Counts include evidence requirements and heuristic screens. Read the reports for locations. The next targets include 21 BGA track gaps, 41 drill edges, 301 through vias under the independent filled-via land recommendation, the stack mismatch, USB and DDR integrity, decoupling, power and radio checks.
* The [isolated review export](export-sha256.json) uses [export-only metadata](review-only.yaml). It checks the actual fixed connector transforms, holes, via families, minimum width and dimensions. [Package comparison](package.json) matched 17 layers including all ten copper layers and three drill files. Every ZIP member matches its loose counterpart. The [JLCDFM input comparison](viewer-match.json) excludes the Gerber job metadata and volatile plot headers. All 20 plot and drill bodies matched, with byte-identical BOM and placement files. The [five-board parts estimate](../v234/README.md) therefore still applies at its stated observation time.
* [JLCDFM](factory-T0.json) reports 30 trace-spacing and 43 pad-spacing dangers. Against N, trace dangers fell by one, covered legend warnings fell by one, and the plated-hole spacing informational count grew by one. All 20 collision danger pairs persist. The tool still flags widths, edges, hole spacing and solderability. The display truncates some lists. No CAM or assembly waiver is implied.
* The [placement screen](placements.csv) found no differences in net, code or footprint identity on 201 positions. The cached pad centers aligned within 25 µm on 56, exceeded that on 144, and lacked Y2. These are comparison results, independent of the primary drawing audit. The [73 selected groups](viewer/index.json) cover 201 positions, with a digest per screenshot. [UD1](viewer/71-C2912103.png) and [Y2](viewer/73-C2757526.png) show a marker without an interpretable package outline. The web display cannot certify their rotation, polarity or body clearance.

## Repeat locally

Use KiCad 10 system Python for pcbnew. Use the REA environment at 0608f3b for the other commands. Ten offline supply and export tests passed. The KiCad and package commands exited zero. Both design commands exited one, as required while either gate fails. Use a new destination outside the checkout.

```sh
python -m pytest -q tools/test_supply.py tools/test_review_package.py
python tools/check_memory_body.py
python tools/check_kicad.py
python tools/review_package.py /tmp/tau-T0-review
python tools/check_design.py --prototype
python tools/check_design.py
```
