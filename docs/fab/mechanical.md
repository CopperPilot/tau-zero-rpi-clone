# 3D check

Written by `tools/mechanical_check.py`, do not edit. Checklist item R6.12.

Measured in the STEP models of the parts, not on hardware. Coordinates and names as in [hard-constraints.md](hard-constraints.md).

**A standard Raspberry Pi Zero case does not fit, on either layout.** The HDMI opening is 5.10 mm off, the USB openings are made for micro USB, and
both layouts have parts on the back, where the Pi Zero has none. The rows named Case give the numbers.

## Layout M (n6l, unrouted base)

| Item | Limit or Pi Zero value | Board | Result |
|---|---|---|---|
| 3D models | one for every fitted part | 229 parts measured. Not on the board, taken from the library: L2, ED20, ED23, ED27, ED25, ED24, ED21, ED22, ED26, U10, U8, L3. Update these footprints from the library | **FAIL** |
| Heights on the front | at most 8.5 mm | 121 parts, tallest: DP40 8.54, HDMI1 3.25, TYPEC1 3.23, TYPEC2 3.23, J1 2.02 mm | PASS |
| Heights on the back | at most 2.0 mm | 108 parts, tallest: UW1 1.51, U1 1.25, L3 1.20, UD1 1.11, LW1 1.01 mm | PASS |
| Legs through the board | listed | DP40 1.40 mm out of the back | for information |
| HDMI1: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 0.70 mm | PASS |
| TYPEC1: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 1.36 mm | PASS |
| TYPEC2: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 1.36 mm | PASS |
| J1: beyond the board edge | listed | 1.43 mm | for information |
| TYPEC1: room for a plug of 12.35 x 6.5 mm | no part in it | free | PASS |
| TYPEC2: room for a plug of 12.35 x 6.5 mm | no part in it | free | PASS |
| TYPEC1 to TYPEC2: two plugs side by side | more than 12.35 mm, the widest plug USB allows (Figure 3-11) | 12.19 mm, -0.16 mm | **FAIL** |
| TYPEC1 to TYPEC2: distance USB recommends | 12.85 mm (Figure 3-79, informative) | 12.19 mm, not met, 0.66 mm short | for information |
| TYPEC2 to HDMI1: two plugs side by side | more than 13.18 mm: USB plug 12.35 mm, mini HDMI plug 14.0 mm (JAE) | 23.91 mm, +10.73 mm | PASS |
| H1: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | free, nearest land J1.26 on the front 3.07 mm | PASS |
| H1: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | none | for information |
| H1: other copper than GND under the head | listed, only solder mask is between it and the screw | none | for information |
| H2: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | D17 on the back 1.57, land D17.2 on the back 1.87, land CW21.2 on the back 2.03, CW21 on the back 2.27 mm | **FAIL** |
| H2: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | land D17.1 on the back 2.52, land CW21.1 on the back 2.61, land CW29.1 on the back 2.90, land CW29.2 on the back 2.90, land Q4.3 on the front 2.92 mm | for information |
| H2: other copper than GND under the head | listed, only solder mask is between it and the screw | Net-(D17-A) land D17.2 on the back 1.87 mm | for information |
| H3: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | free, nearest land J1.25 on the front 3.07 mm | PASS |
| H3: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | none | for information |
| H3: other copper than GND under the head | listed, only solder mask is between it and the screw | none | for information |
| H4: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | free, nearest land TF1.12 on the front 3.12 mm | PASS |
| H4: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | none | for information |
| H4: other copper than GND under the head | listed, only solder mask is between it and the screw | none | for information |
| TF1: path of the card | no part in it | free, 11.0 mm wide from the slot to the edge | PASS |
| TF1: card at its stop | still beyond the board edge, to be pushed by a finger | 0.29 mm beyond the edge, locked 1.09, ejected 5.09 | PASS |
| J1: latch, 3.52 mm high when open | no part over the housing | free | PASS |
| Case: HDMI opening | at most 0.46 mm off, opening 12.13 mm wide | 5.10 mm off. **Collides** | for information |
| Case: USB openings | made for micro USB, 8.8 x 3.8 mm | USB-C shell 8.94 x 3.23 mm, plug body up to 12.35 x 6.5 mm. **Collides** | for information |
| Case: space under the board | at most 1.7 mm with the floor of the base, so less than that inside. The Pi Zero has no parts there | 108 parts on the back, up to 1.51 mm: UW1 1.51, U1 1.25, L3 1.20, UD1 1.11, LW1 1.01, Y3 1.00, U8 1.00, D17 0.95. **Collide** with a floor thicker than 0.2 mm at the tallest | for information |
| Case: header | a lid with the header opening | 8.54 mm high, legs 1.40 mm out of the back. The closed lid is for a Pi without header | for information |
| Case: card and ribbon | Pi Zero positions | card -0.40 mm, ribbon +0.00 mm off. J1 reaches 1.43 mm over the edge, that of the Pi does not | for information |
| Case: posts | Pi Zero holes 2.75 mm | ours are 3.00 mm at the same centres | for information |

## Layout D (base5v, unrouted base)

| Item | Limit or Pi Zero value | Board | Result |
|---|---|---|---|
| 3D models | one for every fitted part | 228 parts measured. No model at all: U10 (no model). Not on the board, taken from the library: L3, U8, ED20, ED23, ED27, ED25, ED24, ED21, ED22, ED26. Update these footprints from the library | **FAIL** |
| Heights on the front | at most 8.5 mm | 39 parts, tallest: DP40 8.54, HDMI1 3.25, TYPEC1 3.23, TYPEC2 3.23, J1 2.02 mm | PASS |
| Heights on the back | at most 2.0 mm | 189 parts, tallest: L2 1.50, L3 1.20, Q4 1.18, U3 1.15, Q2 1.06 mm | PASS |
| Legs through the board | listed | DP40 1.40 mm out of the back | for information |
| HDMI1: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 0.70 mm | PASS |
| TYPEC1: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 1.36 mm | PASS |
| TYPEC2: mouth beyond the board edge | at least 0 mm, or the plug meets the board | 1.36 mm | PASS |
| J1: beyond the board edge | listed | 1.43 mm | for information |
| TYPEC1: room for a plug of 12.35 x 6.5 mm | no part in it | free | PASS |
| TYPEC2: room for a plug of 12.35 x 6.5 mm | no part in it | free | PASS |
| TYPEC1 to TYPEC2: two plugs side by side | more than 12.35 mm, the widest plug USB allows (Figure 3-11) | 12.19 mm, -0.16 mm | **FAIL** |
| TYPEC1 to TYPEC2: distance USB recommends | 12.85 mm (Figure 3-79, informative) | 12.19 mm, not met, 0.66 mm short | for information |
| TYPEC2 to HDMI1: two plugs side by side | more than 13.18 mm: USB plug 12.35 mm, mini HDMI plug 14.0 mm (JAE) | 23.91 mm, +10.73 mm | PASS |
| H1: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | free, nearest land TP8.1 on the back 2.79 mm | PASS |
| H1: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | land TP8.1 on the back 2.79 mm | for information |
| H1: other copper than GND under the head | listed, only solder mask is between it and the screw | none | for information |
| H2: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | free, nearest ED8 on the back 2.85 mm | PASS |
| H2: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | ED8 on the back 2.85, land ED8.2 on the back 2.86 mm | for information |
| H2: other copper than GND under the head | listed, only solder mask is between it and the screw | none | for information |
| H3: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | land R9.1 on the back 1.72, R9 on the back 1.87, land R9.2 on the back 2.11, land Y3.7 on the back 2.39, land Y3.8 on the back 2.43, land Y3.6 on the back 2.45 mm | **FAIL** |
| H3: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | Y3 on the back 2.59, land Y3.9 on the back 2.66 mm | for information |
| H3: other copper than GND under the head | listed, only solder mask is between it and the screw | Net-(DP40-Pin_10) land R9.1 on the back 1.72 mm, UART0_RX_PH1 land R9.2 on the back 2.11 mm, unconnected-(Y3-NC-Pad6) land Y3.6 on the back 2.45 mm | for information |
| H4: M2.5 screw head, both faces | no body or land within 2.5 mm of the centre, head 5.0 mm (ISO 7045) | land C4.2 on the back 1.72, C4 on the back 1.85, land C4.1 on the back 2.07 mm | **FAIL** |
| H4: between head and courtyard | 2.5 to 2.95 mm, the courtyard of MountingHole_2.7mm_M2.5 | none | for information |
| H4: other copper than GND under the head | listed, only solder mask is between it and the screw | +3V3 land C4.1 on the back 2.07 mm, +3V3 via on the front 2.11 mm, +3V3 via on the back 2.11 mm, +3V3 track on the front 2.18 mm | for information |
| TF1: path of the card | no part in it | free, 11.0 mm wide from the slot to the edge | PASS |
| TF1: card at its stop | still beyond the board edge, to be pushed by a finger | 0.29 mm beyond the edge, locked 1.09, ejected 5.09 | PASS |
| J1: latch, 3.52 mm high when open | no part over the housing | free | PASS |
| Case: HDMI opening | at most 0.46 mm off, opening 12.13 mm wide | 5.10 mm off. **Collides** | for information |
| Case: USB openings | made for micro USB, 8.8 x 3.8 mm | USB-C shell 8.94 x 3.23 mm, plug body up to 12.35 x 6.5 mm. **Collides** | for information |
| Case: space under the board | at most 1.7 mm with the floor of the base, so less than that inside. The Pi Zero has no parts there | 189 parts on the back, up to 1.50 mm: L2 1.50, L3 1.20, Q4 1.18, U3 1.15, Q2 1.06, LW1 1.01, Y3 1.00, U8 1.00. **Collide** with a floor thicker than 0.2 mm at the tallest | for information |
| Case: header | a lid with the header opening | 8.54 mm high, legs 1.40 mm out of the back. The closed lid is for a Pi without header | for information |
| Case: card and ribbon | Pi Zero positions | card -0.40 mm, ribbon +0.00 mm off. J1 reaches 1.43 mm over the edge, that of the Pi does not | for information |
| Case: posts | Pi Zero holes 2.75 mm | ours are 3.00 mm at the same centres | for information |

## Sources

- USB Type-C Cable and Connector Specification R2.0, August 2019, Figure 3-11 (p57-58) and Figure 3-79 (p136, informative)
- ISO 7045:2011 Table 1: head of an M2.5 pan head screw, 5.0 mm at most
- Mini HDMI plug 14.0 x 8.4 mm: JAE DC2 cable plug as reported in 2008, https://www.electronicspecifier.com/products/cables-and-connecting/mini-hdmi-connectors-from-jae. One maker's plug, not a limit of a standard
- Raspberry Pi Zero case, https://datasheets.raspberrypi.com/case/raspberry-pi-zero-case-mechanical-drawing.pdf. Its drawing gives the widths of the openings. Heights were read off its front view, about +/-0.2 mm. It gives no inner heights and no wall thickness
- Hirose DM3 series 2017.1 p3 (card positions); HanElectricity 05A20LXX rev A (latch); height limits: rea/spec.yaml, board.max_component_height_mm
- Models of U8, U10, L2, L3, LP1-LP3 and ED20-ED27: tools/simple_models.py, with the data sheet of each
