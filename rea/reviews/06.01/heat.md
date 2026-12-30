# 06.01 Heat by device, and the energy balance

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
**How the heat divides between the devices is assumed.** No maker publishes the efficiency of the AXP313A, nor the power of the H616 by block. Sources: `tools/rescope/field.py` (loads), `five_volt.py` (balance), TABLES.md 1c and 5.

## Heat by device, W

| Device | Idle | Four busy cores | The same, radio and HDMI | Everything, 1008 MHz, SYS 0 / 1.5 W | Everything, 480 MHz, SYS 0 / 1.5 W |
|---|---|---|---|---|---|
| U1 SoC | 0.55 | 1.19 | 1.19 | 1.97 / 3.47 | 1.25 / 2.75 |
| UD1 memory | 0.10 | 0.15 | 0.15 | 0.42 | 0.42 |
| U2 PMIC with LP1 to LP3 | 0.19 | 0.26 | 0.26 | 0.73 / 1.11 | 0.56 / 0.93 |
| U3 with L2 | 0.05 | 0.08 | 0.08 | 0.33 | 0.33 |
| UW1 radio | 0.08 | 0 | 0.42 | 1.06 | 1.06 |
| TF1 card | 0 | 0 | 0 | 0.66 | 0.66 |
| U8 with L3 | 0 | 0 | 0.11 | 0.32 | 0.32 |
| U6 | 0 | 0 | 0 | 0.15 / 0.23 | 0.12 / 0.19 |
| U4 | 0 | 0 | 0 | 0.01 | 0.01 |
| Plug contacts, copper to U2 and U8, flash and small loads of +3V3, reserve on +5V1, spread over the board | 0 | 0 | 0 | 0.36 / 0.46 | 0.32 / 0.41 |
| **Sum** | **0.97** | **1.68** | **2.21** | **6.02 / 8.06** | **5.06 / 7.09** |
| Total comes from | a similar board, measured (N1) | the same, scaled to 1008 MHz | 0.53 W added, assumed | energy balance at the plug | the same |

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

**The table above and the balance agree** (8.06 W). `tools/test_field_6l.py` holds them together within 0.02 W for every clock and both SYS values.

**Corrected on 30 Dec 2026.** The table had 7.71 W, 0.35 W too little, and the test allowed 0.5 W. The cause was found, all of it:

| What was missing | W |
|---|---|
| +3V3: flash and small loads, and 3.3 V instead of 3.318 V | 0.16 |
| Loss of U2 and U3: planned are 80 % for both together. U3 was counted at 85 %, U2 at 80 % alone, so a part of the loss belonged to nobody. U2 now has the rest | 0.13 |
| U6 at 2.2 instead of 2.248 A, copper 0.25 instead of 0.28 W, reserve on +5V1 | 0.06 |

U2 alone comes to 78 % by this. That is a result of the split, not a figure of its maker.

## Junction temperatures with the corrected heat

Layout h12b, **not the final board**, 25 C air, no heatsink, C. All rows and ranges: TABLES.md 5d. The final board (h14) replaces them.

| | SoC | Memory | PMIC | U3 | U8 | Radio | Board, mean |
|---|---|---|---|---|---|---|---|
| Limit | 105 | 95 | 125 | 125 | 125 | 125 | - |
| Four busy cores | 83 | 57 | 68 | 59 | 48 | 57 | 55 |
| The same, radio and HDMI | 91 | 63 | 79 | 64 | 58 | 76 | 63 |
| Everything, 1008 MHz, SYS 0 W, old heat / new | 149 / **151** | 109 / **111** | 138 / **145** | 130 / **131** | 111 / **113** | 131 / **134** | 108 / 110 |
| Everything, 1008 MHz, SYS 1.5 W, old / new | 202 / **206** | 128 / **131** | 176 / **186** | 144 / **145** | 122 / **124** | 153 / **157** | 128 / 131 |
| Everything, 480 MHz, SYS 0 W, old / new | 123 / **124** | 99 / **100** | 119 / **125** | 123 / **123** | 106 / **107** | 120 / **122** | 98 / 100 |
| Everything, 480 MHz, SYS 1.5 W, old / new | 177 / **180** | 119 / **122** | 158 / **167** | 137 / **139** | 117 / **119** | 143 / **146** | 119 / 122 |

The PMIC gets the most of it, 6 to 10 K. No condition changes from inside to outside its limit by the middle values, but the PMIC at 480 MHz and SYS 0 W is now at its limit (125.1 C).

## Heatsink

A heatsink on the SoC cools the PMIC only through the board: 125 to 108 C at 480 MHz and SYS 0 W, 167 to 142 C with 1.5 W, so with 1.5 W it stays over 125 C without a fan. README "Heat" and TABLES.md 5d have the table and the wide heatsink. No heatsink is chosen.

## What the item asks and we do not have

| Asked | State |
|---|---|
| Switching and conduction losses apart | Not possible for U2: no data. U3 and U8 are taken by efficiency |
| Heat of the final supply copper | Final board: `tools/rescope/necks.py`, then `field.py` |
| Idle and typical from our own board | BRINGUP 11.7 and 11.11 |
| Inductors one by one | in the value of their converter. From TABLES.md 1b, at the peak currents: 1.8 A in 30 mOhm at most 0.10 W for LP2, 0.57 A in 42 mOhm at most 0.014 W for L2 |
