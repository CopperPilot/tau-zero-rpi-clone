# DDR widening with spacing guard and DFM widening: board 4e700e7f (26 Dec, REA v399)

From b623370f (22 opens), the `widen` passes were:

1. `widen --nets 'DDR_*' --width 0.15,0.14,0.13,0.12 --below 0.15`. With v399, DDR tracks keep 3 new widths
   centre to centre to other nets.
2. `widen --width 0.13,0.12,0.11 --below 0.105` on every net. JLCDFM flags any track ≤ 0.10 mm, and the pass keeps
   ≥ 0.11 mm gaps.

| | b623370f | 4e700e7f |
|---|---|---|
| Opens (saved / refilled) | 22 / 22 | 22 / 22 |
| DRC errors / warnings | 0 / 0 | 0 / 0 |
| ERC errors / warnings | 0 / 0 | 0 / 0 |
| Parity | 0 | 0 |
| `board.ddr` errors | 74 | 73 |
| DDR spacing over relax / under 2w | 5 / 0 | 5 / 0 |
| DDR length in the 45–55 Ω band | 23.5 mm | 111.7 mm |
| `board.high_speed` errors | 12 | 11 |
| Track length ≤ 0.10 mm (JLCDFM trace-width danger) | 2492 mm (3798 segments) | **1096 mm (1925)** |
| Rail splits / refill stable | — | none / yes |

Without v399, the first pass put 39 DDR nets under 2w and `board.ddr` errors went to 116. That is why v399 exists.

## JLCDFM (CopperPilot jlcpcb-order skill, quote page only, no cart)

Same-day runs, 26 Dec. Summary counts: `danger / warning`.

| Check | cbfc9b15 | 4e700e7f |
|---|---|---|
| Total | 893 / 930 | 908 / 1068 |
| Annular ring | 300 / 0 | 300 / 0 |
| Trace width | 169 / 18 | 179 / 13 |
| Trace spacing | 96 / 83 | 103 / 74 |
| PTH to trace | 0 / 196 | 0 / 242 |
| Unnamed rows | 246 / 154 | 244 / 256 |

- **Annular ring.** This check is new on JLC's side: cbfc9b15 also gets 300 today, and it had none on 24 Dec. The
  board has 328 vias at 0.30 / 0.15 mm (0.075 mm ring). Whether JLC's 6L standard accepts a 0.075 mm ring is still
  unconfirmed; see the drill survey (tau #160).
- **Capped counts.** The summary numbers are samples, capped per layer. Trace width reports "1144 results, only
  showing the first 50". Summary totals can't measure progress; the board-side count above can.
- **New warnings.** Most new PTH-to-trace and unnamed-row warnings come from the widened copper next to the header
  pads. They are warnings, not dangers.

Raw summaries: `jlcdfm-*.json`. Fabrication hold.
