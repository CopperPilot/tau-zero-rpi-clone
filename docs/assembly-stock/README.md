# Five-board sourcing and top-side fit, 17 December 2026

**Fabrication on hold.** JLCPCB must manufacture and fully assemble the board using LCSC parts. No consignment or later component fitting. The two experiments below use different hardware configurations. No single board has passed both.

## Inventory replay

[REA v198](https://github.com/CopperPilot/rea-hardware/pull/63) with `fab.jlc_lcsc_stock_boards` set to 5 checked each exact code in the JLCPCB assembly catalog and direct LCSC inventory. Counts are independent, before attrition, and can change. The [two-sided r7 X.FL control](baseline.csv) passed the default check. Four of 59 lines failed the live check. Blank stock means unverified. The [schematic substitution trial](trial.csv) passed for all 58 codes covering 176 placements per board. LW1 shares L2's code in this trial.

| Original | Direct LCSC | Trial part | Five-board need | JLCPCB | LCSC |
|---|---:|---|---:|---:|---:|
| C1525 | 0 | C71629, 100 nF | 115 | 1,201,914 | 980,200 |
| C23733 | 0 | C335105, 4.7 µF | 20 | 301,865 | 281,220 |
| C98348 | unknown | C435392, 1 µH | 15 | 34,725 | 35,020 |
| C98350 | unknown | C412888, 2.2 µH | 10 including L2 | 22,863 | 20,490 |

At first-tier unit prices multiplied by quantities, component estimates changed from $255.77 to $257.36 for five boards. Extended lines rose from 35 to 36. Excludes overage, assembly, loading fees, PCB, tax and delivery. No quote or parts reservation. Verify land patterns, DC bias, inductor saturation, ripple, DCR and thermal margins before adopting. The top-side design needs its own complete stock check.

## Top-side placement

![KiCad front pads before and after compact placement](top.png)

[Earlier probe](../top-only/README.md) and [new experimental placement envelopes](envelopes.csv). The 65 × 30 mm outline, ports, holes and ten-layer HDI process are unchanged. Bare TP1 remains on the back. These coordinates are bounding boxes, unsuitable for assembly. Purple and gold are empty reservations. No antenna, radio circuit or RF keepout has been validated.

With WSON flash, 105 experimental 0201 footprints and the same 6 × 5 mm antenna reserve, a bounded rectangle search used seed 72 and 35,000 iterations for each radio envelope. The AP6256 envelope left 56 parts out. A 7.40 × 8.00 mm reservation left zero out. This compares space only. An 0201 4.7 µF candidate C335103 is rated 6.3 V versus 10 V previously. Keeping those four capacitors at 0402 left at least five parts out across seeds 55, 72 and 89. No reduced ratings have been accepted.

Reassigning compatible footprints reduced the largest RAM capacitor body gap from 30.47 to 2.59 mm. F1 and CP26 had 0.065 mm pad clearance against 0.090 mm required. Moving F1 0.040 mm right cleared it. Small shifts of U1, UD1, U3–U5 and Q2 cleared 12 spacing flags among 141 modeled bodies. The final RAM gap is 2.60 mm. This is a proximity measure only. The partial [spacing screen](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) excludes inductors. LP2 and LP3 are only 0.11 mm from U1. U61 is 0.33 mm from U1. Resolve package spacing before routing.

KiCad connectivity counted 771 opens, 133 warnings and zero other errors saved and after refill. There were no zones or routed copper. The 28-open two-sided checkpoints remain separate. ERC, net parity, DFM, timing and production files have no sign-off for this experiment.

## Wireless decision

The AP6256 preserves 5 GHz and Bluetooth and showed 4,149 JLCPCB and 4,110 LCSC units. The smaller Murata C2151969 showed only two in each catalog. [CYW43438KUBGT](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf) C2951523 showed 32 in each. It supports 2.4 GHz Wi-Fi, SDIO and Bluetooth. The [original Zero W](https://magazine.raspberrypi.com/articles/pi-zero-w) uses 2.4 GHz and a multilayer antenna cavity. Its geometry cannot be assumed to transfer to this stack.

The bare IC at $2.2606 versus $8.229 for the module saves $29.84 for five before clock, power, RF components, loading and assembly. The compact trial does not establish their fit. Confirm package escape, firmware, RF matching, antenna clearance, assembly process and regulatory requirements before selection. No process change or supplier quote.

**Count correction.** The KiCad CLI listed only 499 entries. The full board connectivity count is 771. See [the follow-up](../compact-radio/README.md).
