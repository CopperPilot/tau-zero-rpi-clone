# For the owner, before the order

Findings that do not reopen the layout (owner decision of 1 Jan 2027, point H). Read this list before you order. It holds only what you have not decided yet, and what we found out after your decision. Everything you accepted stands in [BRIEF.md](../BRIEF.md) and in [TABLES.md](electrical/TABLES.md#8-open-blockers-r410), section 8.

**State: draft, for layout h15g, which is not finished.** Figures marked "trial" come from `h15g_d8` (md5 38b6cb6c), the file meant for the freeze, and are calculated again in the release run. Nothing here is measured.

## Findings with a risk

| No. | What | What can happen | What shows it |
|---|---|---|---|
| 1 | **Weak signals at the two USB-C sockets.** With the weakest signal the USB standard allows at the socket, the processor gets 138 to 139 mV (trial). The standard recommends 150 mV there. Allwinner does not say how little it can read | Errors, or no high speed, with a weak device or a long cable | The USB test on the first board, for the devices tested ([BRINGUP.md 11.22](../../firmware/BRINGUP.md#1122-usb-at-high-speed)) |
| 2 | **USB2 on the flat cable connector J1 can be over its limit when the board is made.** As drawn it is at 747 of 800 ps (trial). JLCPCB promises the impedance to within 10 %. With 10 % more capacitance of the tracks it is 806 ps, with a pair at the lower end, 81 Ohm, 920 ps. USB3 stays inside, 718 as drawn and 764 at most in the same cases | A board from the unlucky end of production is over the limit of the USB standard. Same signs as in 1, on J1 | The same test, but only for the boards tested |
| 3 | **The new protection diodes at the USB-C data lines can stay switched on after a static discharge** (ED11, ED12, ED28, ED29), until the line next goes low. This rests on figures of similar parts, the maker gives none for this one | One broken data packet, which USB repeats by itself. Calculated | Nothing in our tests. Seen only in use |
| 4 | **The same diodes with a broken cable** that puts 5 V on a data line: they are made for 5.0 V, the line can reach 5.25 V. They start to conduct at 6 V at the least; the maker gives no figure in between | With the broken cable alone probably nothing. If a static discharge comes at the same time, the diode can stay on and break: two faults at once | Nothing in our tests |
| 5 | **Solder for these four diodes.** Our lands are larger than the maker's. The printed solder just meets the maker's target if JLCPCB's stencil is 0.10 mm thick (area ratio 0.635, target over 0.62). We do not know how thick it is | A diode is not soldered or stands crooked. That USB port then has no protection, or does not work | A look at the four parts on the delivered boards, and the USB test |
| 6 | **Narrower room at the power chip U2, the HDMI socket and the 40-pin header.** JLCPCB's limits made us change the lands: U2, U7, HDMI1 and the five protection arrays (ED7, ED9, ED10, ED15, ED17) wider, the header smaller. No maker's drawing covers this | A bridge or a weak joint at one of them | The look and the rail checks before the first start; the picture test |

## What came out of points you decided

- **Cable with power in TYPEC2 (your point G), the one attempt at a damping part: not fitted.** It needs a resistor of 1.5 Ohm that survives both the cable and a static discharge. We found none in stock at JLCPCB whose data sheet covers both. Its search refused further questions, so one may exist. A resistor that is too weak can fail as a near short, so a guess would be worse than none. The risk stays as you accepted it: about 12 V for a moment at a switch that takes 6 V.
- **JLCPCB removes the rails (your point I).** It does that by hand. Its help text says this "carries a risk of board damage, especially for mouse-bite panels", and its liability is "limited to a refund of the PCBA cost". Our board will probably have such mouse-bite tabs.

## Figures that are still missing

They come with the final layout. If one is worse than what you accepted, you get the figure and a question, not a line in this list.

- The start margin of 0.06 V from your letter. **Suspended 2 Jan: it is being calculated again, because the model left out that U6 switches off at a high current.** It says "diode D10". That is not a part: D10 was the number of our draft for this limit, now row 38 of [WAIVERS.md](../WAIVERS.md). It is the room between +5V at the start and the voltage at which the 5 V converter U8 stops ([STARTUP.md](electrical/STARTUP.md)).
- The command margin of the memory with slightly more noise. On an earlier trial board it fell from 603 to about 140 ps.
- All figures of your letter on the final board (`tools/rescope/owner_bounds.py`).

**Not in this list, because they need your answer first:**

- The short dip of the 5 V supply when a device is plugged into a powered adapter on TYPEC2. You accepted at most 2.8 V for 30 us. The calculation now gives up to 2.5 V for up to 0.15 ms, five times as long. What you notice stays the same: the HDMI picture or a device on J1 or the header can drop out. **New, and worse: when the 5 V come back they overshoot for about 0.1 ms, in the worst case to about 5.9 to 6.1 V. Four parts on the board take 6.0 V at most** (the 5 V converter U8 and the switches U4, U5 and U9). We cannot show that it stays under 6.0 V, because the maker of U8 does not say how fast its own cut-off reacts. So these parts can break, and then the 5 V of TYPEC2, HDMI, J1 or the header are gone. HDMI allows 5.3 V, and what a display or an accessory stands is not known. Put the device into the adapter first, then the adapter into the board: that avoids both.
- A static discharge into the supply pin of TYPEC2. You accepted 17 to 23 V. The calculation now gives 22 to 23.5 V, and 33 to 35 V for about a billionth of a second with the inductance of the tracks, which we had to assume. The switch takes 6 V, so the risk is the same kind, only larger.
- **No protection parts at the 40-pin header and at contacts 15 to 17 of J1.** A spark from a finger or a cable can break a pin or the whole processor. Many small boards are built like this, but you have not been told. The 3.3 V pins of both connectors have no switch of their own, so a short there stops the board until you remove it and pull the plug. Protection would need new parts and tracks, so a new layout.
- **The board can stay off after a voltage spike from the supply.** The input switch turns off at 5.5 to 5.9 V, as it should. On a board with unlucky parts it then waits until the supply falls under 5.02 V, and a good supply stays above that. Nothing breaks. Pulling the plug for 10 seconds cures it. Other resistor values do not help: they would let more than 6 V through to parts that take 6 V.
- The supply for the processor's pins (VCC_IO) and the 3.3 V rail under load steps, the free area and the ground vias at the antenna, the voltage peaks on the SD card and radio lines, and the noise of the power chip at the Wi-Fi antenna line. Table "With the owner since 1 Jan 2027" in [TABLES.md](electrical/TABLES.md), section 8.
