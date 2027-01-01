# Pinout: pin tables, land patterns and netlist

**DRAFT, NOT SIGNED.** Author: the author of the electrical tables. The fields are filled for the release board h15f.

Schematic read here: branch `fab/evidence` 71a6249. Per part, with document and page: [parts-audit.md](../../docs/fab/parts-audit.md).

## Settled now

**Pin tables (02.02).**

| Compared with a maker's pin table | Parts | By |
|---|---|---|
| Name of every pin, net, and for U1 and the three TPS22950 the place of every ball | 44 parts, 554 pins, all 284 balls of U1 among them | `tools/check_pinmaps.py` |
| Name of every pin | U8, U10, UD1 (96 balls), UW1 (47 lands), the inductors, CP26 | `pin_tables` of `rea/critical.json`, read by board.critical |
| Pitch of the contacts, and which pins carry 5 V, 3.3 V and GND | J1, DP40 | `tools/check_pinmaps.py` |
| Position in the maker's drawing, not only the number | every active part, connector and polarised part | by eye, `parts-audit.md`, column "Position checked" |

**Known differences, none of them changes a net:**
- H616 data sheet: AC_VRA1 stands at D17 in table 4-2 and at C17 in figure 7-1. We use C17, as the reference design does.
- UW1.37 and .38 are GPIO4 and GPIO3 in our symbol and NC in AMPAK's sheet. Both are open.
- D1, the footprint of U7 and pins 2 and 4 of XS1 have other names in the library. Cosmetic.
- UD1.F7 to F9: the supplier's symbol is wrong, ours follows Samsung's ball table.

**Netlist (02.04), counted on the release board h15f.** 259 components, 333 nets, 1182 pins.
- 114 nets have one pin. Each of these pins carries a no-connect mark: 47 on U1 (upper half of the DDR bus, Ethernet, audio, TV, free GPIO), 18 on UW1, the rest on 19 other parts. No net has one pin by accident.
- No net stays inside a single part.
- HDMI1: all 19 contacts agree with HDMI 1.3a, table 4-3.
- J1 is **not** the pinout of the Orange Pi Zero 2W: 5 V on 1, 12, 23 and 3.3 V on 9. The table is in [BRINGUP.md](../../firmware/BRINGUP.md).

**Land patterns (02.03).** 168 of the 242 fitted parts are held to a land pattern in `rea/critical.json`, each with its source; for some the source is a maker's drawing, for others our own choice, and the entry says which. The other 74: 48 capacitors and RW20 on standard 0201 to 0603 lands, most of them without a recommended land of the maker, LW1, and 24 parts compared by eye in `parts-audit.md` (U1, U2, U6, U61, HDMI1, J1, DP40, XS1, YW1, SW1, SW2, Q2, Q4, Q5, ED8, ED16, ED20 to ED27).

## Not verified by any document

| What | Why | What closes it |
|---|---|---|
| J1: which end is pin 1 | Han's drawing marks no contact 1. The end is our own choice, marked on the board | A loose part, BRINGUP.md |
| J1: contacts at the bottom | Settled by the drawing only: read from section A-A of the drawing: the lower spring arm, next to the board, has the raised contact points; not stated in words, not seen on a part. LCSC and JLCPCB list bottom contact too | Look at a loose part |
| DP40: numbering | The maker's drawing has none. Ours agrees with Raspberry Pi's published order, pin 1 at the SD end, inner row | View of the preview, square pad of pin 1 |
| U1: function of the DDR3 names (SA, SBG, SCS, SODT) | Not in the H616 data sheet. Taken from the reference design that boots | Memory test, BRINGUP.md section 5 |
| U2 and H616 figure 7-1: seen from above? | The views have no label. Read as top views from the package drawing | A second reader |
| UW1.21 and .23 | The sheet says only "internal buck generation pin" | Output of the buck, BRINGUP.md 11.8 |
| Lands of LW1 and of most passives | No recommended land in the documents read | JLCPCB's DFM report on the real files |
| Polarity of D1, D2, D17, CP26 as placed | No mark on the silkscreen | JLCPCB's preview, `assembly.md` |

## On the release board h15f

- Board: fab/release d4f81c73 (1 Jan 2027), MD5 1980e4c392baadc932a66b8b8d022273, SHA-256 2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13.
- `python tools/check_pinmaps.py`: exit 0, 554 of 554 pins mapped, largest ball position error 0.000 mm.
- `kicad-cli pcb drc --severity-all --schematic-parity`: 0 violations, 0 unconnected, parity 0.
- `pin_tables` (33) and `land_patterns` (31) of board.critical: no finding, pipeline v422. The gate itself is red for other reasons.
- `python -m pytest tools/test_fitted_parts_6l.py`: exit 0 with the pinned pipeline v422 at a64c094c, the same board file. At d4f81c73 itself the supplier pad map still had C51 and CS13 on the front; both are on the back. 2711fa7e corrected the record.
- Footprints that differ from the library: none, by the same DRC run with the project's libraries.
- Lands of UW1 and the keep-out of TF1 on the final copper: no finding in board.critical (`land_patterns`, `package_keepouts`).
- Second reading by a3bbfee8b8d12b761 on h15f, 1 Jan: all 1182 pins of the schematic have the same net on the board; the 50 connections between U1 and UD1 agree with the ball tables of both makers and with the reference design; DP40 agrees with Raspberry Pi's order. 0 differences. The only extra pad is U61.9, without a net. File: `/media/NG/tau-fab/dsreview/h15f-pinout-read.txt`, not in the repository. Not signed.
- **Open:** pin 1 end of J1, and the use of the DDR names of U1 in DDR3 mode, which no document of Allwinner read here gives: ____________

## What this does not show

- That a part from stock is the part of the sheet.
- That a cable for J1 has its contacts on the right side. Check pin 1 against the mark on the board before plugging one in.
- The size of the lands. The dimensioned overlay of each footprint is in [02.03](../reviews/02.03/index.md).
