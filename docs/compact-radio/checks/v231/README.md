# Tau Zero engineering queue · REA 231

**Hold both fabrication and assembly.** Same board as [D](../v230/REVIEW.md). [Prototype](board.prototype.json) and [production](board.critical.json) contain the complete findings. The 67-item [checklist](../../../../rea/checklist.json) remains binding. No supplier approval or electrical signoff is implied.

## 03 · Why the 2.556 A point matters

5 V is specified at the source. Assume 7 W delivered locally, 80% aggregate conversion, 0.50 A USB, 0.05 A HDMI, no external FPC or GPIO load and 250 mΩ total (200 cable and source plus 50 switch). The board needs 8.75 W at the protected bus. Solve I = 0.55 + 8.75 / (5 − 0.25 I). The stable solution demands 2.556 A at 4.361 V. This is prospective demand before limiting. Once protection operates the DC solution may no longer apply. It is neither measured consumption nor a claim the load can run there.

The [Orange Pi Zero 2W Linux test](https://plati.ma/orange-pi-zero-2w/) observed about 2.4 W input with a CPU matrix workload. Its H618, firmware and workload differ. That comparison makes 8.75 W local input aggressive for CPU alone, but cannot bound combined processing, memory, radio bursts or startup. Keep 7 W and the highest resistance as sensitivity cases. Do not discard them or certify the operating range. The [TI trip tolerance](https://www.ti.com/product/TPS25947) and assumed 1% high RE2 give 2.5 × 0.90 / 1.01 = 2.228 A conservative limit. This is a screen pending full temperature and exact threshold characterization.

The 3 W and 5 W cases at 100 and 150 mΩ are provisional engineering targets. At 5 W and 150 mΩ the 1.874 A current passes but 4.719 V misses our 4.75 V bus screen. At 100 mΩ we get 4.815 V. At the screen boundary the maximum total resistance is 134 mΩ, leaving 84 mΩ after a 50 mΩ switch, before PCB and connector losses. A downstream host switch needs additional voltage allowance. Derive the actual floor from peripheral, PMIC and protection requirements, include source tolerance and capture simultaneous rail demand. Avoid raising the eFuse threshold as a substitute for this work.

## 04 and 06 · New [conditional sweeps](corners.json)

The netlist check verifies R39/R46, U3 enable, U60 rails, RE2 and ILIM. Use [CYW43438 §20](https://datasheet.lcsc.com/datasheet/pdf/0b233141a5b874961d70da172f11c103.pdf?productCode=C2951523#page=84) and [SY8089A](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495). Model a 40 µs to 2 ms linear DLDO ramp, 1.5 V enable through a 10k/100k divider and 0.6–2.4 ms soft start around the typical 1.2 ms. Simultaneous ALDO/DLDO failed all nine conservative full-VBAT-before-I/O cases. A 2 ms lead can miss by 1.4 ms. A 4 ms lead leaves at least 0.6 ms within these assumptions. Verify the exact [PMIC programmed sequence](https://mangopi.org/_media/axp313a_datasheet_v0.1-20201105.pdf#page=18), rail ramps, brownout and backfeed. If unavailable or unsafe, compare local I/O gating with independent VBAT startup, including SDIO pull-ups and off-state leakage. A late REG_ON alone cannot correct the supply order.

RF extends the 60 feed cases with [TDK FL1](https://datasheet.lcsc.com/datasheet/pdf/aa637d2f0e00c2ea131f227fdeb4e55f.pdf?productCode=C415314) 25 °C insertion and VSWR corners and assumed 0–1 dB matched attenuation. For a matched source bound the multiple reflection term using |1 − S22 Γ| ≤ 1 + |S22 Γ|. Across 720 combinations the largest upper loss bounds are 4.90 dB nominal, 6.54 dB at ±40 MHz, 8.17 dB at ±80 MHz. These conservative bounds cover transfer to the antenna terminals only. Obtain complex S parameters, model the actual ground, header and enclosure, evaluate shunt tuning pads and measure installed match and efficiency.

## Next experiments in order

1. **07 DFM**. Isolate D1 from the E capacitor trial. Compare D1 alone, each capacitor family and combined changes against D. Locate new via and pad flags in CAM. Hold the edge rule. Reconcile all mask, silk, copper, placement, drill, via cap and panel findings with the selected stack. Retain only reproducible improvements.
2. **02 manufacturer audit**. For every populated reference record source revision, page, numbered function, orientation, tolerances, pad dimensions, mask and stencil. Resolve the five wired NC balls, all 144 library differences, directional exceptions and supplier rotations. Review in the actual assembly preview.
3. **03–04 power and startup**. Close the constraints above. Include reset, straps, clock and LPDDR initialization. Extract branch DC and return resistance, capacitor bias and loop inductance. Run simultaneous workload and transient corners. Bound passive operation at 45 °C with local heat sources, spreading and package temperatures.
4. **05 signals**. Target USB1 coupling first, then USB0 skew, then byte-lane and CA escapes. Lock unaffected copper, track end-to-end vias, reference gaps, impedance and delay. Use the same refill and DRC criteria for every trial. Keep AM62x comparisons advisory. Re-evaluate DDR read/write and PDN corners against H616 evidence.
5. **06–08 RF and handoff**. Recheck installed antenna with final copper. Regenerate all deliverables from one frozen revision, verify every plot and drill against fresh export, refresh stock, cost and factory DFM. Require zero KiCad issues and both pre-fabrication review paths dispositioned. Keep physical first-article and production checks separate.

Run tools/check_design.py with --prototype and without it under REA 231. Run tools/corners.py to reproduce the conditional results. A simulation report alone cannot accept a checklist item.

## DFM isolation log

Run /usr/bin/python3 tools/trial_lands.py NEW_DIRECTORY VARIANT. With REA installed, run python tools/check_drill_edge.py NEW_DIRECTORY/hardware to compare top SMD lands containing via centers. A negative margin means the nominal drill crosses the modeled individual land boundary. Merged copper, mask, drill registration and fill quality require separate checks. The model uses REA pad geometry, including its corner approximations.

* led moves only D1 by 55 µm. Saved and refilled parity DRC both clean. Copper edge margin remains only 2.5 µm above the project rule.
* E narrowed C5 and left the VBUS drill 12.5 µm beyond pad 1, previously 25 µm inside. F shifts C5 by −40 µm in Y. This gives 27.5 µm nominal containment on pad 1, while pad 2 drops from 362.5 to 322.5 µm relative to E. Saved and refilled parity DRC clean.
* CP4.1 already crossed the pad by 25 µm on D, improved to 5 µm outside on E and F. Compare the edge CSVs and raw JSON in this directory. Supplier attribution remains open. Do not promote these trials without repeating package checks and both factory views.
* G adds a −35 µm X displacement to CP4. Pad 1 now contains the drill by 30 µm. Pad 2 retains 217.5 µm. Both KiCad checks remain clean. Next compare G with D and E on JLCDFM before choosing a candidate.

![Top copper comparison of trial E with G](pads231.png)

### Live G results

[Browser rows](factory-G.json) · [Export comparison](package-G.json) · [Hashes](hashes-G.txt)

The supplier matched all 73 BOM groups against the same 201 reference-to-code assignments. G restored D's PCB counts including 43 pad-spacing and two via-to-pad dangers, recovering both E regressions. It retained E's 20 collision dangers and zero component spacing dangers. D1 to DP40 displays 0.21 mm. Both capacitor changes were made together so individual CAM attribution remains uncertain. There are still 50 spacing warnings displayed. U1 and UD1 have multiple collision flags. Compare all 20 pairs against dimensioned bodies and factory placement tolerances. Inspect edge, hole and lead overlap examples recorded in the browser rows. Reconcile the generic rule deck with the actual HDI profile before acceptance. Keep G as a review candidate until these checks and a full electrical rerun permit promotion. The disposable export uses the same historical benchmark metadata as D.
