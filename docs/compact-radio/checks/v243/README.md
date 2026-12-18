# A11 radio start and sleep clock

**Hold fabrication and assembly.** This change removes a power-order conflict on the schematic. The radio still has a low-voltage RF corner and needs timing and jitter evidence. No change to the published manufacturing directory, outline, connectors, memory, ten-layer construction or via tools.

## Supply change

[D16](../v242/README.md) inherited the [split rail conflict](../v238/README.md). The H616 PLL rail could start U60 I/O while the buck that powers the radio battery inputs still waited for its enable. Holding the radio in reset would leave this order unchanged.

![Actual previous supply fanout and rerouted PG and radio power pins](W5.png)

The W5 step moves U60 F6, U1 D7, R5, R6, RW1 through RW5 and C11/C12 to the same 3.3 V net as B7 and F7. U1 D12 remains on 1.8 V. The [H616 DC table](https://datasheet.lcsc.com/datasheet/pdf/70d494d8126b37af902c2f2e0228af6d.pdf?productCode=C5365289#page=35) allows 2.97–3.63 V on PG. Keep PIO_POW_MOD_SEL bit 6 at its 3.3 V reset state, with PG voltage protection enabled. Check all boot stages, pull-ups and the device tree for inadvertent 1.8 V switching. See [H616 manual §9.6.5.61](https://linux-sunxi.org/images/2/24/H616_User_Manual_V1.0_cleaned.pdf) and [CYW43438 Rev M Table 24 and §20.1](https://datasheet.lcsc.com/datasheet/pdf/0b233141a5b874961d70da172f11c103.pdf?productCode=C2951523#page=60).

The startup graph checks 80 connections and 28 intervals. The four-edge conflict is gone. With ideal wires the [ngspice sweep](boot.json) gives **0/54 early 90% crossings**, previously 45/54. Only 18 cases are distinct after the ALDO ramp stops affecting the radio. Equal arrival is a consequence of the ideal node. Probe the local ramps against local ground for rise time of at least 40 µs, no early VDDIO and no prebias on restart. Delay first SDIO access at least 150 ms after both VDDC and VDDIO are present. Both enables must stay low together for at least 10 ms before reassertion.

## Clock choice

The old PG10 path relied on firmware and an unverified output swing. For example, 24 MHz divided by 750 is 32 kHz, 23,437.5 ppm low. [Upstream clock source](https://github.com/torvalds/linux/blob/master/drivers/clk/sunxi-ng/ccu-sun6i-rtc.c) and the H616 manual describe multiple choices. This calculation only excludes that one divider setting. CYW43438 §3.3 allows grounding F5 to select a lower-accuracy internal clock with a power-save penalty. The external precision option retains predictable wake timing without a GPIO clock dependency.

![Saved clock copper in green and strap in amber, followed by a close view of the component lands](A11-lpo.png)

Y3 drives F5 through RW9 (10 kΩ series) and RW10 (27 kΩ to ground). U1 C8 is unused. OE and VDD share the radio supply. Allow at least 5 ms after Y3 supply regulation and verify a stable F5 clock before enabling WLAN or Bluetooth. The oscillator startup spec ends at 90% amplitude. The clock margin calculation is conditional on power and output drive.

| Receiver check | A11 screen | CYW Table 4 |
| --- | --- | --- |
| First-year frequency error | ±43 ppm, initial 10 + temperature 30 + age 3 | ±200 ppm |
| Input swing | 1.623–2.663 Vpp | 0.2–3.3 Vpp |
| Duty | 44.45–55.55% | 30–70% |
| Period jitter | No bound in source sheet | Below 10,000 ppm |

The [SCTF 1CKM specification](https://datasheet.lcsc.com/datasheet/pdf/dd97b9e0e6b66bfd6e90e984cff4896a.pdf?productCode=C2901615) gives 15 pF loading, 25 ns maximum 10–90% edge and 90 µA maximum no-load current. Assume monotone edges, 3.0–3.63 V, 1% resistors, the receiver limits of 100 kΩ and 5 pF, 0.18 pF/mm, 0.45 pF per via and 1 pF for pads. Total 8.848 pF, worst RC time constant 65.2 ns. Check drive at up to 117 µA steady high, supply noise, overshoot and jitter under temperature. The board current case allocates 250 µA to Y3. Neither that allowance nor the lumped model certifies operation.

The recommended 1CKM pattern has four 0.90 × 0.80 mm lands at ±0.70 and ±0.50 mm. Pin 1 is bottom left in the unrotated top view. [Yageo Table 1](https://yageogroup.com/content/Resource%20Library/Product%20Guide-Catalog/yageo_PYu-R_Mount_10_19050818_343.pdf#page=4) gives the divider's 0.35 × 0.40 mm reflow lands on 0.65 mm pitch. The [numbered pin comparison](pins.csv) includes the oscillator's OE, ground, output and supply. These three new land patterns differ by 224 µm for Y3 and 85 µm for the resistors from cached library centroids. The supplier preview and rotation still require review.

## Measured regressions and checks

* Adding Y3 initially left 13 opens and 15 violations. Routing WL_GPIO2 through the existing CC2 escape failed. Moving the two pull resistors and using a separate layer restored connectivity. The static 10 kΩ strap grew from 6.88 to 17.65 mm and adds a transition. Check strap noise and sampling. Clock copper fell from 12.70 to 10.82 mm including the divider. A8 left 0.2305 mm from the refilled In3 supply to the clock. A trace-only adjustment left the same problem. Trimming the [local polygons](local-3v3.json) gave 0.3000 mm against our 0.2700 mm rule.
* [Pair measurements](A11-pairs.json) and all measured DDR end delays are identical to D16. The [adjacent plane projection](A11-in5.json) still needs electrical review. Vias rose from 1,066 to 1,073. The 12-net loss estimate grew from 202.031 to 202.331 mW. Host margin fell from 7.806 to 7.753 mV with exactly 5 V at the input and typical switches. F7 margin to the 3.2 V RF performance floor fell from −24.294 to −25.768 mV. Address setpoint tolerance and local bypass next.
* [JLCDFM](factory-A11.json) matched all 76 rows and 204 top placements. Trace spacing dangers fell from 30 to 28. Component collision 20, edge distance 35, trace width 430 and pad spacing 43 remain. The viewer caps detailed rows and does not certify the HDI stack. There are still 41 drill-edge crossings and 301 via land reviews. Unresolved items include plating, plugged and capped vias, NPTH mapping, solder mask, placement, stencil and actual stack geometry.
* [Stock and unit prices](stock.csv) on 18 December 2026 at 23:19 UTC cover 73 distinct codes for five fitted sets. LCSC had 11 antennas and 32 radios. The fitted subtotal is $255.2585 for 1,020 parts, including $3.0845 for five oscillators and $0.0135 for the ten divider parts. Stock is unreserved. Attrition, setup, additional feeders, PCB, assembly, tax and freight are extra. No change to the requested process. No supplier quote.
* [KiCad](../../../../rea/evidence/ki243/copper.json) has zero ERC, saved or refilled DRC findings, parity issues or opens. [Prototype](prototype.json) and [production](critical.json) still fail with 207 and 246 errors, including 59 and 66 missing checklist records. Only item 01.05 has been accepted. The [isolated package](package.json) checks 17 plotted layers, three drill files, 21 ZIP entries, BOM and placements against the [same board](export-sha256.json). The [archive comparison](review-check.json) also matches all 21 files in the actual JLCDFM upload after normalizing export timestamps. The BOM, CPL and board match byte for byte. [Cached library screening](library-screen.csv) has 56 aligned, 147 for review and Y2 absent, with no assembled identity or net differences. The published package belongs to an older revision.

Run with REA 5e9d40a, KiCad 10.0.4 and ngspice 36. Use `python tools/startup_screen.py` with and without `--split`, `python tools/check_design.py` with and without `--prototype`, `python tools/review_package.py /path/to/new/isolated/dir` and `python -m pytest -q tools`. Both design gates exit 1. The 16 Tau tests and 346 REA core and tuning tests pass, with one REA skip.
