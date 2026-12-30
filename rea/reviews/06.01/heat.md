# 06.01 Heat by device, and the energy balance

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
**How the heat divides between the devices is assumed.** No maker publishes the efficiency of the AXP313A, nor the power of the H616 by block. Sources: `tools/rescope/field.py` (loads), `five_volt.py` (balance), TABLES.md 1c and 5.

## Heat by device, W

| Device | Idle | Four busy cores | The same, radio and HDMI | Everything, 1008 MHz, SYS 0 / 1.5 W | Everything, 480 MHz, SYS 0 / 1.5 W |
|---|---|---|---|---|---|
| U1 SoC | 0.55 | 1.19 | 1.19 | 1.97 / 3.47 | 1.25 / 2.75 |
| UD1 memory | 0.10 | 0.15 | 0.15 | 0.42 | 0.42 |
| U2 PMIC with LP1 to LP3 | 0.19 | 0.26 | 0.26 | 0.60 / 0.97 | 0.42 / 0.79 |
| U3 with L2 | 0.05 | 0.08 | 0.08 | 0.34 | 0.34 |
| UW1 radio | 0.08 | 0 | 0.42 | 1.06 | 1.06 |
| TF1 card | 0 | 0 | 0 | 0.66 | 0.66 |
| U8 with L3 | 0 | 0 | 0.11 | 0.32 | 0.32 |
| U6 | 0 | 0 | 0 | 0.22 | 0.22 |
| U4 | 0 | 0 | 0 | 0.01 | 0.01 |
| Copper | 0 | 0 | 0 | 0.25 | 0.25 |
| **Sum** | **0.97** | **1.68** | **2.21** | **5.84 / 7.71** | **4.94 / 6.82** |
| Total comes from | a similar board, measured (N1) | the same, scaled to 1008 MHz | 0.53 W added, assumed | data sheet and guide maxima | the same |

A 0 in the first three columns means "not split off", not "no heat": the total of the similar board holds it. U5, U7, U9, U10 and the LEDs are under 0.05 W each by their currents and are not listed. "Everything" = memory, radio sending, card, HDMI, 0.5 A on TYPEC2.

## Energy balance at the planned peak, SYS 1.5 W, 4.845 V at the plug

| | W |
|---|---|
| **In: 2.248 A x 4.845 V** | **10.89** |
| U6 (45 mOhm) | 0.23 |
| Contacts of the plug and copper to +5V (36 mOhm) | 0.18 |
| Copper from +5V to U2 and U8 | 0.10 |
| Into U2 and U3: 5.77 W of load at 80 % | 7.21 |
| Into U8 for 0.5 A on TYPEC2 | 2.80 |
| Into U8 for HDMI and its pull-ups | 0.37 |
| **Sum** | **10.89, closes** |
| Leaves the board: TYPEC2 2.52, HDMI 0.31 | 2.83 |
| **Stays as heat** | **8.06** |

**The balance gives 0.35 W more heat than the table above** (8.06 against 7.71). Known parts of it:

| Difference | W |
|---|---|
| +3V3: 1.88 W planned, 1.72 W given to radio and card; the flash and small loads are missing in the table | 0.16 |
| Losses of U2 and U3: 1.44 W by 80 %, 1.31 W in the table (U2 80 %, U3 at 85 %) | 0.13 |
| Copper, U6 and a small reserve on +5V1 | 0.06 |

So the peak columns are about 5 % low. By the 19 C/W from board to air of TABLES.md 5b, 0.35 W are about 7 C more on the board. This makes no row in README better: all "everything" rows without a fan are over a limit already.

## What the item asks and we do not have

| Asked | State |
|---|---|
| Switching and conduction losses apart | Not possible for U2: no data. U3 and U8 are taken by efficiency |
| Heat of the final supply copper | Final board: `tools/rescope/necks.py`, then `field.py` |
| Idle and typical from our own board | BRINGUP 11.7 and 11.11 |
| Inductors one by one | in the value of their converter. From TABLES.md 1b, at the peak currents: 1.8 A in 30 mOhm at most 0.10 W for LP2, 0.57 A in 42 mOhm at most 0.014 W for L2 |
