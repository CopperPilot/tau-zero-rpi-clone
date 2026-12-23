# Via lands and power paths · 39b877fd

**Fabrication remains on hold.** Relative to [140c0dc9](../socket-v336/README.md)
the saved and refilled boards have [the same 64 opens](checks.json). Both
have zero other DRC errors, warnings or parity issues and ERC is clean.
All 1,064 assigned pads remain in the same 369 connected groups.

![R39 and R49 copper and holes](via.svg)

## Nominal copper

[REA #202](https://github.com/CopperPilot/rea-hardware/pull/202) checks
all pairs of through-via lands using the portal's 0.10 and 0.15 mm
pad-spacing bands. It preserves the signed gap between nominal flashes
and between bores. Unlike the capped viewer examples, this counts a pair
once on the board. Traces, pours and layer selection change what the
viewer sees. These gaps are diagnostic.

| Screen | [Prior](bore335_before.json) | [Revised](bore335_after.json) |
|---|---:|---:|
| Through vias | 657 | 649 |
| Below 0.10 mm | 12, all same net | 0 |
| 0.10 to under 0.15 mm | 25 | 23 |
| Partial drill contacts | 31 | 0 |
| Drill completely within SMD land | 124 | 136 |
| Annulus intersects but bore outside | 22 | 34 |

Two pairs were tangent at R39 and Q5. Keep one supply via on each.
Other changes include CD3 and CD7, HDMI return access, a dedicated VREF
landing shared with CP12 on the opposite face, and the flash geometry
at R49. The smallest remaining nominal gap between via lands is 0.1074 mm
between I2C2_SDA_PI10 and SDC0_D3. All holes span the full six layers.
The four diameter/drill combinations remain 0.30/0.15, 0.35/0.15,
0.40/0.20 and 0.45/0.25 mm. The 0.30/0.15 population grows from 242 to
250. The 0.45/0.25 population drops from 193 to 177. No new process was
specified. Check filled and capped construction, tolerances and assembly.
Ten contained contacts have less than 0.02 mm nominal inset, up from
seven. This includes R49.1, CP3.2 and UW1.3. RP4.1 is internally tangent.

[Edits](copper.json) replace 25.356 mm, 41 segments and 36 vias with
26.659 mm, 65 segments and 28 vias. CP12, CP3 and R49 move by at most
0.153 mm without rotating or changing sides. Body screening remains at
26 flags on 182 classified parts. The [socket exclusions](socket_after.json)
pass and no existing [control path](controls_after.json) is broken.
DDR stays at 78 findings including 75 errors, longest projected gap
0.551 mm. [USB](compare_after.json) still fails on ports 2 and 3.
No claim of completed nets or electrical qualification.

## Controlled power comparison

[83 small trials](trials.json) split the changes into four groups.
The first removes redundant vias, the second places bores away from
land edges, the third tests the CPU/SYS plane bottlenecks and the last
isolates C43 and U61. Each group starts at the recorded common base.
43 trials held 64 opens with no other reported DRC issue on refill.
Rejected variants hit U2, the antenna feed, the enable line and LP3.

At 1 A on CPU, va17 produced 27.962 mV. Moving the PMIC return vias
alone barely changed this. In the final group restoring C43 (vc1)
gave 27.958 mV and restoring U61.4 (vc2) gave 27.032 mV but each
restored one crossing. vc6 uses existing 0.30/0.15 mm vias at both
sites and keeps the grounds local. The CD3 choice saves one barrel
at a cost of 0.016 mV under this assumed DRAM load.

| Peak forward drop, mV | Prior | Revised |
|---|---:|---:|
| CPU, 1 A shared by U1 supply pins | 26.994 | 26.748 |
| SYS, 1 A shared by U1 supply pins | 21.700 | 21.596 |
| 3.3 V, 100 mA at U7 and 200 mA each at UW1.9 and UW1.22 | 36.930 | 36.826 |
| 1.8 V, 20 mA at each of 11 pins | 22.114 | 22.114 |
| 1.35 V, 1 A shared across 18 UD1 and five U1 pins | 18.576 | 18.592 |
| I/O, 20 mA at five U1 pins and 2 mA each at R39, RH14, Q5 | 12.408 | 12.408 |

[Prior](rails_before.json) and [revised](rails_after.json) results plus
the new [DRAM and I/O cases before](vdc_before.json) and [after](vdc_after.json)
use 85 °C copper, 20 µm barrel wall and 0.045 mm mesh with a 0.09 mm
comparison. Reproduce with `python tools/rescope/rail_study.py`.
These are independent sensitivity loads. Values smaller than the mesh
variation are not evidence of a physical gain. RP7.1 and RS9.1 remain
isolated from U2.12. The calculation excludes return, transient, source
and thermal behavior. 32 decoupling findings remain.

## Authenticated JLCDFM and package

[33 completed rows](factory.json) for the same 13 Gerbers and two drill
files used in the clean verification. The upload display stopped at 96%.
Reopened the original parsed file and refreshed the viewer to recover
the results. No second upload or order. The [CopperPilot detail export](details.json)
has six front and one rear pad-spacing danger. No inner-layer pad-spacing
dangers remain. Per-layer examples can be capped at 50. A displayed
0.10 mm width includes 0.0975 mm apertures after rounding. Inspect
actual dimensions and job-specific thresholds before acting.

| Portal row | Danger change | Warning change |
|---|---:|---:|
| Via placed within a pad | 0 | −2 |
| Unnamed, zero-based row 11 | 0 | −1 |
| Pad spacing | −39 | +8 |
| Via to pad | −1 | −1 |
| Solder mask opening exposing trace | 0 | −2 |
| Plated through-hole spacing | 0 | −6 |
| All 33 rows | 691 → 651 | 782 → 778 |

The [clean build](package.json) matched all 15 machine files after
timestamp normalization. Regenerated BOM and placements matched exactly.
All 37 six-layer regressions passed including the fresh refill. The
unchanged 69-line BOM covers 199 placements. [Replay](availability.csv)
of the 23 Dec stock capture leaves C59461 and C17531353 short at
LCSC retail. Five boards carry $216.84 in estimated fitted parts before
attrition, board costs, assembly, freight and tax. No supplier quote.
Keep these artifacts separate from manufacturing. Resolve the residual
viewer hits, SD and USB protection placement and other unrouted nets.
