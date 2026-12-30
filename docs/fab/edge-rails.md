# Board edge and tabs

Written by `tools/rescope/edge_rails.py --write`, do not edit. Board md5 f20de9aaee48a1a4edb37a3e02602c84.

**Open: 2.5 mm, JLCPCB's assembly terms, Notes on DFM no. 3: not met by 24 parts. Rails probably answer it; JLCPCB has not confirmed it (owner question 16).** Its words and addresses are in the head of the script.

## Places for the tabs

**For whoever checks the production file.** JLCPCB chooses where the tabs go. A tab of 3 mm in these places keeps 1.5 mm to every body and land, as its article on mouse bites advises, and to the clear area of the antenna, which is our choice. In mm, seen from the front with the USB and HDMI edge at the top: along the top and the bottom from the left corner, along the sides from the top corner. The corners are rounded, a tab needs a straight piece of the edge.

| Edge | Free from - to |
|---|---|
| top | 0 - 4.9, 54.8 - 65 |
| bottom | 0 - 5.6, 59.4 - 65 |
| left | 0 - 5, 25 - 30 |
| right | 0 - 7.2, 24.9 - 30 |

## Parts with the body nearer than 2.5 mm to the edge: 24

Body at the maker's largest size where it is on record. Minus: it stands over the edge. Our own rule at a routed edge is 0.5 mm for body and land.

| Part | Side | Edge | Body to edge, mm | Land to edge, mm | |
|---|---|---|---|---|---|
| R9 | back | bottom | 1.88 | 1.69 |  |
| RW22 | back | left | 1.09 | 1.05 |  |
| Y3 | back | left | 1.36 | 1.06 |  |
| CW27 | back | left | 1.88 | 1.65 |  |
| CU4 | back | top | 1.12 | 1.14 |  |
| CU7 | back | top | 1.14 | 1.14 |  |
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
| RH14 | front | top | 1.78 | 1.74 |  |
| U7 | front | top | 1.79 | 1.59 |  |
| ED7 | front | top | 1.88 | 2.08 |  |
| R10 | front | top | 1.92 | 1.73 |  |
| U6 | front | top | 1.94 | 1.94 | no body on record, its lands count |
