# M19 · Land patterns, radio bypass and USB shell clearances

**Hold fabrication and assembly.** KiCad and the engineering export pass. Factory DFM, the remaining component audits and electrical margins still fail release. No change to the 65 × 30 mm outline, top assembly, connector positions, Hynix device, ten layers, drill tools or HDI process. The published manufacturing files remain separate.

## What changed

* [REA v244](https://github.com/CopperPilot/rea-hardware/pull/109) checks contact numbers, coordinates, copper sizes and one-to-one mask and paste apertures against the declared drawings. [A11](A11-lands.json) matched 3 of 71 placements. M19 matches 71 of 71 with 147 numbered lands. The other 133 placements still need equivalent coverage. Matching the drawing alone cannot validate pin functions, orientation or solderability.
* The 68 Yageo RC0201 positions use the [reflow pattern, table 1](https://yageogroup.com/content/Resource%20Library/Product%20Guide-Catalog/yageo_PYu-R_Mount_10_19050818_343.pdf#page=4) at 0.35 × 0.40 mm and 0.65 mm pitch. RW9 and RW10 already matched. [Chilisin, p27](https://datasheet.lcsc.com/datasheet/pdf/da990aa7bb045a9a3e5896c9529471e6.pdf?productCode=C412888) sets L2's 1.20 mm gap and 2.80 mm span. [Silergy, p9](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495) sets U3's 0.55 × 0.80 mm lands and 2.40 mm row pitch. Y3 retains its [checked pattern](../v243/README.md). Reviewed source identifiers and hashes are in the [critical profile](../../../../rea/critical.json).
* The [same 92 bodies](experiments.json) give 15 → 0 centered maximum-size gaps under 0.20 mm. The minimum is exactly 0.20 mm. Placement tolerances and the other 112 references still need review. The top-side drill-edge screen falls from 41 to 33 and filled-land reviews from 301 to 289. R33.2 gained 32 µm of containment. CS10.1 has only 4.5 µm nominal margin. Factory registration and the permitted via-in-pad construction remain open.

![Actual top copper and drills around L2, U3 and R33](M19-pattern.png)

* [REA v245](https://github.com/CopperPilot/rea-hardware/pull/110) keeps spacing coverage through the footprint renames. The [matched comparison](spacing.json) covers the same 162 placements. A11 had 39 findings, M7 introduced five, M14 had two new findings and M19 restored 39. There are 42 unclassified footprints. Moving a via into neighboring copper shorted several inner layers in M3. M19 uses a smaller PG0 via displacement and keeps the HDMI escape intact.
* CS15 previously lay just inside the 3 mm heuristic around L2, 13.39 mm from U1.D7. Moving the inductor exposed the assignment. CS15 now sits by U60.B7, the switcher battery pin, 19.30 → 1.96 mm. Its supply pad is 0.676 mm from a connected through via and its ground microvia is centered. The I/O ball F6 is 3.46 mm away. The shared rail meets the local coverage count at U60. U1.D7 still needs dedicated review. The L2 output and U3 input need effective local capacitance and switching-loop validation.

![Radio supply and bypass capacitor before and after, on front copper](M19-radio.png)

## USB retention trials

[M15](factory-M15.json) left 0.09 mm on each side of the overvoltage divider. Rotating R47 in M17 fixed the two gaps but left just 0.7075 mm to U2 against 1 mm guidance. M18 increased the long land ends to 0.20 mm rings and produced 23 [clearance violations](experiments.json), including both USB1 lines. M19 uses 1.06 mm wide shell lands in the board and local library. The two gaps are now 0.16 mm. The 0.65 mm wide holes, 1.70 and 1.40 mm slot lengths and connector positions are unchanged.

![KiCad top geometry showing a longer shell land that could not clear other layers](M19-shell.png)

The [HRO drawing](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948) suggests 0.90 mm copper and 0.60 mm slots. Tau uses wider copper and slots. [REA v246](https://github.com/CopperPilot/rea-hardware/pull/111) measures both axes against [JLCPCB's multilayer 1 oz PTH guidance](https://jlcpcb.com/capabilities/Capabilities?type=1). Side rings are 0.205 mm. TYPEC1 and TYPEC2 pads 1 and 4 have 0.15 mm ends, at the published minimum and short of the 0.20 mm recommendation. These four recommendations remain explicit failures under the strict gate. Confirm finished slot dimensions, insertion and solder fillets before release.

## Engineering checks

The [saved and independently refilled board](../../../../rea/evidence/ki246/copper.json) has zero KiCad 10.0.4 violations, warnings, exclusions, opens or schematic discrepancies. Six sheets pass ERC. Both states have 232 pad-connected groups and the same 34 zone contours. A11 → M19 has 3,846 → 3,840 segments, 1,073 vias unchanged and +2.298 mm of total track. USB data, DDR, HDMI high-speed and RF feed copper are unchanged. [Pair skew, coupling, approximate impedance and load measurements](M19-pairs.json) agree with A11. Coverage of 78 selected nets passes the existing filled-reference screen. The [adjacent layer projection](M19-in5.json), package timing and electrical validation remain separate.

Under the [copper load assumptions](../v240/README.md), 12-net loss changes from 202.331 to 202.303 mW. USB host headroom changes from 7.753 to 7.661 mV and HDMI from 31.773 to 31.667 mV. RF B7 and F7 still miss the 3.2 V performance floor by 21.33 and 25.73 mV at the low converter corner. The [CYW43438 routing keep-outs in Figure 39](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf#page=89) also warrant a local overlay and reroute of RESET and ground paths. No RF qualification is claimed.

## JLCPCB engineering review

[PCB and assembly capture](factory-M19.json) and [PCB detail rows](pcb-rows-M19.json) are from the browser. The public viewer caps lists, mixes layers and uses generic thresholds. Its visible counts include the following danger entries.

| Screen | A11 | M15 | M19 |
| --- | ---: | ---: | ---: |
| Component collision | 20 | 18 | 18 |
| Component to board edge | 35 | 35 | 35 |
| Trace spacing | 28 | 28 | 28 |
| Trace width | 430 | 430 | 430 |
| Pad spacing | 43 | 45 | 43 |
| Solder mask bridges | 8 | 8 | 6 |
| Mask exposing trace | 1 | 0 | 0 |
| Silkscreen to pad / hole | 50 / 53 | 50 / 53 | 50 / 53 |

The lead-overlap result list across all levels fell from 585 to 461. Lead-to-hole rose from 682 to 686. The component spacing list grew from 1,933 to 1,941. The three drill layers still display as plated. Twenty PTH-without-pad warnings need separation from NPTH and CAM interpretation. Reconcile actual mark clearances, exposed copper, assembly orientation, body dimensions, annular rings and HDI capability before treating individual results as closed.

* All 204 top references matched the intended 73 BOM lines on the supplier site. The [pin and library comparison](pins.csv) found zero net or identity discrepancies, 50 aligned library entries, 153 for review and one missing library entry. The nine supplier rotations and rendered body placement still need independent verification.
* The [independent export](review-check.json) agrees with the uploaded board and BOM/CPL after removing export dates. [Package check](package.json) and [file hashes](export-sha256.json) cover 17 Gerbers and three drills. The 21-entry archive also contains the job file. The ZIP is an isolated review artifact.
* [Live supplier lookup](stock.csv) on 18 December 2026 at 23:57 UTC covered five sets of the identical fitted BOM for M15 and M19. LCSC showed 11 antennas and 32 radios. Listed parts subtotal **$255.2585 for five**, excluding assembly allowances, PCB, assembly, taxes and freight. Stock is unreserved. No process change, new supplier quote or order.
* [Prototype](prototype.json) has 210 errors and [production](critical.json) has 249 including the four new slot recommendations. Only the independent KiCad item is reviewed. 59 and 66 reviews respectively are missing. Tau tests passed 19 of 19. Keep the factory hold.
