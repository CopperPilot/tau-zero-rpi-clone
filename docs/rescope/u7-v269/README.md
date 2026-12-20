# USB-C controller spacing and preliminary manufacturing review

**Fabrication hold.** Six-layer board from f7405bf. The earlier 10-layer
factory review does not apply. CopperPilot MCP preflight passed for the
baseline but status returned login required. No upload, quote or order.
For the revised board use only the archive identified by SHA-256 in
[verification.json](verification.json). The local copy is under
`build/dfm-review/405f3f26/`. The CopperPilot skill passed its offline
preflight. REA independently refilled and matched all 13 Gerber layers
and both drill files. This engineering archive excludes BOM and CPL.

![Selected top copper before and after](u7.svg)

## What changed

The name-only spacing screen classified 56 packages. Run
`python tools/rescope_spacing.py` with REA v269 to add the 94 fitted
0201 parts matching audited supplier codes and land patterns. This avoids
applying the old HDI memory body to the new UD1. Compare the same 150
classified packages [before](before.json) and [after](after.json).
48 still need classification. Flags fell from 13 to 11.

| Pair | Prior gap, mm | Revised gap, mm | Recommendation, mm |
|---|---:|---:|---:|
| RP3 / U7 | 0.1075 | 1.119 | 1.0 |
| RP4 / U7 | 0.159 | 1.119 | 1.0 |

An eastward RP3 move ran into HDMI1 shield pad 23. A vertical move
left 0.786 mm. Placing both resistors horizontally at Y 94.049 mm
clears both flags. Moved their existing supply vias, no added vias.
RP4.2 to U7.3 closes PORT_DFP. RP3.2 to U7.9 closes one HOST_ID branch.
Q2.1 on the bottom remains open. Neither connection is a USB data pair.
DDR_A3 was untouched. The DDR screen output matched the baseline.
Normalized supply-only drops at 1 A per rail, equal load shares, 85 °C,
20 µm barrel plating and 0.15 mm mesh remained 25.46 / 10.17 / 23.68 mV
for CPU / SYS / DRAM. No load or thermal signoff.

KiCad 10.0.4 reported zero ERC, DRC errors and schematic parity findings.
Saved and fresh refill both had 306 → 304 opens, 542 warnings, 611 → 609
pad groups across 1,062 pads and zero splits. The two control connections
and both pull-up supplies to U7.12 passed on both boards after the edit.

## Findings still blocking release

- REA v268 flags U1.V19 and V21. Both contain 0.30/0.15 mm through
  vias. The fab section declares POFV, while routing rules disable BGA
  via-in-pad and specify 0.35 mm fallback lands. Keep both failures open.
  Of 545 through vias, 339 have 0.15 mm holes. JLCPCB's
  [general drilling discussion](https://jlcpcb.com/blog/via-aspect-ratio-critical-pcb-reliability)
  lists 0.15 mm but also recommends at most 10:1. Nominal 1.6/0.15
  is 10.67:1. Its [POFV article](https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv)
  lists 0.20–0.50 mm holes. Obtain process-specific disposition or
  measure an alternative escape. Automated DFM alone cannot resolve this.
- OpenCascade STEP bounds before board rotation give 7.5 × 13 mm for
  UD1 and 14 × 12 mm for U1. REA v269 corrected the inferred UD1 axes.
  The nominal gap is 1.985 mm, still below 2 mm. U2/UW1 is the tightest
  classified pair at 0.2175 mm. Review the 30 courtyard flags against
  assembly drawings. A screening flag alone is not a confirmed collision.
- Next check U2/UW1 while planning LX1/LX2 and bypass loops. Complete
  HOST_ID to Q2.1, +3V3 to Q2.2 and the remaining USB-C circuit.
  Re-run manufacturing checks after further edits. Do not release fab/.
