# Which results turn with which assumption

**DRAFT, NOT SIGNED.** Author: a85. Lines marked **h13** are filled on the final commit. Calculated, not measured. Figures are from the boards named; TABLES.md sections 5, 6 and 9 hold the sources.

"Turns" means: inside the range that we consider possible, the result changes from met to not met.

## Summary

| Result | Unknown | Range looked at | Turns? | Damage or no start possible? | First board |
|---|---|---|---|---|---|
| DDR write | Data drive and edge of the SoC | 29 to 60 Ohm, 114 to 400 ps | **Yes, from 45 Ohm with 114 ps edges.** Our code is taken as 29 to 40 Ohm | No start or memory errors. No damage | BRINGUP 5, 11.14 |
| DDR commands | Command drive | 15 to 40 Ohm | **Yes, at 17 Ohm with 114 to 150 ps.** Not trained | the same | the same |
| Reference for the DDR result | Return path between planes | capacitors only, or planes joined everywhere | No for ours at the assumed drive. The reference fails in the strict bound and still boots | - | - |
| +1V35 rise in 200 ms | Time of the boot ROM and SD card | 120 to 210 ms, open upwards | **Yes** | No start or memory errors possible | BRINGUP 11.2 |
| Supply droop | Loop speed of PMIC and U10 | 50 to 300 kHz | **Yes, on every PMIC rail**, table below | Reset or errors under load | 11.12; 11.23 |
| USB receiving | Pin capacitance of the SoC | 1 to 10 pF | **Yes**: 154 to 156 or 136 to 138 mV against 150 mV | No. Errors on a weak link | 11.22 |
| HDMI 1080p60, 720p60 | Drive, edge, pin capacitance | as in TABLES.md section 9 | No, 98 mV or more over the mask | - | BRINGUP 7 |
| HDMI 2160p30 | Termination in the SoC | with, without | **Yes**, -6 to +156 mV. Not promised | - | - |
| Wi-Fi beside HDMI | Edges, noise figure | middle case and ceiling | **Yes**, table below | No. Loss of range | BRINGUP 6 |
| Antenna before tuning | Phase of the antenna, ground around it | 32 models | **Yes**, 4.3 dB at worst, 7.4 dB median, limit 6.0 dB | No | 11.9 |
| SoC temperature | Power of VDD_SYS, board to air | 0 to 1.5 W; three air figures | **Yes**, below | SoC shuts down at 105 C. **PMIC, radio, U8 and memory have no guard in the firmware** | 11.3, 11.7 |

## DDR edges

At 480 MHz, board h12, least time left in ps in the strict bound (return only through capacitors):

| Path | Edge 114 ps | Edge 400 ps |
|---|---|---|
| Write | 115 | 161 |
| Commands, one clock | 113 | 603 |

Read has 91 ps. The step from 40 to 45 Ohm of data drive takes write from 115 ps left to 230 ps too late. The ohms of our drive code are inferred, so this is the assumption that matters most.

- **h13** The same table on the final board: ____________

## Supplies

Largest step in 100 ns with the capacitors at their worst. Board h12b. The step in brackets is a bound, the whole maximum of the rail, not a published step.

| Rail (step) | Loop at 300 kHz | Least loop speed that holds the step |
|---|---|---|
| VDD_CPU (1.1 to 1.2 A at our 1008 MHz) | 1.60 A (h14: 1.58 A) | 200 kHz (h12b) |
| VDD_SYS (1.6 A) | held | 300 kHz |
| +1V35 at the memory (0.2 A, published) | held | 100 kHz |
| +1V8 (0.1 A) | **0.097 A, short** | none in the range |
| VCC_IO (0.2 A) | **0.192 A, short** | none in the range |
| AVCC (0.1 A, the guide's total for all 1.8 V pins) | **0.052 A, short** | none in the range |

- VDD_SYS and +1V35 are from h12. 1.1 to 1.2 A is the guide's 1.8 A at 1512 MHz, scaled to 1008 MHz: a calculation, not a figure of Allwinner.
- Larger capacitors on the same lands would close +1V8 (0.101 to 0.109 A) and VCC_IO (0.233 to 0.263 A), but not AVCC (0.073 A). Proposed, not decided.
- Our planning figure for AVCC alone is 0.013 A.
- Capacitance inside the SoC and its package is not published. In 10 ns no PMIC rail holds its whole maximum from the board alone, except +1V35 at the SoC.
- **h13** All rails on the final board: ____________

## HDMI beside the Wi-Fi feed

Our own design target, no published limit: at most 3 dB of sensitivity lost, middle case, HDMI on at 1080p60.

| | HDMI off | 1080p60 | 720p60 |
|---|---|---|---|
| Board h12, middle / ceiling | 5.3 / 21 dB | **34 / 40 dB** | 30 / 36 dB |
| **h13**, middle / ceiling | | | |
| Candidate for h14 (MD5 b8163dda), **not a released board**, channels 7 to 10 | | 2.5 / 23.4 dB | **10.6 / 22.7 dB** |
| The same, channels 1 to 6 and 11 to 13 | | 2.5 / 23.5 dB | 2.3 / 22.7 dB |

**720p60:** the 33rd harmonic of the 74.25 MHz clock lies on 2450.25 MHz, inside channels 7 to 10 (20 MHz wide). Alone it costs 10.3 dB, -86 dBm at the radio. By the free-space rule 10.6 dB leave about 30 % of the range. Channels 6 and 11 end 3.25 and 1.75 MHz beside it: close, and not proven free, because the filter of the receiver is not modelled. 720p50 and 1080p at 24, 25 and 30 Hz have the same clock. 1080p60 has no harmonic in the band. The figures count nets up to 2 mm away, worst channel of each group; with every net to 25 mm 10.7 dB, and 2.8 dB on the other channels. The ceiling assumes a harmonic in every channel. **Calculated, not measured; the final figure comes from h14.** **Other picture modes hit other channels. Not calculated;** probably weaker, because the harmonic is of a higher order:

| Pixel clock | Modes | Odd harmonic in the band | Channels, 20 MHz wide |
|---|---|---|---|
| 27 MHz | 480p60, 576p50 | 89th, 2403 MHz; 91st, 2457 MHz | 1; 9 to 11, 8 and 12 at the edge |
| 25.175 or 25.2 MHz | 640x480 | 97th, 2442 or 2444 MHz | 5 to 9 |
| 40 MHz | 800x600 | 61st, 2440 MHz | 5 to 8 |
| 65 MHz | 1024x768 | 37th, 2405 MHz | 1 |

Bluetooth hops, so little effect of the harmonic is expected there; not calculated and not tested.

Assumed: edges of 200 ps on HDMI and 2 ns on the switch nodes, 5 dB noise figure. SD and SDIO clocks, counted since 30 Dec: 0.8 ns, the middle of 0.3 to 2 ns, by the choice of the coordinator; the total with 0.3 ns is printed beside it (TABLES section 9). Even if h13 meets 3 dB in the middle case, its ceiling is printed beside it. A 74.25 MHz mode has a harmonic on 2450 MHz, which no copper removes.

## Interference and test access (06.07)

What can disturb the radio on this board. "Beside the feed" is the calculation of `rf_neighbours.py`: copper beside the way from UW1.2 to ANT1, board h12, middle case.

| Source | Harmonic in 2400 to 2483.5 MHz | Beside the feed | State |
|---|---|---|---|
| HDMI | 33rd of 74.25 MHz at 2450 (720p60). None of 148.5 MHz (1080p60), but its data is wide | h12: 34 dB at 1080p60. Candidate for h14: 720p60 10.6 dB on channels 7 to 10 | **FAIL on h12**. 720p60 on these channels stays a stated limit in README |
| Switchers | Close steps over the whole band | LX3 4.4 dB, LX2 0.5 dB | **Open**, edges assumed |
| USB | Data, wide | USB1_DM 1.7 dB | Open, counted in the 3 dB |
| DDR | 5th of 480 MHz at 2400, the lower edge of the band. At 408 MHz the 6th is at 2448 | Under 0.2 dB | **Through the air not calculated.** 1.35 V, on both sides of the board |
| SD card and SDIO clock, 40 MHz since 30 Dec | 60th to 62nd: 2400, 2440 and 2480 MHz | On h14 (MD5 43e7134c), both together: 0.01 dB with edges of 2 ns, **up to 0.52 dB with edges of 0.3 ns** and the strongest assumed driver. Ceilings 0.01 and 0.56 dB. With CMD and data 0.59, ceiling 0.67 dB. Alone; to the total of all nets they add 0.35 dB at 0.3 ns. Nearly all from WL_SDIO_CLK, 4.9 mm from the feed | **Open, not provable:** Allwinner publishes no edge. Through the air it is not calculated. The guide warns of the SDIO clock, therefore 33 Ohm at R33 |
| 24 MHz of U1 | 100th to 103rd, 2400 to 2472 | Under 0.2 dB | Open through the air |
| Bluetooth against Wi-Fi | Same chip, same antenna | - | The chip shares the time. **Not tested**, and no Bluetooth patch file is in the image |

- **Not calculated at all:** what the antenna picks up through the air, what comes over +3V3 into the radio, cables on HDMI and USB, and a case.
- **How to find a culprit on the first board:** lowest signal received at 1 and 54 Mbit/s (A p9: -90 and -71 dBm, +/-2 dB), idle first, then memory, HDMI at each format, USB and SD card one at a time.
- **VNA access:** no connector and no test stub. R10 and CW29 come off, a thin 50 Ohm cable goes to R10.2 with its shield on the nearest ground, calibrated at its end (BRINGUP 11.9). So no permanent stub stays on the feed; the empty pad of CW28 lies on the feed itself.
- **Open:** the 1 to 2 mm between the end of the cable and R10.2 is not calibrated, and there is no fixture that repeats the hand-soldered joint.
- **Reserve for tuning:** R10 2.7 to 33 pF, CW29 1.0 to 4.7 nH, CW28 empty or 0.5 to 2.2 pF, never a coil.
- **Regulatory plan: none exists.** No radio or emission approval is claimed for this board, and none is planned in our documents. The approval of the module, if AMPAK has one, does not cover our antenna and layout by itself.
- **h13** The table on the final board: ____________

## Antenna

- Abracon part before tuning: 4.3 dB at worst, 7.4 dB median of 32 models. With the largest shift of the ground loop: 2.5 and 5.7 dB. Limit 6.0 dB.
- No fixed set of matching parts reaches 6.0 dB in every corner. So the antenna is measured and tuned on the first board (BRINGUP 11.9).
- **h13** Loop, strip, slit and patch as ordered (`tools/rescope/antenna.py`): ____________

## Heat

Release board h15f (md5 1980e4c3), open board, still air, no heatsink. Middle and range of the assumptions.

| Load, 25 C air | SoC | Memory | PMIC | 3.3 V converter U3 | Radio | Limits |
|---|---|---|---|---|---|---|
| Four busy cores, 1.68 W | 83 C (78 to 92) | 57 C (54 to 63) | 69 C (64 to 76) | 59 C (55 to 64) | 56 C (53 to 61) | 105 / 95 / 125 / 125 / 125 C |
| Everything in use, 1008 MHz, until it slows down, VDD_SYS 0 W | **151 C (140 to 186)** | **111 C (102 to 130)** | **146 C (134 to 179)** | **131 C (121 to 150)** | **134 C (124 to 156)** | the same |
| The same, VDD_SYS 1.5 W | **205 C (191 to 247)** | **131 C (121 to 153)** | **187 C (171 to 225)** | **145 C (135 to 166)** | **157 C (145 to 180)** | the same |
| Everything in use, 480 MHz, VDD_SYS 0 W | **124 C (115 to 156)** | **100 C (93 to 119)** | **126 C (115 to 156)** | 123 C (114 to 142) | 122 C (113 to 143) | the same |
| The same, VDD_SYS 1.5 W | **180 C (167 to 218)** | **122 C (112 to 142)** | **168 C (153 to 204)** | **139 C (128 to 158)** | **146 C (135 to 169)** | the same |

- **"Everything in use" without a heatsink: the SoC is over its limit in every assumption.** Memory and PMIC are over it by the middle value; at 480 MHz and VDD_SYS 0 W the cool end of the range is just inside, 93 and 115 C. U3 and the radio are over 125 C too, except at 480 MHz and 0 W, where only the hot end is over. The X5R capacitors (85 C) are over in every case.
- With busy cores alone the result turns with the air: 25 C is inside, 40 C gives 97 C (92 to 106), at the hot end 1 C over the limit.
- The firmware slows the CPU from 70 C and shuts down at 105 C.
- `tools/rescope/field.py` on h15f, 1 Jan, tools at d4f81c73: the table above and [TABLES.md](../../docs/fab/electrical/TABLES.md) 5d. If the ordered board has another md5, it runs again

## Residual risk

No electrical assumption above leads to damage of the DDR or USB parts. Heat can: under full load without a heatsink the SoC, the memory, the PMIC, U3, the radio and the X5R capacitors are above their limits, and only the SoC is watched. Two can keep the first board from starting: the drive codes of the DDR and the rise of +1V35. The limits for use stand in README, "Heat".
