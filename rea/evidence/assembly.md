# Assembly: gaps, polarity, preview, solderability, edges and rails

**DRAFT, NOT SIGNED.** Author: the JLCPCB agent. Lines marked **h13** are filled on the final commit. JLCPCB's pages were read on 29 and 30 Dec 2026, without a cart, an order or a message.

## Rotations

- The rule is `tools/jlc_angles.py`; the evidence per part is in [jlc-orientation.md](../../docs/fab/jlc-orientation.md). It was read from JLCPCB's assembly preview of 29 Dec, one draft board each of layouts M and D, and compared with the pads of JLCPCB's library footprints.
- ANT1 (C50311081) needs half a turn more. Seen in the preview of layout D on 30 Dec: pin 1 mark on our pad 1 at the feed. Its fallback C43716014 has no footprint in JLCPCB's library and no pin 1 in the preview ([record](../../docs/fab/jlc-orientation.md#ant1-fallback-c43716014-angle-not-seen)), so `tools/jlc_angles.py` refuses it, like every code in no list.
- **Not proven by a picture:** DP40, HDMI1, ED20 to ED27 and TF1 show no pin 1 mark in the preview. Their angle comes from laying our pads on JLCPCB's library footprint: a calculation. ED20 to ED27 are bidirectional.
- ED11, ED12, ED28, ED29 (C461221) and ED30 (C436349) are new on h15g. Their angle was not seen yet, and the CPL is refused until it was. ED30 has a direction, the other four do not.
- **TF1:** it is ordered as C49260564. Land and outline are from C114218's drawing, sister part, photos agree by eye. The angle was measured on C114218 only, JLCPCB's library has no footprint for C49260564. That it takes the same angle is an inference from Hirose's tape drawing. The h14 preview of 30 Dec shows no body for C49260564: **open, not passed**, until the owner has seen JLCPCB's placement file and confirmed it. He has accepted the angle as not proven (1 Jan, point C). The order waits for him with "Do not confirm automatically"; only if that choice is missing, JLCPCB confirms after 72 hours ([argument](../../docs/fab/jlc-orientation.md#tf1-with-c49260564-inferred-not-shown-by-jlcpcb)).
- **The silkscreen goes before the CPL.** "If the silkscreen markings conflict with the rotation specified in the CPL file, the silkscreen markings take precedence by default." If the orientation cannot be seen there, JLCPCB asks by mail and holds the order ([help page](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly), last updated 19 Dec 2026, read 1 Jan 2027, 09:18 IST). So every dot has to stand at the real pin 1, and nearer to it than to any pin of another part with a direction.
- **Parts drawn as squares** (TF1, LP1 to LP3, L2, RE2, and the fallback of ANT1): "our engineers will create the correct footprints before production begins" (same page). It does not say that the file then marks pin 1.
- JLCPCB's own terms put this check on us: "For SMD parts, please check the placement and polarity in 2D production file. For through-hole parts, please check the placement in 3D production file" ([terms][t], Notes on DFM no. 6). So "Confirm Production file" is set to Yes.

## Distances that JLCPCB publishes

| What | JLCPCB's words or value | Source | Ours |
|---|---|---|---|
| Body to board edge | "The distance between the body of the components and the edge of the board must be equal or greater than 2.5mm" | [terms][t], Notes on DFM no. 3 | **Not met** by the parts in [edge-rails.md](../../docs/fab/edge-rails.md). Rails probably answer it; JLCPCB has not confirmed it in writing, which the owner asks for before the order (1 Jan, point D, R9.01). No exception is written there |
| Part to edge, blog | "at least 0.5 mm (ideally 1.0–3.0 mm) away from the board edge and depanelization tabs" | [board outline](https://jlcpcb.com/blog/pcb-board-outline) | Our own rule is 0.5 mm for body and land at a routed edge (`edge_rails.py`). **ANT1 is under it:** body 0.30, land 0.40 mm. CW29 on `h15f`, as on h14: body 0.73, land 0.50 |
| Part to a mouse-bite tab, blog | "1.5mm keep-out distance between the tab edge and the nearest component or solder pad" | [mouse bites](https://jlcpcb.com/blog/pcb-mouse-bites) | Advice, no term of the order. JLCPCB places the tabs. A 3 mm tab finds this room in very few places: [edge-rails.md](../../docs/fab/edge-rails.md). Asked in text A of R9.01 |
| Part to a routed tab, blog | "1.0mm from V-scores and 0.5mm from tab routes" | [panelization](https://jlcpcb.com/blog/pcb-panelization) | **Open for ANT1**, land 0.40 mm. The remark asks for no tab at the antenna; JLCPCB has not confirmed it |
| Chip to chip | 0201 and 0402: 0.15 mm; 0603 and 0805: 0.18 mm | [SMD spacing][s], "recommended minimum" | **h13** ____________ |
| Chip to QFN, chip to BGA | 1.0 mm | [SMD spacing][s] | **h13** ____________ |
| BGA to BGA | 2.0 mm | [SMD spacing][s] | **h13** U1 to UD1: ____________ |
| Any two bodies, blog | "minimum of 0.3 mm between adjacent component bodies" | [layout guide](https://jlcpcb.com/blog/pcb-layout-process-guide-2026-mastering-pcb-design) | DP40 to UW1: 0.14 mm on h12b |
| SMD to hand-soldered through-hole part | nothing found | | R6 and R4 beside DP40: **h13** ____________ |
| Placement accuracy for a module of 12 x 12 mm | no commitment found. Blogs speak of "±25 μm" for machines in general | [methods](https://jlcpcb.com/blog/pcb-assembly-methods-soldering) | not usable as a limit |

The blog figures are advice, not terms of the order.

## DP40

- **Soldering:** JLCPCB's part page for C50980 says "Assembly Type: Wave Soldering". Its [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) says that parts so marked "will be assembled manually". The draft quote of 29 Dec billed 200 joints by hand (5 boards x 40), $3.30, plus $3.61 labour and a $16.54 fixture. This shows the price class, not the method: the [capability page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) says "THT components are assembled using wave soldering".
- If a wave or a selective nozzle is used after all, JLCPCB's blogs ask 2.5 mm ([wave](https://jlcpcb.com/blog/mixed-technology-pcb-assembly-combining-smt-and-tht)) or 5 mm ([selective](https://jlcpcb.com/blog/selective-soldering)) to SMD parts. The board does not have that.
- **Body beside UW1:** C50980's drawing gives 5.0 ±0.1 mm. With the 0.14 mm gap, UW1's body tolerance of 0.05 and JLCPCB's hole position of 0.075 mm, the worst corner is -0.035 mm, before any placement error of UW1. That is with the header centred in its holes. Its pins are 0.64 mm square with the sides parallel to the edge, so in a 1.10 mm hole it can move 0.127 mm straight towards UW1 or away from it. Leaning towards UW1 leaves 0.01 mm at nominal sizes and -0.16 mm at the worst corner, or -0.24 mm with JLCPCB's largest hole of 1.23 mm; held away, the worst corner is +0.06 mm, or +0.02 mm with JLCPCB's smallest hole of 1.02 mm. As in row B24, "held away" counts the least play (across the pin's diagonal) and "leaning" the most. All of this is before UW1's placement error.
- **No better header in stock** (30 Dec, 07:41 to 08:06). Every 2x20 whose drawing was read is 5.0 mm nominal or wider, ±0.1 at best. The narrowest is Amphenol 67996, 4.83 ±0.13 mm: its 2x20 (C38148450) has stock 0, only the 2x10 (C464650) is there. Not read: the drawings of C5364405 (Wurth) and C18078221.
- Text for JLCPCB's assembly remark, with the sentences for TF1 and ANT1 268 characters. It names no gap, so it holds for every board. UW1 cannot move: the gap is 0.14 mm on h13 and h14. The field is "Other requirements" in the assembly's Advanced Options, at most 500 characters; the DP40 sentence was tried on 30 Dec. The page shows "Quote after review" for it, so its price is open.

> DP40 (40-pin header): fit after reflow, by hand. Seat it flat and hold it towards the nearest board edge, away from module UW1. TF1 (microSD): pin 1 at the silkscreen dot, card opening towards the board edge. ANT1 (chip antenna, top edge): pin 1 at the silkscreen dot.

- **h13** Gap DP40 to UW1, and how the open point was closed: ____________

## Rails and tabs

- JLCPCB adds rails: "5 mm process rails on two sides" ([after-sales FAQ](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq)). Below 70 x 70 mm it chooses the method itself ([terms][t] no. 14). The quote page enlarged the 65 x 30 mm board to 75 x 70 mm.
- V-cut does not suit this board: copper stands 0.30 mm from all four edges, JLCPCB asks 0.4 mm to the centre of a V-cut and 0.2 mm to a routed edge.
- Connectors overhang by 1.4 mm. JLCPCB's [panel guide](https://jlcpcb.com/blog/technical-guidance-v-cut-panelization-standards) asks for slots in the rail for such parts.
- Delivery Format stays "Single PCB". PCB Remark, 192 of 200 characters. Tried on a blank quote on 30 Dec, 09:28: the field holds all of it and the price does not change.

> Route all four board edges, no V-cut: copper is 0.3 mm from edge. USB-C, HDMI and FPC J1 overhang 1.4 mm: slot rails there. Use mouse-bite tabs away from connectors and antenna. Keep mask 1:1.

- "Keep mask 1:1" has nothing to do with the rails: see the mask openings in [fabrication.md](fabrication.md).
- **Delivery:** "By default, assembled PCBs will be delivered with edge rails attached." Removal on request with the order, for a fee ([edge rails](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order)). The field is "Depanel boards & edge rail before delivery", default No. Its help text, read on 1 Jan 2027, 08:49: "$1.4 service fee plus $0.3 per panel", one more day, done by hand, no grinding, "a risk of board damage, especially for mouse-bite panels", and for such boards the liability "is limited to a refund of the PCBA cost". The owner chooses, see README, step 5 of the order.
- JLCPCB has not answered or confirmed any of this. Its panel drawing comes with the order.

## Fiducials

Read by the JLCPCB agent on 1 Jan 2027, 08:13 to 08:15, the order form on 30 Dec 2026. Nothing was sent to JLCPCB.

- The board carries no fiducials of its own. Both-side assembly needs Standard, and there the [capability page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) calls edge rails and fiducials "Necessary". So the order says **Edge Rails/Fiducials: Added by JLCPCB**.
- **With rails from JLCPCB:** "if you select "Panel by JLCPCB" with the Edge Rails, fiducial marks and tooling holes will be added to the Edge Rails by default. Fiducial marks will not be added to each small piece in the panel." ([panels](https://jlcpcb.com/help/article/pcb-panelization)). For "Single PCB", which is ours, where the marks go is not stated by JLCPCB. Its [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) says "No, you don't have to. We'll add fiducial marks for SMT assembly."
- **Without rails:** the form has one field for both, with the choices "Added by JLCPCB" and "Added by Customer", none without. If the customer's file has none: "to avoid delays, we will help to add or modify them by default" ([terms][t] no. 5). Our board is below the 70 x 70 mm that Standard asks of a single board, so we expect rails in production in any case. "Without rails" can then only mean that they are taken off before delivery. Whether JLCPCB ever refuses such an order is not stated.
- Whether JLCPCB puts marks on both faces of its rails is not stated. Its [blog](https://jlcpcb.com/blog/fiducial-marks) says that a double-sided assembly must have them on both.
- Trial quote of h15f, 1 Jan 2027: with "Added by JLCPCB" the form says "The board size is modified to be 75mm*70mm as for Standard PCBA each side should be longer than 70mm and the edge rails should be added."
- **h13** The two fields on the quote of the release board: ____________

## Solderability

- JLCPCB's mask: opening 1:1 with the pad, bridge at least 0.10 mm at 1 oz in green ([capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)).
- CW29 (0201) keeps our general land, gap 0.18, length 1.10, width 0.40 mm. Murata's reflow land is 0.30 / 0.90 / 0.25 to 0.30, JLCPCB's library land 0.18 / 0.92 / 0.32.
- **CP26, h14 only:** C600583 (T520 polymer) has moisture level 3, C696794 before it level 1. KEMET allows at most 3 reflow passes with a peak of 260 C (T2076, 2026-12-03, p24 and p39); two-sided assembly takes 2. A reel open for more than 168 h has to be baked: JLCPCB's handling, not asked. The land does not change.
- **CP26, h14 only, placement angle:** JLCPCB's library footprint of C600583 has + on the other side than that of C696794, so the CPL gives it half a turn more. Seen in the preview of h14 on 30 Dec: the stripe is over pad 1 (+5V). To be seen again on the final board.
- Paste release and voiding were not calculated.

## To fill in

- **h13** Commit and SHA-256 of the board: ____________
- **h13** `tools/rescope/assembly.py`, and every pair under JLCPCB's table with its row: ____________
- **h13** Parts nearer than 1.0 mm to the edge, body and land: ____________
- **h13** Narrowest mask bridge: ____________
- **h13** Preview pictures of both faces, and the 46 parts with a direction in `rea/reviews/02.06.md`: ____________
- **h13** Pin 1 of ED30, ANT1 and TF1, and ED11, ED12, ED28, ED29 along their lands, in the preview: ____________

## What this does not show

The preview shows JLCPCB's drawing of a part at our angle. It does not show how the part lies in its reel. Only the production file and the first board do.

[t]: https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service
[s]: https://jlcpcb.com/help/article/minimum-spacing-for-smd-components
