# Tau Zero release review · 19 December 2026

**[Y16 switches, bypass and USB losses](checks/v253/README.md)** · REA v253 · Fabrication hold. [Prototype](checks/v253/prototype.json) and [production](checks/v253/critical.json) fail. Check source and protection limits, U3 output and U5 input bypass and the six hot CPU contacts. [Factory review](checks/v253/factory-Y16.json) still shows 17 collision dangers. Keep the [stack investigation](checks/v251/README.md) open.

## Earlier checkpoints

[Drawing checks and trial results](checks/v233/README.md) and [power and pin review](checks/v230/REVIEW.md) record the prior design.

**Hold fabrication and assembly.** REA v229 and KiCad 10.0.4. Selected PCB SHA-256
`d2293abbcde3662206bbf97965f527c221ae9fc7215cab671fadbb912805fe60`.
Based on f5f17a0 with corrected UD1 CS labels. No copper or order file change.

## Acceptance and evidence

[Checklist](../../rea/checklist.json) preserves the 67 accepted criteria and required evidence.
Run `python tools/check_design.py --prototype` and `python tools/check_design.py` with REA v229
and KiCad CLI. The wrapper also checks the Hynix pin map and key supply nodes.
[Prototype](checks/v228/board.prototype.json) requires 60 design reviews, with 59 missing.
[Production](checks/v228/board.critical.json) requires all 67, with 66 missing.
Both also enforce automatic checks. Neither a review nor an archive comparison overrides a failure.
The evidence directory retains the v228 checklist introduction number. Use v229 for inclusive
pad comparisons. [01.05](../../rea/reviews/01.05.md) has a dated automated review
with [raw reports](../../rea/evidence/ki228). Each subsequent accepted review needs its own
Markdown record and JSON with reviewer, date, accepted flag, report hash and the current
input fingerprint from the gate. Review metadata does not authenticate a human signature.
An approval record requires explicit authorization. Changes to hardware, fab or REA inputs
invalidate earlier reviews. The notes below are triage only.

### Interpreting the 155 observations shared by the two paths

- Confirmed design discrepancies include the stack mismatch and the incorrect CS polarity
  depiction corrected here. [Factory placement review](HDI.md) identifies the remaining D1
  clearance danger. A tool warning alone cannot establish an assembly failure.
- Vendor or process screens include 51 H616 geometry findings and the HDI fill and land
  question. Match the H616 rule scope and JLC order class to individual locations.
- Engineering screens include the 31 comparative DDR messages, 49 decoupling distances,
  14 USB messages, one high-speed message, the 22 BGA gaps and recommended placement
  spacing. TI AM62x thresholds have no authority over H616. Two informational records
  describe timing methodology. Inspect each message and its severity in the reports.
- Missing evidence includes the manufacturing review, unclassified placements and channel
  validation. The [selected PCB viewer](checks/v228/pcb.txt) and [rule samples](checks/v228/rules.json)
  supplement [assembly results](checks/hdiprofile/summary.json). Display limits and generic
  thresholds prevent treating these as exhaustive HDI acceptance. See [stack trials](HDI.md)
  for the filled-via rule conflict and rejected width changes.

### Component and layout experiments

[UD1](checks/v228/ud1.csv) uses the [SK hynix drawing and pin table, pp. 6–7](https://datasheet.lcsc.com/datasheet/pdf/8c6bc79fc4ddd7e4f398b954dcc5c828.pdf?productCode=C2912103#page=6).
H4 and R4 now show CS0_A and CS0_B without inverted notation. All 12 DNU balls isolated.
NC A8, H3, R3, J5 and P5 have external copper. Check the intended use of those nets.
In a scratch copy restoring the nominal 0.65 mm row pitch removed 5 µm rounding but
caused 0.0875 mm clearance at A1 and A3 and 0.086 mm at P1. Moving the center
4 µm in +Y restored clean saved and refilled DRC and zero opens. Gaps below the
0.10 mm target fell from 22 to 17. Minimum gap fell from 0.091 to 0.090 mm and
nominal header separation from 0.204399 to 0.200399 mm. No placement improvement
on the 38 spacing pairs. Rejected because the worst margins decreased.

[201 placements](checks/v228/pads.csv) compare schematic, board, engineering BOM, CPL and
cached EasyEDA pad centers. Rotation is a numbered-pad fit. Cache differences are review
prompts. Y2 compared separately to [Hosonic pp. 3–4](https://datasheet.lcsc.com/datasheet/pdf/5717a1bb18683af9bc071aafb2de0065.pdf?productCode=C2757526).
The two 18 pF loads need approximately 3 pF combined stray to reach 12 pF.
[RF aperture](checks/v228/rf.json) agrees with [Johanson terminal assignments](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3).
The 5 × 3 mm window contains lands and launch copper. The 35.504 mm, 0.108 mm wide
front-layer RF_LINE has 0.00164 mm² projected outside In1 ground. This area metric
cannot predict impedance, efficiency or installed antenna tuning.

### Conditional limits

[Power screen](checks/v228/power.json) assumes 3 or 7 W useful local load, 80 or 92%
conversion, 4.75 or 5 V after protection, 0.50 or 0.83 A USB and 0.05 A HDMI.
At 7 W, 80%, 4.75 V and 0.83 A USB the sum reaches 2.722 A. The nominal 2.5 A
boundary leaves 6.156 W useful local load in that scenario. No tolerance allowance.
At 45 °C ambient, 8.75 W local dissipation and assumed 8–18 K/W board resistance,
the lumped estimate spans 115–202.5 °C. These are sensitivity examples with arbitrary
thermal resistance, no enclosure calibration, switch losses or junction model.
They establish no actual device temperature or safe operating point.

[Timing, PDN and USB sweep](checks/v228/sensitivity.json) uses [explicit assumptions](../../tools/sensitivity.py).
Read aperture is fixed across 600, 672 and 792 MHz. Only 56.04 ps remains before
the assumed 50–200 ps uncertainty allowance. This does not predict training success.
Worst PDN budget miss is about 61 mV. USB branch delay reaches 0.674 of assumed edge
time across 48 cases. Neither screen supplies a compliance waveform.
[Stock](checks/v228/stock.csv) is time-sensitive. Estimated parts cost is $252.17
for five before extra pieces, PCB, assembly and logistics. No confirmed quote.

## Item register

### Section 01

- [ ] **01.01 Freeze one candidate** — Fingerprint recorded in both reports. Firmware, orderable stack and final package remain unfrozen.
- [ ] **01.02 Define operating envelope** — Bounded power and rate sweeps only. No qualified combined load, cooling or cable envelope.
- [ ] **01.03 Resolve specification conflicts** — Keep Hynix, top assembly, 65 × 30 mm and fixed GPIO. Reconcile selected stack and radio target with order files.
- [ ] **01.04 Classify findings** — Classified report groups below. Individual CAM and electrical dispositions remain open.
- [x] **01.05 Run KiCad independently** — Verified 2026-12-18 by Codex using KiCad 10.0.4. See rea/reviews/01.05.md and raw reports.
- [ ] **01.06 Run both REA paths** — Both board paths fail. Independent engineering archive passes local comparison only. Repeat together on final revision.

### Section 02

- [ ] **02.01 Lock primary sources** — Primary sources for UD1, ANT1 and Y2 linked below. Complete revision-controlled library for all 72 codes.
- [ ] **02.02 Audit every symbol** — UD1 chip-select labels repaired and 200 balls checked. Other symbols need independent primary-source comparison.
- [ ] **02.03 Audit every land pattern** — 56 cached patterns within 25 µm, 144 outside, one missing. Verify dimensions, mask, paste and tolerances from drawings.
- [ ] **02.04 Check actual connectivity** — No pad-net or part identity differences on 201 fitted parts. Resolve five routed NC balls and verify intended peer mapping.
- [ ] **02.05 Verify loaded components** — BOM identifiers agree. Check passive derating, bias, ESR, saturation and part suffixes under load.
- [ ] **02.06 Prove polarity and orientation** — Numbered quarter-turn comparison agrees on 200 cached placements. Verify tape orientation, polarity marks and final preview.
- [ ] **02.07 Inspect directional exceptions** — D1, D2 and CP26 matched library rotation. Confirm physical cathode and capacitor markings against reel drawings.
- [ ] **02.08 Verify special items** — Y2 pad geometry checked independently. Audit connectors, anchors, slots, test points and mating envelopes.

### Section 03

- [ ] **03.01 Trace every supply and return** — Traced 19 named supply, return and control nets in power.json. Check actual return currents and remaining branches.
- [ ] **03.02 Check input and protection** — U6 feeds +5V. DP40 pins 2 and 4 and J1 pin 1 share its output. Check reverse drive, cable drop and fault limits.
- [ ] **03.03 Check conversion paths** — U2 supplies LP1/2/3 and distinct IO supply. U3 feeds L2. Confirm PMIC defaults, converter compensation and startup loads.
- [ ] **03.04 Budget simultaneous loads** — Two of 16 electrical assumptions exceed 2.5 A before GPIO or FPC loads. Obtain actual worst simultaneous current.
- [ ] **03.05 Simulate startup and faults** — No timed protection or shutdown model. Exercise source steps, shorts and reverse bias on every externally driven path.
- [ ] **03.06 Extract DC losses** — Net membership is known. Extract resistance, via sharing and return rise using final copper thickness.
- [ ] **03.07 Validate PDN and decoupling** — 49 distance flags. 14 of 32 assumed transient cases miss budget. Extract loop impedance before moving bulk capacitors.
- [ ] **03.08 Check protection coordination** — Check discharge loops and standoff for each port, especially the relocated HDMI protection.

### Section 04

- [ ] **04.01 Prove cold-start dependency chain** — U2.13 drives reset through RS1. No earliest/latest PMIC and BootROM sequence established.
- [ ] **04.02 Audit reset and straps** — FEL is pulled up via RS9 and accessible at TP1. Check thresholds, power-off leakage and sampling time.
- [ ] **04.03 Validate clock startup** — Y2 nominal series load is 9 pF before stray. Verify oscillator margin, stray load and clock startup.
- [ ] **04.04 Validate boot media** — Inspect U61 and TF1 default pulls, boot priority, voltage and recovery image compatibility.
- [ ] **04.05 Verify memory organization** — Four byte groups align with masks and strobes. Confirm H616 mapping, address organization and NC handling.
- [ ] **04.06 Sequence LPDDR4** — LPDDR4 supplies traced through RD6 and LP3. Prove ramp order, reset, CKE, ZQ and training at initial rate.
- [ ] **04.07 Prove a recovery path** — TP1 reaches FEL. Verify access with fixture, safe USB powering and a reproducible recovery image.

### Section 05

- [ ] **05.01 Lock an orderable stack** — Saved dielectric and copper differ from JLCH101611N1-1078D. Require manufacturable dimensions and impedance basis.
- [ ] **05.02 Check reference continuity** — Check reference changes, voids and ground stitches across all fast routes on the selected stack.
- [ ] **05.03 Analyze DDR channel** — Worst byte mismatch 103.33 ps in board model. Nine read and three write corners lack positive margin. Resolve at target rate.
- [ ] **05.04 Validate USB0 through USB3** — USB1 coupling screen 6.1%. USB0 B6/B7 mismatch 2.501 mm. Verify all four channels including launches, loads and eyes.
- [ ] **05.05 Verify Type-C behavior** — Check both plug orientations, attach, detach, marked cable and unpowered behavior with U4 and the CC controller.
- [ ] **05.06 Verify HDMI** — Check all TMDS pairs, DDC, HPD and U5 current. Close D1 spacing and remeasure after movement.
- [ ] **05.07 Verify Ethernet and expansion** — Confirm Ethernet pinout, reference paths, external loading and expansion connector return pins.
- [ ] **05.08 Verify lower-speed buses** — Verify SPI, I2C, SDIO and UART voltage domains, pulls, rise times and contention during reset.
- [ ] **05.09 Control model uncertainty** — Sensitivity results include assumptions. Missing package, termination and material bounds prevent robust signoff.

### Section 06

- [ ] **06.01 Build a heat-source model** — Lumped rail scenarios only. Allocate package and copper dissipation from actual duty cycles and losses.
- [ ] **06.02 Simulate thermal corners** — Ambient and board thermal resistance swept. Need spatial solution with enclosure, airflow and contact conditions.
- [ ] **06.03 Check thermal margins** — Compare local junction and surface predictions against derated limits after solving hotspots.
- [ ] **06.04 Check radio reference circuit** — ANT1 feed and ground numbering checked. Verify installed matching elements and feed impedance on final stack.
- [ ] **06.05 Model the antenna installation** — Aperture screen includes antenna lands and launches. Include header, cables, housing and host in EM model.
- [ ] **06.06 Simulate RF performance** — No calibrated S11, efficiency or pattern. Sweep installed antenna and component tolerances at 2.4 GHz.
- [ ] **06.07 Check interference and test access** — Assess receiver desense with HDMI, memory and switching regulators active. Establish RF test access.

### Section 07

- [ ] **07.01 Reconcile factory reports** — Selected JLCDFM PCB report captured. Some displayed rows are capped. Obtain complete location-level dispositions.
- [ ] **07.02 Resolve drill classification** — Resolve NPTH interpreted as plated and confirm through and laser spans before CAM approval.
- [ ] **07.03 Verify via-in-pad construction** — 301 in-pad sites need merged-land and fill review. No general exception established for 0.25 mm lands.
- [ ] **07.04 Verify etched copper** — Reconcile 430 trace-width and 348 pad-to-line dangers with selected HDI rules. Inspect 22 BGA gap screens.
- [ ] **07.05 Check solderability** — Eight mask bridge dangers and one exposed-trace danger. Check paste, aperture alignment, wicking and reflow.
- [ ] **07.06 Close assembly spacing** — D1 to DP40 gap 0.15 mm. Also review 21 inflation dangers, 38 local spacing pairs and 41 unclassified footprints.
- [ ] **07.07 Check mechanics** — 35 edge dangers. Verify connector overhangs, header fit, UD1 body tolerance, mounting and enclosure with mated parts.
- [ ] **07.08 Plan panel and assembly process** — Confirm rails, fiducials, tooling, separation, stencil, top-side placement and through-hole process.
- [ ] **07.09 Plan inspection and test** — Resolve lead warnings and define BGA X-ray coverage, AOI, accessible probes and reject limits.

### Section 08

- [ ] **08.01 Reconcile BOM and sourcing** — 72 codes cover nominal five-board demand in snapshot. ANT1 has three spare at LCSC. Recheck attrition and reserve stock.
- [ ] **08.02 Verify CPL and factory preview** — 201 BOM matches. Reconcile each package orientation against factory preview and assembly drawing.
- [ ] **08.03 Verify fabrication archive** — [Local comparison](checks/v228/package.json) matched 17 plots and three drills. Independent CAM connectivity and drill interpretation still open.
- [ ] **08.04 Package only the verified revision** — Historical fab directory is incompatible. Regenerate and hash one release archive after design closure.
- [ ] **08.05 Confirm cost and order settings** — Five-board parts estimate only. Require configured assembly quote including HDI, attrition, test and shipping.
- [ ] **08.06 Prepare prototype bring-up** — Prepare current-limited staged startup with stop limits, probe maps, firmware, expected readings and recovery procedure.
- [ ] **08.07 Authorize the prototype** — Explicit user approval required after prototype gates pass. No fabrication authorization.

### Section 09

- [ ] **09.01 Inspect first articles** — Inspect and X-ray actual assemblies before applying power.
- [ ] **09.02 Measure startup and faults** — Capture rails, clocks, reset, inrush and safe fault recovery on first articles.
- [ ] **09.03 Exercise boot and DRAM** — Run cold and warm boot loops, memory stress and rate shmoo on physical samples.
- [ ] **09.04 Validate interfaces and power** — Measure interface compliance and simultaneous peripheral loading on the bench.
- [ ] **09.05 Correlate thermal and RF** — Correlate temperatures, antenna tuning, coexistence and throughput with installed hardware.
- [ ] **09.06 Authorize production separately** — Require independent production approval after evidence review and yield assessment.

[Smaller D1 placement experiment and KiCad results](checks/v228/led/README.md) · Review only.
