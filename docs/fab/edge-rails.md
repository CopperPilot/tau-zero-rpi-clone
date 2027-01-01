# Board edge and tabs

Written by `tools/rescope/edge_rails.py --write`, do not edit. Board md5 1980e4c392baadc932a66b8b8d022273.

**Open: 2.5 mm, JLCPCB's assembly terms, Notes on DFM no. 3: not met by 26 parts. Rails probably answer it; JLCPCB has not confirmed it in writing, which the owner asks for before the order (1 Jan, point D, R9.01).** Its words and addresses are in the head of the script.

## Places for the tabs

**For whoever checks the production file.** JLCPCB chooses where the tabs go. A tab of 3 mm in these places keeps 1.5 mm to every body and land, as its article on mouse bites advises, and to the clear area of the antenna, which is our choice. In mm, seen from the front with the USB and HDMI edge at the top: along the top and the bottom from the left corner, along the sides from the top corner. The rounded corners are left out. **The 1.5 mm are advice, no term of the order, and with so few places JLCPCB may not manage it. A tab elsewhere is a point to ask about. Refuse it only at the antenna, at a connector or on a part or land (README, order list).**

| Edge | Free from - to |
|---|---|
| top | 54.8 - 62 |
| bottom | none |
| left | none |
| right | 3 - 7.2 |

## Parts with the body nearer than 2.5 mm to the edge: 26

Body at the maker's largest size where it is on record. Minus: it stands over the edge. Our own rule at a routed edge is 0.5 mm for body and land.

| Part | Side | Edge | Body to edge, mm | Land to edge, mm | |
|---|---|---|---|---|---|
| R9 | back | bottom | 1.88 | 1.69 |  |
| RW22 | back | left | 1.09 | 1.05 |  |
| Y3 | back | left | 1.36 | 1.06 |  |
| CW27 | back | left | 1.88 | 1.65 |  |
| CU4 | back | top | 1.12 | 1.14 |  |
| CU7 | back | top | 1.14 | 1.14 |  |
| RE1 | back | top | 1.23 | 1.04 |  |
| RH12 | back | top | 1.23 | 1.20 |  |
| L2 | back | top | 1.78 | 1.73 |  |
| U3 | back | top | 1.83 | 1.08 |  |
| R44 | back | top | 2.43 | 2.40 |  |
| DP40 | front | bottom | 0.96 | 1.34 |  |
| J1 | front | left | -1.76 | 0.30 | stands over the edge by design |
| TF1 | front | right | -0.19 | 0.31 | the card goes in over the edge |
| RH4 | front | right | 1.56 | 1.53 |  |
| CH2 | front | right | 2.18 | 2.20 |  |
| TYPEC1 | front | top | -1.39 | 0.31 | stands over the edge by design |
| TYPEC2 | front | top | -1.39 | 0.31 | stands over the edge by design |
| HDMI1 | front | top | -1.18 | 0.38 | stands over the edge by design |
| ANT1 | front | top | 0.30 | 0.40 | **under our 0.5 mm** |
| CW29 | front | top | 0.73 | 0.50 |  |
| RH14 | front | top | 1.78 | 1.74 |  |
| U7 | front | top | 1.79 | 1.59 |  |
| ED7 | front | top | 1.88 | 2.08 |  |
| U6 | front | top | 1.94 | 1.94 | no body on record, its lands count |
| R10 | front | top | 2.02 | 1.83 |  |
