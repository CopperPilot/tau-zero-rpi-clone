# Remove printed procurement data and repair silkscreen

**Fabrication hold.** No change to the 65 × 30 mm board outline, six
copper layers, mask, paste or drills. [Verification](record.json) and
[package gate](package.json).

![KiCad silkscreen plots viewed from the top](comparison.png)

The old plot printed part numbers over pads and even an alternate DDR
description across the board. Keeping 37 sourcing fields in the PCB
but hiding their printing took KiCad warnings from 545 to 215. Hiding
the alternate memory field and moving five reference labels to the
corresponding Fab layer left 176. Shortening three lines on the AP6212
and crystal outlines cleared the last three silk warnings. The edits
retain the pin markers and match the project libraries. REA v276
checks both silkscreen layers for visible sourcing fields.

Saved and refilled checks both report 178 opens, zero DRC errors,
zero schematic parity issues and 173 warnings. ERC zero. All 1,062 pads
remain in 483 groups without splits. The BOM and CPL were byte-identical
to 5a45cfa0. Independent replot matched all 15 machine files. The
[drill inventory](sites.csv) identifies 168 distinct potential via-in-pad
sites touching 176 lands among 720 total drill hits including slots.
Supplier process coverage remains unconfirmed.

## Remaining KiCad work

- 80 dangling vias. Revisit unfinished signal escapes and power islands
  before removing planned connections.
- 37 isolated fills, including 11 on +3V3_VCC_IO and eight each on
  +3V3 and +1V8. Verify rail continuity under load before trimming.
- 27 dangling tracks, including 19 on the DRAM supply. Check which
  belong to decoupling paths before pruning.
- 29 track endpoints offset from vias. Retest skew and reference coverage
  on DDR after centering. LX1 and LX2 also remain open.

## JLCDFM comparison

CopperPilot MCP submitted two Gerber and drill archives only. Both
detected six layers and 30 × 65 mm. Matched viewer labels to the board
hash prefixes and completed 34 checks each. The counts below are viewer
flags, subject to row limits. They are not unique defect counts.

| Board | Danger | Warning |
|---|---:|---:|
| 5a45cfa0 | 889 | 810 |
| 6e2b0f46 | 859 | 786 |

Silkscreen to hole went from 100 danger to 70 danger plus five warnings.
Line width warnings fell from 100 to 70. Silkscreen to pad still shows
100 danger. Inspect the remaining marks using viewer locations, including
pin indicators, before any further edit. The via-in-pad warning count
rose from 54 to 55 despite identical copper, drill and mask plots.
Investigate viewer classification before attributing this to layout.
The online check is PCB-only. Assembly review and pricing remain open.
