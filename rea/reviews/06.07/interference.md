# 06.07 Interference: risk matrix and test plan

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Calculated or read from documents, nothing is measured.
Figures: TABLES.md 9 and 6b, board h12 and earlier. They are calculated with assumed edges and a 5 dB noise figure. **The run on the final board replaces them.** "Loss" = sensitivity of the 2.4 GHz receiver.

## Risk matrix

| Source | Path to the radio | Loss | Likely | Harm | What holds it down | Shown by |
|---|---|---|---|---|---|---|
| HDMI data, 1080p60 | HTX0_P 0.141 mm beside the feed for 4.3 mm | **34 dB, FAIL** | high | high | layout must change; target 3 dB for all sources together, our own choice | BRINGUP 11.27 |
| HDMI at 720p60 | a harmonic of its clock on 2450.25 MHz, Wi-Fi channels 7 to 10 | **30 dB, FAIL**. Candidate for h14: 10.6 dB on these channels | high | high | the same; 1080p60 or another channel, by calculation. Stated in README | 11.27 |
| HDMI clock alone | the same | 7.6 dB | medium | medium | the same | 11.27 |
| LX3, switch node of the memory rail | land of LP3 0.26 mm from the feed | 4.4 dB | medium | medium | distance on the final copper | memory load on and off |
| USB1 D- | 0.15 mm from the feed; the lands of TYPEC2 are fixed | 1.7 dB | medium | low | at least 0.2 mm is asked, h12 has less; counted in the 3 dB | copy on TYPEC2 while `iperf3` runs |
| LX2, switch node of the CPU rail | 0.45 mm | 0.5 dB | medium | low | distance | CPU load on and off |
| All sources, HDMI off | - | **5.3 dB, FAIL against 3 dB** | medium | medium | layout | 11.27 |
| DDR at 480 MHz | 5th harmonic at 2400 MHz, the edge of the band | conducted path under 0.2 dB; through the air not calculated | low | medium | distance | memory test while `iperf3` runs |
| 24 and 26 MHz crystals, 32.768 kHz | harmonics every 24 and 26 MHz | not calculated apart; under 0.2 dB each on the conducted path | low | low | short tracks | channel scan |
| Switchers U3, U8 | through +3V3 and the air | supply noise is left out of the model | not known | medium | capacitors at UW1 | 11.8, 11.23 |
| Radio to HDMI, USB and memory | its sending power on their lines | **not calculated** | not known | low | distance | 11.22, 11.25 and memory test while sending |
| Bluetooth against Wi-Fi | one antenna, one chip | time sharing inside the AP6212 | certain | low | made by the maker; no result of ours | `iperf3` with a Bluetooth link |
| USB 3 devices near the antenna | 2.4 GHz noise of USB 3 | the ports are USB 2.0, a USB 3 stick runs at 480 Mbit/s | low | low | - | - |

"Through the air", from tracks and cables straight into the antenna, is in no figure here.

## Matching and access for the instrument

- Plan, parts and limits: BRINGUP 11.9. Lands: R10 in series, CW28 and CW29 to ground.
- **No permanent stub and no connector.** The cable is soldered to R10's lands with R10 lifted, and calibrated at its end.
- Tuning range: R10 2.7 to 33 pF, CW29 1.0 to 4.7 nH, CW28 empty or 0.5 to 2.2 pF, never a coil.

## Fixture for the desense test

| Need | Why |
|---|---|
| Access point at 2.4 GHz, 20 MHz, wired computer with `iperf3` | throughput and signal, 11.27 |
| Step attenuator with a cable to R10, or a shielded box | sensitivity at 1 and 54 Mbit/s (A p9: -90 and -71 dBm, +/-2 dB). Without it only throughput is seen |
| One source at a time: HDMI off, 720p60, 1080p60; memory test; CPU load; USB copy | names the source |

BRINGUP.md has the first row only. The other two are not in it.

## Regulation

README says it, "Radio regulation": the board has no radio approval of its own, and the certificates of the AP6212 do not automatically cover it. We found no approval that covers another antenna than the maker's. **No plan for an approval exists; the coordinator decided on 30 Dec 2026 that none is needed at this stage.**
