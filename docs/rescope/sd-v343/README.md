# microSD protection and data escape · da7c93e6

**Fabrication hold.** [KiCad 10.0.4](checks.json) reports 52 opens,
down from 54 on [44f3a44f](../pmu-v342/README.md). Saved and refilled
copper agree on 357 connected pad groups. ERC, parity, warnings and all
other DRC violations are zero. The schematic, connectors, board outline
and six-layer through-via process are unchanged.

![Actual microSD data and H616 escape copper before and after](sd.svg)

## Work from the socket

The previous ED9 position forced long branches toward the HDMI end of
the board. D2 missed the shunt, and D1 never reached its receiver.
Moving ED9 on the rear from (174.38, 92.89) to (167.60, 107.85) mm and
rotating it to 90° brought the branches next to the card. Its two ground
lands share a centered filled through via reaching the two ground planes.
This move [still left 53 opens](intermediate-checks.json) including U1.J2.

| Card line | Old shunt path, mm | New shunt path, mm | New card to SoC, mm |
| --- | ---: | ---: | ---: |
| D0 | 32.136 | 4.580 | 46.370 |
| D1 | 29.923 | 6.073 | 26.465 |
| D2 | open | 7.978 | 45.769 |
| D3 | 20.859 | 5.849 | 25.884 |

[REA v343](https://github.com/CopperPilot/rea-hardware/pull/208)
measures the actual layer changes to each destination. D0 previously
changed layer three times before reaching its shunt. All four now take
one transition. The [original gate](protection_before.json) reports
12 findings, the [placement trial](protection_intermediate.json)
one missing load and [the completed connections](protection_after.json)
zero. The 8 mm path and 0.25 mm ground lead ceilings are engineering
regression budgets. D2 has just 0.022 mm to that path ceiling. The
20.486 mm spread to the SoC needs a separate SD timing check. This
screen establishes neither immunity nor a guaranteed card data rate.

## Escape and costs of the change

Two ground vias and the CPU feed via moved near U1. A shorter escape
on In2.Cu routes D1 between D3 and card detect. The [first complete
trial](trials.json) introduced two narrow segments. Widening data
and then the command line initially put the latter just under 0.10 mm
from DQS0. Shifting the command bend clears that pinch. The [final
scope](scope.json) includes the clock and data gap correction on the
PMIC bus and the TYPEC1 power via. It preserves all earlier pad groups.
The three removed sub-limit pairs are on D3 beside the I²C clock.
[Nominal screening](route-gaps.json) shows 840 → 801 segments below
0.10 mm and 116 → 113 pairs below 0.10 mm. It excludes poured copper.

[Physical changes](copper.json) remove 35.72 mm of net trace length and
three vias overall. The modelled 1 A CPU path at 85 °C grows from
27.011 to 27.087 mV. The closest qualifying ground contact to CP7
moves from 1.08 to 0.94 mm, still above the 0.70 mm review limit.
[32 decoupling findings](fixdec.json) and [78 DDR findings](ddr_after.json)
remain. DDR geometry and the 0.551 mm longest reference gap are
unchanged. [USB0 and USB1 pass](compare_after.json) in both orientations.
USB2 still fails skew and branch checks and USB3 is open. The [70 control
connections](controls_after.json) include 36 explicit path measurements.
Protection paths and contacts to the SoC include the traversed barrels.

## Factory and assembly

The [three DFM archives](factory.json) match their respective exports.
All 33 displayed checks completed on each board. Dangers/warnings went
from 667/795 to 665/791 and finally 667/786. The trace-spacing row fell
from 71 to 69 dangers. Unnamed row 11 rose from 105 to 107. The
[detail dialogs](factory-details.json) show only the first 50 sites on
each selected layer. The [coverage report](modal-limits.json) keeps
those rows unclassified. The selected In2.Cu layer in row 11 reports
820 results across severities with 50 displayed. Do not interpret the
delta as a count of unique defects or declare the other sites clear.
The mask-opening warnings fell by four, but the via-to-pad and
silkscreen width rows each gained a warning.

[REA v344](https://github.com/CopperPilot/rea-hardware/pull/209)
matched each dialog to a unique row by upload, section, blank label
and three severity totals. [Selecting the four layers](row11-limits.json)
returned 820, 121, 1584 and 1164 results respectively, with 50 visible
on each. The [visible danger sites](row11.json) for row 11 matched all
105 from 1a1f6b42 within 0.025 mm by layer, value and object sizes.
The two new sites are on In2.Cu at (145.43, 109.20) and
(155.85, 108.37) mm in board coordinates. Their closest geometry is
the widened SDC0_CMD track by the DDR_DQ6 and DDR_DM1 vias. The
calculated edge gaps are 0.100028 and 0.10091 mm. Both read 0.1 mm
in the viewer. These meet the nominal local 0.10 mm screen with
almost no margin. Keep both open for improvement and retain the
factory classification without assigning a name to the row.

The [body review](local.json) flags 26 pairs across 182 checked bodies,
down from 27. The [664 through vias](bore335_after.json) have no partial
land bore intersections. 140 distinct faces contain a bore and four
additional labels share bores. Confirm fill, plating and DFM disposition.
Only ED9 moves in the CPL. The [69 BOM lines](bom_changes.json) and 199
placements retain 52 front and 147 rear parts. [Stock](stock.json)
is a dated snapshot with two LCSC shortfalls. No process or part cost
change is assumed. No supplier quote, purchase or release.

## Reproduce

Use KiCad 10.0.4 and REA v343 or later on the six-layer branch.

- `python tools/rescope/checkpoint.py --root . --baseline OLD_PCB`
  exits 1 for remaining opens. Run `python tools/rescope/control_paths.py`
  and `python tools/rescope/sd_protection.py` for the passing connections.
- `rea-hw route-gaps NEW_PCB --baseline OLD_PCB --width-mm .10 --gap-mm .10`
  retains all 914 remaining findings. Use the named nets and layers in
  the scope file with `rea-hw route-scope` and `--verify-pads`.
- `python -m pytest -q tools/test_*_6l.py` passed 40 tests in a clean
  archive of 071efc9. Fresh [package](package.json) generation matched
  all 15 machine files after timestamp normalization and both CSVs byte
  for byte. The release package on main is separate.
