# Fabrication: stack, drills, vias in pads and copper against JLCPCB's limits

**DRAFT, NOT SIGNED.** Author: the JLCPCB agent. Lines marked **h13** are filled on the final commit. Limits read again on 30 Dec 2026, 08:07, from JLCPCB's [capability page][c].

## The build

- **JLC06101H-1080B, 6 layers, 1.0 mm.** F.Cu / 1080 0.0764 / In1 / core 0.3 / In2 / 3313 0.0918 / In3 / core 0.3 / In4 / 1080 0.0764 / B.Cu. Outer copper 0.035, inner 0.0152 mm. Published at https://jlcpcb.com/impedance under "1.0mm".
- These figures add up to 0.975 mm without solder mask. JLCPCB's thickness tolerance is ±10 %: 0.90 to 1.10 mm for a 1.0 mm board.
- The owner accepted 1.0 mm. The board file, the fab files, the impedance table, the preview and the quote all have to say 1.0 mm.
- **Surface finish must be ENIG.** U4, U5 and U9 have ball lands of 0.20 mm, and JLCPCB's page says "0.2mm-0.25mm BGA pad diameter requires ENIG". The board file says ENIG. **The quote page starts with OSP for 6 layers, so ENIG has to be chosen by hand.** Price on 30 Dec, 09:24, 5 boards, 1.0 mm, 0.15 mm vias: "Surface Finish" $17.20 against $0.00 with OSP. The full quote of 29 Dec added an "ENIG Area Surcharge" of $0.12.
- **The options can be ordered together.** On 29 Dec the quote page took, for a draft of layout D: 1.0 mm, JLC06101H-1080B, impedance control ±10 % (±5 ohm up to 50 ohm), ENIG 1 u", vias 0.15 mm / (0.25/0.3 mm), "Epoxy Filled & Capped". The page itself added FR4 TG155 and the 4-wire Kelvin test. PCB price $204.77 for 5 boards. This is not the quote of the release board.

## Limits

| Item | JLCPCB, multilayer, 1 oz | Ours by design | Measured |
|---|---|---|---|
| Track and gap | 0.09 / 0.09 mm | 0.09 / 0.09 mm | **h13** ____________ |
| Track width tolerance | ±20 % | none, a tolerance [1] | |
| Via hole / diameter | 0.15 / 0.25 mm, 0.30 preferred | 0.15 / 0.30 mm at least | **h13** ____________ |
| Ring of plated part holes and slots | 0.15 mm absolute minimum, 0.20 recommended | 0.20 mm, warning below; error below 0.15 (`process_checks.py`) | **h13** ____________ |
| Via hole to via hole | 0.2 mm | 0.2 mm | **h13** ____________ |
| Part hole to part hole | 0.45 mm | 0.45 mm, plated or not (`process_checks.py`) | **h13** ____________ |
| Via hole to part hole or slot, any net [3] | no row; 0.2 mm is its row for two via holes | 0.2 mm, plated or not (`process_checks.py`) | **h13** ____________ |
| Via hole to track | 0.2 mm | 0.2 mm | **h13** ____________ |
| Inner via hole to copper | 0.2 mm | 0.2 mm | **h13** ____________ |
| Inner part hole to copper [2] | 0.3 mm | 0.3 mm to tracks, vias and fills on In1 to In4 (`process_checks.py`); tracks and fills also in the `.kicad_dru` | **h13** ____________ |
| Part hole to track [2] | 0.28 mm, 0.35 recommended | 0.28 mm on F.Cu and B.Cu (`process_checks.py` and `.kicad_dru`) | **h13** ____________ |
| Land to track of another net, no ball | 0.1 mm, "stay well above if possible" | 0.1 mm on all six layers (`process_checks.py`); the DRC asks 0.09 | **h13** ____________ |
| Ball land to track | 0.1 mm, 0.09 at least on multilayer | 0.1 mm (`process_checks.py`) | **h13** ____________ |
| SMD land to land, different nets | 0.15 mm | 0.15 mm (`process_checks.py`) | **h13** ____________ |
| Same-net track spacing | 0.25 mm | see `same_net.py` | **h13** ____________ |
| Mask bridge | 0.10 mm, green | 0.10 mm (gate `fab.mask_web`, run by `review_package.py` on the plots) | **h13** ____________ |
| Mask opening to a neighbouring track | 0.09 mm | 0.09 mm (`process_checks.py`) | **h13** ____________ |
| Mask opening to a fill or via land | no row, "neighboring traces" only | 0.09 mm by our stricter reading (`process_checks.py`) | **h13** ____________ |
| SMD land, no ball | 0.25 x 0.25 mm | 0.25 mm (`process_checks.py`) | **h13** ____________ |
| Legend shapes | 0.15 mm wide | 0.15 mm, pin 1 marks also on the plot (`legend_widths.py`) | **h13** ____________ |
| Whose pin 1 a mark shows | the silkscreen goes before the CPL ([help page](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly)) | its own pin 1 is the nearest land on that side (`mark_owner.py`) | **h13** ____________ |
| Web in a fill | no row; 0.09 mm is its row for tracks | 0.09 mm by our reading (`fill_webs.py`) | **h13** ____________ |
| Plated slot width | 0.35 mm | 0.35 mm, and at least twice as long as wide (`process_checks.py`) | **h13** ____________ |
| Hole position, hole size | ±0.075 mm, +0.13 / -0.08 mm | none, a tolerance [1] | |
| Routed outline | ±0.2 mm, ±0.1 mm "Precision" | none, a tolerance [1]; copper stands 0.30 mm from the edge | |

[1] A tolerance says how far the made board may differ from the files. No distance on our board can break it, so there is no check.

[2] Words of the [capability page][c], section "Traces", read on 31 Dec 2026, 03:03: "Inner layer PTH pad hole to copper clearance | 0.3mm" and "PTH to Track | 0.28mm | 0.35mm is recommended, minimum 0.28mm".

[3] KiCad's `hole_to_hole` leaves out slots: the source of 10.0 says "Slots are generally milled _after_ drilling, so we ignore them". JLCPCB's page says "Plated slot is made by drill tools." A small trial board with `kicad-cli` 10.0.4 and bores 0.05 mm apart agreed: round part holes, plated or not, and pairs of vias were found, on one net too; a plated slot was not. **Before figures**, board h15f, MD5 1980e4c3, withdrawn: HDMI1.20 0.016 mm, TYPEC2.1 0.112 and 0.129 mm, all GND vias at GND slots.

- **Before figures**, board h15f, MD5 1980e4c3, withdrawn, read from its Gerbers by the second reader: 73 places from a land to a track of another net between 0.0900 and 0.0993 mm, none at a ball, 39 of them at DP40. Four fills or via lands on B.Cu stood under 0.09 mm from a mask opening, the least 0.0638 mm at ED3.2. Until 1 Jan no check of ours asked either.
- We measure from the wall of the hole as drawn, not from its ring. **Not stated by JLCPCB:** whether it means the finished or the drilled hole, whether planes count as copper, and whether slots count as holes. We take planes and slots (HDMI1, TYPEC1, TYPEC2) as included.
- JLCPCB's [article on plated holes](https://jlcpcb.com/blog/pcb-pth) says "Anti-pad clearance in internal planes should be at least 0.2 mm". That is general advice and less strict. We hold the 0.3 mm.
- Until 31 Dec our files asked for 0.20 mm only, the value for vias. **Before figures**, trial board MD5 edce0245, withdrawn: 97 places under the limit, counted once per hole, net and layer: In1 31, In2 14, In3 30, In4 22. The least was 0.2005 mm, a fill at DP40.1. One was a track: I2C2_SDA on In3, 0.220 mm from DP40.23. None on F.Cu or B.Cu; the least there was 0.2998 mm.
- KiCad's rule leaves out vias, because it would measure from the via's hole to the land of the part. Only `process_checks.py` has them.
- The same board had one mask opening too near to a track: U4.A2, 0.080 mm to USB1_VBUS on B.Cu. The opening is 0.025 mm wider than the land there.

## Vias in pads

- JLCPCB fills with epoxy and plates over. By its page this is the default from 6 layers up, for vias of 0.15 to 0.55 mm, and vias may stand in BGA pads.
- 0.15 mm through 1.0 mm is an aspect ratio of 6.7 to 1.
- **Via wider than its land, outside U1 and UD1.** JLCPCB's [via-in-pad guide](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) says "the via size must not exceed the pad size". It speaks of BGA pads, so we hold it at U1 and UD1 (`ball_vias.py`) and name the other places here. Board h15f, MD5 1980e4c3, withdrawn: 35 places, counted on its Gerbers by the second reader and by us on the board file. At all 35 the bore lies inside the land and the via has the net of the land. What the wider ring does: it widens the copper beside the land. Distances to other copper are checked with the ring, the ring lies under the mask outside the opening.

  | Land, narrow side | Via | Lands |
  |---|---|---|
  | 0.20 mm | 0.40/0.20 | ED10.5 |
  | 0.20 mm | 0.35/0.15 | HDMI1.4 |
  | 0.20 mm | 0.30/0.15 | HDMI1.7, .13, .19; U2.2 (two vias), .8, .16, .17, .20; ED7.4; ED9.1; ED10.1; ED15.1, .2, .4, .5 |
  | 0.25 mm | 0.30/0.15 | U6.8, .9 |
  | 0.30 mm | 0.35/0.15 | CD13.1, .2 |
  | 0.30 mm | 0.40/0.20 | CS16.2 |
  | 0.30 mm | 0.45/0.25 | CC8.1, CW26.2 |
  | 0.35 mm | 0.45/0.25 | CP11.2, CS14.1, R39.1, RW10.2, R49.1, RH14.1, RP4.1 |
  | 0.40 mm | 0.45/0.25 | CP13.2, ED2.2, Y3.7 |

  **h13** The same list on the final board: ____________
- **h13** Every via that touches a land, from `board.via_lands` and `process_checks.py`: ____________

## Mask openings at ball lands

- The [capability page][c] says "Pad size:soldermask opening can be 1:1". JLCPCB's [mask guide](https://jlcpcb.com/blog/pcb-solder-mask-expansion-guide) gives for fine-pitch BGA pads "1:1 (0 mm) supported via LDI (±0.02 mm)" and elsewhere "±0.02–0.025 mm". The registration comes from that guide, not from the capability page.
- Nothing found says that JLCPCB widens a 1:1 opening on a multilayer board, and nothing promises that it does not. For openings smaller than the land it does say so: unless told, they "will be enlarged" ([article](https://jlcpcb.com/help/article/How-to-Order-Boards-with-Solder-Mask-Defined-Pads), 24 Apr 2025). Compare the openings in the production file.
- **The openings of U1 and UD1 must stay 1:1.** The capability page asks for "at least 0.09 mm clearance between soldermask openings and neighboring traces". On h12b the nearest copper is 0.10 mm from the land (`rea/reviews/02.03/findings.md` on fab/land-overlays), so 0.05 mm more on each side would leave 0.05 mm.

## Edges

- The outline is routed, not V-cut: copper stands 0.30 mm from all four edges, JLCPCB asks 0.2 mm to a routed edge and 0.4 mm to the centre of a V-cut. The PCB remark asks for it, see [assembly.md](assembly.md). JLCPCB has not confirmed it.
- **h13** Least distance from copper to the edge: ____________

## Rehearsal on h12b (not the board to be ordered)

30 Dec 2026, board MD5 1b384b66:

- 829 vias: 607 of 0.15/0.30, 60 of 0.15/0.35, 55 of 0.20/0.40, 1 of 0.20/0.45, 106 of 0.25/0.45 mm. Narrowest track 0.09 mm.
- `process_checks.py`: PASS. Least slot ring 0.20 mm, no drill across a land's edge, no ball land nearer to a track than allowed.
- `ball_vias.py`: PASS. No via in a ball land of U1 or UD1; least gap from a bore to a ball land 0.101 mm, 0.1 needed (UD1.P1).

## JLCDFM

- No run on this board yet. The one of [28 Dec](../../docs/fab/jlc-check-2026-12-28/README.md) was layout M, unfinished, and 1.6 mm thick. Its counts say nothing about the release board.
- It showed how to read the tool: at most 50 results per layer and check, and presets stricter than the capability page. It also takes vias in small SMD pads for part holes with thin rings. Each finding needs its own answer.
- **"tht to smd"** (SMD parts under 2.03 mm from a plated hole): explained in [COMMON_ROWS.md](../../docs/fab/COMMON_ROWS.md), "SMD parts beside plated holes", with process, sides and distances for DP40, TYPEC1, TYPEC2 and HDMI1. On h12b our own count, added up per connector, is 69 on the back and 21 on the front; a part near two connectors counts twice. JLCDFM's list can be cut off, so compare it with our count and not the other way round.
- **h13** "tht to smd": JLCDFM's count against ours, per connector and side: ____________
- **h13** Run on the release archive, PCB and SMT, with date, counts and an answer for each category: ____________

## To fill in

- **h13** Least distance from a ball land of U1 and UD1 to other copper: ____________
- **h13** Commit, SHA-256 of the board and of the Gerber zip: ____________
- **h13** Drill map: every plated drill from F.Cu to B.Cu, no blind, buried or laser drill, NPTH unplated: ____________
- **h13** `process_checks.py`, `ball_vias.py`, `same_net.py`, `board.jlc_6l`: ____________
- **h13** Quote page of the release board: thickness 1.0 mm, Layer Stackup JLC06101H-1080B (the page starts with "No requirement"), surface finish ENIG, via option, "Confirm Production file": ____________

## What this does not show

JLCPCB's limits are what it sells, not a yield. Nobody at JLCPCB has looked at the board yet: CAM review, the impedance table and the panel come with the order.

[c]: https://jlcpcb.com/capabilities/pcb-capabilities
