# Placement angles against JLCPCB's own footprints

29 Dec 2026. The rule is in `tools/jlc_angles.py`. JLCPCB's assembly preview confirmed it by the pin 1 mark, but its pictures do not show pin 1 of DP40, HDMI1, ED20 to ED27 and TF1. For these the footprint that JLCPCB's part library shows for the same LCSC number was compared with ours.
**Calculated from pad positions. JLCPCB has not confirmed it.** The pad files belong to JLCPCB and are not in this repository; the tables hold our numbers only.

**Method.** The pads of the library footprint are turned by 0, 90, 180 and 270 degrees as seen from the part's own side, mirrored for the bottom, shifted by the mean and laid on our pads of the same number. "Off" is the largest distance of a pad with the same number, in mm. The best angle must be the angle that `cpl_angle()` writes. K is the angle of our export before the rule. Boards: the preview packages of 29 Dec, one of each layout.

## Parts without a mark in the preview
| Layout | Parts | LCSC | Side | K | Best angle | Off at the best | Off at the next best | Pads compared |
|---|---|---|---|---|---|---|---|---|
| M | TF1 | C114218 | Top | 90 | 90 | 0.002 | 20.61 | 14 of 14 |
| M | DP40 | C50980 | Top | 180 | 180 | 0.000 | 34.17 | 40 of 40 |
| M | HDMI1 | C2682170 | Top | 180 | 180 | 0.010 | 10.49 | 23 of 23 |
| M | ED20, ED21, ED22, ED24, ED25, ED26, ED27 | C970028 | Top | 270 | 270 | 0.000 | 0.28 | 2 of 2 |
| M | ED23 | C970028 | Top | 180 | 180 | 0.000 | 0.28 | 2 of 2 |
| D | TF1 | C114218 | Top | 90 | 90 | 0.002 | 20.61 | 14 of 14 |
| D | DP40 | C50980 | Top | 180 | 180 | 0.000 | 34.17 | 40 of 40 |
| D | HDMI1 | C2682170 | Top | 180 | 180 | 0.010 | 10.49 | 23 of 23 |
| D | ED20, ED21, ED22, ED23, ED24, ED25, ED26, ED27 | C970028 | Bottom | 270 | 270 | 0.000 | 0.28 | 2 of 2 |

The best angle is the one of the rule for all 22 placements. TF1 was C114218 then. It is now C49260564, DM3AT-SF-PEJM5(21), the same socket: it has no footprint in the library, and the assembly preview of 30 Dec shows no body for it, so its 90 is a strong inference and **not** proven. The same holds for C597971. ED20 to ED27 have two lands 0.28 mm apart in this measure, so their result rests on the pad numbers alone.

## Check of the method on other parts
64 placements of 32 more parts with a direction, on both layouts, most of them with a mark that the preview shows: U1, UD1, UW1, U61, U10, U8, ED9, ED10, ED15, ED17, ED7, U2, Q2, Q4, Q5, U3, ED11, ED12, U4, U9, U5, U6, U7, D17, CP26, D1, D2, J1, Y3, XS1, YW1, ANT1. **For all of them the best angle is the one of the rule**, 0.43 mm off at most, where the library uses other pad sizes than ours. U10 (C2870458) shows by itself the extra quarter turn that the preview had shown (`BOTTOM_TURN`): M bottom K 90 fits at 0, D bottom K 0 fits at 90, 0.000 mm off, 1.66 mm at the next best.

**C117562** (RClamp0502A, ED11 and ED12 since 29 Dec, both layouts): the best angle is 270 - K, a quarter turn more than C15999 before it. 0.056 mm off, the other three angles 1.33 mm or more. No preview picture yet.

**C50311081** (Abracon AANI-CH-0070-T, ANT1 since 30 Dec): **half a turn more than the rule**, on both faces (`HALF_TURN`). C17531353 before it had none. 0.046 mm off with pin 1 on pin 1. The land looks the same after half a turn, so only the pad numbers show it: with the old angle the feed is on GND. **Seen in the assembly preview** of layout D on 30 Dec: K 270, CPL 90, the pin 1 mark on our pad 1 at the feed. The bottom is by geometry.

**C600583** (KEMET T520, CP26 for h14, since 30 Dec): **half a turn more than the rule**, on both faces (`HALF_TURN`). C696794 before it had none. JLCPCB's library footprint, read on 30 Dec, has pad 1, the stripe and the symbol's plus on the right, ours has pad 1 (+5V) on the left. 0.34 mm off with pin 1 on pin 1, because the library's lands are placed further out; the next angle is 2.32 mm off. With the old angle the part would be reversed on +5V. **By geometry, not yet seen in the preview:** the stripe must be over pad 1, +5V.

**On the release board** the angles are checked again in JLCPCB's preview. A changed part number needs a new comparison.
