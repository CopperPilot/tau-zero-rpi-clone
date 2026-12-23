# PI0 and PI16 to the header · db6506eb

**Engineering draft, 30 opens.** The original PI15 dogleg blocked two
rear escapes. Merely moving the card resistor did not connect either
header pin. Taking PI15 more directly to pin 31 opens two paths across
the rear. A 0.0206 mm move of the I²C2 SDA via to the left clears
the common neck. U1, the header, the card and RS4 stay fixed.

![Rear copper before and after, with the inner PI0 segment dashed](pi.svg)

### Results

| Path to the front header face | [Before, mm](paths_before.json) | [After, mm](paths_after.json) | Transitions after | Regression limit, mm |
|---|---:|---:|---:|---:|
| PI0, U1.H6 to 29 | Open | 20.017 | 3 | 20.5 |
| PI16, U1.K6 to 37 | Open | 25.868 | 2 | 26.5 |
| PI15, U1.L4 to 31 | 19.349 | 16.230 | 2 | 16.5 |
| I²C2 SDA, U1.L5 to 27 | 15.206 | 15.223 | 2 | 16 |

[Six final trials](trials.json) all closed these pins. Three failed the
clearance check. The selected path is shortest on both newly joined
nets among the other three. [Allowed changes](scope.json) limit
rip-up to PI15 and SDA and retain 0.13 mm SDA copper. No previous pad
group split. PI0, PI16 and PI15 change layers at the plated header.
The path lengths include those vertical spans.

* [Saved and freshly filled](checks.json) both have 30 opens, down
  from 32, and zero other errors, warnings, ERC or parity findings.
  [103 path limits and 138 contact checks](controls_after.json)
  pass. Fresh export matched 15 time-normalized manufacturing
  files, BOM and placements. All 43 six-layer tests passed.
* Three more through vias bring the count to 689. No array bore
  intersects a land. [142 contained land contacts](bore335_after.json)
  remain, with no partial bore contacts. [80 distinct bores](drill.json)
  need tolerance review in the 0.075 mm displacement scenario. This
  sensitivity does not establish the supplier's actual registration.
* [DDR support](projection.json) has no additional gap in 94 checks.
  DDR, high-speed, route quality and decoupling findings persist.
  At a modeled 1 A, [CPU rail drop](refined_cpu.json) increases
  by at most 0.3884 mV at the finer mesh. The cumulative comparison
  stays within 0.5 mV per load. The system, 3.3 V and 1.8 V comparisons
  show no change. These steady loads do not qualify transient response.
* [17 nominal drill gaps](drill-gap.json) remain below 0.200 mm.
  The [0.201 mm sensitivity screen](sensitivity-drill.json) rises
  from 157 to 164. The next trial addresses the 17 deficits without
  relaxing the 0.200 mm rule.

### Factory comparison

CopperPilot recovered the original JLCDFM upload after a stalled
status request. [All 33 checks](factory.json) completed on db6506eb.
Dangers went from 595 to 597 and warnings from 883 to 882. The
[unnamed routing check](modal-after.json) at index 11 gained two
rear dangers and lost two warnings. The viewer caps each layer at 50
items. The first trace spacing row gained one warning and kept its
[60 danger locations](spacing.json). The second retained
[42 danger locations](spacing-secondary.json). Tolerance for matching
coordinates was 0.025 mm. Reconcile both new dangers. No supplier
acceptance, cost change or fabrication authorization is inferred.
