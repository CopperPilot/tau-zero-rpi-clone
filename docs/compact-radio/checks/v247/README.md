# F5 · CYW43438 front copper and package exclusions

**Fabrication and assembly remain on hold.** The 65 × 30 mm outline, ten copper layers, first-order HDI, drills, parts, placement, BOM and CPL are unchanged from M19. Published fabrication files are untouched.

![Front copper and nominal exclusion boundaries before and after the radio escape](F5-copper.png)

## What the drawing supports

[Infineon CYW43438, Figure 39](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf#page=89) shows the bumps-down routing exclusions. The [archived Rev *M source identity](../v230/sources.csv) corresponds to LCSC C2951523. Run `python tools/derive_radio_keepouts.py <C2951523.pdf>` to regenerate and compare the screen using Poppler and the REA environment.

The artwork has different display scales on its two axes. Fit those to 56 intact bump outlines at the stated 0.4 mm pitch. The largest residuals are 1.72 and 1.64 µm. Enclose paired red strokes with convex hulls. Register all 63 named contact centres rigidly to the saved board. [REA #112](https://github.com/CopperPilot/rea-hardware/pull/112) checks front tracks, via lands, pads and filled copper at actual size or with conservative bounds. A 10 µm drawing margin covers the observed fitting residual. The figure lacks dimensioned tolerances, so die registration and assembly variation remain open.

[M19](M19-overlay.json) crossed five areas. E3 to G2 ran through 3 and 5. RESET overlapped 13 and RF_135 overlapped 16 and 17. RF_BT and L3 ground missed 2 and 12 by 8.06 and 2.85 µm. The [trial record](experiments.json) captures failures on the same checkpoint.

* F0 left an open at a ground island. F1 returned E3 to H3 directly but left a track off the via centre. F2 repaired that endpoint and cleared the overlays by 14.37 µm.
* F3 pushed into WL_SDIO_D2 with only 65.2 µm clearance. F4 shifted the EPHY_RTX bend locally, reaching 16.0 µm minimum. F5 revised three returns and the RF_135 via. The minimum rose to 21.526 µm. At 20, 25 and 50 µm screens, zero, five and fourteen areas would need review.
* [Pair measurements](F5-pairs.json) match M19 for the four HDMI pairs, LPDDR4 CK and all four DQS pairs. The board has one fewer segment, 0.684 mm more centreline length and the same 1,073 vias. All 78 configured reference paths pass. This does not establish an eye or package timing margin.

## Remaining electrical work

The 12-net DC case gives 202.314 mW board copper loss, +7.661 mV at USB and +31.667 mV at HDMI in the illustrative load case. The low divider corner misses the radio performance threshold by 21.33 and 25.70 mV. The supply may still operate there. Full-load LDO3P3 performance also has its own 3.5 V input condition in Table 36. Check the operating point and power-routing losses separately.

[Before](M19-feed.json) and [after](F5-feed.json) list two-terminal mΩ at 60 °C, assumed 20 µm plating, 0.06 mm mesh and a 1 A normalization. Other loads are open. Moving the via increased RF_135 from L3.2 to M2 from 101.08 to 104.18 mΩ. E7 to M1 rose from 59.72 to 60.03 mΩ. Reduce these paths with local copper while protecting USB and ground references. Confirm CW3 effective capacitance, regulator headroom and return paths before qualification.

## Rechecks

* Six sheets, saved board and fresh refill have zero ERC, DRC, parity or connectivity findings. [All 34 filled contours](../../../../rea/evidence/ki247/copper.json) agree. All 4,912 track and via objects have pad connections. The unchanged settings have no ignored checks.
* The [review archive comparison](review-check.json) matches the independent export after removing export dates. [Verification](package.json) and [hashes](export-sha256.json) cover 17 plotted layers and three drill files. [Pin comparison](pins.csv), BOM and placement files match M19 byte for byte. JLCDFM matched all 204 placements to 73 codes. [Supplier lookup](stock.csv) at 00:28 UTC on 19 December 2026 covered five sets, with only 11 antennas and 32 radios at LCSC. Listed parts total $255.2585 for five before attrition, board, assembly, taxes and freight. No quote, stock reservation or order.
* [Viewer results](factory-F5.json) and [detail rows](pcb-rows-F5.json) still show 18 collision, 35 edge, 28 trace-spacing, 430 width, 43 pad-spacing, six mask-bridge and 50/53 silk-to-pad/hole danger entries. The unlabeled routing row 11 rose from 344 to 345 dangers. SMT lead-to-hole list fell from 686 to 685. Lists are capped and generic. The viewer still interprets all three drill layers as plated. No CAM clearance is inferred.
* U60 adds the 93rd maximum-body check with zero sub-0.20 mm gaps across that subset. CW5 to U60 is 0.309 mm against a 1 mm assembly recommendation. There are 39 recommendations among 162 classified placements, 33 drill-edge crossings and 289 via-land reviews. Nineteen Tau tests pass. The [prototype](prototype.json) and [production](critical.json) gates retain 210 and 249 errors with 59 and 66 missing reviews. Only the independent KiCad review is accepted.
