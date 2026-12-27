# JLCPCB 6-layer 1.6 mm stackups and impedance of the Tau Zero copper

Date of research: 2026-12-27. No login, order or upload was used.

## 1. Sources (all fetched 2026-12-27)

- Stackup tables: https://jlcpcb.com/impedance (server-rendered HTML, section "6-Layer Impedance Control Stackup", thickness options 1.2/1.6/2.0 mm, outer copper 1 oz/2 oz, inner 0.5/1/2 oz). Saved copy parsed by `scripts/stackups.py` (`tmp/web/imp.txt`).
  The same page gives: prepreg Er 7628 = 4.4, 3313 = 4.1, 1080 = 3.91, 2116 = 4.16; core Er = 4.6; solder mask Er 3.8, 1.2 mil on laminate, 0.6 mil over trace, 1.2 mil between traces. Every 6-layer stackup lists outer Cu 0.035 mm and inner Cu 0.0152 mm (0.5 oz finished). Page header: "The PCB will be strictly produced in accordance with the following stackup." Impedance-controlled multilayer minimums on that page: 3.5 mil track/space, 0.2 mm via, 0.25 mm BGA (differs from the 0.15 mm via surcharge option in the brief: check with a quote).
- https://jlcpcb.com/help/article/multi-layer-pcb-standard-laminated-structures (updated 2026-11-16): "more than 200 laminate structures ... You can freely choose these when making an order"; PP thickness is after lamination; 2313 = 3313 (same thickness and Er); copper numbers are finished thickness.
- https://jlcpcb.com/help/article/User-Guide-to-the-JLCPCB-Impedance-Calculator (updated 2026-11-10): calculator parameters (outer Cu 1.6 mil, inner 0.5 oz 0.6 mil, trace top width = base - 0.7 mil, mask 1.2/0.6/1.2 mil, Er 3.8, NP-155F core); "The first stack-up recommended by the calculator usually has the lowest cost and quickest turn-around."
- https://jlcpcb.com/capabilities/pcb-capabilities: controlled impedance on 4/6/8... layers, tolerance +-10 %.
- JLC's calculator itself (https://jlcpcb.com/pcb-impedance-calculator) is a JS app that calls a server API through the shopping-cart service (`/shoppingCart/getImpedanceTemplateSettings`, `/jlcTools/impedance/...`); an unauthenticated call returned nothing, so no calculator values could be fetched and no published JLC example width/impedance exists to calibrate against (searches found none). The solver below is therefore checked against the board's own design data and closed forms instead (section 4).

## 2. Selectable stackups (6 layers, 1.6 mm)

All 20 names below are listed by JLC under 6-layer / 1.6 mm with impedance control. All are plain through-via laminates (core + prepreg, no blind/buried/HDI structure), so they are valid on a normal 6-layer order; JLC says the laminate is picked on the order page. "No requirement" is identical to JLC06161H-3313, and 3313A has the same numbers as 3313. Cost: JLC publishes no price per stackup; I could not see the order-page quote without logging in, so any surcharge is UNVERIFIED (JLC states controlled impedance is offered with +-10 % tolerance, the calculator note says the first recommended stackup is usually cheapest/fastest). A quote must be taken for 1080A / 1080B before committing.

Thicknesses in mm; "top" is the prepreg stack between F.Cu and In1 (L2). Cu: 0.035 outer, 0.0152 inner (all). L2 = In1 (GND), L3 = In2, L4 = In3 (GND), L5 = In4. Mid = dielectric between L3 and L4 (listed from L3 to L4). Bottom side is the mirror (3313C/3313D/1080-family differ by 0.002 mm, ignored). Er: prepreg per list above, core 4.6.

| Stackup | outer prepreg (top, mm) | L2-L3 core | L3-L4 (mid) | L4-L5 core | sum Cu+diel (mm) |
|---|---|---|---|---|---|
| No requirement | 3313 0.0994 | 0.55 | 2116 0.1088 | 0.55 | 1.538 |
| JLC06161H-3313 | 3313 0.0994 | 0.55 | 2116 0.1088 | 0.55 | 1.538 |
| JLC06161H-7628 | 7628 0.2104 | 0.4 | 7628 0.2028 | 0.4 | 1.554 |
| JLC06161H-7628D | 7628 0.2180 + 7628 0.2104 | 0.2 | 7628 0.2028 | 0.2 | 1.590 |
| JLC06161H-1080 | 1080 0.0764 | 0.55 | 7628 0.2028 | 0.55 | 1.586 |
| JLC06161H-2116A | 2116 0.1164 | 0.13 | 2116 0.1164 + core 0.70 + 2116 0.1164 | 0.13 | 1.556 |
| JLC06161H-1080A | 1080 0.0764 | 0.6 | 3313 0.0918 | 0.6 | 1.575 |
| JLC06161H-3313C | 3313 0.1070 + 1080 0.0764 | 0.4 | 1080 0.0764 + 1080 0.0764 | 0.4 | 1.452 |
| JLC06161H-1080B | 1080 0.0764 | 0.1 | 7628 0.2104 + core 0.70 + 7628 0.2104 | 0.1 | 1.604 |
| JLC06161H-3313B | 3313 0.0994 | 0.4 | 7628 0.2104 + 7628 0.2104 | 0.4 | 1.550 |
| JLC06161H-3313E | 3313 0.0994 | 0.1 | 7628 0.2104 + core 0.70 + 7628 0.2104 | 0.1 | 1.650 |
| JLC06161H-1080C | 1080 0.0764 | 0.075 | 7628 0.2104 + core 0.70 + 7628 0.2104 | 0.075 | 1.554 |
| JLC06161H-7628E | 7628 0.2104 | 0.1 | 2116 0.1164 + core 0.55 + 2116 0.1164 | 0.1 | 1.534 |
| JLC06161H-3313A | 3313 0.0994 | 0.55 | 2116 0.1088 | 0.55 | 1.538 |
| JLC06161H-2116B | 2116 0.1164 | 0.5 | 1080 0.0764 + 1080 0.0764 | 0.5 | 1.516 |
| JLC06161H-2116 | 2116 0.1270 + 2313 0.0964 | 0.3 | 7628 0.2084 + 7628 0.2084 | 0.3 | 1.594 |
| JLC06161H-7628B | 7628 0.2180 + 1080 0.0764 | 0.35 | 1080 0.0764 + 1080 0.0764 | 0.35 | 1.572 |
| JLC06161H-3313D | 3313 0.1070 + 1080 0.0764 | 0.25 | 7628 0.2104 + 2116 0.1240 + 7628 0.2104 | 0.25 | 1.542 |
| JLC06161H-2116C | 2116 0.1270 + 2116 0.1194 | 0.3 | 2116 0.1194 + 2116 0.1270 + 2116 0.1194 | 0.3 | 1.589 |
| JLC06161H-7628A | 7628 0.2180 + 7628 0.2180 + 1080 0.0764 | 0.1 | 2116 0.1164 + 2116 0.1164 | 0.1 | 1.588 |

JLC's own totals (copper included, from the page): 3313 1.54, 1080 1.59, 1080A 1.58, 1080B 1.60, 1080C 1.55, 2116 1.59, 7628D 1.59, 3313E 1.65.

## 3. Method

`scripts/fd2d.py`: own 2D finite-volume electrostatic solver (graded tensor mesh, 3 um steps at the copper, scipy sparse direct solve). Copper is trapezoidal (top = base - 0.7 mil, as in JLC's calculator parameters), the KiCad track width is taken as the base width. Solder mask Er 3.8: 1.2 mil on laminate, conformal 0.6 mil on copper (including side walls), air above. Z = eta0 / (2 sqrt(E E0)) single, Zdiff = 2 eta0 / sqrt(E_odd E0_odd), from stored energy with and without dielectric. Outer layers: microstrip over In1. In2: stripline between In1 (above, through the L2-L3 core) and In3 (below, through the L3-L4 stack); the etched gap on In2 is filled with the Er of the prepreg below. In4 (a pour, not a clean reference) is not modelled. Run `scripts/run_all.py` (about 40 min on the loaded box), results in `scripts/results.json`, tables from `scripts/gen_tables.py`.

## 4. Validation

- Mesh convergence (3313, 0.098 single): 61.40 / 61.68 / 61.81 ohm at 8 / 4 / 2.5 um steps; the run uses 3 um (about +0.1 ohm from converged).
- Reproduces the numbers already in the project: 3313, 0.098 mm outer = **61.8 ohm** (owner estimate "near 61"); 3313, 0.155 mm outer = **50.6 ohm** (gen_wifi_sheet.py states RF_LINE "50 ohm F.Cu microstrip 0.155 mm over In1 GND"). Two independent checks within 1 ohm.
- Bare rectangular microstrip vs Hammerstad-Jensen: the FD value is lower by 4 to 11 % at t = 0.035 mm (HJ is for t = 0; the sign and size match the finite-thickness correction). `scripts/validate.py`.
- Assumption sensitivity (`scripts/sens.py`): rectangular copper instead of trapezoid lowers outer single by 1.4-1.6 ohm and pairs by 3.5-4 ohm; no mask would raise single by 4.6-4.8 ohm. So treat all numbers as +-3 ohm; JLC's own etch compensation and calculator may differ by that much. Treat the absolute widths as a first pass and confirm with JLC's calculator (login) before release.

## 5. Impedance of the EXISTING copper (ohm)

Outer 0.098/0.11/0.13 are single-ended on F.Cu/B.Cu over In1; RF = 0.155 mm F.Cu (read from board 84fc3205: RF_LINE and ANT_FEED are 0.155 mm on F.Cu, 20.5 mm + 1.6 mm); pairs are width/gap; In2 values are stripline between In1 and In3.

| Stackup | outer_single_0.098 | outer_single_0.11 | outer_single_0.13 | rf_0.155 | outer_pair_0.10/0.10 | outer_pair_0.12/0.15 | in2_pair_0.10/0.20 | in2_single_0.098 | in2_single_0.11 |
|---|---|---|---|---|---|---|---|---|---|
| JLC06161H-3313 | 61.8 | 59.0 | 54.9 | 50.6 | 95.6 | 98.1 | 104.1 | 58.5 | 55.7 |
| JLC06161H-7628 | 83.3 | 80.4 | 76.1 | 71.4 | 106.1 | 115.1 | 116.2 | 69.7 | 66.9 |
| JLC06161H-7628D | 105.4 | 102.5 | 98.1 | 93.3 | 110.4 | 122.7 | 110.9 | 62.4 | 59.7 |
| JLC06161H-1080 | 55.0 | 52.3 | 48.4 | 44.3 | 89.8 | 90.0 | 116.9 | 71.7 | 68.9 |
| JLC06161H-2116A | 66.3 | 63.4 | 59.3 | 54.9 | 98.8 | 102.8 | 108.9 | 63.1 | 60.3 |
| JLC06161H-1080A | 55.0 | 52.3 | 48.4 | 44.3 | 89.8 | 90.0 | 99.2 | 54.8 | 52.1 |
| JLC06161H-3313C | 81.4 | 78.5 | 74.1 | 69.4 | 107.0 | 115.4 | 114.6 | 66.2 | 63.4 |
| JLC06161H-1080B | 55.0 | 52.3 | 48.4 | 44.3 | 89.8 | 90.0 | 100.1 | 56.3 | 53.6 |
| JLC06161H-3313B | 61.8 | 59.0 | 54.9 | 50.6 | 95.6 | 98.1 | 123.0 | 81.8 | 78.9 |
| JLC06161H-3313E | 61.8 | 59.0 | 54.9 | 50.6 | 95.6 | 98.1 | 100.1 | 56.3 | 53.6 |
| JLC06161H-1080C | 55.0 | 52.3 | 48.4 | 44.3 | 89.8 | 90.0 | 90.5 | 49.4 | 46.8 |
| JLC06161H-7628E | 83.3 | 80.4 | 76.1 | 71.4 | 106.1 | 115.1 | 101.2 | 56.5 | 53.8 |
| JLC06161H-3313A | 61.8 | 59.0 | 54.9 | 50.6 | 95.6 | 98.1 | 104.1 | 58.5 | 55.7 |
| JLC06161H-2116B | 66.3 | 63.4 | 59.3 | 54.9 | 98.8 | 102.8 | 115.1 | 67.4 | 64.5 |
| JLC06161H-2116 | 87.1 | 84.1 | 79.7 | 75.0 | 108.6 | 118.3 | 121.0 | 77.2 | 74.3 |
| JLC06161H-7628B | 94.5 | 91.5 | 87.2 | 82.5 | 108.9 | 119.9 | 114.1 | 65.4 | 62.5 |
| JLC06161H-3313D | 81.4 | 78.5 | 74.1 | 69.4 | 107.0 | 115.4 | 119.9 | 76.1 | 73.3 |
| JLC06161H-2116C | 90.1 | 87.2 | 82.8 | 78.0 | 109.4 | 119.7 | 122.2 | 76.8 | 73.9 |
| JLC06161H-7628A | 110.9 | 108.0 | 103.6 | 98.8 | 110.9 | 123.6 | 98.9 | 52.9 | 50.2 |

Reading: the existing 3313 numbers (61.8 / 59.0 / 54.9 outer single) are the reason DDR is high. Any 1080-outer stackup (1080, 1080A, 1080B, 1080C) gives 55.0 / 52.3 / 48.4. Outer pairs 0.10/0.10 and 0.12/0.15 land on 89.8 / 90.0 with a 1080 outer: both are USB-90 geometries, but they stop being HDMI/clock-100 geometries (they are 95.6 / 98.1 on 3313). 7628/2116/3313C/D outers are far too thick (70-110 ohm single at these widths) and are not usable for 0.1 mm lines.

## 6. Widths needed per stackup (mm, base width as drawn in KiCad)

Gaps are edge to edge; for diff targets 90 and 100 ohm. ">0.40" means beyond the search range (stackup is unusable for that target at 0.10 mm-class widths).

### F.Cu / B.Cu (microstrip over In1)

| Stackup | outer_50_single | outer_90d_gap0.1 | outer_90d_gap0.15 | outer_90d_gap0.2 | outer_100d_gap0.1 | outer_100d_gap0.15 | outer_100d_gap0.2 |
|---|---|---|---|---|---|---|---|
| JLC06161H-3313 | 0.159 | 0.119 | 0.147 | 0.163 | 0.087 | 0.114 | 0.129 |
| JLC06161H-7628 | 0.343 | 0.181 | 0.250 | 0.292 | 0.126 | 0.187 | 0.227 |
| JLC06161H-7628D | >0.40 | 0.240 | 0.372 | >0.40 | 0.156 | 0.263 | 0.345 |
| JLC06161H-1080 | 0.122 | 0.099 | 0.120 | 0.130 | 0.074 | 0.093 | 0.103 |
| JLC06161H-2116A | 0.188 | 0.132 | 0.167 | 0.187 | 0.096 | 0.129 | 0.147 |
| JLC06161H-1080A | 0.122 | 0.099 | 0.120 | 0.130 | 0.074 | 0.093 | 0.103 |
| JLC06161H-3313C | 0.317 | 0.182 | 0.244 | 0.282 | 0.129 | 0.185 | 0.221 |
| JLC06161H-1080B | 0.122 | 0.099 | 0.120 | 0.130 | 0.074 | 0.093 | 0.103 |
| JLC06161H-3313B | 0.159 | 0.119 | 0.147 | 0.163 | 0.087 | 0.114 | 0.129 |
| JLC06161H-3313E | 0.159 | 0.119 | 0.147 | 0.163 | 0.087 | 0.114 | 0.129 |
| JLC06161H-1080C | 0.122 | 0.099 | 0.120 | 0.130 | 0.074 | 0.093 | 0.103 |
| JLC06161H-7628E | 0.343 | 0.181 | 0.250 | 0.292 | 0.126 | 0.187 | 0.227 |
| JLC06161H-3313A | 0.159 | 0.119 | 0.147 | 0.163 | 0.087 | 0.114 | 0.129 |
| JLC06161H-2116B | 0.188 | 0.132 | 0.167 | 0.187 | 0.096 | 0.129 | 0.147 |
| JLC06161H-2116 | 0.383 | 0.199 | 0.275 | 0.322 | 0.138 | 0.206 | 0.250 |
| JLC06161H-7628B | >0.40 | 0.213 | 0.311 | 0.376 | 0.143 | 0.227 | 0.286 |
| JLC06161H-3313D | 0.317 | 0.182 | 0.244 | 0.282 | 0.129 | 0.185 | 0.221 |
| JLC06161H-2116C | >0.40 | 0.208 | 0.292 | 0.345 | 0.143 | 0.218 | 0.266 |
| JLC06161H-7628A | >0.40 | 0.251 | >0.40 | >0.40 | 0.160 | 0.279 | 0.373 |

### In2 (stripline between In1 and In3)

| Stackup | in2_50_single | in2_90d_gap0.1 | in2_90d_gap0.15 | in2_90d_gap0.2 | in2_100d_gap0.1 | in2_100d_gap0.15 | in2_100d_gap0.2 |
|---|---|---|---|---|---|---|---|
| JLC06161H-3313 | 0.140 | 0.103 | 0.127 | 0.141 | 0.077 | 0.098 | 0.110 |
| JLC06161H-7628 | 0.220 | 0.128 | 0.171 | 0.200 | 0.091 | 0.128 | 0.153 |
| JLC06161H-7628D | 0.165 | 0.117 | 0.149 | 0.168 | 0.085 | 0.113 | 0.131 |
| JLC06161H-1080 | 0.239 | 0.130 | 0.175 | 0.206 | 0.092 | 0.130 | 0.157 |
| JLC06161H-2116A | 0.169 | 0.113 | 0.142 | 0.159 | 0.083 | 0.108 | 0.124 |
| JLC06161H-1080A | 0.121 | 0.094 | 0.114 | 0.125 | 0.071 | 0.088 | 0.098 |
| JLC06161H-3313C | 0.189 | 0.127 | 0.162 | 0.183 | 0.093 | 0.124 | 0.143 |
| JLC06161H-1080B | 0.128 | 0.095 | 0.116 | 0.128 | 0.070 | 0.089 | 0.100 |
| JLC06161H-3313B | 0.349 | 0.148 | 0.213 | 0.261 | 0.102 | 0.153 | 0.194 |
| JLC06161H-3313E | 0.128 | 0.095 | 0.116 | 0.128 | 0.070 | 0.089 | 0.100 |
| JLC06161H-1080C | 0.095 | 0.079 | 0.093 | 0.101 | 0.060 | 0.073 | 0.080 |
| JLC06161H-7628E | 0.129 | 0.098 | 0.119 | 0.131 | 0.073 | 0.092 | 0.103 |
| JLC06161H-3313A | 0.140 | 0.103 | 0.127 | 0.141 | 0.077 | 0.098 | 0.110 |
| JLC06161H-2116B | 0.198 | 0.129 | 0.164 | 0.187 | 0.094 | 0.125 | 0.145 |
| JLC06161H-2116 | 0.293 | 0.142 | 0.199 | 0.238 | 0.099 | 0.145 | 0.179 |
| JLC06161H-7628B | 0.183 | 0.126 | 0.160 | 0.181 | 0.093 | 0.122 | 0.141 |
| JLC06161H-3313D | 0.282 | 0.139 | 0.192 | 0.229 | 0.097 | 0.141 | 0.173 |
| JLC06161H-2116C | 0.285 | 0.147 | 0.203 | 0.241 | 0.103 | 0.149 | 0.183 |
| JLC06161H-7628A | 0.111 | 0.095 | 0.113 | 0.123 | 0.071 | 0.088 | 0.097 |

## 7. Recommendation

1. **Use JLC06161H-1080B** if In2 can be treated as referenced to In1 (it is 0.10 mm below In1; In3 is 1.12 mm away): with the existing copper it gives outer single 55.0 / 52.3 / 48.4 (0.098 / 0.11 / 0.13), outer pairs 89.8 / 90.0 (0.10/0.10, 0.12/0.15), In2 pair 0.10/0.20 = 100.1 ohm, In2 single 0.098 = 56.3. Total 1.60 mm (best thickness match). Extra: In3/In4 are 0.10 mm apart, which gives strong plane capacitance for the power pours; low-speed channels on In3 stop mattering for In2 (In2 no longer references In3).
   Downside: In2 return current now depends entirely on In1, so In1 must be continuous under every In2 high-speed route (the present rule "In3 channels only where no high-speed route references it" is replaced by "In1 must be solid under In2 routes"); In2 routes are 1.1 mm from In3 so no useful second reference; In1/In2 coupling is tight, so In2 pairs 0.1 mm over In1 have little fringe field and crosstalk between pairs is lower.
2. **Fallback / minimum change: JLC06161H-1080A** (1080 outer 0.0764, core 0.6, mid 3313 0.0918, core 0.6). Same regime as today (In2 closest to In3, which is how the present board behaves): outer same as above, In2 pair 0.10/0.20 = 99.2, In2 single 0.098 = 54.8, 0.11 = 52.1. Total 1.58 mm. In3-In4 spacing stays large (0.6 mm), as now.
3. Do not use plain JLC06161H-1080 (7628 mid 0.2028): In2 becomes 71.7 ohm single at 0.098 and 116.9 for the 0.10/0.20 pair. 1080C also works for outer but In2 pairs drop to 90 and single to 49 (0.075 core).

What must change on 1080A/1080B (outer = 1080 0.0764 mm, Er 3.91):
- DDR 50 ohm singles on F.Cu/B.Cu: 0.098 gives 55.0 (+10 %), 0.11 gives 52.3 (+4.6 %), 0.122 gives 50. Widening to 0.11-0.12 where space allows is better; 0.098 is at the edge of the +-10 % window.
- RF_LINE and ANT_FEED: 0.155 mm becomes **44.3 ohm** on 1080-outer; set both to about **0.122 mm** for 50 ohm (+-3 ohm model uncertainty; JLC's calculator should confirm). Check the 0.155 antenna matching network pads/footprint transition after narrowing.
- USB 90 ohm on outer: 0.10/0.10 (89.8) or 0.12/0.15 (90.0) as drawn are fine; they must NOT be changed to the 3313-era widths.
- HDMI / DDR clock 100 ohm on outer: if currently 0.12/0.15 (98 on 3313) it becomes 90 ohm and must be narrowed to about 0.093/0.15 (or 0.103/0.20, 0.074/0.10 which is below the 0.09 mm rule). If HDMI TMDS sits at 0.10/0.10 on outer it also becomes 90 ohm; 100 ohm needs about 0.074/0.10 or 0.093/0.15.
- In2 pairs: 0.10/0.20 stays at 99-100 ohm on 1080A/B (it was 104 on 3313); In2 single 0.098 = 55-56, so use about 0.12-0.13 for 50 ohm if they carry 50 ohm nets.
- Pairs that were tuned to 100 ohm at 3313 outer widths 0.11-0.13 with gap 0.15-0.2 all drop 6-10 ohm.
- Zero effect on via rules; the 0.15 mm drill option is untouched, but see the min-via 0.2 mm note on the impedance page (needs a quote check).

Unresolved: price and lead-time difference for 1080A/1080B (not published); JLC's own calculator output (login needed) for a final calibration; whether JLC applies width compensation to the KiCad width (unknown, +-3 ohm).

Files: `s1/REPORT.md`, `s1/scripts/{stackups.py,fd2d.py,run_all.py,gen_tables.py,validate.py,sens.py,stackups.json,results.json,tables.md}`, saved source HTML in `s1/tmp/web/`.
