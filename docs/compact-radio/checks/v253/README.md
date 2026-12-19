# Y16 · Rebuild the USB and HDMI power switches

**Hold fabrication and assembly.** Board `f6256acec01611a23ae3b611c1eca4c71a8b9cf4539a9a1fda754378e448e1d3` supersedes [X10](../v252/README.md) for engineering only. The eight placement changes are U4, U5, R45, RH12, C40, CP27, CC7 and CC8. Same fixed ports, GPIO, memory, outline, drill sizes and ten layers. No release files changed.

![Actual switch copper before and after rerouting](Y16-switch.png)

## Selection and drawings

The [SY6280AAC layout guide, p. 8](https://www.silergy.com/download/downloadFile?ftype=note&id=4369&type=product#page=8) specifies 2 oz power traces. The board does not have that copper weight. The new switches also release room for nearby capacitors. Use TI TPS22950YBHR, C3230039, from [SLVSFJ2B](https://www.ti.com/lit/ds/symlink/tps22950.pdf), SHA-256 `e0f4f5766ba30309af96287e20345b34b38986da59bb0e644bf5401e009c0c66`.

* Page 4, top view. A1 ON, A2 open-drain fault intentionally unused, B1 VIN, B2 VOUT, C1 ground, C2 ILIM. Rotate the drawing 90° counterclockwise for local A1 at lower left. Supplier rotations of 90° and 180° for U4 and U5 align all contacts. [Numbered functions and grid](pin-map.csv) and [library comparisons](pins.csv) are separate checks. The latter covers 1,196 numbered pads, with 51 components aligned, 148 requiring dimensional review and five missing library comparisons. No net, identity or best-rotation discrepancy. Manufacturer approval of all 204 placements remains open.
* Pages 21–23, YBH0006-C02, 0.4 mm pitch. Max body 1.126 × 0.726 × 0.4 mm. The local STEP is a clearance envelope with assumed 0.205 mm balls and 0.152 mm standoff. TI prefers mask defined. [JLCPCB's 0.076 mm overlap](https://jlcpcb.com/help/article/how-to-order-boards-with-solder-mask-defined-pads) around a 0.20 mm opening leaves only 0.048 mm between lands. Use TI's alternative 0.20 mm non-mask-defined lands with 0.025 mm radial mask clearance. The 0.21 mm square paste apertures with 0.05 mm corners assume 75 µm stencil thickness. Confirm registration and paste transfer on the actual assembly process. [REA v253](https://github.com/CopperPilot/rea-hardware/pull/118) independently checks all 12 paste apertures along with their copper and mask. Total drawing coverage is 83 land patterns with 181 numbered contacts.
* Equation 1 gives 1.18 × R^−1.072 A for R in kΩ. R45 1.5 kΩ sets USB to about 0.764 A, previously 0.829 A. RH12 4.7 kΩ sets HDMI to 0.225 A, previously 0.453 A. A 2.49 kΩ trial target of 0.444 A could exceed the [HDMI 0.5 A protection limit](https://www.ti.com/lit/an/snva412c/snva412c.pdf#page=2) with tolerance. Check the actual limits, peak, inrush, trip and retry. Section 9.3.4 gives continuous reverse blocking when off. When on, the typical reverse threshold is about 900 mA with delay. The 600 µs rise and 800 µs turn-on times are typical at 1 µF and 100 Ω. No guarantee at the fitted loads.
* C40 is now [Samsung CL05A226MQ5QUNC](https://product.samsungsem.com/mlcc/CL05A226MQ5QUN.do), 22 µF X5R 6.3 V, 0.54 × 0.68 mm lands with 0.44 mm gap. Check derating at 5 V and temperature. C40 is shared with U4. U5 has 100 nF locally at CC7, below TI's usual 1 µF input example in §10.3. CP26 is 150 µF and remote. Keep port transients open. [U3's 2 A guidance](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495#page=7) is not qualified. Its output capacitors C41 and C43 are still 21.472 and 19.653 mm from L2.2.

## Controlled routing experiments

Y1 put C40 between the original switches and overlapped U3. Y2 failed three checks, including 0.085 mm R45 clearance and 0.1576 mm DDR_CA5 hole clearance. Y3 cleared U4. Y4's U5 enable via interfered with SDC0_CLK, DDR_DQ10 and DM1. Y5 shorted ED10 and Y6 left a 0.0659 mm gap. Y7 passed KiCad. U4 ILIM fell from 5.579 to 0.683 mm. U5 ILIM fell from 31.409 mm and three vias to 0.720 mm on top alone. But spacing recommendations rose from 39 to 41.

![Rejected and retained power paths around the antenna](Y16-bus.png)

With the X10 loads and switch losses held constant, USB margin at exactly 5.000 V was +5.960 mV on X10, +4.247 on Y7 and +4.710 after relocating capacitors on Y10. Y12 restored the spacing count with a rotation but left a 0.0454 mm gap near CP27 ground. Y13 added a parallel bottom VBUS path for +6.536 mV. Y14 moved UART5 and fed U3 via a wider bottom branch, reaching +13.361 mV but [intruding 0.260692 mm²](Y14-rejected.json) into the antenna exclusion. Y15 without the branch reached +8.736 mV. Y16 clips the pour clear of the antenna and retains reference guards. [No RF intrusion](Y16-rf.json), [USB +13.421 and HDMI +31.216 mV](Y16-equal.json). RF feed still 35.147 mm. [Pair metrics and pin delays](Y16-pairs.json) match [X10](../v252/X10-pairs.json) exactly. Total routing 5952.579 → 5903.548 mm, 1,073 → 1,066 vias and 3,834 → 3,829 tracks.

Distances in mm are center to center on the common rail, independent of the ground loop.

| Bypass and pin | X10 | Y16 |
|---|---:|---:|
| C40 to U3 VIN | 29.558 | 0.979 |
| C40 to U4 VIN | 29.168 | 2.231 |
| CP27 to U4 VOUT | 11.743 | 1.315 |
| CC7 to U5 VIN | 10.061 | 1.559 |
| CC8 to U5 VOUT | 13.462 | 1.715 |

## Operating point and remaining risk

Use `python tools/board_current.py --verify` and `python tools/board_current.py --sweep --scale 0.6 --replay`. Include 500 mA USB plus 5.5 mA R49 and 55 mA HDMI plus 5.5 mA for two asserted DDC pulls. At 1.896 A total, 45 mΩ U6 and 54 mΩ U4/U5, all 89 base budgets pass, USB +24.062 mV and HDMI +25.094 mV. Model 200.34 mW copper loss on 12 nets against X10's 203.84 mW with earlier assumptions. The switch resistance uses the 5 V, 200 mA max over temperature from §7.5, extrapolated to these currents. [Finer mesh](fine.json) gives +22.793 and +24.212 mV. At 105 °C copper and 15 µm through-wall the finer check gives +10.715 and +14.741 mV. CPU H8, H9, J10, J11, J9 and L8 miss their allocation by up to 1.259 mV.

The model assumes **5 V at the input connector**. Even 50 mΩ upstream at 1.896 A loses 94.8 mV. A 5 V supply nameplate does not ensure connector voltage. The 5 W, 150 mΩ load line also fails. [Lumped power cases](power.json) and [corners](corners.json) describe sensitivity only. The 2.672 A extreme combines 7 W useful load, 80% efficiency, 4.75 V protected bus, a host loaded to the new nominal trip point and HDMI plus auxiliary load. It exceeds the 500 mA host target. At 500 mA the same stress is 2.408 A, only 92 mA below nominal input limit before tolerance and inrush. Keep source, cable, thermal, startup and protection tests open.

## Verification

* KiCad 10.0.4 [saved and refill evidence](../../../../rea/evidence/ki253) shows zero warnings, errors, parity differences and opens, unchanged settings, 31 zones, 38 contours and 4,895 connected copper items. [Package](package.json) and [second export](review-check.json) match 17 Gerbers and three drill files with [manifest](export-sha256.json), 74 BOM lines and 204 top placements. Review ZIP `e20651be48e8472cdfca4e7c4c89564fb5db4aabb6f2fa07c04d9fbc0bd8a7e8`. [Stock](stock.csv) covered five boards at the recorded snapshot. Estimated parts $263.07, up $7.71 between snapshots. No attrition, assembly, PCB, freight, taxes or supplier quote included.
* [JLCDFM](factory-Y16.json) matched all 204 references. Collision dangers stay at 17, board-edge dangers fall 35 → 33. [PCB rows](pcb-rows-Y16.json) still show 28 trace spacing, 430 trace width, 42 pad spacing, two via to pad, six solder mask bridge and 50 silk to pad dangers. Silk to hole 53 → 52. Displayed detail rows are capped. Total lead overlap results rose 461 → 473. The viewer still shows all three files as plated. Verify NPTH mapping and filled via construction.
* REA still finds 39 recommended clearances below target among 163 classified SMD packages, with 41 unclassified. Four flags around U4/U5 to U3 and the two BGAs drop out. RH12/U1, RH12/U5, R45/U4 and CP27/U4 enter. No gap below 0.20 mm among 105 maximum-body checks. 31 drill crossings and 286 filled-land reviews remain.
* 23 Tau and 382 REA tests passed with one REA skip. [Prototype](prototype.json) fails with 242 errors including 59 missing reviews. [Production](critical.json) fails with 281 including 66 missing reviews. Only 01.05 is accepted. Next check switch programming and protection bounds, improve U3 output and U5 input bypass and reduce CPU loss. Continue [stack and SI validation](../v251/README.md), manufacturer drawings, RF and factory work.
