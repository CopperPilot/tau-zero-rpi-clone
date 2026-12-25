# PI3 to pin 40 on the six-layer board

**Keep the fabrication hold.** KiCad 10.0.4 verified [35 opens](checks.json)
on c0a20d3f, down from 36 on [0b636ee5](../pwm-v358/README.md). Saved and
refilled checks agree. ERC, parity, all other DRC errors and warnings
are zero. [PI3](scope.json) changed from two groups to one with no
splits among 1,064 assigned pads. The whole board still fails DRC.

![Fixed placement, rejected CPU slot and short supply bridge](pi3.svg)

## Why this route

- A direct [22.423 mm trial](signals_rejected.json) lengthened UART0
  from 51.164 to 52.828 mm, beyond the 52 mm screen. Its cut through
  In4 raised the modeled CPU drop by 1.306 mV at 1 A. Discarded.
- R19 rotated 90° and moved 0.46746 mm on the back. Two existing-size
  through vias take 3.3 V across In2. PI3 uses a third via to reach
  B.Cu. The [24.297 mm path](signals_after.json) includes the header
  barrel to the front face. UART0 stayed at 51.164 mm. U1.D3 to R19.2
  grew 0.011 mm to 2.602 mm. [All 119 contacts and 85 length guards](controls_after.json)
  passed. [Copper and placement changes](copper.json) are confined to
  PI3, the two supply nets and R19.
- [REA v360](https://github.com/CopperPilot/rea-hardware/pull/225)
  checked all 204 footprints. On the first bridge the [placement lock](first-locked.json)
  and [0.46 mm limit](first-limit-046.json) caught the move. The
  [0.50 mm allowance](first-limit-050.json) passed. Use `route-scope`
  with `--move-ref R19 --max-move-mm .5` and the nets and layers in the
  final scope report.

## What JLCDFM changed

![Bridge and revised clearance to U1](margins.svg)

CopperPilot matched three [15-file DFM archives](factory.json). All
33 checks completed for each board. The first bridge raised the displayed
total from 616 dangers and 858 warnings to 620 and 860. A 31 µm offset
of PI3 and a width change from 0.174 to 0.166 mm on the short top feed
brought that to **616 dangers and 865 warnings**. The front layer in
the [unnamed row at index 11](margins.json) went from 46 to 50 to 46
dangers among 50 shown. This is consistent with the four measured gaps.
The viewer caps the list and gives no one-to-one confirmation.

Compared with 0b636ee5, pad spacing adds four warnings and mask opening
over trace adds three. [All 60 visible trace spacing dangers](spacing.json)
match within 25 µm. [Selected details](factory-details.json) are samples.
[Three ambiguous rows](modal-after.json) prevent a complete machine
interpretation. Local checks still flag [792 narrow traces and 79
different-net gaps](route-gaps.json) below 0.10 mm. No pad or segment
to fill gap fell below 0.10 mm. The 70 pairs below 0.12 mm are unchanged
in count. A [second refill](repeat.json) reproduced both screens.

## Electrical and assembly limits

- The 45 µm copper mesh at 85 °C predicts an added [0.155 mV CPU drop](refined_cpu.json)
  at 1 A and [0.254 mV on the 3.3 V feed](refined_3v3.json) with 100 mA
  on VCC_PG. The [system rail](refined_sys.json) was unchanged. Both
  mesh pitches pass the 0.5 mV per-change screen. [Across two changes](cumulative.json)
  the worst CPU increment is **0.624 mV** against d5329c26. Retain that
  longer comparison when testing the next supply fix. These forward-path
  estimates exclude return, transient and regulator effects.
- The [PI3 trace estimate](geometry_after.json) is 60.37 Ω. Its 12.114 mm
  on the back has no directly projected ground on In4. Restrict fast
  edges until the return and loading have been verified. No new
  [reference loss](reference_after.json) on 52 locked DDR nets over 93
  plane comparisons. [75 DDR errors](ddr_after.json), [USB2 geometry and
  USB3 opens](usb_after.json), decoupling and full SI checks remain.
- [681 through vias](bore335_after.json) on the existing span, no partial
  bore contacts. [25 assembly pairs](local.json) remain for review.
  There was no change to the outline, connector placement, six-layer
  process or [BOM](bom_changes.json). Only R19 changed in the CPL.
  [Packaging](package.json) checked 50 front and 149 back placements.
  All 40 project tests passed on a fresh archive of ac9b438. Replot
  matched the 15 machine files after date normalization, BOM and CPL.
  The committed manufacturing folder stays separate. No price change
  assumed and no quote obtained.

Next, route HDMI SCL around TYPEC2 while keeping hot-plug connected.
Watch the CS and BA0 return paths and the nearby USB power control.
