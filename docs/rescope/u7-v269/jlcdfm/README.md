# JLCDFM online review: board 405f3f26 (20 Dec 2026)

- Archive: `build/dfm-review/405f3f26/Tau6L-405f3f26-DFM-ONLY.zip` (sha256 57c892ab…), uploaded to the JLCPCB quote page and analysed in JLCDFM via the CopperPilot `jlcpcb-order` skill. No quote saved, nothing added to cart, no order.
- JLC detected: 6 layers, 30 x 65 mm, 1.6 mm, default via covering for 6L = **Epoxy Filled & Capped** (Tented/Plugged disabled).
- Totals: **814 danger, 722 warning, 34 checks**. JLCDFM lists at most 50 items per layer; the true per-check totals are in each JSON `description`.
- Raw results: `summary.json` (all checks) and one JSON per check (`<Check_name>.json`).
- Coordinates: JLCDFM `board_xy_mm` equals KiCad absolute coordinates with Y negated (the Gerbers are exported in absolute coordinates). The skill's `kicad_xy_mm` adds the aux origin (116, 90) a second time; subtract it.

## Disposition

| Check | JLC result | Thresholds (danger / warn) | What it is on this board | Disposition |
|---|---|---|---|---|
| Trace width | 846 results, all 0.09 mm | 0.10 / 0.13 | DDR3 0.0975 mm impedance tracks and 0.09 mm fan-outs | Within JLC 6L capability (3.5 mil, 0.09 mm). At the limit; widen non-impedance 0.09 mm tracks where space allows. |
| Trace spacing | 81, min 0.10 mm | 0.10 / 0.15 | DDR/BGA escape | Within JLC 6L capability (0.09 mm). Accept. |
| Pad spacing | 1931, min 0 mm | 0.10 / 0.15 | 0 to 0.03 mm: overlapping **same-net** 0.45/0.25 vias (9 pairs, hole gaps 0.20 to 0.29 mm); 0.06 to 0.13 mm: 0.4 mm-pitch WLCSP/BGA pads | Same-net, no short. Open item: separate or merge the 5 pairs with hole-to-hole under 0.25 mm. Fine-pitch pads are inherent to the parts. |
| tht to smd | 996, 0.13 to 2.0 mm | 2.03 / 3.05 | THT connectors (GPIO, USB-C shell, HDMI) next to SMD | Assembly note: JLC solders THT by hand or selectively. Confirm at PCBA review. |
| Silkscreen to pad / hole | 676 / 506, 0 mm | 0.13 / 0.18 | Footprint silk over pads | Cosmetic: JLC clips silk from pads. KiCad 10 `subtractmaskfromsilk` did not change the CLI silk output (tested). |
| Via placed within a pad | 51 warnings | n/a | BGA/WLCSP via-in-pad | Covered by the 6L default Epoxy Filled & Capped (POFV). |
| Via to pad | 6, 0 to 0.04 mm (bottom) | 0.10 / 0.15 | Same-net 0.45 vias touching U4/U5 WLCSP balls (GND, +3V3_VCC_IO) and at CP9 | Same net. Filled and capped vias prevent solder wicking. Accept with POFV. |
| Solder mask opening exposing trace | 3 danger (0.02 to 0.06 mm) | 0.08 / 0.15 | +1V35 track next to CD4.1 (same net), GND tracks near CS14/C5 (same net) | Same-net exposure. Accept. |
| PTH to trace | 1 danger 0.15 mm, 149 warnings 0.18 to 0.22 mm | 0.18 / 0.23 | Via at CD3 (+1V35) next to a same-net track | Accept. Warnings are within JLC capability. |
| Soldermask bridge | 6 at 0.10 mm | 0.10 / 0.15 | Fine-pitch top pads | Within JLC green-mask dam capability. Accept. |
| Unconnected trace end / via | 18 / n.a. | n/a | Known open nets (KiCad: 304 unconnected) | Tracked in the routing checklist. |
| Pth without pad / Missing PTH | 20 / 3 warnings | n/a | Unused inner pads removed; fiducial-like pads | Accept. Re-check after routing completes. |
| Slot width | 12 at 0.65 mm | 0.61 / 0.81 | USB-C shell slots | Within capability. Accept. |

**Result:** none of the danger findings shows a short between nets or a feature outside JLC's 6-layer capability. Open DFM items before fab:
1. Separate or merge 5 same-net via pairs whose hole-to-hole gap is under 0.25 mm.
2. Widen non-impedance 0.09 mm tracks where possible.
3. Re-run JLCDFM once the 304 opens are routed.
