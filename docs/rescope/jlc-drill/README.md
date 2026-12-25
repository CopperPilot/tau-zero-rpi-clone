# JLC 6-layer drill and via limits (survey, 24 Dec 2026)

**Question (R1.05):** will JLCPCB's standard 6-layer process take the board's 0.15 mm via drills in the BGA fields, or
do we have to move to 0.20 mm?

**Answer:** yes, 0.15 mm is within JLC's published 6-layer capability. It is a priced option, not a rejection:
0.15 mm drills cost more (the exact amount only shows in the quote form). Moving to 0.20 mm is not possible under
the 0.65 mm-pitch H616 and DRAM fields, because a 0.20 mm drill needs a pad of at least about 0.40 mm (see
"Fan-out geometry" below). So we keep 0.15 mm and accept the surcharge. The final online quote for 5 boards will show
the price.

## Board inventory (cbfc9b15)

| via (pad / drill, mm) | count | where |
|---|---|---|
| 0.30 / 0.15 | 331 | BGA dog-bones (U1, UD1, UW1) |
| 0.35 / 0.15 | 106 | fan-out and HDMI |
| 0.40 / 0.20 | 90 | general signal |
| 0.45 / 0.25 | 173 | power and GND stitching |

That makes 437 vias with a 0.15 mm drill. All of them are through vias (no blind, buried or HDI vias).

## What JLC publishes

These figures come from jlcpcb.com/capabilities/pcb-capabilities and jlcpcb.com/6-layer-pcb (read 24 Dec 2026), and
from JLC's BGA design guide (updated 9 Sep 2026).

| item | JLC figure | this board | status |
|---|---|---|---|
| minimum via, 6 layers and up | 0.15 mm drill / 0.25 mm pad | 0.15 / 0.30 | OK (surcharge tier) |
| drill surcharge | 0.10 / 0.15 mm holes cost more; 0.20 / 0.25 mm holes cost more when the via is under 0.45 mm | 437 × 0.15 mm, 90 × 0.40/0.20 | surcharge expected |
| via hole to via hole | 0.20 mm | DRC enforced | OK |
| via hole to track | 0.20 mm | 0.20 mm hole clearance in the rules | OK |
| inner-layer hole to copper | 0.20 mm | same rule | OK |
| trace / space, 1 oz outer | 0.09 / 0.09 mm (3 mil accepted in BGA fan-out) | 0.10 / 0.10 mm minimum | OK |
| BGA pad minimum | 0.25 mm | 0.256 mm | OK |
| via copper to BGA pad | ≥ 0.10 mm | DRC enforced | OK |
| via-in-pad (resin filled, capped) | free on 6 to 20 layers; guide recommends a pad ≥ 0.35 mm | not used (dog-bones) | not needed |
| aspect ratio | not stated for 1.6 mm / 0.15 mm (10.7 : 1) | 10.7 : 1 | **unconfirmed** |
| annular ring | 0.15 mm for PTH in general; the 0.15/0.25 via spec implies 0.05 mm | 0.075 mm on 0.30/0.15 | OK under the via spec, **confirm** |

## Fan-out geometry: why 0.20 mm does not fit

At 0.65 mm pitch the diagonal between four balls is 0.919 mm. The ball pads are 0.256 mm and need 0.10 mm of copper
clearance to the via. That leaves room for a via pad of at most 0.919 − 0.256 − 2 × 0.10 ≈ 0.46 mm, which looks
enough for a 0.40/0.20 via. The dog-bone neck and the escape track also have to pass between the vias, though, and with
0.40 mm pads the gap left between neighbouring vias is 0.65 − 0.40 = 0.25 mm: one 0.10 mm track with 0.075 mm space on
each side. That is below JLC's 0.09/0.09 mm. The routed DDR byte lanes and the HDMI escape need that channel, so the
field has to stay on 0.30/0.15.

## Open with JLC (to be answered when an order is prepared; no message sent)

1. Does 0.15 mm drill / 0.30 mm pad through a 1.6 mm 6-layer stack (10.7 : 1) pass, or must the board be thinner
   (a 1.2 mm stack is 8 : 1)?
2. Is the 0.075 mm annular ring on the 0.30/0.15 vias accepted, as the 0.15/0.25 published via implies?
3. The exact surcharge for 437 × 0.15 mm holes. The final online quote (no order) will show it.

The quote form shows items 1 and 3 when the drill option is selected. JLCDFM flags item 2 if it is a problem. Neither
needs a message to JLC before the quote run.

## 26 Dec: JLC's quote page on board 84fc3205 (quote only, nothing saved or ordered)

Uploading the 84fc3205 Gerbers detects a 6-layer, 30 × 65 mm board. The quote page offers
**Min via hole size/diameter = 0.15mm/(0.25/0.3mm)** as an enabled option. Only 0.1mm/(0.2/0.25mm) is disabled.
That is exactly the board's 0.30 / 0.15 mm via (0.075 mm ring). With it selected, alongside JLC06161H-3313,
Epoxy Filled & Capped and 1.6 mm ([screenshot](quote-0p15-via-84fc3205.png), [options and price](quote-84fc3205.json)):

| Line | 5 boards |
|---|---|
| Special offer | $32.00 |
| Material FR4 TG155 (forced by the via option) | $3.36 |
| Min via hole size/diameter 0.15/(0.25/0.3) | $33.57 |
| 4-Wire Kelvin Test (forced by the via option) | $16.67 |
| Deburring | $0.10 |
| **Calculated price, 7–8 days** | **$85.70** (shipping estimate $9.50) |

JLC's note on the option: "High-precision PCBs with 0.15mm/(0.25/0.3mm) Via are much more difficult to produce.
To ensure the board quality, '4-Wire Kelvin Test' and 'FR4 Tg155' options are automatically selected." The 3313
stack is 1.538 mm actual (±10%), not 1.6 mm. JLC asks for an acknowledgement; this is the stack the impedance
numbers use.

JLCDFM "Annular ring" ([details](jlcdfm-annular-84fc3205.json); 486 results, 50 shown per layer, thresholds
0.10 / 0.15 mm, with the note "the software may misidentify vias as through-holes, so via violations can be
ignored"):

- Inner layers: all 0.07 mm on 0.15 mm drills. That is the 0.30 / 0.15 via JLC sells above, so it is within JLC limits.
- Outer layers: 0.01–0.05 mm on vias drilled into small SMD pads (via-in-pad under Epoxy Filled & Capped).
  Board-side count: 172 via holes touch SMD pads, all on their own net. 6 break out of the pad edge, 84 sit
  0–0.10 mm from it, 67 are ≥ 0.10 mm in. These are the candidates for a centring or off-pad pass.

R1.05 is settled by the vendor's own option, so no JLC message is needed. Production-file confirmation
("Confirm Production file = Yes") is an order-time choice for the owner.
