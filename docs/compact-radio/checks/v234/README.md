# Memory escape and five-board supply review

**Fabrication and assembly on hold.** These experiments start with the D project at 48ea282. The R3 escape solved the local body gap problem, but left inadequate margin at HDMI protection lands. R3 was rejected. No order files were replaced.

![D and R3 memory escape, GPIO and protection network at the same scale](memory.png)

## What changed

[Trial N](../v232/README.md) corrects three capacitor patterns and shifts the clamps laterally. [Z](../v233/README.md) opens the processor crystal pocket. [ZA](../v233/ZA-traces.csv) moves an Ethernet bias via 13 µm left, increasing the local flash clearance from 0.10028 to 0.10853 mm. The [plan](R3.plan.json) keeps the GPIO header and Hynix part, moves UD1 30 µm right and 97 µm toward HDMI, shifts seven clamps 60 µm toward HDMI, and brings CD7 and CD11 along by 109 µm. Two more capacitor offsets are solved with the escape. All connectors stay fixed.

| Measure | Before | R3 | Interpretation |
|---|---:|---:|---|
| Centered maximum body gaps under 0.20 mm | 10 on D | 0 | Project screen, 21 parts only, excludes placement error |
| DP40 to UD1 | 0.104399 mm | 0.201399 mm | Maximum drawings at nominal centers |
| CD7 to UD1 | 0.190601 mm | 0.202601 mm | Same basis |
| Drill edges crossing SMD land boundaries | 49 on D | 41 | Needs solderability review |
| U1 or UD1 short track gaps | 21 on ZA | 21 | Still open |
| DDR nets with close neighbors | 43 on ZA | 43 | 78 directed relations |
| DQS3 absolute path mismatch | 0.19344 mm on ZA | 0.18998 mm | Checks both distance and delay |
| DQS3 N outer reference coverage | 46.26% on ZA | 41.52% | Shorter crossing, 0.551 mm still unsupported |
| Vias and segments | 1066 and 3853 on ZA | 1066 and 3853 | Same diameters, layers and spans |

The [48.9 s trial](R3-trial.json) completed with 231 connected multi-pad nets and no partial nets. Both CK destinations and all four strobes are below 0.00001 ps endpoint skew in the geometric delay model. DQS3 still has about 0.216 ps total-copper skew when a short stub is counted. Neither calculation includes the package, driver or load. The CS0 comparator grew to 12.8 mm, beyond a 12.7 mm TI AM62x benchmark. This adds one production warning counted as an error, with no change to the H616 vendor rules. See [prototype](prototype.json) and [production](critical.json). Both failed, with 184 and 223 errors respectively, including the deliberately stale D review.

[ZA contacts](ZA-contact-screen.json) and [R3 contacts](R3-contact-screen.json) are an initial geometric screen. Each row lists an unused field, minimum track vertex inset and drill edge inset in mm. Some vertices are bends. On inspection five actual centerline endpoints finish only 2.5 µm inside a land and seven ground drill edges have only 18 µm left. The minimum in the next plan applies to actual terminations and drill edges separately.

## Independent checks

* KiCad 10.0.4 reported [no ERC violations, saved or refilled DRC violations, opens or parity differences](R3-kicad/). The isolated [package check](R3-package.json) compared 17 plotted layers and three drill files against fresh plots. The R3 review ZIP SHA-256 was 34fb0cb4491a8db1f7f6f7f8c3e056843a4aae9c00bd273dadeedb3b2a1cbf59.
* [JLCDFM R3](factory-R3.json) gave 30 trace-spacing and 43 pad-spacing dangers vs 31 and 43 on [N](../v232/factory-N.json). An earlier [H1 trial](factory-H1.json) had 40 and 46. All three have the same 20 collision danger pairs. The web tool caps some detail lists at 50. The messages do not establish whether JLCPCB can build the specified stack, holes or stencil.
* With REA [v234](https://github.com/CopperPilot/rea-hardware/pull/99), create a fresh N as in v232, then run the commands below from the root. Use KiCad system Python for the first command and REA's Python environment for the second. The SHA-256 of the result reproduced on replay.

```sh
/usr/bin/python3 tools/trial_clock.py NEW_N NEW_ZA ZA
OPENBLAS_NUM_THREADS=1 python -m rea_hardware.fit_trial NEW_ZA/hardware/tau-zero-rpi-clone.kicad_pcb docs/compact-radio/checks/v234/R3.plan.json --max-seconds 120 --trial-dir NEW_R3
```

## Parts estimate for five boards

[Engineering BOM](engineering-bom.csv) has 73 groups, 201 placements and 72 unique supplier codes. [JLCPCB BOM Tool](https://jlcpcb.com/parts/bom-tool/) matched all 73 groups. An extra header row in the UI contains no part. C106224 covers two rows including R48, with a single cost line. C50980 has the same supplier code with English and Chinese header descriptions. The [inventory snapshot](stock.csv) at about 20:12 UTC on 18 December 2026 and [recommended quantities](recommended.csv) agree on sufficient JLC and LCSC stock for every code. The narrowest LCSC margin was eight antennas available against five needed. Recheck at release. Stock is unreserved.

[Reconciliation](procurement.json) prices the 1,005 fitted parts at USD 252.1605 and 1,607 recommended parts including allowances at USD 261.3449. **Parts estimate only.** This excludes PCB fabrication, assembly and setup charges, stencil, inspection, taxes and shipping. No supplier quote or order. The older USD 704 estimate uses different hardware and scope.

```sh
d=docs/compact-radio/checks/v234
python tools/reconcile_supply.py "$d/engineering-bom.csv" "$d/stock.csv" "$d/recommended.csv"
python -m pytest -q tools/test_supply.py
# To take a new public stock snapshot for this exact BOM
python tools/check_supply.py "$d/engineering-bom.csv" NEW_STOCK.csv --boards 5
```

The five offline regressions exercise exact codes, duplicate designators, cost grouping, shortages that appear only with allowances and price tiers. A matching code or package orientation still needs the manufacturer's pin and land checks.
