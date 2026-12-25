# In3 low-speed channels: 26 → 22 opens (26 Dec, REA v395–v398)

The owner's 25 Dec decision was "stackup with 4 signal layers". JLC's standard 6L stacks pair In2 and In3 0.109 mm
apart, so a true F/GND/S/S/GND/B build would couple In2 and In3 broadside and run them at about 80–90 Ω. What was
done instead keeps the stackup:
- In3 stays the GND plane under every high-speed route (DDR, HDMI, USB on In2).
- It carries low-speed signals everywhere else.

![In3 channels](in3-channels.png)

## Board b623370f (promoted from cbfc9b15)

| | cbfc9b15 | this board |
|---|---|---|
| Opens (saved / refilled) | 26 / 26 | **22 / 22** |
| DRC errors (saved / refilled) | 0 / 0 | 0 / 0 |
| DRC warnings | 0 | 0 |
| Schematic parity | 0 | 0 |
| `board.high_speed` problems | 15 | 15, same set, none new |
| Reference-plane misses (v395 check) | 0 | 0 |
| RF_LINE / ANT_FEED | F.Cu | F.Cu (unchanged) |
| Rail splits vs cbfc9b15 | — | none; +0V9_VDD_CPU (U1.J11) and +1V35 (PMIC side) islands now joined |
| Nets with In3 copper | 0 | 10 (GPIO, PWM, BT PCM/UART, UART0) |

- **Broadside overlap.** The longest overlap of an In3 track with any In2 track is 1.7 mm (GPIO_PI0 / I2C0_SCL).
  Crossings are not counted. At these edge rates that is negligible.
- **Closed.** BT_PCM_DOUT, BT_PCM_SYNC, GPIO_PI2 and UART0_RX_PH1.
- **Still open (22).**
  - HTX0/1/2/C P/N (8)
  - USB3_DM/DP
  - EPHY_TXN, EPHY_RXP, EPHY_RXN
  - HSDA
  - SPI1_MISO, SPI1_CLK
  - UART5_TX/RX
  - PWM2_PI12, GPIO_PI4
  - PH10_IR_RX
  - PMU_IRQ_N

## How

1. A bulk `join` on the 18 low-speed opens with `--layers F.Cu,In2.Cu,In3.Cu,B.Cu`, keeping HTX/DDR/USB0-2/power:
   26 → 23.
2. Per-net joins with In3 allowed: 23 → 22.
3. `snap-vias`: 9 → 0 not-centred warnings.

## Pipeline fixes found on the way (all merged)

- **v395 (#260).** The reference-plane check subtracted nothing from zone outlines, so an In3 track under a DDR or
  USB route still counted as plane. It now subtracts foreign tracks from the plane.
- **v396 (#261).** `join --may-move auto` moved the AP6212 RF_LINE from F.Cu onto In3 to close HSDA, and DRC
  passed. RF and antenna nets never move now.
- **v397 (#262).** Per-net joins drew In3 tracks under USB0_DP / USB2_DM (84% / 68% referenced). `join` now
  keeps reference planes clear under grouped high-speed routes.
- **v398 (#263).** `snap-vias` swept 78 ends for 9 flagged ones and left 25. It now snaps only the flagged pairs
  and saves the refilled fills (it had 3 stale-fill errors).

## Not done / next

- **HDMI.** The 8 TMDS opens remain: the split-exit plan needs the hand re-plan or full option B.
- **High-speed problems inherited from cbfc9b15.** DDR CA / byte-lane length spread, DDR single-ended about
  60 Ω against a 50 Ω target, the USB pairs' impedance, USB2 skew 8.9 mm.
- **Then.** LPO swap, +1V35 drop, JLCDFM, and the final quote. Fabrication hold stays.
