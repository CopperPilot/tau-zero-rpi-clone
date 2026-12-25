# Refilled ground, HDMI protection and placement audit

**Engineering checkpoint 4756bbf7. Fabrication hold.** The previous committed PCB had stale copper even
though its freshly refilled DRC had zero rule errors. The published manufacturing files are untouched.

![Ground around a new REXT via on the saved board and after cleanup](refill.svg)

## What actually connected

| KiCad 10.0.4 | 4cbf8921 | 6930162c cleanup | 4756bbf7 HDMI |
|---|---:|---:|---:|
| Saved rule errors | 360 | 0 | 0 |
| Fresh rule errors | 0 | 0 | 0 |
| DRC warnings | 98 | 59 | 59 |
| Open items | 117 | 113 | 105 |
| Physical pad groups | 418 | 418 | 410 |
| Through vias | 733 | 719 | 719 |

On reopening the parent, KiCad found 181 clearance and 179 hole-clearance violations. Saving the refill
removed them without changing any pad group. Removed 14 unattached single-layer power vias and six
isolated In4 pours. Four open markers disappeared without joining pads. The remaining 59 warnings all
identify dangling vias. Seventeen track ends now reach their via centres. The U1 outline in the board
and project-local land library has a break above D1 so ink stays off both LED pads. Pin marks remain.

![Eight signal legs to the protection diodes](hdmi.svg)

The [eight short legs](legs.json) join HDMI1 to ED20–ED27 with 0.13 mm front tracks and no new vias.
The lengths are between pad centres. The processor ends of all eight nets remain open. No finished
pair, impedance or eye claim follows from this improvement.

[KiCad reads](checks.json) show zero ERC findings and zero schematic parity issues. Both pad
comparisons show the same eight joins with no splits. A rejected power trial connected U1.D7 and
R4.1 on In4 while splitting the CPU and SYS rails, keeping the open count unchanged. Neither cut
was retained. REA [v307](https://github.com/CopperPilot/rea-hardware/pull/172) now verifies the
persisted pours, pad gains and splits before promoting a join. [Replay of the earlier 130→117 change](replay.json).

## What remains

- [Local gates and before/after data](evidence.json). DDR still produces 78 messages including
  informational output. Decoupling still produces 36. DDR_DM1 reported uncovered centreline
  grew 9.1 to 9.2 mm and [USB2_DM](planes.json) grew by 0.125 mm into its via. The
  [projected track and via copper union](footprint-delta.json) is unchanged for both and DDR_BA2
  at 64 segments per quadrant. Do not interpret the recorded centreline extension as extra electrical
  length. [USB0](pair.json) skew 4.386 mm and [DQS0](dqs.json) skew 0.222 mm remain open reviews.
- 23 of the earlier front-to-back moves had stale side records. Verified the two board revisions,
  CPL side and exact BOM code, then checked the revised assignments against unchanged drawings.
  All 124 registered parts pass, 98 on the rear. 74 placements lack this coverage. The separate
  engineering stencil test covers nine C170153 parts. The shared pin and cached library screens still
  cover 427 pins and 198 placements respectively. Neither checks all component functions.
- [CopperPilot MCP and JLCDFM](factory.json) identified the 6-layer, 30 × 65 mm upload and completed
  34 checks. Danger 821 → 817 and warning 848 → 848. Pad spacing decreased by five dangers and
  three warnings. Trace spacing increased by one danger. Via-in-pad gained one warning and silk
  width gained two. [26 located danger markers](markers.csv) include all seven mask bridges,
  three mask-to-track, ten via-to-pad, one plated-hole clearance and five sampled silk-to-hole
  sites. Coordinates invert the absolute Gerber Y axis. Counts are viewer reports and may be capped.
  Local checks still flag four edge parts, 66 THT-adjacent SMDs and 31 close pairs.
- The [scratch package](package.json) matches all 13 Gerbers and two drill files. The current
  viewer archive contained only those 15 machine files. The assembly files have 70 BOM lines and
  198 placements, 63 front and 135 rear. REA [v308](https://github.com/CopperPilot/rea-hardware/pull/173)
  applies the configured 0.20 mm silk clearance in an independent replot. No mismatches are exempted.
  Sourcing, live stock, pricing, placement preview and supplier disposition are open.

## Reproduce

Use a clean checkout with REA v308 on the Python path. Run
`python tools/rescope/checkpoint.py --baseline /path/to/parent/hardware/tau-zero-rpi-clone.kicad_pcb`
with the parent project and rules beside that file. The command runs ERC and both DRC modes with
parity. It exited 1 as intended because opens and warnings remain. The KiCad processes exited 0.
`python -m pytest -q tools/test_*.py` exited 1 with 14 passed and [12 remaining failures](open-tests.txt),
down from 13 failures on the parent. The REA full suite exited 0 with 802 passed and 7 skipped.
Rebuild packages on an isolated copy with `fab.build_package` and `gates.package.fab_gate`.
