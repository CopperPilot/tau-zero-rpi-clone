# Placement angles against JLCPCB's own footprints

29 Dec 2026. The rule is in `tools/jlc_angles.py`. JLCPCB's assembly preview confirmed it by the pin 1 mark, but its pictures do not show pin 1 of DP40, HDMI1, ED20 to ED27 and TF1. For these the footprint that JLCPCB's part library shows for the same LCSC number was compared with ours.
**Calculated from pad positions. JLCPCB has not confirmed it.** The pad files belong to JLCPCB and are not in this repository; the tables hold our numbers only.

**Method.** The pads of the library footprint are turned by 0, 90, 180 and 270 degrees as seen from the part's own side, mirrored for the bottom, shifted by the mean and laid on our pads of the same number. "Off" is the largest distance of a pad with the same number, in mm. The best angle must be the angle that `cpl_angle()` writes. K is the angle of our export before the rule. Boards: the preview packages of 29 Dec, one of each layout.

## Every code needs a proof

`cpl_angle()` in `tools/jlc_angles.py` gives an angle only to a code in `SEEN`, `SYMMETRIC` or `OWNER`. Every other code stops the export, a new one too, and no CPL is left behind.

- **`SEEN`:** seen in JLCPCB's preview, with the date. For ED8, ED16, ED20 to ED27 and DP40 the picture shows the body on its lands, and the two ends are equal by the maker's sheet.
- **`SYMMETRIC`:** two equal ends by the maker's sheet. That says nothing about a quarter turn, and no check of the export would find one. **Looked at on h15f:** 184 of its 189 resistors, capacitors and inductors lie along their two lands, by JLCPCB's pads and by its picture ([record](preview-h15f-trial.md#resistors-capacitors-and-inductors-along-their-lands)). A new or changed part is looked at again.
- **Quarter turn not seen, and it cannot be seen in the preview:** LP1, LP2, LP3 (C5122469), L2 (C24383011) and RE2 (C851667). JLCPCB has no footprint for them and draws a checker square. The owner looks at them in the placement picture after the order, with TF1.
- **`OWNER`:** accepted by the owner, not proven. Only TF1 with C49260564, on the top, at 90 degrees, and only while his words of 1 Jan stand in [BRIEF.md](../BRIEF.md). He was told that the rotation is inferred; the 90 degrees are our figure. The row "Pin 1 seen in JLCPCB's preview" stays red for TF1.
- **`NOT_SEEN`:** codes of the board that are refused until they were seen: C461221 and C436349.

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

The best angle is the one of the rule for all 22 placements. TF1 was C114218 then. It is now C49260564, DM3AT-SF-PEJM5(21), a sister part of the same Hirose socket. Neither it nor C597971 has a footprint in the library, and the preview of 30 Dec shows no body for it, so its 90 is a strong inference and **not** proven, see [below](#tf1-with-c49260564-inferred-not-shown-by-jlcpcb). ED20 to ED27 have two lands 0.28 mm apart in this measure, so their result rests on the pad numbers alone.

## Check of the method on other parts
64 placements of 32 more parts with a direction, on both layouts, most of them with a mark that the preview shows: U1, UD1, UW1, U61, U10, U8, ED9, ED10, ED15, ED17, ED7, U2, Q2, Q4, Q5, U3, ED11, ED12, U4, U9, U5, U6, U7, D17, CP26, D1, D2, J1, Y3, XS1, YW1, ANT1. **For all of them the best angle is the one of the rule**, 0.43 mm off at most, where the library uses other pad sizes than ours. U10 (C2870458) shows by itself the extra quarter turn that the preview had shown (`BOTTOM_TURN`): M bottom K 90 fits at 0, D bottom K 0 fits at 90, 0.000 mm off, 1.66 mm at the next best.

**C117562** (RClamp0502A, ED11 and ED12 since 29 Dec, both layouts): the best angle is 270 - K, a quarter turn more than C15999 before it. 0.056 mm off, the other three angles 1.33 mm or more. **Seen in the assembly preview** of h14 on 30 Dec: the pin 1 mark on our pad 1, both parts.

**Since h15g C117562 is not on the board.** C461221 (ED11, ED12, ED28, ED29) and C436349 (ED30) took its place. **Their angles were not seen yet:** `tools/jlc_angles.py` refuses both until somebody has looked at the preview. C461221 may lie either way round, but not a quarter turn off.

**C50311081** (Abracon AANI-CH-0070-T, ANT1 since 30 Dec): **half a turn more than the rule**, on both faces (`HALF_TURN`). C17531353 before it had none. 0.046 mm off with pin 1 on pin 1. The land looks the same after half a turn, so only the pad numbers show it: with the old angle the feed is on GND. **Seen in the assembly preview** of layout D on 30 Dec: K 270, CPL 90, the pin 1 mark on our pad 1 at the feed; again on 1 Jan 2027 with the files of h15f ([record](preview-h15f-trial.md)). The bottom is by geometry.

**C43716014** (Abracon AANI-CH-0070-Q-T, fallback for ANT1, not on the BOM): **angle not seen**, [below](#ant1-fallback-c43716014-angle-not-seen).

**C600583** (KEMET T520, CP26 for h14, since 30 Dec): **half a turn more than the rule**, on both faces (`HALF_TURN`). C696794 before it had none. JLCPCB's library footprint, read on 30 Dec, has pad 1, the stripe and the symbol's plus on the right, ours has pad 1 (+5V) on the left. 0.34 mm off with pin 1 on pin 1, because the library's lands are placed further out; the next angle is 2.32 mm off. With the old angle the part would be reversed on +5V. **Seen in the assembly preview** of h14 on 30 Dec: K 180, CPL 0, the stripe over our pad 1, +5V.

**C2905641** (TECH PUBLIC AZ5825-01F, ED8 and ED16): the dot on JLCPCB's drawing is at the end away from our pin 1. The end does not matter: the data sheet, page 1, calls it "1-Line Bi-directional TVS Diode", gives the operating voltage as ±5 V and draws two opposed diodes between pins 1 and 2.

## TF1 with C49260564: inferred, not shown by JLCPCB

C49260564 is Hirose DM3AT-SF-PEJM5(21). It replaces C114218, DM3AT-SF-PEJM5, which showed 0 in stock on 30 Dec at 16:24. **Angle in the CPL: 90, the same as for C114218. No JLCPCB picture proves it.** JLCPCB's library has no footprint for C49260564, and the preview of h14 on 30 Dec shows a placeholder square without a body or a pin 1 mark.

Why 90 is expected to be right:
1. **Land and outline from C114218's drawing, sister part, photos agree by eye.** Our pads lie on Hirose's mounting pattern EDC-325165-00-00, 0.000 mm off and of the same sizes. That drawing is C114218's; none was found that names the (21). Hirose's sheet for every suffix, ETAD-F0345 p6, shows the same pads to 0.03 mm, read off at scale ([sources](parts-audit.md#tf1-what-the-land-of-the-21-rests-on)). Seen from above with the card opening down, pin 1 (DAT2) is at the right end of the contact row.
2. **Same way up on the board.** On h14 TF1 is at (172.19, 106.15) mm, top, 90 degrees: contacts towards the inside, pin 1 at the upper left beside the silkscreen dot, card opening towards the right board edge. Side, position and angle are those of layout D.
3. **C114218 was seated correctly there.** JLCPCB's preview of layout D on 29 Dec, with C114218 at 90, shows the contacts on their pads and the opening at the board edge.
4. **Same tape.** Hirose's tape drawing ETAD-F0345 (rev. 4, page 1) is for "DM3AT-SF-PEJ* (**)", so for every suffix, and shows one direction in the tape. The drawing of the (40), EDC-325165-40-00, shows the same one. ETAD-F0345 says that only quantity and pocket pitch may vary.
5. **Same part by eye.** JLCPCB's photos of C49260564 show the features of Hirose's drawing: nine tails and the ground tail, the switch, the side legs and the ejector on the same sides. Nothing was measured in them.

What this does not prove: no drawing of the (21) was found, so land and angle both rest on sister parts. What (21) stands for is not published there. And which way JLCPCB's staff take as zero for a part without a footprint is not published. The pads fit the part only one way round, so a wrong angle should show, but that is no substitute for the picture.

**The owner has to check JLCPCB's placement file before he confirms it. With "Do not confirm automatically" the order waits; without it, JLCPCB confirms after 72 hours.** Order step R9.01; how, in the [README](../../README.md#for-the-order-four-routed-edges-10-mm-jlc06101h-1080b-enig), step 5. Until then the preview row of TF1 is **not passed**: angle inferred, picture open.

**On the release board** the angles are checked again in JLCPCB's preview. A changed part number needs a new comparison.

## ANT1 fallback C43716014: angle not seen

ANT1 is C50311081, whose angle was seen on 30 Dec and 1 Jan. C43716014 is the written fallback. **No angle is entered for it, and with it the preview row of ANT1 would be red.** `cpl_angle()` in `tools/jlc_angles.py` refuses it like every code in no list, so no CPL is written with it.

- **Preview of 1 Jan 2027, 09:15 IST**, trial files of h15f with this one code changed, ANT1 at 90 on the top: placed at its CPL position, drawn as a checker square, no body, no pin 1 mark.
- **No footprint:** the answer of JLCPCB's library to the preview page holds 81 of the 86 codes of that trial BOM. Missing are C43716014, C49260564 (TF1), C5122469 (LP1 to LP3), C24383011 (L2) and C851667 (RE2), the parts drawn as squares.
- **Files**, not in the repository: `/media/NG/tau-fab/jlc-work/h15f-ant1q/a-ANT1.png` (SHA-256 `ed7977e80f5f9fba68febaee5673b37e2d528da9433c5ddf98c4cad3e8095dfd`), `a-top.png` (`0e8d5e09194a8e8f2cdec23e4d28d68e4d0f629e67a2a92b882bd2ea673355b1`) and `b1-searchByNumbers-0.json` beside them.
- **A picture counts only if the other parts have bodies.** At the first load every part was a square, because the footprints had not arrived yet.

**Likely, not proven: 90, as for C50311081.** Both Abracon sheets draw the same part: pins 1 and 4 feed, with the black mark on the body at that end (p3 of both), and the same tape, "Device Pad 1 In Quadrant 1" (Q p12, plain p13). That helps whoever places or checks the part. It does not prove the angle: JLCPCB can set its own zero, and half a turn off the feed is on GND.

**What decides in the end is the silkscreen.** JLCPCB says that the marks on the board go before the CPL, that it draws missing footprints before production, and that it assembles by its parts placement file ([help page](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)). So the dot at pad 1 of ANT1, which h15g has and h15f had not, and that file are the real check. Both hold for TF1 as well.
