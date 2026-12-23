# Fitted memory and Wi-Fi review

**Engineering checkpoint 7db88c03. Fabrication hold.** The first [manufacturer audit](oldpins.json) of
4756bbf7 found ten symbol issues despite clean ERC and parity. The [same audit](newpins.json)
now matches all 96 memory balls and 47 module contacts. The [placement definitions](../../../rea/parts-6l.json)
are transcribed independently of the schematic generators.

![Actual front copper with original lands, revised lands and rerouted wake via](wake.svg)

## Part-specific changes

* [Samsung K4B4G1646E Rev 1.1 pp 4, 6–8](https://datasheet.lcsc.com/datasheet/pdf/93e08929cb6df02951a3e8ade9d17a70.pdf#page=6)
  lists the BYMA order code. D3 and E7 are data mask inputs. M7 has no internal electrical connection.
  The fitted symbol now identifies it as NC with a passive pad on DDR_A15 so the existing trace can
  remain reserved. A larger alternate needs independent qualification. The 0.8 mm ball grid and polarity
  agree with the top view. The 0.35 mm land and 1:1 mask and stencil are engineering choices.
* [AMPAK AP6212 v2.3 §8 and §9](https://atta.szlcsc.com/upload/public/pdf/source/20211112/AA78F03D5C0D0696D3667FAF5868FDF6.pdf#page=13)
  assigns FM_RX, GPIO4 through GPIO1 and TP1/TP2 to pins 4, 37–40, 45 and 46. Restored their functions
  and directions. All seven have explicit no-connect marks. Pin 47 remains isolated. SDIO_Dn abbreviates
  SDIO_DATA_n. Pin 21 drives the buck inductor and 23 is on its filtered side.
* The project-local AP6212 footprint follows §9.2. The 44 perimeter lands changed from 1.50 × 0.60 to
  1.125 × 0.50 mm at 0.90 mm pitch. The three 0.60 mm interior contacts moved 0.01 mm onto the drawing.
  No edits to the supplier library. No package centre or orientation changes. Nominal module-to-PMIC
  **body and land envelope** clearance increased from 0.2175 to 0.6075 mm. It remains below 1 mm.
  The automated [name-based spacing check](local.json) lost UW1 with the new library name. The two
  part audits explicitly restore its 12 × 12 mm outline and the prior QFN comparison class. On identical
  coverage (177 packages), close pairs fell from 31 to 30. CP8 to UW1 cleared the screen. Another 21
  packages are unclassified. This is a recommendation screen, subject to body tolerances.
* With the original via, new UW1.7 clearance was 0.0886 mm to copper and 0.1886 mm to drill. A move to
  (129.425, 103.045) mm shorted EPHY_TXP. Moving the same 0.40/0.20 mm via to (129.21, 102.83) mm
  kept its inner 45° path and the Ethernet pair intact. No vias added. The hole now clears by 0.3197 mm.
  The replacement was accepted only after KiCad verification.

## Verification and limits

[KiCad 10.0.4](checks.json) still reports 105 opens and 59 dangling vias. ERC, parity and saved and
freshly refilled DRC errors are zero. [Physical comparison](islands.json) found exactly seven renamed
isolated singleton nets, no splits or joins and the same 410 groups on all 1,062 assigned pads.
The earlier shared 427-pin screen reran. With the two new drawing checks the geometry register now
covers 126 of 198 placements, including project choices. No claim of factory orientation approval.

Both radio supplies and oscillator enable reach L2.2. The divided clock reaches UW1.24, with both pull-down
returns present. WL_REG_ON from U1.A2 to UW1.12 and BT_WAKE_AP to U1.B8 are open. U1.D7 still lacks
3.3 V. [AMPAK §10 and §11](https://atta.szlcsc.com/upload/public/pdf/source/20211112/AA78F03D5C0D0696D3667FAF5868FDF6.pdf#page=17)
specifies ±30 ppm and shows approximately two sleep-clock cycles before enable. The
[SCTF oscillator](https://datasheet.lcsc.com/datasheet/pdf/dd97b9e0e6b66bfd6e90e984cff4896a.pdf)
full range sum of 10 ppm initial, 30 ppm drift and 3 ppm aging exceeds that by 13 ppm.
This does not predict the drift at 45 °C ambient. Check delay, jitter and a better source.

[USB0](pair.json) and [DQS0](dqs.json) skew remain 4.386 and 0.222 mm. [Reference samples](planes.json)
and [78 DDR and 36 decoupling findings](evidence.json) did not change. These are incomplete channels and
engineering screens. [Local checks](local.json) still flag four near-edge parts, TYPEC1 and 66 parts near through holes.

## Factory and cost

The [scratch package](package.json) matched 13 independently plotted Gerbers and both drills. The original
supplier rotation screen stopped on the 0.20275 mm centre difference. REA v310 verified the full manufacturer
pattern, three common interior anchors and every supplier centre inside its corresponding land. The CPL is
byte-identical, including UW1 at 270° and UD1 at 180°. The original direct supplier discrepancy remains
visible. The [fresh CopperPilot JLCDFM report](factory.json) matched this upload at six layers and 65 × 30 mm.
Across 34 checks dangers fell from 817 to 802 while warnings increased from 848 to 860.
One pad-spacing and three through-hole-to-SMD dangers shifted into warnings. An unnamed row changed from
95/94 to 84/105. Two via-in-pad warnings and one missing plated hole warning disappeared. Keep the unnamed
check unresolved. [All 76 listed silk distances](silk.csv) have coordinates. The [viewer limit](silk-coverage.json)
may hide more because the front list hit 50.

[Live API captures](availability.csv) for the 70 BOM lines price five fitted boards at $215.58 in components
only, using quantity tiers for 990 placements. No spares, minimum buys, setup, board cost, assembly, shipping
or tax. No confirmed quote. [The gate](stock.json) requires both inventories. All 70 lines had sufficient
JLC assembly stock at capture. LCSC retail was short C59461 (0/20) and C17531353 (2/5).
Recheck before release, including attrition and assembly eligibility. No purchases or published package edits.

### Reproduce

From a clean six-layer checkout with REA v310, run the following commands.

| Command | Exit | Evidence |
|---|---:|---|
| `python tools/rescope/parts.py --root /path/to/4756bbf7-checkout` | 1 | [Before](oldpins.json) |
| `python tools/rescope/parts.py` | 0 | [After](newpins.json) |
| `python tools/rescope/checkpoint.py` | 1 | [Open release gate](checks.json) |
| `python -m pytest -q tools/test_{fitted_parts_6l,lands_6l,checkpoint_6l}.py` | 0 | Five passed |
| `python -m pytest -q tools` | 1 | 17 passed, [12 outstanding](evidence.json) |
| `python tools/rescope/availability.py /path/to/scratch-bom.csv` | varies | Live refresh of the [snapshot](availability.csv) |

The full REA suite passed 804 tests with seven skipped. Build and replot only on a scratch copy.
