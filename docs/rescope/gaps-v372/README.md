# Clear nominal drill gaps and three DQ14 spacing sites

**Engineering checkpoint 852423ab, fabrication hold.** The six-layer board
still has 30 opens. This pass leaves parts and placement unchanged and keeps
the through-only drill set. The [edit audit](scope.json) and
[copper inventory](copper.json) compare against [db6506eb](../pi-v371/README.md).

![DQ14 fold and nominal drill clearance](drill.svg)

## Geometry and electrical checks

- [Before](drill-gap-before.json) and [after](drill-gap.json), 17 straight
  trace edges below 0.200 mm from an unrelated nominal drill fell to zero.
  KiCad had passed the old geometry. Explicit edge measurements catch
  smaller deficits. [The sensitivity check](sensitivity-drill.json) still
  finds 164 pairs below 0.201 mm. Three moved from 0.20003 to 0.20000 mm.
  The 0.200 mm screen is nominal and carries no registration allowance.
- The trial revised 76 segments, two via centers and one In4 DRAM supply
  outline. The two center moves changed each coordinate by 0.00003 mm.
  The board retains 689 through vias. [Land checks](bore335_after.json)
  find no partial bore contacts. Via filling, process limits and
  positional tolerances still require confirmation.
- The 0.204 mm pitch trial kept wider pad clearances while eliminating
  three narrow DQ14 folds. [Parallel gaps](parallel.json) below 0.102 mm
  fell from 137 to 134, with 32.2925 to 29.7350 mm of paired run.
  Eleven trace-to-annulus gaps below 0.100 mm cleared. Two other tight
  DQ14 pairs remain. [REA v372](https://github.com/CopperPilot/rea-hardware/pull/237)
  checked the projected return copper across 52 nets and 94 layer pairs.
  [Comparison](projection.json) found no new uncovered intervals.
- [DDR before](ddr_before.json) and [after](ddr_after.json) show summed
  uncovered length falling from 37.6410 to 37.4302 mm. BA1 on the back
  improved from 0.78450 to 0.57371 mm. The longest gap stays at 0.551 mm.
  DQ14 gained 0.0098 mm. Total single-ended length outside the model's
  impedance band increased from 680.9184 to 680.9295 mm over the same 42
  affected nets. DDR still has 74 errors. [High-speed](high_speed_findings_after.json),
  [route quality](route_quality_findings_after.json) and decoupling still
  have 12, 32 and 30 findings respectively. These are board screens.
- The [DRAM sensitivity](dram-power.json) assumes 1 A divided equally
  among 23 loads, 85 °C copper and 20 µm barrel walls. At 0.045 mm mesh,
  worst drop from LP3.2 to UD1.F1 fell from 20.648 to 20.569 mV.
  The [CPU](refined_cpu.json), [system](refined_sys.json),
  [1.8 V](refined_1v8.json) and [3.3 V](refined_3v3.json) load checks
  stayed inside the per-load change and cumulative limits. These are
  steady-state assumed loads. Startup, transient and thermal limits remain open.

## Factory comparison

![The ground trace at T17 on all three revisions](return.svg)

CopperPilot collected [three JLCDFM reports](factory.json). Each
upload matched all 15 machine files of its respective engineering export
byte for byte. The viewer analyzed all 33 rows.

| Board | Dangers | Warnings | Spacing row 4 | Spacing row 5 |
| --- | ---: | ---: | ---: | ---: |
| db6506eb | 597 | 882 | 60 | 42 |
| eef33e34 | 595 | 884 | 61 | 39 |
| 852423ab | 594 | 885 | 60 | 39 |

The intermediate board cleared the three DQ14 sites but narrowed the
A14 clearance to 0.10151 mm. The viewer added a [danger at 146.93,
100.65 mm](trial-spacing.json). Centering the T17 ground escape widened
the A14 side to 0.10325 mm and reduced the A2 side from 0.10499 to
0.10325 mm. The [0.102 mm local screen](return-clearance.json) clears
three segment combinations and the [supplier site](return-site.json)
disappears. The local threshold is a regression guard. The viewer rounds
values and does not establish the exact factory cutoff.

All 60 [first-row danger locations](spacing.json) still match the
starting board. The [second row](spacing-secondary.json) lost only
the three DQ14 sites. Matching requires identical layer, displayed
value and object types within 0.025 mm. The total number of warnings
rose by three. [Modal coverage](modal-after.json) remains incomplete
where the viewer caps detail. Zero unexamined rows does not imply
zero issues. No supplier release, quote or order.

## Reproduction and remaining work

[Saved and refill checks](checks.json) have zero ERC, parity, KiCad
warnings or other DRC errors. [All 103 explicit paths and 138 pad
checks](controls_after.json) pass. All 45 six-layer tests passed in a
clean checkout. [Package](package.json) regeneration matched the BOM,
CPL and 15 timestamp-normalized machine files. [Compared with the
previous board](normalized-archives.json), both silk plots change at
the two moved via coordinates, along with the six copper layers and
plated drill file. The outline, masks, paste and NPTH are unchanged.
Factory reports identify the boards by the first eight characters
of the PCB MD5 and record full SHA-256 hashes. The published package
remains separate.

Next, close the status LED escape without crossing the TF1 rule
areas, protect 3.3 V and CPU drops, and retain the nominal drill
floor. The [pre-fab checklist](../CHECKLIST.md) remains open.
