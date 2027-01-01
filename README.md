# Tau Zero: a 65 × 30 mm single-board computer with Allwinner H616 and 512 MB DDR3L

> **Status: design in progress. Neither this board nor its firmware has ever run on hardware.** No board has been made, assembled or powered on.
> Every electrical figure on this page is calculated from data sheets, not measured. The layout is not finished: do not order from this repository.

Values marked **TBF** depend on the final layout. They are *to be filled from the final board*.

## What is on the board

| | |
|---|---|
| Board | 65 × 30 mm, 6 copper layers, through vias only, JLCPCB stackup JLC06101H-1080B, nominal 1.0 mm, parts on both sides |
| SoC | Allwinner H616, four Cortex-A53 cores. The device tree limits the clock to 1008 MHz |
| Memory | 512 MB DDR3L, 16 bits wide: one Samsung K4B4G1646E-BYMA (4 Gbit, 256M × 16). Designed for 480 MHz (DDR3-960) with CL8 and CWL6; calculated, with assumed drive and edges of the H616, which are unpublished. In our calculation, on the copper of the board to be ordered, every margin is over 0 at the drive we assume: at least 133 ps on write, 92 ps on read and 603 ps on commands. It fails if the H616 drives the data weakly (50 Ω or more) or the commands very strongly (17 Ω or less), each with fast edges ([table](docs/fab/electrical/TABLES.md#9-signal-links-and-supply-on-the-10-mm-board)). **This cannot be proven before a board exists.** The risk is accepted for the first boards, and a memory test on two of them decides |
| Power | USB-C input with an input eFuse, X-Powers AXP313A PMIC, SY8089 buck for 3.3 V, TPS63802 buck-boost for the regulated 5 V of the ports |
| Wireless | AMPAK AP6212 module: Wi-Fi 802.11 b/g/n, 2.4 GHz only, and Bluetooth 4.1. Chip antenna on the board, no antenna connector. Radio range and tuning: TBF, then measured |
| Display | Mini-HDMI, designed for up to 1080p60. 2160p30 may work and is not promised. 2160p60 is not supported. Calculated, not measured ([table](docs/fab/electrical/TABLES.md#9-signal-links-and-supply-on-the-10-mm-board)). U-Boot shows nothing on it. Linux needs patches that are in our image, never run on this board, see [Software](#software) |
| USB | Two USB-C connectors, and two more USB 2.0 ports on J1. High speed (480 Mbit/s) is calculated, not measured ([table](docs/fab/electrical/TABLES.md#9-signal-links-and-supply-on-the-10-mm-board)) |
| Storage | microSD socket and 16 MB SPI flash (Winbond W25Q128JV) |
| Expansion | 40-pin header (pinout differs in part from a Raspberry Pi, see below) and J1, a 24-contact 0.5 mm ribbon connector |
| Service | RESET and FEL buttons, 16 test pads (rails, UART, power-on, ground) |
| Parts, side and height | 242 parts: 39 on the front, 203 on the back. The 40-pin header is 8.5 mm high, the connectors at most 3.3 mm, parts on the back at most 1.2 mm ([3D check](docs/fab/mechanical.md)). Positions: the board file |
| Fit in a Raspberry Pi Zero case | **Not a target: a standard Pi Zero case does not fit.** The mini-HDMI connector sits 5.10 mm from the Pi Zero position and stays there ([table](docs/fab/hard-constraints.md)). Mounting holes and 40-pin header are at the Pi Zero positions. The holes are 2.7 mm, for M2.5 screws. The USB openings of that case are made for micro USB, and it leaves about 2.3 mm under the board including its own floor, where our back has parts up to 1.2 mm high and the header's legs stand out by 2.0 mm ([3D check](docs/fab/mechanical.md)) |

### The board is thin: how to handle it

The board is 1.0 mm thick and bends more easily than one of 1.6 mm. Bending can crack the solder joints under the SoC and the memory chip, and you would not see it.

- **Support the header when you fit a HAT: put a spacer under the middle of the 40-pin header** before you press, or press the HAT on before you screw the board down, with the board on a flat, hard, insulating surface. Without support in the middle the calculated strain is too high.
- The spacer goes against the header's legs on the back. It must not conduct, must be firm, and may be at most 16 mm long and 6 mm wide: centred on the header, from the board edge inwards. It must touch no part. The legs stand out by about 2.0 mm.
- **When you pull a HAT off, hold the board down at the header** and pull straight, evenly at both ends. Do not rock it and do not hold the board by the far edge.
- **Use insulating (nylon) washers, at least 5 mm wide, at all four mounting holes and on both faces, or plastic screws.** Tracks and vias lie under some of the screw heads with only the solder mask between: a metal head that cuts through it can short them.
- **Do not press on the SoC**, also not to stick a heatsink on: support the board from behind, without pressing on the parts there.
- **Do not bend a plugged-in USB-C cable sideways**, nor up or down. The same goes for the HDMI cable. Fix the cables so that they do not pull on the board. A bending load that the USB standard tests plugs with (0.75 Nm) is too much for this board. Plugging in straight is fine.

Calculated with our plate model, not measured: [table](docs/fab/electrical/TABLES.md#10-bending-of-the-10-mm-board).

### The two USB-C connectors

| | TYPEC1 | TYPEC2 |
|---|---|---|
| Where, seen from the side with the sockets | The outer one, next to the flat cable connector J1 | The inner one, towards HDMI |
| Use | **Power input**, and USB 2.0 device (USB0) | USB 2.0 host (USB1) |
| Power | 5 V in. It has no USB Power Delivery and never supplies power | 5 V out, up to 0.5 A, within the shared budget below. Switched on only when a device is attached |
| Good for | Supply, recovery from a PC (FEL mode), USB gadget functions | Keyboard, storage, a hub |
| Not possible | Host mode | Powering the board, USB 3, video |

Both sockets stand 1.39 mm over the board edge. That is meant so: a plug seats fully and does not touch the board.

### For the order: four routed edges, 1.0 mm, JLC06101H-1080B, ENIG

JLCPCB adds rails for the assembly, by V-cut for a board of regular shape ([source](https://jlcpcb.com/help/article/how-to-design-multi-color-silkscreen-using-easyeda)). A V-cut is not allowed on any edge of this board.

1. Write this into **PCB Remark** (Advanced Options, at most 200 characters):

   > Route all four board edges, no V-cut: copper is 0.3 mm from edge. USB-C, HDMI and FPC J1 overhang 1.4 mm: slot rails there. Use mouse-bite tabs away from connectors and antenna. Keep mask 1:1.

   And this into the remark for the **assembly**, at most 500 characters. The assembly options appear only after the Gerber upload: open **Advanced Options** under PCB Assembly, set **Other requirements: Yes**, write the text into the window and save it there. JLCPCB says "Quote after review", so it can add to the price later.

   > DP40 (40-pin header): fit after reflow, by hand. Seat it flat and hold it towards the nearest board edge, away from module UW1. TF1 (microSD): pin 1 at the silkscreen dot, card opening towards the board edge. ANT1 (chip antenna, top edge): pin 1 at the silkscreen dot.

   Both are requests. **Do not order before JLCPCB has confirmed in writing** that it holds the header away from the module while soldering (text B), and that it builds the board with 26 parts nearer than 2.5 mm to the edge (text A). The owner sends both texts of [this letter](docs/fab/OWNER-LETTER-3.md). If a figure in them changes on the final board, or JLCPCB says no to one, the owner decides again. Checklist R9.01. The drawn gap between the two bodies is 0.14 mm; the remark names no figure on purpose.

2. Keep **Delivery Format** on "Single PCB". "Panel by JLCPCB" offers V-cut as its only panel type.
3. Set these four by hand. The page does not start with them for six layers:
   - **PCB Thickness: 1.0 mm.** Set it first: the 1.0 mm stackups are listed only after that.
   - **Specify Stackup: Yes**, then **Layer Stackup: JLC06101H-1080B**. The page starts with "No requirement".
   - **Surface Finish: ENIG.** The page starts with OSP. U4, U5 and U9 have ball lands of 0.20 mm, and JLCPCB says "0.2mm-0.25mm BGA pad diameter requires ENIG" ([capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)).
   - **Specify Layer Sequence: Yes.** The lists start empty. Choose the files, all named `tau-zero-rpi-clone-…`: L1 `F_Cu.gtl`, L2 `In1_Cu.g1`, L3 `In2_Cu.g2`, L4 `In3_Cu.g3`, L5 `In4_Cu.g4`, L6 `B_Cu.gbl`.
4. Choose **Confirm Production file: Yes**. The remarks are only requests. Before you release the production, look at the rails on all four edges: USB and HDMI, J1, TF1, header. **Refuse the file if you see:**
   - a V-cut line on any of the four edges
   - a rail that is not open in front of the USB-C sockets, HDMI or J1, which all stand over the edge
   - a tab at the antenna (top edge, between the second USB-C socket and HDMI), at a connector, or on a part or its land
   - openings in the solder mask at U1 or UD1 that are larger than the lands. JLCPCB asks for 0.09 mm from an opening to the next track, and the nearest copper is at 0.10 mm. It publishes no promise to leave 1:1 openings alone
5. Choose **Confirm Parts Placement: Yes**. **Choose "Do not confirm automatically" too** (owner's decision of 1 Jan): then the order stays on hold until you confirm the parts placement file. With "Yes" alone, JLCPCB confirms by itself after 72 hours and builds ([help page](https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly), last updated 19 Dec 2026, read 1 Jan 2027). We did not see the second choice on the quote page: if it is missing, **look and answer within 72 hours**. The file is under Order History, DFM Analysis. JLCPCB assembles by this file, not by the preview on the order page, and its engineers draw the parts that the preview shows as black and white squares. **What you must see at TF1, the microSD socket C49260564: its contacts towards the middle of the board, its opening at the board edge.** The owner looks at this picture himself. **Do not confirm if you see:**
   - TF1, the microSD socket, in any other position than this: contacts towards the inside of the board, pin 1 at the silkscreen dot, card opening towards the nearest short board edge. The preview before the order shows no body for its part number C49260564, so this picture is the first proof of its angle ([why](docs/fab/jlc-orientation.md#tf1-with-c49260564-inferred-not-shown-by-jlcpcb))
   - ANT1, the chip antenna at the top edge, with pin 1 anywhere but at the silkscreen dot. Pins 1 and 4, the feed, point to the inside of the board, pins 2 and 3 to the edge. Half a turn off, the feed is on ground and the radio does not work
   - TF1 or ANT1 without a body or without a visible pin 1. Then the picture proves nothing: do not confirm, and ask JLCPCB to show where pin 1 lies
   - LP1, LP2, LP3, L2 or RE2 a quarter turn off: the two end caps of each must lie on its two pads. The preview before the order shows no body for these five either
   - the stripe of CP26 not over pad 1 (+5V)

   **Ask JLCPCB before you release if** a tab comes nearer than 1.5 mm to a part or land. That distance is advice from its [blog](https://jlcpcb.com/blog/pcb-mouse-bites), no term of the order, and our board leaves room for it in very few places: [edge-rails.md](docs/fab/edge-rails.md).

   If JLCPCB refuses a part near the edge, do not release: the board has to be looked at again.
6. **Rails on delivery: JLCPCB removes them** (owner's decision of 1 Jan). Set "Depanel boards & edge rail before delivery" to **Yes**. What that means:
   - The field starts at No, and then the boards come with the rails on. Its help text, read on 1 Jan 2027, names "a $1.4 service fee plus $0.3 per panel", so $2.90 if the 5 boards are 5 panels, and one more day. The shipping cost "may be higher than shipping unseparated panels".
   - With Yes, JLCPCB does it by hand: "edge or burr grinding is not provided. Manual depanelling carries a risk of board damage, especially for mouse-bite panels."
   - With Yes on a mouse-bite board you also accept: "If we find during production that separation is not technically feasible, only the depanelling service fee will be refunded, and no further claims will be accepted." And: "If separation causes boards to be scrapped, our liability is limited to a refund of the PCBA cost". We ask for mouse-bite tabs in the PCB remark, so expect this to apply. The form does not say it.

**Why:** the copper comes to 0.30 mm from all four edges. JLCPCB asks for 0.2 mm at a routed edge, which is met, and for 0.4 mm at a V-cut, which is not ([capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)). Distances: [3D check](docs/fab/mechanical.md).

**Two open points at the edge:**
- a minimum from a whole plated slot to the edge. JLCPCB publishes none that we found. The front slots of the USB-C sockets are at 0.51 mm.
- 2.5 mm between the body of a part and the edge (accepted by the owner, not proven, on the condition that JLCPCB confirms it in writing), [assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) no. 3: **not met** by the parts in [edge-rails.md](docs/fab/edge-rails.md), among them the sockets and the antenna. Rails probably answer it. **No order before the written yes of step 1.**

## Power

**Supply:** a USB-C supply rated 5.1 V and 3 A, which must hold **at least 4.845 V at the TYPEC1 plug under load** (up to 2.3 A). A 5.0 V supply works if it holds that
voltage. Use a short cable with thick conductors. The board cannot tell a weak supply from a strong one: with a weak one it resets under load.

**Plug the cable into the board first, then switch the supply on, or use a USB-C charger with a C-to-C cable.** When a cable from a live supply is plugged in, for example from a USB-A charger, the input voltage rings. With a short thick cable it may fall faster than the input switch U6 is rated for. Calculated, not measured.

**Do not short the USB-C plug or cable at TYPEC1 while it has power.** That is over the rating of U6 too and can damage it.

**Power goes only into TYPEC1, the outer socket next to J1. Never plug a charger, a cable that already has power, or a PC into TYPEC2.** TYPEC2 is for USB devices, such as a keyboard or a memory stick, and gives power itself. A USB-A to USB-C cable on a charger or PC always carries 5 V. When it is plugged into TYPEC2, the voltage there can jump to about 12 V for a moment, and the power switch of TYPEC2 (U4) takes 6 V at most. **The switch can break, and TYPEC2 then has no power for devices.** If the switch fails shorted, the charger feeds the 5 V of HDMI, J1 and the 40-pin header through it. Nothing else was found, by reading and estimate. Calculated, not measured. The warning does not protect the board: nothing on it stops this mistake.

**Starting:** the board should start by itself as soon as you plug in the supply. That is expected, because similar boards do it, but **not yet tested** on this one. If nothing happens: use a wire to touch test pad **TP13 to a GND pad for about 1 second, then let go**. You may have to do this at each plug-in. Never hold it for 6 seconds or more and never connect TP13 to GND permanently: that switches the board off.

**The board can NOT be powered through the 40-pin header.** This differs from a Raspberry Pi. The 5 V pins of the header and of J1 are outputs only.

**Do not use HATs or accessories that feed 5 V into the board** (UPS, battery, PoE, powered hubs without back-feed protection). They do not start the board, and they push current into its USB and HDMI supply. Above 6 V parts can be damaged.

**Never plug a cable, a HAT or an accessory into J1 or the header while the board has power.** The current limiter is too slow for that, and USB and HDMI lose their 5 V. **Shut Linux down, then pull the power plug at TYPEC1.** `poweroff` alone is not enough: the board may start again by itself a moment later.

### Accessory budget

TYPEC2, J1 and the header share one budget, 5 V and 3.3 V pins together. It is **2.9 W** unless you have measured a higher voltage at the plug under load:

| At the TYPEC1 plug, under load | Budget for all accessories | Of it at most on the 5 V pins of J1 and the header together |
|---|---|---|
| under 4.845 V | not supported | not supported |
| 4.845 V | 2.9 W | 0.52 A (2.9 W) |
| 5.0 V | 3.2 W | 0.52 A (2.9 W) |
| 5.1 V | 3.5 W | 0.52 A (2.9 W) |

- 1 A counts as 5.7 W on TYPEC2 or on a 5 V pin, and as 4.3 W on a 3.3 V pin. A 0.5 A USB device on TYPEC2 therefore uses the whole 2.9 W.
- **The board does not enforce this budget, and it is calculated, not measured.** If the board and its accessories together draw more than the input limiter allows (2.3 A at the least), the whole board restarts, and a write to the SD card may be lost.
- **The 3.3 V pins of J1 and the header together: at most 0.17 A** (0.73 W of the budget), in air up to 50 °C. More can overheat the 3.3 V converter. Calculated, not measured.
- **A short on an accessory can reset the board** while it is busy. No part of the board is overloaded by it, but a write to the SD card may be lost.
- **A short on a 3.3 V pin of J1 or the header stops the board** (Wi-Fi, SD card and more lose their supply), and a write to the SD card may be lost. It stays that way until you remove the short and pull the power plug. The RESET button does not help. These pins have no current limit of their own.
- **The signal pins of the 40-pin header and contacts 15, 16 and 17 of J1 have no protection against static discharge.** Apart from the two console pins of the header they go straight to the processor. A spark from your finger or a cable can break the pin or the whole processor. Touch something grounded first, for example a radiator, and touch the metal shell of a socket before the pins.
- The input is protected against static discharge, not against a surge of more than 1 A, for example from lightning on the mains or a faulty supply.
- The budget assumes copper losses, and the layout to be ordered meets them by calculation. The least that is left is 7 mV, at 5.1 V at the plug with the full budget on the 5 V pins.

Examples and reasons: [firmware/BRINGUP.md](firmware/BRINGUP.md), "FPC connector J1".

### Known limits at the start and when the radio restarts

Nothing here is measured. The first two stay as they are, nothing on the board can change them.

- **The start of the 24 MHz main clock is not under our control.** The H616 starts it by itself. Its maker asks for a waiting time of 4 ms and nobody states that the chip keeps it. You may notice that the board does not start, or not at every plug-in. Pull the plug, wait 10 seconds and plug in again.
- **Switching the radio off and on again under Linux can be too quick for it.** The maker of the chip wants Wi-Fi and Bluetooth both off for at least 10 ms before one of them comes on again. Our boot script keeps to that at every start of the board. Linux does not, when it restarts Wi-Fi or Bluetooth later. You may notice that Wi-Fi or Bluetooth does not come back, for example after its driver was loaded again. Restart the board. If that does not help, shut Linux down, pull the plug, wait 10 seconds and plug in again.

- **Wi-Fi and Bluetooth are started in the right order only by our own image, started in the normal way from the card or the board's flash.** With another system, a start from a USB stick, the network or an EFI loader, a start by hand, an `extlinux.conf` on the card or changed U-Boot settings, nobody has shown that the radio gets the waiting time it needs. You may notice that Wi-Fi or Bluetooth does not come up.
- **After a voltage spike from the supply the board can stay off, although the supply is good again.** The input switch U6 turns off at 5.5 to 5.9 V to protect the board. On some boards it comes back only when the supply falls under about 5.0 V, and a good supply does not do that. Nothing is broken. Pull the plug, wait 10 seconds and plug in again. Calculated, not measured.
- **After unplugging, wait more than 10 seconds before you plug in again.** The clock chip of the radio needs that time without power. After a quick replug Wi-Fi or Bluetooth may not come up.

### Known limits of USB

These stay as they are. They are calculated or read from data sheets, not measured.

- **A USB device that is plugged into an adapter which is already on TYPEC2 can interrupt the 5 V of HDMI, J1 and the header** for up to 0.15 ms. The owner accepted 30 µs, he has not decided on the longer time. You may notice that the HDMI picture drops out, or that a device on J1 or the header restarts. The board and the SD card go on. **To avoid it, plug the device into the adapter first, then the adapter into TYPEC2. The other way round can damage the board:** when the 5 V come back they can rise to a calculated 5.9 to 6.1 V for about a tenth of a millisecond, and four parts of the board take 6.0 V at most.
- **J1 cannot supply two USB devices at 500 mA each.** Together they need 5.6 W, the budget is 2.9 W. You may notice that devices on J1 drop out or do not start. If the board is busy it can reset, and a write to the SD card may be lost. One device at 500 mA works if nothing else draws power from TYPEC2, J1 and the header. For more, use a hub with its own supply, which must not feed power back.
- **Linux is not told when a USB port is overloaded.** The board only limits the current. You may notice that the port goes dead or that the device comes and goes, and Linux gives no reason. Unplug the device, or use a hub with its own supply.
- **A cable that already has power must not go into TYPEC2**, the socket marked "USB". The one marked "PWR" is TYPEC1. The voltage at the power switch U4 can jump to a calculated 11.5 V from a 5.0 V supply, 11.8 V from 5.25 V and 12.1 V from 5.5 V, for a moment, and U4 takes 6 V. You may notice that TYPEC2 no longer supplies a device. Accepted by the owner, not proven.
- **A static discharge into the supply contact of TYPEC2 can break the same switch.** A spark of 8 kV gives a calculated 22 to 23.5 V there, and 33 to 35 V for about a billionth of a second if the inductance of the tracks is counted, which we had to assume. U4 takes 6 V. The clamp beside the socket lowers the peak, not far enough. You may notice that TYPEC2 no longer supplies a device. Touch the metal shell of a socket before you plug something in. Not proven: the owner accepted 17 to 23 V, the higher figures are with him.

### Known limit of Wi-Fi and Bluetooth with HDMI

**While HDMI is on, 2.4 GHz Wi-Fi and Bluetooth can be weaker in every picture mode, and Wi-Fi much weaker at 720p on channels 7 to 10.** The HDMI lines run near the antenna line. You may notice a shorter range, a slower link or drop-outs.

- **How much:** on the layout to be ordered 2.5 dB of sensitivity at 1080p60 and 2.2 dB with HDMI off, calculated with middle values for what is not published. Our own target is 3 dB at 1080p60.
  The clocks of the SD card and the Wi-Fi chip count too. How fast their edges are is not published: the 3 dB are for a middle value (0.8 ns), our choice. The 2.5 dB are with that middle value; with the fastest edge we assume (0.3 ns) it is 2.8 dB at 1080p60. With all our assumptions at their worst it is 24 dB.
- **Use 1080p60, or a Wi-Fi channel outside 7 to 10.** The owner has accepted this as a stated limit, not proven.
- **With a display at 720p60, Wi-Fi loses much of its range on channels 7 to 10** (around 2450 MHz). A harmonic of the HDMI clock falls on 2450.25 MHz. On the layout to be ordered that costs 7.9 dB in all, calculated: by the free-space rule about 40 % of the range is left. Channels 6 and 11 are close to it and not proven free. The same holds for 720p50 and for 1080p at 24, 25 and 30 Hz, which use the same clock.
  **What avoids it, by calculation, not measured:** 1080p60, or another channel, best 1, or 13 where it is allowed. You set the channel on your access point. **This advice on channels is for the picture modes named here only.** 480p, 576p, 640x480, 800x600 and 1024x768 have other clocks and hit other channels: 480p, 576p and 1024x768 channel 1 too. Their loss is not calculated. The smaller loss above stays in every mode. In the worst case we assume, the loss is over 20 dB on every channel and at 1080p60 too.
- **What helps:** switch HDMI off, or unplug the cable, when you need the range. Nothing of this is measured.

### Heat

**Expect the board to slow down at full load without a heatsink.** Sustained full speed without one is not a goal. The firmware limits the clock to 1008 MHz, slows the CPU down from 70 °C on (to 480 MHz at the lowest),
shuts down at 105 °C, and refreshes the memory every 3.9 µs, which DDR3L needs from 85 to 95 °C. Whether slowing down always prevents the shutdown is not known.

**No range of air temperature and no lifetime is claimed for this board.** The figures of this project are calculated for 25 °C air unless a line says otherwise.

**Without a heatsink the 1008 MHz do not last at room temperature.** Open board, still air, calculated on the copper of the release board h15f. In brackets the range of our assumptions:

| Load at 1008 MHz | SoC reaches 70 °C and slows down, in air from | SoC would reach 105 °C and shut down, in air from |
|---|---|---|
| Four busy cores | 10 °C (0 to 16) | 49 °C (39 to 54) |
| The same with radio and HDMI | 2 °C (−10 to 9) | 42 °C (30 to 48) |
| Everything in use at once | at any temperature from 0 °C up | at any temperature from 0 °C up |

The last column is for a clock that stays at 1008 MHz.

**Every number below is calculated, not measured**, for an open board in still air, from a similar board (MangoPi MQ Quad) and from Allwinner's design guide. A closed case is worse. The section on everything in use at once is calculated on our own copper, on h15f.

**Heatsink on the H616 for 1008 MHz without slowing down** (SoC at 70 °C, estimate):

| Whole board takes | 25 °C air | 40 °C air |
|---|---|---|
| 1.68 W, four busy cores | at most 126 °C/W, any small stick-on one | at most 24 °C/W |
| 2.21 W, with radio and HDMI | at most 39 °C/W | at most 9 °C/W: needs a fan |

The H616 is on the front of the board, beside the memory chip. The 40-pin header on the same side is 8.5 mm high.

**What a heatsink on the SoC does for the power chip (PMIC):** some, not enough. The PMIC sits 3 mm beside the SoC and gets no contact with that heatsink, only a cooler board. In 25 °C air, by the middle of our assumptions, with a heatsink of 24 °C/W:

| Everything in use at 480 MHz, SYS at 0 / 1.5 W | SoC, limit 105 °C | PMIC, limit 125 °C |
|---|---|---|
| No heatsink | 124 / 180 °C | 126 / 168 °C |
| Heatsink on the SoC | 80 / 113 °C | 109 / **144 °C** |
| Heatsink on the SoC and a fan | 67 / 97 °C | 88 / 118 °C |
| One wider heatsink on SoC and PMIC, no fan | 82 / 116 °C | 82 / 109 °C |
| The wider one and a fan | 69 / 101 °C | 69 / 93 °C |

**A wider heatsink over both is possible by the heights of the parts, but not as a plain flat plate.** By the 3D models the SoC is 1.25 mm high and the PMIC 0.76 mm: a thermal pad of about 0.5 mm has to fill the gap (calculated with 3 W/(m·K)). The coil between them (LP3) is 1.0 mm high and must not touch metal; the plate clears it by 0.25 mm. The radio module beside them is 1.51 mm high, higher than the SoC, so the plate must leave it out, and so must it the USB-C sockets (3.2 mm). We have chosen no such heatsink, and what the metal does to the antenna is not calculated.

**What to do and what to avoid.** Without a heatsink these conditions are calculated above a limit, at least with the worst of our assumptions. They are named here, not solved. The degrees are in [TABLES.md](docs/fab/electrical/TABLES.md#temperature-map-of-the-board), section 5d.

| What the board does, for minutes or longer | Air around it | What gets too hot | What you should do |
|---|---|---|---|
| Four busy cores | 40 °C | SoC, capacitors only if slowing down did not work | Fine at room temperature, but the board gets slower. In hot air put a heatsink of 24 °C/W or better on the SoC, or give the board pauses. Without that it may switch off |
| Four busy cores with radio and HDMI | 25 °C | capacitors, only if slowing down did not work | Nothing extra, if you leave the slowing down switched on in the software |
| Four busy cores with radio and HDMI | 40 °C | SoC, capacitors | Put a heatsink of 24 °C/W or better on the SoC, or give the CPU less to do. Switching off only Wi-Fi or the display is not enough. Otherwise the board may switch off |
| Everything in use at 1008 MHz | 25 and 40 °C | SoC, memory, power chip, radio, 3.3 V converter, 5 V converter | Lasts only seconds, then the board slows down or switches off. See the next line |
| Everything in use, slowed down to 480 MHz | 25 and 40 °C | SoC, memory, power chip, radio, 3.3 V converter, 5 V converter, capacitors | **Avoid it, also with a heatsink and a fan.** Do not run CPU, memory, Wi-Fi, SD card, display and a USB device at full load together. Heatsink and fan help, but the capacitors can still get too hot, and with a high load inside the SoC the SoC and the power chip too |

- **"Everything in use"** is four busy cores, memory, Wi-Fi sending without a pause, SD card, HDMI and a USB device that takes 0.5 A.
- **Only the SoC protects itself.** The board slows down and switches off by the temperature of the SoC. No software watches the power chip, the memory, the radio or the capacitors. If the board is too hot to touch or switches off, take load away before you start it again.
- **Size of the heatsink:** its seller states a figure in °C/W, lower is better. A small one of about 126 °C/W is not enough in hot air with radio and HDMI.
- **Do not switch the slowing down off, and do not raise the clock limit.** All of this assumes both.
- **Do not close the board into a small case without vents** if it has to work hard: everything gets hotter.
- **Capacitors that are too hot** hold less and wear out sooner, and a short circuit is not excluded.

**The figures behind it**, without a heatsink. Limits: 70 °C at the SoC (it slows down), 105 °C at the SoC (shutdown), 95 °C at the case of the memory chip, 125 °C for the PMIC, the converters and the radio, 85 °C for capacitors with X5R ceramic.

| Condition | Calculated | Limit |
|---|---|---|
| **Four busy cores at 1008 MHz, room temperature (25 °C)** | SoC 83 °C (78 to 92): **it slows down** | 70 °C |
| **The same with radio and HDMI, in air from about 42 °C (30 to 48)** | SoC 105 °C: **shutdown**, if slowing down does not prevent it | 105 °C |
| **Everything in use, slowed down to 480 MHz, SYS at 0 W, 25 °C air** | **PMIC 126 °C (115 to 156)**; SoC and memory over theirs, see the table below | 125 °C |
| The same with SYS at 1.5 W | PMIC 168 °C (153 to 204) | 125 °C |
| Everything in use at 1008 MHz, before it slows down, SYS at 0 / 1.5 W, 25 °C air | PMIC 146 / 187 °C, SoC 151 / 205 °C, memory 111 / 131 °C, radio 134 / 157 °C, 3.3 V converter 131 / 145 °C | 125, 105, 95, 125, 125 °C |
| Everything in use, slowed down to 480 MHz, 25 °C air: the X5R capacitors, all 54 | 93 to 115 °C with SYS at 0 W, 106 to 151 °C with 1.5 W, if it lasted. Outside the makers' limit: capacitance no longer guaranteed, shorter life, and a short circuit is not excluded ([table](docs/fab/electrical/TABLES.md#x5r-capacitors-against-85-c)) | 85 °C |
| The same: the X6S capacitors at the SoC and the PMIC, all nine | 109 to 116 °C with SYS at 0 W, 143 to 151 °C with 1.5 W, if it lasted. The same consequences | 105 °C |
| Four busy cores with radio and HDMI (2.21 W), held at 1008 MHz, 40 °C air | SoC 104 °C (98 to 113) on our own copper: **the hot end is above the limit**. 96 to 113 °C from the similar board, up to 120 °C if the similar board took less power than assumed | 105 °C |
| 1008 MHz at the maxima of the design guide, supply SYS at 0 W, 25 °C air | SoC 96 °C, or 110 °C if the memory supply takes the guide's 1 A | 105 °C |
| The same in 40 °C air | SoC 111 °C, or 125 °C | 105 °C |
| The same with SYS at 1.5 W, 25 / 40 °C air | SoC 148 / 163 °C, or 162 / 177 °C | 105 °C |
| Slowed down to 480 MHz, SYS at 0 W, 40 °C air | SoC 92 °C, or 106 °C | 105 °C |
| Slowed down to 480 MHz, SYS at 1.5 W, 25 / 40 °C air | SoC 128 / 143 °C, or 142 / 157 °C | 105 °C |
| Whole board over 3.68 W in 25 °C air, or over 2.89 W in 40 °C air | memory case over 95 °C | 95 °C |

**Do not run CPU, GPU and memory at full load without a pause, also not with a heatsink and a fan.** With everything in use at once (four busy cores, memory, Wi-Fi sending, SD card, HDMI and a 0.5 A USB device) and slowed down to 480 MHz, the calculation gives for 25 °C air, on the copper of the release board h15f. In brackets the range of our assumptions:

| | Supply SYS at 0 W | SYS at the planned 1.5 W | Limit |
|---|---|---|---|
| Board, average | 100 °C | 122 °C | - |
| SoC | 124 °C (115 to 156) | 180 °C (167 to 218) | 105 °C |
| Memory | 100 °C (93 to 119) | 122 °C (112 to 142) | 95 °C |
| Power chip | 126 °C (115 to 156) | 168 °C (153 to 204) | 125 °C |
| Radio | 122 °C (113 to 143) | 146 °C (135 to 169) | 125 °C |
| 3.3 V converter: **may** exceed its limit, its efficiency is not known | 99 to 123 °C | 115 to 139 °C | 125 °C |
| 5 V converter | 107 °C (100 to 121) | 119 °C (111 to 134) | 125 °C |
| SoC with a heatsink of 24 °C/W and a fan (2 m/s along both faces) | 67 °C | 97 °C | 105 °C |

You would notice that the board gets slow within seconds and then shuts down. The firmware watches the SoC only: **nothing slows the board down or switches it off when the PMIC gets too hot.** A heatsink without a fan is not enough. With both, all six parts of this table stay inside their limits in 25 °C air after slowing down, by the middle of our assumptions; in 40 °C air only with SYS at 0 W. **The capacitors do not:** in 25 °C air the hottest one is at 77 °C (up to 90) with SYS at 0 W and at 101 °C (up to 116) with 1.5 W, limit 85 °C. With the worst of our assumptions the SoC (108 °C) and the PMIC (137 °C) are over theirs too at 1.5 W. In a closed case the SoC gets 17 to 54 °C hotter still.

The rows with the guide's maxima are pessimistic: 1.5 W on SYS includes the GPU, which is switched off. In these conditions the board may shut down. Use less load; a heatsink and a fan help.
Sources and assumptions: [TABLES.md](docs/fab/electrical/TABLES.md), section 5. The first board is measured in [BRINGUP.md](firmware/BRINGUP.md), section 11.7.

## Radio regulation

**The board has no radio approval of its own.** The certificates of the AP6212 module do not automatically cover it: antenna, antenna line and board are ours. Nobody has tested the board for radio or for emissions.

## J1, 24-contact ribbon connector

**J1 is not compatible with the Orange Pi Zero 2W, although the connector looks alike.** Only contacts 15, 17 to 19, 21 and 24 can carry the same signal. An Orange Pi expansion board on J1
would connect our 5 V to its ground. Use only accessories wired to this table.

| Pin | Signal | Pin | Signal | Pin | Signal |
|---|---|---|---|---|---|
| 1 | **5 V out** | 9 | **3.3 V out** | 17 | PH10, infrared receiver |
| 2 | GND | 10 | GND | 18 | PWRON |
| 3 | USB3 D− | 11 | not connected | 19 | GND |
| 4 | USB3 D+ | 12 | **5 V out** | 20 | not connected |
| 5 | USB2 D− | 13 | GND | 21 | GND |
| 6 | USB2 D+ | 14 | LRADC (1.8 V analog input) | 22 | GND |
| 7 | GND | 15 | PC15 | 23 | **5 V out** |
| 8 | GND | 16 | PC1 | 24 | GND |

Each contact is rated 0.4 A. Logic level of PC15, PC1 and PH10 is 3.3 V. Marks on the board: '1 +5V' and '24 GND' on the front, at the two ends of J1. 'NOT ORANGE PI' is on the back, under J1: you do not see it while you plug in the cable.

**Do not plug in a cable before you have checked pin 1 and the contact side.** By the maker's drawing the contacts lie at the bottom of the slot: the bare conductors of the cable face the board, the stiffener faces up. The latch is on the side where the cable goes in: lift it, push the cable in, press it down. This is read from the drawing, not yet seen on a part. The drawing marks no contact 1. **A cable with its conductors on the same face at both ends, between J1 and another connector of the same type, reverses the order: contact 1 meets 24.** Then contact 18 (PWRON) meets ground: **the board switches off after about 6 seconds and does not start again until you take the cable out.**

## 40-pin header

Power, ground, the console UART and the two usual I²C and SPI positions sit where a Raspberry Pi has them. Other functions differ, and Raspberry Pi GPIO numbers and
software overlays do not apply. All signals are 3.3 V, none tolerates 5 V.

| Signal | Pin | Pin | Signal |
|---|---|---|---|
| 3.3 V out | 1 | 2 | 5 V out |
| I2C1 SDA (PI8) | 3 | 4 | 5 V out |
| I2C1 SCL (PI7) | 5 | 6 | GND |
| PWM1 (PI11) † | 7 | 8 | UART0 TX, console |
| GND | 9 | 10 | UART0 RX, console |
| UART5 TX (PH2) | 11 | 12 | PI1 |
| UART5 RX (PH3) | 13 | 14 | GND |
| I2C0 SCL (PI5) | 15 | 16 | PWM4 (PI14) |
| 3.3 V out | 17 | 18 | PC14 † |
| SPI1 MOSI | 19 | 20 | GND |
| SPI1 MISO | 21 | 22 | I2C0 SDA (PI6) |
| SPI1 CLK | 23 | 24 | SPI1 CS0 |
| GND | 25 | 26 | SPI1 CS1 |
| I2C2 SDA (PI10) | 27 | 28 | I2C2 SCL (PI9) |
| PI16 † | 29 | 30 | GND |
| PC10 † | 31 | 32 | PWM3 (PI13) † |
| PWM2 (PI12) | 33 | 34 | GND |
| PI2 | 35 | 36 | PC12 |
| PH4 † | 37 | 38 | PI4 |
| GND | 39 | 40 | PI3 |

† Chosen for the routing, so another board may have it elsewhere. The header has no I²S master clock, no digital microphone clock and no UART4 RTS
([what the pin swap removed](firmware/BRINGUP.md#pin-swap-on-the-header-and-j1)).

## Software

[`firmware/`](firmware/) builds a boot image from pinned sources: Trusted Firmware-A, mainline U-Boot, Linux v7.4 and a device tree for this board. It starts a small bring-up system, not a Linux distribution. Built twice with identical files ([build record](firmware/logs/BUILD-RECORD.md)).

- The image has never been started on hardware. Memory settings, PMIC voltages and the expected boot log come from data sheets and source code.
- **HDMI:** the kernel carries 17 display patches for the H616, because Linux v7.4 has no driver for it, and one of ours that allows at most 148.5 MHz pixel clock, so 1080p60 ([list](firmware/linux/patches/series)). They build. Nobody has seen a picture from this board. U-Boot has no display driver: the screen stays dark until Linux starts. No sound over HDMI.
- **Wi-Fi and Bluetooth** have their drivers (`brcmfmac`, `hci_uart`) in the kernel. The build downloads the Wi-Fi files ([sources](firmware/radio/files.txt)), they are not in this repository. There is no Bluetooth patch file with a clear licence, so Bluetooth starts without one. Bluetooth is wired over UART, and music (A2DP) goes over it. The hardware path for voice calls (SCO over PCM) is not wired. Voice over the UART (HCI) is unproven.
- The GPU is switched off in the device tree until the current of its supply has been measured.
- The bring-up system opens a root shell without a password on the UART and on HDMI. Do not connect such a card to a network.
- First power-up, recovery over USB and tests: [firmware/BRINGUP.md](firmware/BRINGUP.md).

## Repository

| Path | What |
|---|---|
| [`hardware/`](hardware/) | KiCad 10 project. Schematic and board are the release candidate `h15f` (md5 1980e4c3): they match, no connection is open, KiCad's design check is clean. **Not ordered and not signed yet:** open questions are in [FINDINGS.md](docs/rescope/FINDINGS.md) |
| [`firmware/`](firmware/) | Boot image sources, build script, pin check against the schematic, bring-up procedure |
| [`fab/`](fab/) | **Files of the earlier ten-layer LPDDR4 board. Do not order from them.** Production files of this board: TBF |
| [`docs/rescope/CHECKLIST.md`](docs/rescope/CHECKLIST.md) | What must be proven before an order, how, and its state |
| [`docs/WAIVERS.md`](docs/WAIVERS.md) | Design limits that were changed, with sources and risks |
| [`docs/fab/electrical/`](docs/fab/electrical/) | Electrical tables, changes and sources |
| [`docs/STATE.md`](docs/STATE.md) | Work log |
| [`rea/`](rea/), [`tools/`](tools/) | Limits and scripts of the design checks |

Pictures of the board, routing figures, cost of five assembled boards: TBF.

## The earlier board

Until December 2026 this repository described a ten-layer board with 1 GB of LPDDR4 and blind and buried vias. It was never built either. Its
[files](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/a1e55ef4dfc4a1b7d664b38bb2c01ec2f909c97d), its [review](REVIEW.md), its
[later engineering log](docs/compact-radio/README.md) and the pictures in `docs/images/` do not apply to this board. The article
[How CopperPilot routes LPDDR4, and how it knows good routing from bad](https://copperpilot.ai/blog/lpddr4-routing-pi-zero-sized-board-ai-agent) is about that board.
The change to six layers and DDR3L is explained in [docs/rescope/PLAN.md](docs/rescope/PLAN.md).

## License

CERN Open Hardware Licence Version 2, Strongly Reciprocal (CERN-OHL-S-2.0). See [LICENSE](LICENSE).

Designed by CopperPilot's agents. Questions and review comments are welcome as issues.
