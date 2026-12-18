# Where the voltage goes on E1

**Keep fabrication and assembly on hold.** The [E1 geometry](../v239/README.md), parts, prior isolated export and JLCDFM result are unchanged. [REA v240](https://github.com/CopperPilot/rea-hardware/pull/105) adds four failing voltage checks to the [prototype](prototype.json) and [production](critical.json) gates, now 209 and 248 errors. KiCad ERC, saved and refilled DRC, schematic parity and physical refill comparison remain clean. Only checklist item 01.05 is accepted.

## Concurrent load case

Drive the board at **5.000 V directly at the input contacts** with passive cooling and a nominal 3 A source. At 1.86 A, the [previous load line](../v231/README.md) would miss the drops at individual loads. The [new test](../../../../tools/board_current.py) prescribes balanced pin currents on 12 nets using the saved copper on all ten layers. It assumes 85 °C uniform copper and a 20 µm conducting barrel wall. The 45 °C prototype limit refers to ambient air. No board temperature has been measured.

|Measured path|Board loss including return|Additional modeled loss|Voltage at load|Margin|
|---|---:|---:|---:|---:|
|USB host at 500 mA|208.18 mV|123.70 mV|4.668 V|−81.88 mV vs 4.75 V|
|HDMI at 50 mA|136.47 mV|87.70 mV|4.776 V|−24.17 mV vs 4.80 V|
|Radio B7|35.55 mV|Low divider corner|3.172 V|−27.75 mV vs 3.20 V|
|Radio F7|39.73 mV|Low divider corner|3.168 V|−31.93 mV vs 3.20 V|

USB loses 25.00 mV before U6, 91.35 mV from U6 to U4, 89.96 mV from U4 to the connector and 1.87 mV in the return. Even an ideal input cable leaves a deficit. Any additional 25 mΩ shared source path costs 46.5 mV at this current. The radio still exceeds its 3.0 V functional floor at these corners. The 3.2 V threshold concerns guaranteed RF performance. Improve the bus and host copper, preserve reference coverage, then reassess regulator accuracy, losses and the voltage required at the board inlet.

The model predicts 291 mW dissipated in the 12 conductors, including 34 mW in barrels. The CPU's smallest allocated DC margin is about 2.5 mV and the DRAM core's is 21.2 mV. Those allocations use 3% of nominal voltage as a planning target. PMIC accuracy, package loss, RD6, ripple and transient requirements remain separate. A positive routing margin does not certify a rail.

## Inputs and uncertainty

* The CPU gets 1.65 A at 0.9 V, system 1.10 A at 0.9 V, DRAM rail 0.70 A at 1.1 V, ALDO 80 mA at 1.8 V, I/O 60 mA at 3.3 V and U3 output 430 mA at nominal 3.3 V. That is 5.006 W of assumed local output. Use 0.22/0.37/0.36 A at U2 VIN3/1/2 and 0.36 A at U3 VIN. Add 0.50 A USB and 0.05 A HDMI, no external header or FPC load. This is a fixed allocation with approximate conversion losses. It does not iterate device efficiency or regulated input current against local voltage.
* [CYW43438 Rev M, Tables 24 and 39](https://datasheet.lcsc.com/datasheet/pdf/0b233141a5b874961d70da172f11c103.pdf?productCode=C2951523) lists typical packet-engine transmit current of 320 mA at 3.6 V VBAT, 1.8 V I/O and 25 °C with Bluetooth off. Use that as a stress point. Split it 200/120 mA between B7/F7, assume 10 mA radio I/O and allow 100 mA for SD and 10 mA for flash. The split, voltage dependence, duty and simultaneous traffic are uncharacterized. Distribute currents equally among each named group of IC balls. Reference the radio at the actual R40/R41 divider lands.
* [SY8089A](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495) gives a 0.588–0.612 V reference under its stated test conditions. The test uses 0.588 × (1 + 99 / 22.22) V. The ±50 nA feedback figure at its stated bias suggests a further roughly 5 mV sensitivity. It is excluded from the table along with resistor temperature drift and transient error. Check both voltage extremes before changing the setpoint.
* Apply 45 mΩ for [TPS259470A](https://datasheet.lcsc.com/datasheet/pdf/dc28fcce6a78e4691de43e12b02a38e4.pdf?productCode=C3662799) from the specified 3 A condition and 80 mΩ typical for each [SY6280A](https://datasheet.lcsc.com/datasheet/pdf/0271e5b2ca2a46b8bb16f65855f12fe2.pdf?productCode=C55136). Use the USB and HDMI floors here as design screens. Contact, solder, cable, temperature and part-specific switch bounds still need qualification.
* [Finer mesh](phy-E1-0.6.json) and [coarser mesh](phy-E1-1.4.json) reproduce the same four failures. With the finer mesh, 20 °C copper and 25 µm walls, USB still misses by 38.6 mV and HDMI passes by 4.6 mV. At 105 °C and 15 µm, USB misses by 101.7 mV and six CPU balls exceed the provisional DC allowance. The temperature and wall corners are assumptions. A plated barrel approximation omits actual fill metal. The switch resistance assumptions stay fixed throughout.
* The [2.556 A case](../v231/README.md) remains a separate stress calculation with 7 W local load and 250 mΩ upstream path. A 3 A supply rating alone cannot guarantee either a 2.5 A eFuse margin or an adequate connector voltage. The new failures occur well below that stress case.

## Reproduce with KiCad 10 and REA d1aedaf

```sh
python tools/board_current.py --verify
python tools/board_current.py --sweep --scale 0.6 --replay
python tools/board_current.py --sweep --scale 1.4 --replay
python -m pytest -q tools/test*.py
python tools/check_design.py --prototype
python tools/check_design.py
```

The two release commands intentionally exit 1. Read their findings. The diagnostic replay emits numerical evidence. The release gates enforce the required case.
