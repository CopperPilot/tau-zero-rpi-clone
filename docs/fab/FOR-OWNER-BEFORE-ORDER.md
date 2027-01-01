# For the owner, before the order

Findings that do not reopen the layout (owner decision of 1 Jan 2027, point H). Read this list before you order. It holds only what you have not decided yet, and what we found out after your decision. Everything you accepted stands in [BRIEF.md](../BRIEF.md) and in [TABLES.md](electrical/TABLES.md#8-open-blockers-r410), section 8.

**State: draft, for layout h15g, which is not finished.** Figures marked "trial" come from its trial file `h15g_d5` (md5 23d8699f) and are calculated again on the final file. Nothing here is measured.

## Findings with a risk

| No. | What | What can happen | What shows it |
|---|---|---|---|
| 1 | **Weak signals at the two USB-C sockets.** With the weakest signal the USB standard allows at the socket, the processor gets 138 to 139 mV (trial). The standard recommends 150 mV there. Allwinner does not say how little it can read | Errors, or no high speed, with a weak device or a long cable | The USB test on the first board, for the devices tested ([BRINGUP.md 11.22](../../firmware/BRINGUP.md#1122-usb-at-high-speed)) |
| 2 | **USB2 on the flat cable connector J1 is almost at its limit:** 798 of 800 ps (trial), USB3 742 | A cable or a board from the unlucky end of production is over it. Same signs as in 1, on J1 | The same test |
| 3 | **The new protection diodes at the USB-C data lines can stay switched on after a static discharge** (ED11, ED12, ED28, ED29), until the line next goes low. This rests on figures of similar parts, the maker gives none for this one | One broken data packet, which USB repeats by itself. Calculated | Nothing in our tests. Seen only in use |
| 4 | **The same diodes with a broken cable** that puts 5 V on a data line: they are made for 5.0 V, the line can reach 5.25 V. They start to conduct at 6 V at the least; the maker gives no figure in between | With the broken cable alone probably nothing. If a static discharge comes at the same time, the diode can stay on and break: two faults at once | Nothing in our tests |
| 5 | **Solder for these four diodes.** Our lands are larger than the maker's, and the printed solder is a little under the maker's target (area ratio 0.60, target over 0.62). We do not know how thick JLCPCB's stencil is; we assume 0.10 mm | A diode is not soldered or stands crooked. That USB port then has no protection, or does not work | A look at the four parts on the delivered boards, and the USB test |
| 6 | **Narrower room at the power chip U2, the HDMI socket and the 40-pin header.** JLCPCB's limits made us change the lands: U2 and HDMI1 wider, the header smaller. No maker's drawing covers this | A bridge or a weak joint at U2 or HDMI1 | The look and the rail checks before the first start; the picture test |
| 7 | **The supply VCC_IO of the processor** (3.3 V for its pins) was in none of our questions to you. By calculation it holds a fast load step only if the power chip reacts as fast as we assume | Errors of the SD card or the radio under load, or a restart | The ripple test ([BRINGUP.md 11.23](../../firmware/BRINGUP.md#1123-ripple-of-the-soc-supplies)) |

## What came out of points you decided

- **Cable with power in TYPEC2 (your point G), the one attempt at a damping part: not fitted.** It needs a resistor of 1.5 Ohm that survives both the cable and a static discharge. We found none in stock at JLCPCB whose data sheet covers both. Its search refused further questions, so one may exist. A resistor that is too weak can fail as a near short, so a guess would be worse than none. The risk stays as you accepted it: about 12 V for a moment at a switch that takes 6 V.
- **JLCPCB removes the rails (your point I).** It does that by hand. Its help text says this "carries a risk of board damage, especially for mouse-bite panels", and its liability is "limited to a refund of the PCBA cost". Our board will probably have such mouse-bite tabs.

## Figures that are still missing

They come with the final layout. If one is worse than what you accepted, you get the figure and a question, not a line in this list.

- The start margin of 0.06 V from your letter. It says "diode D10", but the board has no such diode. We read it as the room between +5V at the start and the voltage at which the 5 V converter U8 stops ([STARTUP.md](electrical/STARTUP.md)).
- The command margin of the memory with slightly more noise. On an earlier trial board it fell from 603 to about 140 ps.
- All figures of your letter on the final board (`tools/rescope/owner_bounds.py`).

**Not in this list, because they need your answer first:**

- The short dip of the 5 V supply when a device is plugged into a powered adapter on TYPEC2. You accepted 30 us, the calculation now gives 31.2 us.
- A static discharge into the supply pin of TYPEC2. You accepted 17 to 23 V. The calculation now gives 22 to 23.5 V, and 33 to 35 V for about a billionth of a second with the inductance of the tracks, which we had to assume. The switch takes 6 V, so the risk is the same kind, only larger.
