# Tau Zero D · engineering hold · REA 230

[Board and export hashes](match.json) · [prototype](board.prototype.json) · [production](board.critical.json) · [package comparison](package.json) · [KiCad](../../../../rea/evidence/ki230/) · [factory](factory.json)

Use the KiCad project on this branch. The published fab directory is historical. A disposable export with legacy benchmark metadata passed the plot and drill comparison (17 plots, three drill files). This tests reproduction only. The legacy spec, radio and sourcing data must be reconciled before assembling an order. No purchase authorization.

![Local copper before and after, identical view per column](geometry.png)

## Electrical corrections and review coverage

* The [AXP313A IRQ requirement, pp 7 and 26](https://datasheet.lcsc.com/datasheet/pdf/ace17b6ccf0935eec1dd20b25fd5d623.pdf?productCode=C5365290#page=26) was unmet. The original series link provided no external bias. An extra resistor conflicted with existing GPIO copper (17 errors). D uses R42 as 4.7 kΩ C138135 to +3V3_VCC_IO and connects U2.11 directly to PC9. The existing via now supplies the resistor. Verify the interrupt high level against the receiving bank at startup. Corrected VREF and SCL symbol names. CP12 already bypassed VREF. J1.18 exposes PWRON. Check the specified button network including 510 Ω before attaching an external switch.
* [Pin tables](pinmaps.csv) cover 615 positions including the H616 package drawing and CYW43438 table 15. [UD1](ud1.csv) adds 200. Function strings are normalized, so active polarity, alternate functions and timing need separate review. Resolve five wired NC balls against the exact memory revision. The 12 DNU positions are isolated. The flash permits the exposed pad to float per section 10.3.
* [Pad and identity comparison](pads.csv) covers 201 populated references. Compare numbered pads with the netlist, check header supply positions and connector pitches, then compare cached patterns allowing rotation. 56 of 200 comparisons were within 25 µm, 144 exceeded that screening tolerance. Y2 had a separate review. These coordinate differences need dimensional checks against vendor drawings. They do not count as 144 proven defects. [72 PDF links and hashes](sources.csv) identify the documents examined or acquired. A download alone does not validate land toes, heels, paste, tape orientation, mating clearances or polarity.
* U1 and UD1 had rounded ball centers. Restored exact pitch and adjusted the SDC0_D3, DDR_CA1, DDR_DQ22, HOST_ID and interrupt escapes. The measured clearance minimum improved from 0.091 to 0.091707 mm. The local shortfall count fell from 22 to 21. No change to stack, hole diameters, header, outline or assembly side. C moved UD1 3 µm and added a supplier spacing danger. D restores the package center and 0.204399 mm modeled gap. This is a very small nominal margin.

## Independent boot risk

[CYW43438 §20](https://datasheet.lcsc.com/datasheet/pdf/0b233141a5b874961d70da172f11c103.pdf?productCode=C2951523#page=84) requires VBAT before or together with VDDIO. Check at least 40 µs ramps, 150 ms before SDIO after power stabilizes and 10 ms between enable cycles. U60.B7/F7 use U3 +3V3 enabled from DLDO1 via R39/R46. U60.F6 uses ALDO1 directly. [SY8089A](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495) has 1.2 ms typical soft start. Simultaneously enabling both LDOs could bring up I/O first. Even 2 ms staggering would leave only 0.8 ms nominal before accounting for enable threshold, loads and tolerances. AXP313A supports customized defaults. Obtain the C5365290 programmed rail table or capture both LDOs and U3 on a sample across startup and brownout. If order is unsafe, sequence the radio I/O locally. Firmware cannot establish pre-boot PMIC defaults.

## Conditional simulations

Run tools/envelope.py from the root with REA installed. [Inputs](../../../../rea/operating-envelope.json) include the approved supply, ambient, USB and GPIO limits. Other values are assumptions. [Sweep](bounds.json) and [channel sensitivities](sensitivity.json) are screens.

* Two of 36 DC cases exceed the nominal 2.5 A eFuse limit, both at 7 W useful board load, 80% efficiency and 0.2 Ω cable path. Worst input is 2.556 A. 18 cases fall below an illustrative 4.75 V bus threshold. Add measured rail loads, fuse tolerance, regulator transients and distributed copper loss. A 3 A adapter alone cannot ensure headroom.
* At 45 °C ambient, two isothermal board faces in free air reject 1.585–3.108 W at an assumed 85 °C surface. At 3 W dissipated, equilibrium ranges from 83.7 to 114.6 °C. This omits package hotspots, mount conduction and enclosure effects. Set sustained clocks from thermal resistance and workload data, then verify with instrumented hardware.
* [Johanson p5](https://datasheet.lcsc.com/datasheet/pdf/0fd736d5d6873cf37e062fd6fe3fbbcc.pdf?productCode=C17531353#page=5) supplies three unmatched return-loss points. Piecewise fitted RLC loads and a 35.504 mm lossless feed at 45–55 Ω give worst-band return loss of 7.92–8.46 dB nominal and 4.37–4.87 dB with ±40 MHz detuning. The latter misses the evaluation-board 6.5 dB benchmark. Magnitude samples cannot recover unique phase or efficiency. The model excludes the radio network, [FL1](https://datasheet.lcsc.com/datasheet/pdf/aa637d2f0e00c2ea131f227fdeb4e55f.pdf?productCode=C415314), header, cables and enclosure. R10 allows series tuning only. Provide shunt tuning access and measure installed S11, range and radiated efficiency.
* 9/12 DDR read and 3/12 write scenarios have nonpositive margins. USB1 coupled share is 6.1%, USB0 skew 14.91 ps. PDN has 14/32 adverse cases. TI AM62x limits are heuristic here. Revisit USB routing and return paths, extract channels and rail impedance using the final stack, constrain initial DDR clocks using actual training results and check eye margins. No factory email can establish these electrical limits.

## Live JLCDFM review

D matched all 73 BOM groups including R42 and RP4, 201 placements and 72 distinct codes. [Stock snapshot](stock.csv) covers nominal demand for five at both suppliers. ANT1 had eight LCSC units for five required. Recheck before release for waste, minimums and reservations. USD 252.16 is first-tier parts only. It excludes PCB, assembly, attrition, shipping and tax. No quote.

The [D browser capture](factory.json) records danger, warning and good counts. Some categories stop at 50. Do not sum the rows or interpret every flag as an HDI defect. The ten short-slot flags disappeared in [A](slot-A.json), which introduced eight slot-width dangers. [B](slot-B.json) and D use 0.65 mm widths with 12 warnings and no slot dangers. Check finished tolerance and shell fit before acceptance. [C](grid-C.json) illustrates the extra memory clearance danger.

D still has 430 trace-width, 31 trace-spacing, eight mask-bridge and one exposed-trace danger flags. The viewer also flags silkscreen and treats the NPTH drill as plated. SMT shows 21 collision, 35 edge, 50 lead-to-hole and one spacing danger (D1 to DP40, 0.15 mm). Four pin-edge categories and lead overlap each show 50 dangers. No pin without pad. Check the selected HDI profile, solder paste and real body drawings before disposition. REA flags the stack dimension mismatch and 301 in-pad via diameters below drill plus 0.15 mm. Resolve effective merged copper and fill/cap requirements with CAM along with drill mapping. The email covers these process questions only.

Reproduce with KiCad 10.0.4 and REA 230 using python tools/check_design.py --prototype and then python tools/check_design.py from a clean checkout. Both return 1 deliberately while findings remain. A clean archive reproduced all metrics, 181 prototype errors and 219 production errors, including missing reviews. One independent KiCad review is accepted, 59 prototype reviews remain open, seven later decisions are deferred. Run python tools/check_hdiprofile.py for the separate snapshot reconciliation.

## E · isolated land-pattern and LED trial

![Capacitor and LED copper before and after](lands.png)

Run /usr/bin/python3 tools/trial_lands.py /tmp/tau-new-trial with KiCad 10 and a fresh destination. D remains the selected design. E uses unique project-local patterns for 25 capacitors, preserving center pitch. All dimensions below are mm. Check the exact source PDFs in [sources](sources.csv).

* Sixteen C15525, Samsung §5-4 metric 1005 ±0.20. Gap/length/width 0.40/0.56/0.62 becomes 0.425/0.535/0.66 against 0.42–0.50/0.53–0.61/0.66–0.74.
* Five C96446, Samsung §5-4 metric 1608 ±0.20. 0.65/0.90/0.95 becomes 0.725/0.825/0.95 against 0.67–0.77/0.74–0.84/0.95–1.05.
* Four C335103, Murata reflow table 2 GRM03 ±0.09. 0.18/0.46/0.40 becomes 0.29/0.35/0.40 against 0.23–0.30/0.25–0.35/0.30–0.40. This replaces independent paste apertures with full pad apertures. Stencil release and via coverage need review.

Direct substitution produced six clearance errors. Moving CC1, CP2 and CD2 by 10 µm and C16 and CP5 by 15 µm cleared them. Moving D1 by 75 µm left only 0.2825 mm copper to edge, failing twice. A 55 µm move gives 0.3025 mm, just 2.5 µm above the design rule. E passes ERC, saved DRC, [refill DRC](refill-E.json), parity and [export comparison](package-E.json). Both REA gates still fail. D's KiCad acceptance is correctly stale on E. The local spacing screen still flags 38 pairs.

[Factory E](factory-E.json) matched the identical 73 part groups. D1–DP40 rose from 0.15 to 0.21 mm displayed. Component spacing dangers fell from one to zero, collision dangers from 21 to 20. Pad spacing dangers rose from 43 to 44 and via-to-pad from two to three. The latter include two zero distances and one 0.08 mm distance. Keep E isolated pending local via and paste review. Next separate D1 from the capacitor changes and identify affected copper from the CAM highlight locations. Do not accept a 2.5 µm nominal margin as proof of finished edge clearance.
