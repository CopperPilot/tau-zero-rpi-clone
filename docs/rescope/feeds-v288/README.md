# Completing the 5 V output rail · v288

**Fabrication hold.** Six-layer engineering branch only. The prior 89f11f15 draft had 155 opens and four separate +5V groups. The [DP40 and CC4 routes](../decap-v287/README.md) brought that to 153 opens and two groups. The last isolated pad, ED11.5, protects the USB port. Direct escape conflicted with the CC2 via. Moving it too far toward A8 caused mask and hole errors. At (125.980, 95.210) mm, VBUS hole clearance was only 0.1986 mm against the 0.200 mm minimum.

![ED11 escape on the rear layer before and after](map.svg)

The accepted trial moves CC2 to (126.005, 95.210) mm with an existing 0.30/0.15 mm via class and uses a 0.12 mm rear stub to (126.640, 95.040) mm with a 0.20 mm In4 connection. This branch serves the clamp. Surge performance still needs review.

[KiCad evidence](checks.json) compares the first and last boards. All 1,062 assigned pads retained their identities. Groups fell from 460 to 457 with no splits. ERC, parity and DRC errors are zero. Both saved and refilled still have 152 opens and 96 warnings (80 dangling vias, ten dangling tracks and six isolated copper regions). USB-C B5 still reaches RP2.1. Run REA v288 rail-islands with --net +5V --source U6.6 --require-all-pads and again with --refill. The [intermediate](scratch-refill.json) fails 18/19. The final [saved](final-saved.json) and [refilled](final-refill.json) checks pass 19/19.

## Limits and regressions

- [5 V DC](ccfive.json) at 85 °C, 20 µm plating and 0.045 mm mesh from U6.6 gives 22.45 mV maximum for 1 A shared equally across U2.2/17/20. Adding 500 mA U4.B1, 600 mA U3.4 and 50 mA U5.B1 gives 114.49 mV worst at U5.B1. No external header load. This excludes upstream losses, ground rise, transients and inrush.
- [3.3 V diagnostic](ccthree.json) on a 0.09 mm mesh with the same temperature and plating, 100 mA U7.12 and 200 mA each UW1.9/22 from L2.2 increases from 33.84 to 34.61 mV at UW1.9. Only the connected island was modeled. [CPU, SYS and DRAM](fixpower.json) at 1 A per separate sweep, evenly split over processor and memory pads on each rail, remain at 37.05, 19.26 and 22.54 mV. These are assumed loads.
- [USB0](pair.json) remains at 4.405 mm skew and 64.6% coupling. [DQS0](dqs.json), [selected In2 plane coverage](planes.json) and all [79 DDR messages](ddr.json) are unchanged. [Decoupling](fixdec.json) still has 37 findings. Proximity improvements do not establish low loop impedance.
- [Scratch package](package.json) independently matched 13 layers and two drill files. The 70-line BOM and 198 placements have identical hashes to the preceding draft. No change to the published package. Supplier orientation review, component qualification, availability and pricing remain open.

## Factory feedback

[Final archive](upload.json) timed out twice in JLCPCB upload. Login succeeded, but neither attempt detected board dimensions or layer count. A follow-up quote read still had no detection. Do not assign prior findings to f13b4ca6. Retry after service recovery and match the label before interpreting any report.

[Intermediate JLCDFM](factory153.json) matched the 65527573 label and all 34 checks. Danger remained 875. Warnings increased 854 → 856, including one additional via-within-pad flag. Counts can overlap.

## Pin and placement review

Run system Python on tools/audit_candidate.py with the scratch fab directory. [All 198 references](pins.csv) matched net, identity and assembly side. Comparing flat library coordinates to flipped placements incorrectly indicated half-turn errors at ED12, U3 and U61. Mirroring local Y before applying the CPL rotation corrects those comparisons. A deliberately flipped ED12 CPL side fails. No CPL rotation changed. At a 0.025 mm pad-center threshold 79 align, 112 need review and seven have no unique cached template (C40, CD16, CW20, CW21, R40, R41 and R45). This screen cannot certify part polarity or supplier machine orientation.

[427 shared pin functions](shared.csv) matched using tools/check_pinmaps.py --shared-six-layer. U3 differs by 0.10 mm from the cached library. The [Silergy SY8089/A Rev 0.9A sheet](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495) matches the v230 source digest. Page 9 specifies 2.40 mm row spacing, 0.95 mm pitch and 0.55 × 0.80 mm pads. All five installed lands match those dimensions and the bottom orientation. The pin table agrees with EN, GND, LX, IN and FB in order. Preserve U3. The cached center offset alone does not justify moving it.

## Next power connections

[Freshly refilled inventory](rails.json) shows 21 +3V3_VCC_IO pads in 18 islands. U2.12 and U1.D10, E18, F5, J6 and M18 are all separate. Route the source to the processor loads before spending the corridor on separate pull-ups. +3V3 has 50 pads in 13 groups with U1.D7 outside the L2.2 group. +1V8 has 11 pads in ten groups including isolated U2.15. Preserve the complete +5V group during each attempt.
