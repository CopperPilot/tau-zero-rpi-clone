# Tau Zero · drill and HDMI protection trials · REA 232

Fabrication remains on hold. The selected hardware D and historical factory files are untouched. All trials are disposable copies. [Previous queue](../v231/README.md) remains in effect.

## Top copper checks

The new REA HDI screen compares a circular drill with the outline of each individual top SMD land, including KiCad corner radii. It finds edges crossed from outside the pad as well as from inside. D has 49 crossings including 14 outside centers. G has 48, also including 14 outside centers. A crossing requires review of merged copper, via fill, mask, registration and stencil. It alone does not prove an electrical or manufacturing failure.

![Top copper at three passives](compare.png)

Each trial starts from G. The moves in the accompanying JSON are mm, with positive Y down. Each KiCad DRC run had a 75 second budget. No signal tracks, layer count, via sizes, interfaces or outline changed.

* H moved 15 components, leaving 33 crossings. Rejected for six DRC violations involving RS9/R4 courtyards, LP1/SDIO, CW2/RF and RC5/header silk.
* I withdrew those four changes and reached 37 crossings with clean DRC. Rejected because CD8 reached 0.71 mm from its power via and REA spacing flags rose from 38 to 42 (RH6, CS10, R33 and CS12).
* J withdrew those five more moves. CD10, CP27, R7, RH12, RH2 and RP5 eliminate six crossings relative to G. No additional spacing, decoupling, channel or package findings. The [J factory report](factory-J.json) retains 20 collision dangers and zero component-spacing dangers. All 201 designators match the expected codes.

## Resolving the 20 collision warnings

[J assembled STEP distances](pairs.csv) cover 13 flagged pairs with actual models. The smallest nominal gap was U1 to XS1 at 0.18943 mm. The other seven pairs all involve missing ED20–ED23 or ED25–ED27 models beside UD1. No missing model is a clearance pass.

[Tech Public p4](https://datasheet.lcsc.com/datasheet/pdf/6e009a9dfa60e7bdcb587106b454bef3.pdf?productCode=C970028#page=4) gives a 0.30 × 0.60 mm body, 0.35 × 0.65 mm maximum. All eight [clamp footprints](hdmi.csv) match the recommended 0.30 × 0.25 mm lands at 0.40 mm pitch. The [Hynix package drawing](https://datasheet.lcsc.com/datasheet/pdf/8c6bc79fc4ddd7e4f398b954dcc5c828.pdf?productCode=C2912103) gives 15.00 × 10.00 mm with ±0.10 mm dimensions. Centered maximum bodies reduce seven nominal gaps from 0.215601 to 0.140601 mm. This excludes placement error.

![ED20 in J, K and L](hdmi.png)

K shifts those seven clamps toward HDMI by 75 µm. [Maximum-body separation](hdmi-K.csv) rises to 0.215601 mm, leaving only 15.6 µm beyond a 0.20 mm comparison before placement offsets. The ground drills became tangent to their lands. L centers the existing 0.10 mm laser drills on pad 2, restoring 75 µm drill margin without altering the span. [Contacts](contacts.csv) show same-net nearest track endpoints and via positions. Negative values denote points outside the individual land, including plane-connected grounds whose nearest track ends elsewhere. The shifted signal trace endpoints remain at least 50 µm inside the rectangles. No SI or placement-tolerance signoff is implied.

## Reproduction

Run /usr/bin/python3 tools/trial_lands.py NEW_DIRECTORY L on the D checkout with KiCad 10.0.4. The output board hash matched the independently edited [trial L](hashes-L.txt) byte for byte. The same procedure accepts G through K. Use a fresh directory each time. With REA v232 installed, copy the repository rea and tools folders alongside each experimental hardware folder, then run tools/check_design.py with --prototype and without it. D's review acceptance is stale by construction. Each experimental board requires a new review record. On L the raw [KiCad reports](L-kicad/) are clean, while [prototype](L-prototype.json) reports 184 errors and [production](L-critical.json) 222 including missing evidence. No review has been transferred from D.

Run tools/step_pairs.py ASSEMBLY.step factory-J.json to measure the J list with OpenCascade. Repeating that list on L produced identical distances for the 13 modeled pairs. Run tools/check_hdmi_lands.py HARDWARE_DIRECTORY for the drawing comparison. [Package comparison](L-package.json) used a disposable copy with benchmark export metadata as in v230. It verifies reproduction only. No order files were replaced.

## Clearance follow-up

The [L browser check](factory-L.json) still flagged all 20 collision pairs including seven at UD1, even though the displayed component spacing reached 0.29 mm. M moved the clamps and ground stitches another 35 µm toward HDMI. KiCad reported five hole-to-track clearance errors down to 0.1952 mm against the unchanged 0.20 mm rule. M was rejected.

![ED20 with ground stitch and protected signal land](clearance.png)

N retains L's vias and moves the seven bodies 25 µm further toward HDMI. Nominal clearance is 0.315601 mm, maximum-body clearance 0.240601 mm before placement offsets. Relative to L the nominal ground drill edge margin falls from 75 to 50 µm and the closest affected signal endpoint has 25 µm inside the pad. Evaluate paste, mask and finished tolerances before release. No extra process, via or BOM line. No supplier quote.

Reproduce N with the same trial command using N as the last argument. [Hashes](hashes-N.txt) matched the independently generated PCB. N passes [KiCad](N-kicad/) and [package reproduction](N-package.json) on the same basis as L. Both [prototype](N-prototype.json) and [production](N-critical.json) remain blocked. G and N have identical DDR, USB, high-speed, decoupling, generic spacing and power metrics. Geometry screening is independent of eye, thermal and RF qualification.

[Live N factory results](factory-N.json) retain the same 20 collision danger pairs as J and L, including all seven near UD1. All 73 BOM groups and 201 placements matched expected codes. The 0.05 value in the collision table is invariant across these moves and cannot be interpreted as measured body clearance. No supplier danger count improved. Keep L and N as trials. Do not shift these clamps further without investigating the collision rule, model and placement allowances. N's reduced endpoint and via margins remain a tradeoff. Next isolate U1–XS1, check the exact manufacturer's and supplier's body envelopes, and compare against the same JLCDFM rule. Maintain all prior power, USB, DDR, sourcing and thermal holds.
