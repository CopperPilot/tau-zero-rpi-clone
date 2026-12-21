# Routed closures, 0.10 mm track floor and JLCDFM thresholds · 983d1f36

**Fabrication hold.** Parent 7bf9007b. Opens **137 → 131**. Tracks under 0.10 mm **2,748 → 759**.
JLCDFM **891/878 → 900/881** (danger/warning).

![Copper F/In2/B before and after; red = new routed copper, blue = widened](route-v297.png)

## What changed

1. **Closures.** Six nets now connect: LRADC (J1.14 to ED17), EPHY_TXP/TXN/RXP (J1 to ED16),
   TYPEC1_CC1 (TYPEC1.A5 to ED3) and the H616 RESET group (U1.A16/RS1 to RS7/CS3). In all: 48 segments
   and 6 vias.
   - LRADC and EPHY came from REA v297: `rea-hw route --clearance 0.1 --nets ...`.
   - RESET and CC1 came from the earlier 0.09 mm route. At 0.10 mm, FreeRouting could not reach them.
   - The CC1 run past CS11 pad 1 moved 0.02 mm, so it no longer adds a gap under 0.105 mm.
   - The first route also drew 78 items on nets that were already connected, including both PMIC switch
     nodes. None of those were kept.
2. **Widening.** Raised 1,989 tracks to 0.10 mm: 1,598 from 0.0975, 314 from 0.09 and 77 from 0.093.
   - Reverted any widening that broke hole clearance, REA 2W/3W DDR spacing, or left a gap under 0.105 mm.
   - The 759 tracks still under 0.10 mm are DDR address/data/command and three SDC0_CMD.
   - [Widen map](widen-map.json) lists every change.

## Checks

From [verification.json](verification.json), KiCad 10 with refilled zones, saved:

- DRC: 0 errors, 85 warnings (parent 85), 131 opens, 0 parity issues. ERC 0.
- [Pad groups](pad-groups.json): 1,062 pads, 442 → 436 groups, six joins, 0 splits.
- REA DDR gate: 79 → 78, and every finding type is unchanged or lower. One more In2 differential pair
  meets impedance ([before](ddr-before.json), [after](ddr-after.json)).
- Gap probe (KiCad clearance at 0.1051 mm): 333 on the parent, 339 on this board. The six extra gaps are
  inside or next to the new EPHY pair.

## JLCDFM (CopperPilot MCP)

The upload was built with `rea-hw fab` on a scratch worktree, using the same plot settings as earlier runs.
All 34 checks completed ([factory.json](factory.json)): 900 danger and 881 warnings.

| Check | Parent (danger / warning) | This board (danger / warning) |
|---|---|---|
| Trace spacing | 73 / 42 | 73 / 48 |
| Trace spacing (second row) | 53 / 8 | 61 / 2 |
| Unlabeled routing row | 93 / 92 | 94 / 91 |
| Mask opening exposing trace | 3 / 58 | 3 / 62 |

Every other check is unchanged.

What the detail views show:

- **Trace width** is flagged as danger at **≤ 0.10 mm** and as a warning below 0.13 mm. The viewer lists at
  most 50 markers per layer, so the 153 shown is 50 + 50 + 50 + 3; the true count is 375. Widening to
  0.10 mm cannot clear this check. Only tracks of at least 0.13 mm would, and the 0.65 mm BGA fields can't
  route that.
- **Trace spacing** values are rounded to 0.01 mm. Any gap that displays as 0.10 mm is danger, so in
  practice the line is about 0.105 mm. Routing at `--clearance 0.1` still lands exactly on it; use 0.11.
- JLC's actual six-layer capability is 0.09/0.09 mm. Under JLCDFM's default thresholds, "DFM clean" is not
  reachable for this design. The remaining markers need a supplier disposition against that capability.
  For any count to move, the work has to raise spacing, not width.

Excluded uploads:

- A kicad-cli `--board-plot-params` export gave 925/1162. Its silk and mask layers differ from `rea-hw fab`.
- Intermediate boards bd8332af (903/881) and 695e25d8 (901/879).

## Before fab

- The EPHY pairs are routed as single-ended tracks, each under 7 mm (100BASE-TX).
- TYPEC1_CC1 detours along the top edge.

## Still open (131)

- Power pads off the In4 split: +3V3_VCC_IO ×15, +3V3 ×8.
- USB1 D± ×8 and USB1 VBUS ×3.
- HDMI TMDS ×4 pairs, plus HSDA, HSCL and HHPD.
- USB3 D±.
- BT UART RTS/CTS, PMU_SDA, FEL, VRA1 and others.
