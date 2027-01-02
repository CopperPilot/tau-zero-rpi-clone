# Power sequence: start order, reset and faults

**DRAFT, NOT SIGNED.** Author: the author of the electrical tables. The fields are filled for the release board h15f.

Read from branch `fab/evidence` 71a6249. A second reader checked it on 30 Dec; it is in `fab/release` as merge 15a298d. Sources and pages: [TABLES.md](../../docs/fab/electrical/TABLES.md) section 2a, [STARTUP.md](../../docs/fab/electrical/STARTUP.md).

**In short: the start order cannot be proven before the first board.** X-Powers does not publish the order, the steps and the default voltages of our AXP313A. Of the 27 required steps in `rea/critical.json` 10 have a calculated bound, 12 were moved to the first board (R9) by the owner, and 5 are accepted by the owner, not proven (30 Dec, second set): 3 of them are measured in R9, 2 are permanent known limits. The gate stays red for 17.

## The chain

1. +5V rises behind U6 in 5 to 26 ms (calculated).
2. U2 starts by itself, **expected, not published for our lot**. Else a touch of TP13.
3. U2 brings up its rails in steps of 2 to 32 ms, order unknown. +3V3 follows VCC_IO through U3, +1V8_AVCC follows +1V8 through U10 by about 1.2 ms.
4. U2 releases PWROK 8 or 32 ms after the last rail. RS7 and CS3 add about 1.2 ms. U1 leaves reset.
5. The boot ROM reads the straps and FEL, then loads from the SD card, the flash or USB.
6. The loader raises +1V35 from its default, expected about 0.9 V, to 1.36 V and starts the memory.
7. `boot.cmd` holds the radio off for 3 s, then Linux switches it on.

## The 27 steps

| Steps | State | Basis or bench step |
|---|---|---|
| vbat-wl, vbat-bt, vddio-wl, vddio-bt | **Bound, with our own boot script only** (a) | The 3 s in `boot.cmd` |
| sdio-io | **Bound, with our own boot script or our device tree** | 1 s in the device tree before the first clock of the radio, 0.15 s needed |
| lpo-before-wl, lpo-before-bt | **Bound, with our own boot script and the built BOOTDELAY of 2 only** (a) | 3.0 s needed. The script alone counts as 2.9 s, with BOOTDELAY 4.8 s |
| radio-start, radio-up | **Bound** | Both supplies of the radio are the same rail, +3V3 |
| tcxo-ramp | **Bound, from a supply at 0 V only** | Supply of the 32 kHz clock Y3 rises through RW22 and CW27 in 3.6 to 10 ms to 1.6 V; its sheet asks 1.6 to 16 ms, and more than 10 s at 0 V after power-off (Epson TG-3541CE rev 3.0, p6). **A quick unplug and replug is not covered** |
| io-pll, dram-stable, reset-sys, reset-cpu, reset-pll, reset-io | **Moved to R9** by the owner, 28 and 29 Dec | BRINGUP.md 11.2 and 11.10 |
| ddr3-ramp, ddr3-reset-low, ddr3-cke-low, ddr3-cke-active, ddr3-clock, ddr3-txpr | **Moved to R9** by the owner, 30 Dec, as "DDR3L start". It covers all six: the row that was decided on, TABLES.md section 2a, names "the `ddr3-*` steps of `rea/critical.json`" itself, since d963597 of 29 Dec, before the decision | BRINGUP.md 11.24. The rise is calculated at 120 to 210 ms against 200 ms. CKE and clock cannot be probed: the memory test tells |
| reset-dram | **Accepted by the owner, not proven (30 Dec, second set, point A, Q7)**, R9.27. Draft row B26 stays refused | BRINGUP.md 11.26. +1V35 is still at its default when U1 leaves reset; Allwinner asks for its final value 8 ms before |
| ramp-vbat, ramp-io | **Accepted by the owner, not proven (30 Dec, second set, point A, Q1)**, R9.21 | BRINGUP.md 11.20. At least 0.040 ms wanted; the sheet of U3 has 1.2 ms, typical only |
| oscillator | **Accepted by the owner, not proven (30 Dec, second set, point C, Q9a)**, permanent known limit in README | No bench step of its own; it would show as a board that does not start (11.26). At least 4 ms after reset is released, made inside U1. The guide says "controlled internally" and promises no time |
| radio-restart | **Accepted by the owner, not proven (30 Dec, second set, point C, Q9b)**, permanent known limit in README | No bench step. 10 ms with both enables low. Our firmware does it at a cold start, not at every restart of the radio |

(a) **Not proven** when our `boot.scr` does not run, or not with its wait: another system image; an `extlinux.conf` on the card, our own card too, because the built U-Boot looks for it first; a start from a USB stick, the network or an EFI loader; a kernel started by hand at the U-Boot prompt, or over FEL without our script; a saved U-Boot environment with another `bootcmd` or BOOTDELAY. They hold at power-on with our card, with U-Boot from the SPI flash or over FEL when it then runs our `boot.scr`, and after a warm reset with SW1.

## What the owner moved to R9

For the points marked * the owner wrote that a bad result could cost one board.

| Day | Point | Bench step |
|---|---|---|
| 28 Dec | Factory voltages and start order of U2 * | 11.2 |
| 28 Dec | Delay of RESET, order of AVCC | 11.10 |
| 29 Dec | VCC_IO together with VCC_PLL * | 11.2 |
| 29 Dec | Efficiency of U2 and U3 at full load * | 11.11 |
| 29 Dec | Restart of U2 after an undervoltage * | 11.13 |
| 29 Dec | Automatic start at plug-in; TP13 accepted as a stopgap | 11.18 |
| 30 Dec | AVCC off while U2 is off * | 11.19 |
| 30 Dec | DDR3L start * | 11.24 |
| 30 Dec, second set | Rise of +3V3 at the radio * | 11.20 |
| 30 Dec, second set | RESET while +1V35 is at its default * | 11.26 |

Moved means: measured on the first board, not proven. It is no waiver, and the gate stays red.

## Reset and straps (04.02)

| Case | What happens | Basis |
|---|---|---|
| Default boot | PC3, PC4, PC6 up, PC5 down: 1101, SPI NOR. The SD card comes first when it holds an image | Guide p8, H616 user manual p126 |
| Recovery | SW2 or TP1 pulls FEL (U1.B17) low at reset; or no card and an empty flash. USB0 then loads the board | Data sheet p29, RS9 10k up |
| Warm reset, SW1 | U1 resets, the rails stay: U2 restarts only if REG1AH bit 4 is set, default 0 | AXP313A p22 |
| SW1 held while plugging in | U2 watches PWROK as it starts. **Do not do it** | AXP313A p22 |
| Brownout | U2 switches off on an undervoltage. How it starts again is not published | BRINGUP.md 11.13 |

Levels: RESET is pulled to +1V8, its own supply. CS3 is 100 nF, as on two reference boards. It may not simply be made larger, because U2 watches the line.

## Faults (03.05)

`tools/rescope/startup_sim.py`, run again on 30 Dec 2026: same figures as in STARTUP.md. No maker's model was used. The start was run again with the copper of h15f, see below; the fault cases were not.

| Case | Result |
|---|---|
| Start, 3840 corners of the assumed numbers | **Suspended 2 Jan, recalculation with U6's real behaviour.** +5V never under 3.99 V after it has passed 93 % of the plug voltage; 3.94 V is needed ([WAIVERS.md](../../docs/WAIVERS.md) row 38). Before that U8 may start up to six times. Every corner comes up. **At 70 % efficiency, outside these corners, 3.89 V on h15f, under the 3.94 V needed:** in one corner a U8 that stops at 3.94 V does stop, at 3.93 V. Up to seven starts, and +5V1 is up at the end in every corner |
| Planned full load, worst plug and limit | 4.665 V, U6 at 2.25 of 2.299 A: **0.05 A left** |
| Every rail at its own maximum | U6 limits, the board restarts. Not expected |
| Short on J1, board idle | Board goes on |
| **Short on J1, board busy** | **The board resets.** A write to the SD card may be lost. Accepted, 28 Dec |
| Short on +3V3 | U3 stays off until the plug is pulled. SW1 does not help |
| Plug pulled at full load | 0.04 ms until +5V is under 3.47 V: no time to save anything |
| Current from a display into the switched-off board | Not covered: about 38 uA is enough to lift AVCC. BRINGUP.md 11.19 |

## On the release board h15f

- Board: fab/release d4f81c73 (1 Jan 2027), MD5 1980e4c392baadc932a66b8b8d022273, SHA-256 2888f5c49d30fc90aeaf704cd2a82243a3aa1477e1619029630c3fab4ae7bf13.
- `python tools/rescope/make_critical.py --check`: exit 0, current. board.critical: **17 of the 27 required steps open**, the same as in the table above. It counts an 18th finding, `system-rise`, a recommendation of Allwinner.
- `control_paths.py`: no failure. RESET: 81.7 mm of track in all, limit 95; U1.A16 to CS3 5.5 of 8.0 mm, to RS7 7.0 of 11.1 mm, clamp ED16 0.47 mm from SW1. FEL: 63.4 of 95 mm.
- Copper at 85 C from the plug through to U8 and back in the ground: 40.9 mOhm (3.0 to U6, 35.3 from U6 to U8, 2.6 in the ground). Start with 36, 45 and 60 mOhm, 3840 corners each: no fault, lowest +5V 3.998 V against 3.94 V, **0.058 V left**.
- The ten bounds were read by a second agent, a3bbfee8b8d12b761, on 1 Jan: all ten hold, under the conditions in the table. By documents and calculation, not measured. File: `/media/NG/tau-fab/dsreview/h15f-bounds-read.txt`, not in the repository. Not signed.

## What this does not show

- Any measurement. The first power-up can cost the board; BRINGUP.md 11.2 comes first, on one board only.
- Ringing, stability of the converters, or anything inside U1.
- Backfeed through USB, J1 or the header into the board while it is off. Only the current from a display is calculated.
