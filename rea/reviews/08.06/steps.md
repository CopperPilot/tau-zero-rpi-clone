# 08.06 Bring-up: stop conditions and owners

**DRAFT, NOT SIGNED.** 30 Dec 2026. Author: the evidence agent. A second reader signs. Read from firmware/BRINGUP.md; nothing has been run.

**Owner of every step: the project owner.** Checklist R9 is marked (H) throughout, and BRINGUP section 11 says: a reading outside "Pass" is a finding for the owner. The one at the bench removes the power at "Stop". No agent may turn a "Stop" into a pass.

## Order

| Step | BRINGUP | Goes on only if |
|---|---|---|
| 1. Look at the board without power | **not in BRINGUP, see "Missing"** | - |
| 2. First power-up: 5.0 V, 300 mA limit, no card, blank flash, one board only | sections 0 and 1, with 11.2 | no stop condition of the table below |
| 3. Console and FEL | 2, 3 | `sunxi-fel ver` answers |
| 4. SPL and memory | 4, 5 | 512 MiB, memory test 0 errors |
| 5. Rails again after SPL | end of section 1 | +1V35 at 1.32 to 1.40 V |
| 6. Radio, HDMI, USB | 6 to 8 | - |
| 7. Power limits, GPU stays off | 9 | - |
| 8. Measurements | 11.1, 11.3 to 11.30 | each row below |

## Stop at the first power-up

| Rail | Stop |
|---|---|
| VBUS | outside 4.75 to 5.25 V, or the supply limits at 300 mA |
| +5V | 0 V |
| +5V1 | over 5.25 V: connect nothing |
| **+1V35** | **over 1.45 V. Over 1.575 V: do not power the other boards** |
| +3V3_VCC_IO, +3V3 | over 3.45 V, or 0 V |
| +1V8 | over 1.9 V |
| AVCC | over 1.836 V, or under 1.764 V with +5V and +1V8 present |
| VDD_SYS, VDD_CPU | over 1.0 V, over 1.1 V |
| DDR_VREF | more than 3 % from half of +1V35 |
| AP_RESET_N, PMU lines | over 2.0 V |
| U2, U3, U6 | hot |

## Steps of section 11

"More boards" = the step itself names a result after which no more boards are ordered, or the owner decides first.

| Step | Pass lines | Stop line | More boards |
|---|---|---|---|
| 11.1 Voltage spikes at U8 | 1 | yes |  |
| 11.2 PMIC factory voltages and start order | 3 | yes | yes |
| 11.3 SYS current with the GPU off | 1 | yes |  |
| 11.4 Resistance of TYPEC2 VBUS to GND | 1 | yes |  |
| 11.5 26 MHz crystal of the radio | 1 | **no** |  |
| 11.6 Load capacitors of both crystals | 1 | **no** |  |
| 11.7 SoC and DRAM temperature | 1 | yes |  |
| 11.8 Output of the Wi-Fi buck, LW1 | 1 | yes |  |
| 11.9 Antenna matching and channel 13 | 1 | yes |  |
| 11.10 Reset delay and AVCC order | 1 | yes |  |
| 11.11 Input current, +5V, heat of U2 and U8 | 4 | yes | yes |
| 11.12 Start and load step of VDD_SYS with C54 | 2 | yes |  |
| 11.13 Restart after a short loss of power | 1 | yes | yes |
| 11.14 Noise of DDR_VREF and memory test | 3 | yes | yes |
| 11.15 3.3 V at the header under its whole budget | 1 | yes |  |
| 11.16 SDIO levels at the radio without external pull-ups | 4 | yes | yes |
| 11.17 Rails after `poweroff` | 1 | yes |  |
| 11.18 Start at plug-in | 1 | yes | yes |
| 11.19 AVCC while the PMIC is off | 1 | yes | yes |
| 11.20 Rise of +3V3 at the radio | 1 | yes | yes |
| 11.21 Jitter of the 32.768 kHz clock | 1 | yes |  |
| 11.22 USB at high speed | 1 | yes | yes |
| 11.23 Ripple of the SoC supplies | 1 | yes |  |
| 11.24 DDR3L start | 3 | yes | yes |
| 11.25 HDMI picture | 1 | yes | yes |
| 11.26 RESET of the SoC while +1V35 is at its default | 1 | yes | yes |
| 11.27 Wi-Fi near the board's own copper | 1 | yes | yes |
| 11.28 Header beside the radio | 1 | yes | yes |
| 11.29 SD card clock at the card | 1 | yes | yes |
| 11.30 Input voltage when a live cable is plugged in | 1 | yes | yes |

## Missing in BRINGUP.md

| What | Why it matters |
|---|---|
| **A check before the first power:** look at U1, UD1, U2 and the connectors with a magnifier; resistance of each rail to GND at TP2 to TP8 | A short is found without damage. Section 1 starts with power on. No limits exist either, and no source gives them: the first good board would have to |
| Stop line of 11.5 and 11.6 (crystals) | They have a pass only. A failed one does no harm: retune, then measure again |
| A log sheet | Section 11 asks for reading, board number, room temperature and instrument; there is no form |
| Damaged boot media | rea/reviews/04.04/boot-matrix.md |
| Attenuator for the desense test | rea/reviews/06.07/interference.md |

## What there is

- Instruments: BRINGUP section 0 and the first line of each step.
- Recovery image and FEL tool: `firmware/SHA256SUMS`, 14 files; section 3.
- Memory trials 1 to 5 in fixed order: section 5.
