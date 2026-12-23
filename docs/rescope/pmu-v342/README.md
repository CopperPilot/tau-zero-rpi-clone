# PMIC data and clock · 44f3a44f

**Fabrication hold.** [KiCad 10.0.4](checks.json) gives 54 opens, down
from 57 on [bca604f4](../routes-v340/README.md). The saved board and
a new fill match, with 359 groups across 1,064 assigned pads. ERC,
parity, warnings and all other DRC violations are zero.

![PMIC bus and rear pull-up, with rejected and selected positions](pmu.svg)

## Decision

Routing order alone stalled at U2.5. Moving CEC onto In4.Cu removed
two vias and shortened the explicit U1.G17 to RH6.1 path from 22.703
to 20.579 mm. Independent escapes let data run on In2.Cu and clock
on B.Cu. To fit them, shift the audio trace, one USB power via, the
CP11 ground via and the local reset branch. Keep the USB connectors,
radio and both high-speed USB routes fixed. The clock now measures
11.814 mm pin to pin, previously 11.181 mm. Its pull-up leg grows to
4.471 mm against the unchanged 4.5 mm regression limit.

The first DRC-clean data pull-up position was just 0.598 mm from a
USB-C plated shield land. [Moving RP7 to the SoC escape](trials.json)
raised this to 2.682 mm and shortened U1.B18 to RP7.2 from 6.678 to
2.707 mm. Its supply end uses a new filled through via. The gap clears
the 2.03 mm screen but remains in the 3.05 mm review band. The complete
U1.B18 to U2.5 path measures 9.356 mm. Both bus nets, both pull-up
legs and both supplies are in the [60 contact checks](controls_after.json).
The 12, 10 and 7 mm new ceilings are local regression budgets. They
cannot establish rise time, pull-up strength or boot sequencing.

[The changed copper](scope.json) stays within eight named nets.
No pad group split. Data is complete and the I/O rail still lacks
RS9.1. The [before](geometry_before.json) and [after](geometry_after.json)
reports include segment lengths, estimated delays and projected reference
coverage. [The feed](aperture.json) retains 0.036 mm of ground margin.
DDR has [78 findings](ddr_after.json), decoupling has 32, USB2 fails
and USB3 is open. The [DC study](rails_after.json) is an assumed-load
copper model. Loaded operation and startup remain unverified.

## Factory evidence and limits

The first data route introduced two sub-0.10 mm gaps. Adjusting the
SoC escape and LINEOUTR removed both. [REA v342](route-gaps.json)
finds 840 narrow segments and 116 sub-limit pairs on both boards.
24 of the pairs are within 1 nm of the threshold. Nominal separations
use exact corner radii and retain the mathematical result below the
threshold. Older approximate counts are not directly comparable.

[The DFM-only archive](factory.json) matches the fresh 15 machine
files. All 33 JLCDFM rows completed. Dangers went from 668 to 667 and
warnings from 798 to 795. A new trace-spacing danger outweighs any
claim of a clean reroute. [CopperPilot details](factory-details.json)
locate a 0.10 mm front-layer hit near (134.85, 96.66) between clock
and data. 61 of 71 trace locations were returned. The inner layer
selector repeated a label and returned no locations for the other ten.
The mask screen grew by one warning. Inspect the rear clock segment
by CS11 and the USB power via by the shield. The individual new mask
site cannot be proved from prior aggregate counts. Open the clock
gap and repeat both checks.

There are 667 through vias in the same four sizes, [zero partial bore
contacts](bore335_after.json) and 138 distinct contained contacts.
The assembly screen still flags 27 body pairs. [The BOM](bom_changes.json)
is unchanged and only RP7 moved in the placement file. No layer, process
or price change is assumed. Stock evidence is a snapshot. No quote,
order or manufacturing release.

## Reproduction

- Run `python tools/rescope/checkpoint.py --root . --baseline OLD_PCB`
  and `python tools/rescope/control_paths.py` with KiCad and REA on
  the path. Inspect [checks](checks.json) and [control results](controls_after.json).
  The latter returned 0. Require zero total opens for release.
- `rea-hw route-gaps NEW_PCB --baseline OLD_PCB --width-mm .10 --gap-mm .10`
  returned 1 with 956 outstanding results. Use the fully qualified names
  in [scope](scope.json) with `rea-hw route-scope` and `--verify-pads`.
- At 5c153ab, `python -m pytest -q tools/test_*_6l.py` returned 0,
  38 passed. Clean regeneration matched all 15 machine files after
  timestamp normalization and both CSVs byte for byte. See
  [package](package.json) and [factory archive identity](factory.json).
