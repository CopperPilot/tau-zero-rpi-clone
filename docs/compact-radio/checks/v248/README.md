# G20 radio supply correction · REA v248

**Hold fabrication and assembly.** This is an engineering checkpoint on the same 65 × 30 mm, ten-layer HDI board with fixed ports and all parts on top. No manufacturing output in `fab/` has changed.

![F5 and G20 front copper. Gold is RF_135, salmon is RF_SW, turquoise is VBAT, lime is RF_LINE and blue is ground.](G20-front.png)

## Findings and changes

The [CYW43438 specification, Tables 35 and 36](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf#page=75) calls for 4.7 µF 10 V X5R 0402 output capacitors. CW3 on F5 was 0201, 6.3 V. CW6 had ±20% tolerance where ±10% is specified. Both are now Samsung CL05A475KP5NRNC (C368809). CW2 remains CL10A475KP8NNNC, moved and rotated so the antenna feed no longer goes between the lands. Clearance to it increased from 0.111 to 0.251 mm.

* Used the reflow ranges from Samsung's specification sheets for [CL05A475KP5NRN](https://product.samsungsem.com/mlcc/CL05A475KP5NRN.do) p34 and [CL10A475KP8NNN](https://product.samsungsem.com/mlcc/CL10A475KP8NNN.do) p33. The selected gap, pad length and width are 0.40/0.52/0.62 and 0.66/0.74/0.84 mm respectively. The five [CL10A106MA8NRN](https://product.samsungsem.com/mlcc/CL10A106MA8NRN.do) patterns already fit the p33 ranges. L3 now follows the CPY160808T drawing on p8 of the C365953 sheet (0.74 gap, 1.98 overall, 0.78 wide) with a nominal 0.8 mm tall model. The STEP envelope is simplified. There are 80 checked land patterns and 102 maximum-body checks. See [source hashes and geometry](../../../../rea/critical.json).
* G1 had 11 DRC errors, G4 cleared them. Closer input placements raised the assembly flags from 39 to 42 or 43 and increased the B7 to CS15 resistance. G10 passed DRC but violated the RF copper guard. G13 and G14 recovered the Samsung land sizes with one extra assembly warning. G15 and G17 hit LX1 clearances. G19 moved CP1 right 0.11 mm and stepped LX1 around it. G20 adds local copper on front and In7 for RF_135, back for RF_PA and In3 for +3V3. The LX1/LX2 minimum gap stays 0.102 mm. Thirty-nine assembly recommendations remain among 162 classified placements. No gap below 0.20 mm was found in the bounded maximum-body subset.
* [Pair metrics](G20-pairs.json) preserve all monitored DDR clock, strobe and HDMI paths, including the via counts and skew. There is one fewer segment and 0.093 mm more total routed length. All 78 reference centerlines pass. [RF screen](rf.json) still finds a 0.00164 mm² ground interruption **under the edge** of RF_LINE near the TYPEC1_CC2 via on both boards, and metal in the antenna aperture. Resolve these separately. No RF or memory performance claim follows from the centerline test.

## Measured copper and bounded component sensitivity

[Two-terminal analysis](../../../../tools/radio_rails.py) uses 85 °C copper, a 20 µm barrel wall, 1 A normalization and other terminals open. Compare [F5](F5-resistance.json) and [G20](G20-resistance.json). The 12-net simultaneous case in [prototype metrics](prototype.json) separately models the [declared load](../v240/README.md), with 201.71 mW copper loss and 7.66/31.67 mV USB/HDMI margin directly at a 5.000 V input. Radio B7 and F7 still miss 3.2 V by 19.69/23.82 mV at the low divider corner. This case does not model PA transients or cable loss.

| Path | F5 mΩ | G20 mΩ |
|---|---:|---:|
| L3.2 to CW3.1 plus CW3.2 to A7 | 19.804 | 7.533 |
| L3.2 to M2 | 113.020 | 22.786 |
| E7 to M1 | 65.124 | 32.767 |
| B7 to CW2.1 | 48.042 | 23.602 |
| A6 to L3.1 | 13.269 | 13.788 |
| U2.18 to LP1.1 | 9.713 | 9.819 |

The first path leaves 12.47 mΩ against the 20 mΩ ripple condition before capacitor ESR and AC effects, up from 0.20 mΩ. Still verify the specified ESR and ESL at operating frequency and voltage, including the 5–240 mΩ window at CW6. The L3 DCR maximum of 0.20 Ω does not establish the entire 0.20 Ω ±25% interval.

The new MLCC gate binds part, pins, rail and return. Assumed retained bias fractions are rounded down from chart 3 for [CL05](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL05A475KP5NRNC_Char.pdf) and [CL10](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL10A475KP8NNNC_Char.pdf) at 1 kHz, 0.5 and 1 Vrms respectively. Multiply by the 90% tolerance factor, 85% for X5R, 95% for aging and 80% for low excitation (65% on CW2, guided by chart 5). Stress uses 90% for aging and ten percentage points less excitation retention. These are typical curves and explicit engineering assumptions. Vendor minimums under combined stress are unknown.

| Part | Bias V | DC retention | Required µF | Initial screen µF | Stress µF |
|---|---:|---:|---:|---:|---:|
| CW2 | 3.60 | 39.5% | 0.67 | 0.877 | 0.703 |
| CW3 | 1.45 | 74.5% | 2.00 | 2.036 | 1.688 |
| CW6 | 3.50 | 37.5% | 1.00 | 1.025 | 0.849 |

CW3 and CW6 are sensitive to combined losses. Figure 4 also shows a PA bypass, retained as CW8. Its parallel contribution brings CW6 plus CW8 to 5.7 µF nominal, up to 6.37 µF at zero bias. Check the 5.64 µF LDO limit for the aggregate load at startup. The 3.5 V full-load LDO condition is separate from the 3.2 V radio performance criterion. Confirm loading, drop and recovery before qualification.

## Rechecks

* Zero ERC, saved/refill DRC, warnings, opens and parity findings. [Copper](../../../../rea/evidence/ki248/copper.json) matches on 39 contours and 4,911 trace/via objects. Drill-edge crossings fell from 33 to 31. There are still 289 filled-land reviews.
* [Archive comparison](review-check.json) matches the independent export after date normalization, with [17 layers and three drills](package.json), [hashes](export-sha256.json), 73 codes and 204 top placements. [Pin comparison](pins.csv) has 51 aligned, 152 for review and one missing. [Stock](stock.csv) at 00:55 UTC on 19 December 2026 covered five sets including 11 available antennas and 32 radios at LCSC. Listed parts total $254.85, down $0.41 for five before overage, PCB, assembly, tax or shipping. No supplier quote or reservation.
* [JLCDFM](factory-G20.json) and [PCB detail rows](pcb-rows-G20.json) show pad-spacing dangers 43 → 42 and via-to-pad 3 → 2. Negative soldermask expansion warnings 46 → 47. Still 18 collision, 35 edge, 28 trace-spacing, 430 width, six mask-bridge and 50/53 silk-to-pad/hole dangers. The generic viewer caps some lists and labels all three drills plated. CAM and assembly confirmation remain open.
* 19 Tau tests pass. [Prototype](prototype.json) and [production](critical.json) still fail with 210 and 249 errors, including 59 and 66 missing reviews. Next clear the RF reference gap and sharp corner, re-evaluate +3V3 accuracy and local bypass, and continue the manufacturer checks and factory findings.
