# Re-scope progress log

## 19 Dec 2026

Decisions (Aditya): option B, H616 + DDR3L x16, 512 MB–1 GB, bottom decoupling allowed, thickness our choice (1.6 mm).

| Step | Commit | Result |
|---|---|---|
| Bank HDI work | ee81f5e, tag `hdi-final` | v254 AD5 archived on `engineering/ports254` |
| DDR3L schematic | 2a7e7aa | K4B4G1646E-BYMA (C2940213); H616 DDR3 remap from Kononenko + Yuzuki boards; ERC 0 |
| 6-layer skeleton | 71a9829 | JLC06161H-3313 stack saved exactly; F / GND / sig / GND / PWR / B; net classes from a quasi-TEM solve |
| Radio swap | f7b80cd | CYW43438 WLBGA (0.4 mm, needs HDI) → AMPAK AP6212 module + AMPAK reference circuit; ERC 0 |
| Placement v2 | 3aacaf1 | UD1 beside U1 (rot 180), power-switch column right of UD1, AP6212 left with PMIC row above, 84 small parts on the bottom |
| Fan-out | ce1d056 | U1 175 + UD1 63 dog-bone vias, 0.3/0.15 mm through; parity 0 |
| DDR routing | 021794c… | CK, DQS0/1, both bytes (≤ 2 vias) routed; CA routed in passes, 3–9 nets open depending on order |
| CK cap | 340fa84 | CD16 2.2 pF across CK near U1 (H616 guide) |

Trace geometry on JLC06161H-3313 (rea quasitem): F.Cu 50 Ω at 0.155 mm, In2 50 Ω at 0.13 mm; 100 Ω pairs 0.10/0.15 (F.Cu 100.7 Ω, In2 94.8 Ω); 90 Ω pairs 0.10/0.10.

Open engineering problems:

1. **DDR command/address.** Half the CA balls are on UD1's far columns. A sequential router seals the U1 corner (V20/T20/U20). Capacity: about 28 exits on F.Cu + In2 + B.Cu for 27 CA/CK nets, so it needs a near-optimal assignment. A FreeRouting trial on a scratch copy is measuring whole-board routability.
2. **Top band conflict.** HDMI pairs need an F.Cu corridor over U1's top edge (y ≈ 96–97.3) to reach HDMI1. CA routes must stay off it.
3. **Length tuning.** Bytes span 7.5–22 mm, against REA v255's ±22 ps (≈ ±3.3 mm) DQ–DQS budget.

REA: v255 (`engineering/ddr3-255`, e79e520): board.ddr now checks DDR3 (Micron TN-41-13 budget, H616 guide geometry). On this board: 0 → 74 findings.
