# Top-only feasibility · 17 December 2026

**Fabrication hold.** The two previously routed 28-open checkpoints both require 145 bottom placements and 31 top placements. The new constraint permits populated parts on top only. Copper on other layers and bare test points remain possible. The 65 × 30 mm outline, four mounting holes, FPC, USB-C pair, HDMI, SD slot and GPIO header are fixed. The ten layers and via process are unchanged.

[REA v197](https://github.com/CopperPilot/rea-hardware/pull/62) rejects a package when the actual assembled board references violate the permitted assembly sides. Using the unchanged r7 X.FL candidate and matching manufacturing files, the old gate passed with top-only selected. The new gate identifies 145 violations. The two-sided control passes. [Raw results and references](checks.json).

![Direct flip and repacked placement](flash.png)

## Placement evidence

Both tests start without traces, vias or pours. A direct flip produced 132 courtyard collisions, 192 short reports, 192 mask bridges and 52 clearance errors. In the repacked experiment the saved and refill runs both reported zero such errors, **771 unconnected items and 197 warnings**. There were no zones to refill. These counts describe an incomplete geometry test, not an improvement in connectivity. Silkscreen and library warnings remain. No schematic parity, functional or production claim applies to this test.

The [trial coordinates](placement.csv) are in KiCad millimetres and exclude fixed ports. They are unsuitable for assembly. The trial uses 64 resistor and 27 capacitor 0201 footprints with 1.30 × 0.60 mm experimental courtyards and unchanged KiCad 0201 copper and paste. TP1, a bare test point, moves to the back. Check capacitor bias derating, ratings, resistor dissipation, stencil and courtyards before choosing actual parts.

The USB-C STEP locating pegs originally landed at y = 97.08 mm, while the holes are at 94.89 mm. Applying a local model offset of −2.19 mm in Y put the exported pegs at 94.89 mm and the shield tabs near y = 91.24 and 95.42 mm versus holes at 91.21 and 95.39 mm. No connector pads moved. This correction is local to the trial.

A bounded rectangle search reserved a 6 × 5 mm area between USB and HDMI. The reservation is a sizing assumption, not a validated antenna or an all-layer RF keepout. The antenna and its actual matching network still need design. U60 has only an 8.45 × 7.85 mm space reservation. U61 uses the C190862 WSON lands, including the exposed pad, whose connection and stencil need review. The copper extends 7.296 mm, exceeding the original 6.45 mm estimate. The search was repeated with 7.50 mm allowed.

Using compatible slot reassignment reduced the maximum RAM capacitor body gap from 5.91 to 4.74 mm in the WSON trial. This metric does not measure electrical loop length. A preliminary [JLCPCB recommended spacing](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) screen covered 141 component bodies. It found ten shortfalls despite KiCad placement passing. ED12, Q2, Q3 and U3 were each too close to U1 and UD1. The closest modeled gap was 0.155 mm versus 1 mm recommended. U5/Q5 and U6/ED11 were below 0.4 mm. Other package classes and the unmodeled radio require separate review.

With extra clearance reserved around the BGAs and PMIC and 1 µF and 4.7 µF parts also downsized, the best of four follow-up searches left three placements outside the layout (CC2, RS8 and CS12). No test has established that a compliant placement is impossible. The current AP6256 also failed to fit in the tested top-only layouts, even in a separate trial removing SPI flash. No boot or radio changes have been adopted.

## Sourcing decision

The [Murata Type 1MW](https://www.murata.com/products/productdata/8813652017182/type1mw.pdf) is a compact dual-band SDIO and Bluetooth candidate. Changing from AP6256 requires a new footprint, rail and pin checks, firmware and RF validation. On 17 December both JLCPCB and direct LCSC returned **two** [C2151969 modules](https://www.lcsc.com/product-detail/C2151969.html), short of five before attrition. The observed $19.4618 versus $8.229 AP6256 adds $56.16 for five at those rates. [C190862 flash](https://www.lcsc.com/product-detail/C190862.html) showed 19,843 units and $3.1046 versus $2.0768, another $5.14. These are component deltas, not a supplier quote. The previous two-sided total does not price top-only assembly, 0201 loading, antennas or procurement. No board process premium was assumed.

An outside supply route would require approval to relax the direct LCSC availability requirement for the radio and [JLCPCB consignment review](https://jlcpcb.com/help/article/consignment-part-terms-conditions). No order or submission has been made.

**Count correction.** The KiCad CLI listed only 499 entries. The full board connectivity count is 771. See [the follow-up](../compact-radio/README.md).
