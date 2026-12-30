# Findings of the second reader on 02.03

**NOT SIGNED.** Read on h12b (md5 1b384b66453dce36730cd495c8ae3e21), 30 Dec 2026. Every number is in [index.md](index.md) and its drawings, which `tools/land_overlays.py` writes again on the final board. This page is written by hand. All numbers in mm.

**No wrong land, number or view.** Three doubts:

1. **U1 and UD1 have ball lands at the small end.** Neither maker gives a land.
   UD1: 0.348 for a 0.50 ball. The IPC-7351 table asks 0.40, allowed 0.35 to 0.45.
   U1: 0.254 for a 0.35 ball. The table has no row for 0.35. Its 20 % for the rows 0.50 and 0.30 gives 0.28 (our calculation).
   The joint works, with less margin. U1's paste opening has an area ratio of 0.64 with a 0.10 stencil. The usual limit is 0.66 (from memory).
2. **U2 and U61 have paste on 100 % of the exposed pad.** That can lift the part or trap voids. Split the opening, or ask JLCPCB whether they reduce it.
3. **DP40's housing stands 0.14 from UW1's body, before tolerances.** It lies over the outer 0.11 of UW1's pads 23 to 33, where solder stands. The nearest copper is 0.22 away.
   No short, but the header can sit tilted. Fit DP40 after UW1 and look at it on the first board.

## Mask, courtyards, neighbours

- The mask opening equals the land on almost every part. TI allows up to +0.05 or +0.07. So registration relies on JLCPCB's own mask rule.
- Courtyards are smaller than the lands on U2, U6, UW1, TF1, HDMI1, Q2, Q4, Q5, XS1, ED8, ED16, D17 and LW1. KiCad's courtyard check does not protect these.
- Measured instead, copper to copper between parts on one side: 0.13 at the least (CC7.2 to HDMI1.20, both GND), 0.152 between different nets (ED20 to ED27).
- C55's lands are 0.12 from Q2's moulding (nominal). U6's lands are 0.35 from TYPEC2's shell.

## Sources that are not the maker

- **IPC-7351 BGA table:** second hand, as printed at https://resources.altium.com/p/whats-your-bga-land-pattern-and-footprint. The standard was not at hand.
- **U2, U61, Q2:** land from KiCad's library 9.0.4, made by its IPC generator. Q2's sheet has no outline at all.
- **Q4, Q5:** KiCad's SOT-323_SC-70 is drawn by hand there, so it is no IPC proof. The ROHM outline decides: the leads are covered.
- **L3, LW1:** compared with the terminals of the maker's outline.
- JLCPCB's library lands could not be read (request refused).

## Limits

- The tolerance beside each drawing is the maker's. Etching, mask registration and placement of JLCPCB are not added up.
- The makers' numbers were typed from their drawings by one reader. Where the maker does not number the pins (J1, DP40, ANT1) the drawing says so.
