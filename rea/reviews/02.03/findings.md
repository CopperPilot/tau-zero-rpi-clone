# Findings of the second reader on 02.03

**NOT SIGNED.** Read on h12b (md5 1b384b66453dce36730cd495c8ae3e21) and again on the rehearsal board h14 (md5 43e7134c15531fd5d3220aa7164365e2, fab/trial-h14 01bd302), 30 Dec 2026, and on the release board h15f (md5 1980e4c392baadc932a66b8b8d022273, fab/release d4f81c7), 1 Jan 2027. Every number is in [index.md](index.md) and its drawings, which `tools/land_overlays.py` writes again on the final board. This page is written by hand. All numbers in mm.

**No wrong land, number or view.** Three doubts are left (1, 3 and 4), one is cured (2). What changed from h14 to h15f is under "The release board".

1. **U1 and UD1 have ball lands under IPC-7352's least.** Neither maker gives a land. The least is 25 % under the ball, second hand (see Sources).
   - UD1: 0.350 for a 0.50 ball, 30 % under it. Least 0.375, nominal 0.40.
   - U1: 0.256 for a 0.35 ball, 27 % under it. Least 0.2625, nominal 0.28. This is a miss of 0.007.
   - The joint works, with less margin. U1's paste opening is 0.300 since h14, area ratio 0.75 with a 0.10 stencil. TI recommends 0.66 or more (SPRAA99C). It was 0.256 and 0.64 before.
   - U1: another board works with 0.254. UD1: no working board we found has a land as small as ours. See "Lands on other boards".
2. **Cured in h14: U2 and U61 had paste on 100 % of the exposed pad.** Now U2 has 4 windows of 0.66 x 0.66 (64 %), U61 has 12 of 0.85 x 0.90 (63 %).
3. **DP40's housing stands 0.14 from UW1's body, before tolerances.** It lies over the outer 0.11 of UW1's pads 23 to 33, where solder stands. The nearest copper is 0.22 away.
   No short, but the header can sit tilted. Fit DP40 after UW1 and look at it on the first board.
4. **TF1's land is not proven for the part we order.** That is C49260564, DM3AT-SF-PEJM5(21). No drawing of the (21) was found. The land is that of the sister part C114218, and it fits that drawing.
   The first proof is the part itself on the first board.

## The release board

Against h14, by `tools/land_overlays.py`: 48 footprints, 263 parts, 0 faults. No land, mask or paste opening changed. Parts that are new or on another land:

| Parts | Land | Result |
|---|---|---|
| RS10-14 (C295718), RW11-15 (C77623) | R_Yageo_RC0201 | Yageo's own land, the same series as the other resistors |
| CS5, CS7, CS22 (C5140319), CS11, CS14, CP12 (C2981729), CS9, CS10 (C2169138) | C_0201_0603Metric_C335103 | Bodies +/-0.09. The land is inside Murata's range for that. CS9 and CS10: length 0.05 over Taiyo Yuden's own range, see below |
| CS8 (C161457) | C_0201_0603Metric | Same body as the part before it |
| TF1 (C49260564) | unchanged | not proven, point 4 |

- Nearest copper between two parts: 0.13 (CC7.2 to HDMI1.20, both GND), 0.152 between different nets (ED20 to ED27), as on h14. The ten new resistors stand 0.20 apart.
- Nearest other copper to a ball land: U1 0.1005, UD1 0.1015. JLCPCB asks 0.10.

## CS9 and CS10: Taiyo Yuden's own land

| | Gap | Length of a land | Width |
|---|---|---|---|
| **Ours**, C_0201_0603Metric_C335103 | 0.29 | **0.35** | 0.40 |
| Taiyo Yuden, type 0603, reflow | 0.20 to 0.30 | 0.20 to 0.30 | 0.25 to 0.40 |
| Murata, 0603M with +/-0.09 | 0.23 to 0.30 | 0.25 to 0.35 | 0.30 to 0.40 |

- Source: Taiyo Yuden specification No. MLRME220S0228, 12 April 2023, for MSASL063AB5105KF1A01, page 20 (PDF page 21), "Recommended land dimensions", reflow: [LCSC copy](https://atta.szlcsc.com/upload/public/pdf/source/20230504/8603A8BB7D27D1CAA6DE5718788EC569.pdf). Specification MLRME220E0193 (2022) and an older catalogue (RS, 2008, type 063) give the same three ranges.
- It is a sheet of the same series and case, not of our part MSASL063BC6474KFNB33. The LCSC sheet of our part (C2169138, 3 pages) has no land. The maker's product page links a land drawing (DXF) and a dimensions sheet; neither could be downloaded.
- **Gap and width fit. Our land is 0.05 longer at the outer end.** In my view acceptable, for the signer to decide: the joint cannot miss the land, it only gets more solder. Taiyo Yuden calls its table examples "to prevent excessive solder amounts", because too much solder can crack the chip when the board bends.
- Its table is for the case in general. It notes that the land may differ with the size tolerance of the product. That sheet's part has +/-0.05, ours +/-0.09.
- The land before this one, C_0201_0603Metric, was further off: gap 0.18, length 0.46.

## UD1: what the memory makers say

- **Samsung K4B4G1646E:** ball and outline only. The sheet has no land and no board advice.
- **Micron MT41K128M16JT** (same 96 balls, 0.45 ball): the sheet says "Dimensions apply to solder balls post-reflow on 0.35 SMD ball pads". That is the pad on Micron's package, not advice for the board. Our 0.350 is as large as that pad, so the joint is about even on both sides, if Samsung's pad is alike. Samsung does not give it.
- Micron's guide CSN-33 and note TN-12-25 could not be read (the site refused the request). They may give a land.
- **TI SPRAA99C table 2-1** (its own nFBGA, 0.80 pitch): land 0.40, mask 0.50. KiCad's library has 0.36 for FBGA-96.
- So no memory maker's text that we could read asks for 0.35 to 0.45, and none backs 0.350 either.

## Lands on other boards

Read from the public board files on 30 Dec 2026. Diameter of the land, and how far the mask opens past it on each side.

| Board | H616 land / mask | 96-ball DDR3 land / mask | Does it work? |
|---|---|---|---|
| **Ours, h12b to h15f** | 0.256 / 0 | 0.350 / 0 | - |
| YuzukiHD Chameleon, Gerber 2022-09-27, commit 611f6246 | **0.254** / +0.050 | **0.356** / +0.102 | On sale. README: DRAM tested |
| Kononenko-K H616_DDR3, commit 94fe1071 | 0.350 / 0 | 0.400 / 0 | Boots Linux, no stress test (its author, issue 2) |
| Olimex A64-OLinuXino Rev H, STMP157-OLinuXino-LIME2 Rev B1, commit 85eee9c1 | - | 0.400 / +0.050 | Olimex's released files |


What the Chameleon proves, and what not:

- **U1 is covered:** ours is 0.256, theirs 0.254. **UD1 is not covered:** ours is 0.350, theirs 0.356. The difference is 0.006, but ours is the smaller one. Growing UD1 to 0.356 would bring 4 balls to 0.099 from other copper, just under JLCPCB's 0.10.
- **It supports the land diameter, not our joint.** Its mask opens 0.050 and 0.102 past the land on each side, ours opens 1:1. With JLCPCB's +/-0.02 the mask can cover part of our land's edge. Its paste for U1 is 0.304, ours is 0.300 since h14.
- **"Tested" is a short test:** a kernel and a small initramfs loaded over USB (FEL). The README says the full image was not booted. Nothing is said about solder yield or life.
- Nothing shows that the boards on sale were made from this Gerber of 2022.

Other notes:

- Mask 0 is the value in the board file. What the fab makes of it shows only in its production file.
- Chameleon prints U1's paste through 0.304, wider than its land. That is an area ratio of 0.76 with a 0.10 stencil. Ours is 0.75 since h14.
- Bogdan8266/h616-board (0.31 and 0.40) is untested by its own README, so it is no proof. MangoPi: no public board file found.
- JLCPCB: BGA lands of 0.20 and up, 0.20 to 0.25 only with ENIG, 0.10 from land to track (0.09 at the least). U4, U5 and U9 have 0.20, so the board needs ENIG.

Room on h12b if the lands grow (not repeated on h15f), against JLCPCB's 0.10 from a BGA land to other copper (0.09 at the least):

| Land | Balls that end under 0.10 | Balls that end under 0.09 |
|---|---|---|
| UD1 0.375 | 16 of 96 | 4 |
| UD1 0.40 | 21 of 96 | 18 |
| U1 0.262 | 7 of 284 | 0 |

## Tolerance stack

All values are in the index, section "Tolerance stack". No terminal can miss its land and no pin jams in its hole, with every tolerance added.

- **24 footprints are under IPC's least somewhere.** For 15 of them the land is the maker's own or in the maker's range, so the maker accepts the smaller fillet. The other nine: Q2, Q4 and Q5, U1, U2, U6, U61, UD1, ED11 and ED12, and the 0201 capacitors on KiCad's land (CD2 and others). An earlier version of this page said 18 and six: it counted three lands as the maker's own that differ from them.
- 0201 on KiCad's land: heel 0.036 under the least. ED11, ED12: side 0.019 under. Small.
- U6: toe 0.065, heel 0.110, side 0.025 under the least, at pads 2 and 5. Those lands follow TI's drawing; only the corner lands of U6 are larger than TI's.
- U2, U61: heel 0.050 and 0.046 under the least. U2 also toe 0.021 and side 0.008. Small.
- Q4, Q5: toe 0.015 under the least. The lead tolerance is assumed.
- Q2: heel 0.37 under the least, because JEDEC allows feet that reach far in and the land ends before them. At least 0.325 of each foot lies on the land. AOS gives no outline.
- **Smallest overlaps:** ANT1 0.025, C335103 group 0.035, RC0201 0.060. All three lands are the maker's. These numbers add every tolerance and are unlikely.
- **Shell pegs of TYPEC1 and TYPEC2:** 0.02 play in the smallest hole. The holes are the maker's.
- Not in the stack: exposed pads, and the shell lands of TF1 and J1. The tail ends of J1 and TF1 are not tied to the lands by the maker, so only their sides are given.

Assumed, not published by JLCPCB: land edges lose 10 % of the narrow side, 0.025 at most, and parts sit up to 0.05 off. Turning of a part is not included.

## Mask, courtyards, neighbours

- The mask opening equals the land on almost every part. JLCPCB's capability page allows 1:1 since its new exposure machines of June 2025, and asks 0.09 between a mask opening and a neighbouring track.
- **Do not widen the mask of U1 and UD1.** Their nearest track or pad is 0.10 away, so +0.05 a side would leave 0.05, under the 0.09.
- JLCPCB does not say whether it widens a 1:1 opening itself. Its blog gives +/-0.02 for the mask's place. Ask for "do not change the mask" in the order remark and look at the production file.
- Courtyards are smaller than the lands on U2, U6, UW1, TF1, HDMI1, Q2, Q4, Q5, XS1, ED8, ED16, D17 and LW1. KiCad's courtyard check does not protect these.
- Measured instead, copper to copper between parts on one side: 0.13 at the least (CC7.2 to HDMI1.20, both GND), 0.152 between different nets (ED20 to ED27).
- C55's lands are 0.12 from Q2's moulding (nominal). U6's lands are 0.35 from TYPEC2's shell.

## Sources that are not the maker

- **IPC's least goals and ball table:** second hand, as KiCad's footprint generator quotes them (gitlab.com/kicad/libraries/kicad-footprint-generator, commit c3da0338, src/kilibs/config/ipc_configs). The standards were not at hand. An older print of the ball table allows 0.35 to 0.45 for a 0.50 ball: https://resources.altium.com/p/whats-your-bga-land-pattern-and-footprint
- **JLCPCB:** https://jlcpcb.com/capabilities/pcb-capabilities, read 30 Dec 2026.
- **U2, U61, Q2:** land from KiCad's library 9.0.4, made by its IPC generator. Q2's sheet has no outline at all.
- **Q4, Q5:** KiCad's SOT-323_SC-70 is drawn by hand there, so it is no IPC proof. The ROHM outline decides: the leads are covered.
- **L3, LW1:** compared with the terminals of the maker's outline.
- JLCPCB's library lands could not be read (request refused).

## Limits

- Registration of the solder mask is not in the stack.
- **Polarity is not seen here.** On a part with two lands, exchanged pins look like a part turned by 180 degrees (D1, D2, D17, CP26). `tools/test_fitted_parts_6l.py` checks pin names and nets of all four (D1, D2, D17: cathode, CP26: plus). Checklist page 02.06 lists the polarity of the parts, and JLCPCB's preview must show it.
- A miss of IPC's least by 0.005 or less is not reported.
- The makers' numbers were typed from their drawings by one reader. Where the maker does not number the pins (J1, DP40) the drawing says so.
