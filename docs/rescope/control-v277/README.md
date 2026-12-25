# DRAM cleanup, SD command and HDMI control clock

**Fabrication hold.** Board 6e2b0f46 → 2bab3290. [Verification](record.json),
[package](package.json) and [via-to-land candidates](sites.csv).

![Selected control routes across all layers](route.svg)

KiCad flagged 15 unconnected 0.566 mm top-layer DRAM dogbones. Removing
them exposed ten newly dangling through vias on the same rail. Removing
only those ten reduced warnings from 173 to 158 without changing the
178 opens. A separate full tidy trial preserved all 483 pad groups,
but we excluded those additional edits pending power and timing review.

A 35 s completion search with a 78 s wall limit used existing signal
layers and preserved existing routes. SDC0_CMD closed three opens and
HDMI_SCL closed one. The first HDMI pass left a dangling branch at RH2.
Removing the redundant branch reduced HDMI_SCL from 35.875 to 33.926 mm.
PMU_IRQ_N and PWRON remain open at U2.11 and U2.14.

On intermediate a9db819e, SDC0_CMD used 45.715 mm and seven vias.
From the same cleaned checkpoint, an 18 s search on F.Cu and In2.Cu
left ED10.2 open on B.Cu. A follow-up completion with all signal layers
closed it. We kept this SD route alongside the HDMI fix. Total SD copper
grew to 47.363 mm but via count fell to five and length outside adjacent
ground fell from 16.376 to 8.418 mm. The 1 A DRAM screen improved from
24.031 to 24.026 mV. Verify the long pull-up branch with clock and data.

Saved and refilled checks verified six pad pairs across eight pads.
1,062 pads, 483 → 479 groups, zero splits. ERC, parity and DRC errors
zero. 174 opens. 156 warnings comprise 80 dangling vias, 37 isolated
fills, 29 off-centre endpoints and ten dangling tracks. The independent
replot matched 13 Gerbers and two drills. BOM and placement files match
the previous draft byte for byte. The package contains 716 drill hits
including slots. 170 distinct via locations touch 178 SMD lands.

## Electrical limits

Independent 1 A supply-only screens at 85 °C with 20 µm via plating,
0.09 mm mesh and equal load shares give CPU 27.768 → 28.061 mV, SYS
10.231 → 10.231 mV and DRAM 24.027 → 24.026 mV. Keep the CPU regression
visible during power routing. The 79 DDR screening messages are unchanged.

The reference arrays in the verification file give total track mm then
mm outside immediately adjacent filled GND polygons. No adjacent ground
fill covers the 2.675 mm of B.Cu SD command routing or 11.077 mm of
B.Cu HDMI clock routing. This is a geometry screen. It ignores power
references, capacitive return, antipads as a separate class and package
effects. Neither bus has electrical signoff.

[Ground via distances](ground.json) are centre-to-centre screens only.
The SD transitions at (152.730,119.375) and (153.755,118.325) are 5.982
and 5.198 mm from the nearest ground via respectively. Test moving the
RC1 branch or adding ground stitching where both ground fills exist,
then compare with this same board. Keep LX1/LX2 and power islands open
on the checklist.

## Factory checks

CopperPilot retrieved silkscreen details on 6e2b0f46. Both silk-to-pad
and silk-to-hole show 0.13 and 0.18 mm thresholds, with zero-distance
samples on each face. The returned rows lack coordinates. Correlate the
small circular apertures with physical marks before changing pin indicators.
The intermediate board a9db819e returned 859 danger and 789 warning flags
across 34 checks. Counts can be capped. No BOM or placement upload.

For selected board 2bab3290, JLCPCB detected a six-layer 30 × 65 mm
board. The JLCDFM viewer did not open within 120 seconds. A summary
lookup found no matching tab. The account remained signed in. No current
supplier verdict. Recheck the selected archive and verify the viewer name
before comparing results. Keep manufacturing files on hold.
