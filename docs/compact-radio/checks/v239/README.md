# E1 HDMI clock and reference coverage

**Engineering only. Fabrication and assembly remain on hold.** The [P8 clock pair](../v237/README.md) had a jog above the opening in the In8 ground fill around LINEOUTL. A whole-route coverage percentage obscured the local gap. E1 straightens both 0.09 mm legs on In6, removing two bends from each. [Four segments replace eight](E1.json). Parts, 1,066 vias, track widths, layer count, HDI spans, outline and interfaces are unchanged.

![Clock pair before and after on actual copper](egview.png)

## Comparison against the same routing screen

|Measurement|P8|E1|
|---|---:|---:|
|HTXC_N on In6 over In8 ground|95.22%|97.82%|
|Uncovered on In6, including via exits|1.266331 mm|0.573698 mm|
|Largest remaining HTXC_N gap away from via exits|0.692633 mm|0 mm|
|Clock P and N length|30.005895 and 30.032079 mm|29.873347 and 29.899531 mm|
|Negative leg samples with mate within three widths|94.8%|95.3%|
|Positive leg samples with mate within three widths|99.1%|99.1%|
|Absolute route skew estimate|0.00000544 ps|0.00000544 ps|
|Geometric differential impedance estimate|98.262 Ω|98.292 Ω|

Compare [P8 metrics](../v237/P8-trial.json) with [E1](E1-pairs.json). The other eight pair measurements agree. The very small skew is a routing calculation with ideal geometry. It does not resolve package delay, fabrication tolerances, phase or an eye diagram.

REA v239 projects routed centerlines on the actual saved ground fill. It reports all missing length and applies a 0.50 mm engineering screen after excluding 0.30 mm around the same net's via exits. Of the 78 signals in [P8](P8-ref.json), only HTXC_N exceeded it. All 78 pass on [E1](E1-ref.json). USB0_DM has the longest remaining gap at 0.082276 mm. In5 is closer to In6 than In8 is. The [P8](P8-in5.json) and [E1](E1-in5.json) projections on the In5 DRAM supply both show copper under the bend. The change improves projected ground coverage. Neither test establishes the physical AC return path, plane impedance or the effect of switching between references.

## Independent checks

* [KiCad 10.0.4](../../../../rea/evidence/ki239/) reports zero ERC and DRC errors, warnings, parity differences or opens on the saved board and after refill. All ten filled contours across eight zones match. All 231 connected copper groups reach pads. Settings match P8.
* The isolated [review export](package.json) matches the board on all 17 plots and three drill files. The [hash manifest](export-sha256.json) identifies that export. BOM and placement data match P8. The [parts estimate](../v234/README.md) has no change from this routing edit. No quote or reservation.
* [JLCDFM](factory-E1.json) maps 73 BOM lines to 201 top placements. The same 20 component collision pairs and 35 component edge dangers remain. Component spacing has zero dangers. Trace spacing still has 30 dangers, 119 warnings and 112 good results. Trace width has 430 dangers and pad spacing 43. The left and right pin-edge detail counts each changed from 596 to 591 despite unchanged footprints and placements. Detail lists can stop at 50. Keep these results open pending physical checks and process-specific interpretation.
* [Prototype](prototype.json) and [production](critical.json) still return 205 and 244 errors. The new screen would add one failure on P8. Only checklist item 01.05 has current evidence accepted. The [shared-supply investigation](../v238/README.md), pin and footprint checks, electrical and thermal margins, factory DFM and assembly orientation remain open.

Run `python tools/check_kicad.py`, `python tools/check_design.py --prototype`, `python tools/check_design.py` and `python tools/review_package.py /new/path/outside/checkout` with REA v239. The historical package in `fab/` remains separate.
