# Third letter: 9 questions

Figures are from the released board (commit d4f81c7). "Calculated" means not measured. Each question can be answered with yes or no.

**1. Processor supply.** The maker publishes no current for our 1008 MHz; we estimate 1.1 to 1.2 A. Calculated with weak capacitors, the board holds a step of 1.63 A that rises in 100 ns, but only 0.89 A if it rises in 10 ns. Both assume a fast voltage regulator (300 kHz); its speed isn't published. With one three times slower, 1.63 A becomes 0.87 A, too little. The system supply (VDD_SYS), the memory supply (+1V35) and +1V8 are not proven either, for the same reason.
- Recommended: yes, measure the voltage dips on the first board.
- If no: we wait for figures from the makers, or add capacitors in a new layout round.

**2. Ground vias beside the memory lines.** 50 of 55 signal vias have no ground via within our limit of 0.635 mm; the worst is 2.27 mm away. If the 49 of them that we can calculate had one, the smallest calculated margins would rise only from 133 to 146 ps (write), 92 to 95 ps (read) and 603 to 605 ps (commands).
- Recommended: yes, accept.
- If no: the memory lines have to be routed again.

**3. Hold time of SD card and Wi-Fi.** Calculated 3.74 and 3.83 ns, 2 ns needed. Allwinner gives no minimum delay, so this cannot be proven on paper. With the series resistors now fitted, the calculated voltage peaks are inside the limits on all these lines except Wi-Fi D2 (question 5). The processor's output strength is assumed.
- Recommended: yes, prove it with the transfer tests on the first board.
- If no: only a figure from Allwinner can close it.

**4. Ground under SD card lines D0 and D1.** Slow lines cut ten small slots into the nearer ground layer under each line: longest 0.43 mm; with the gaps at the lines' own vias 4.94 and 5.17 mm in all. The other ground layer is whole there. The working H616 board we compare with has no slots there. All ten slots are slow lines that run in this ground layer. For the two I2C2 lines to the header our own rule forbids that; I2C2 data makes 1 of the 10 slots, so moving it alone would hardly help. Calculated set-up time is 6.25 ns, 6 needed.
- Recommended: yes, with a 4 GB test with checksums on the first board before more are ordered.
- If no: another layout round; no free path is known.

**5. Wi-Fi line D2.** It runs 6.37 mm without ground beside it, longest 1.87 mm (our limit 0.52), mostly over supply copper. Its calculated set-up time is inside the limit; hold is question 3. Its calculated voltage peak is 0.30 V with the output strength we assume and up to 0.61 V with a stronger one; the radio allows 0.5 V.
- Recommended: yes, measure the peak on the first board before more are ordered. If it is too high, Wi-Fi has to be switched off on these boards.
- If no: another layout round, result open.

**6. microSD socket.** JLCPCB's preview shows only a placeholder for it, so its rotation is inferred. The usual version is out of stock; this is a sister version listed as end of life, and its pads come from the sister's drawing.
- Recommended: yes, and check it in JLCPCB's placement picture before you confirm (72 hours): contacts towards the board centre, opening at the board edge.
- If no: another socket and a new layout around it.
- Risk: no working card slot on five boards (about $712 in the last quote, made for an earlier version) without rework.

**7. Parts near the board edge.** JLCPCB's assembly terms ask for 2.5 mm; 26 of our parts are closer. The antenna's body is at 0.30 mm and its pads at 0.40 mm, where our own limit is 0.5 mm.
- Recommended: yes, if JLCPCB accepts it (text A).
- If no, or if JLCPCB refuses: another panel or assembly offer, or a new layout.

**8. Wi-Fi while HDMI runs at 720p60.** Calculated loss on channels 7 to 10 is 7.9 dB, our target 3 dB. At 1080p60 it is 2.45 dB.
- Recommended: yes, accept as a stated limit in the README.
- If no: we block 720p60 in the firmware, or move the HDMI lines (new routing).

**9. Memory with a weaker processor output.** You accepted the calculated failures for a too weak output, naming 60 ohm. On the released board writing already fails at 50 ohm in the stricter of our two calculations; 45 ohm passes. Our settings are taken as 29 to 40 ohm, inferred, not published.
- Recommended: yes, 50 and 55 ohm are covered by your acceptance; the memory test on two boards, cold and warm, decides.
- If no: only a figure from Allwinner or a new layout can close it.

**Two texts for JLCPCB, please send both**

A, parts near the board edge:
> Our board is 65 x 30 mm, assembled on both sides, with routed edges and your edge rails. Your assembly terms ask for 2.5 mm from part body to board edge. 26 parts are closer, on both sides, among them a chip antenna at 0.30 mm, an 0201 inductor at 0.73 mm and connectors that overhang the edge. Do you accept this with edge rails? Where would you place the mouse-bite tabs, and how close would they come to parts and pads? The antenna on the long edge must stay free of tabs.

B, header beside the radio module:
> We plan to order an assembled board. A 2x20-pin through-hole header, 2.54 mm pitch, stands on the top side next to a radio module that is soldered flat on the same side. The gap between the two bodies is only 0.14 mm in our design. Will you solder the header after reflow, seated flat, and hold it away from the module, towards the nearest board edge, until the solder is solid, so that the two do not touch? Please answer yes or no.

**For information, no answer needed**
- Header gap: 0.14 mm is the drawn gap you accepted. With both parts at their largest allowed size it is 0.04 mm, and with JLCPCB's hole tolerance they can touch unless the header is held away. So text B matters.
- The largest capacitor of the processor's system supply (C54) stands 4.1 mm from its pins; our own limit was 3 mm. Two boards that work according to their authors have 22 mm or more.
- The HDMI clock runs up to 1.44 mm without ground beside its own vias; our own limit was 0.6 mm. One board that works according to its author has far more, about 30 mm; its picture mode is not stated.
- On an earlier trial board, slightly more noise would have cut the calculated command margin of the memory from 603 to about 140 ps. Not recalculated on this board.
- Still being calculated on this board: the start margin of diode D10 (0.06 V on an earlier version). The cost of removing the edge rails comes with the quote.
