# P8 cold start · fabrication hold

[REA v238](https://github.com/CopperPilot/rea-hardware/pull/103) checks [71 physical pins and 26 time relations](../../../../rea/critical.json). All bindings match [P8](../v237/README.md). The two declared circuit dependencies plus two required relations form a contradiction in the conservative, fully discharged case.

1. U2 DLDO1 starts H616 VCC_IO and drives R39/R46, the enable divider on U3.
2. U3 must see its enable rise before it supplies L2, U60 B7 and F7. Assume no prebias, no injection and a valid 5 V input.
3. [H616 §5.11.1](https://linux-sunxi.org/images/3/30/H616_Datasheet_V1.0.pdf#page=55) starts VCC_PLL and VCC_IO together. U2 ALDO1 supplies PLL, GPIO G and radio I/O.
4. [CYW43438 §20.1](https://datasheet.lcsc.com/datasheet/pdf/0b233141a5b874961d70da172f11c103.pdf?productCode=C2951523#page=84) needs VBAT before or with VDDIO. A radio reset delay cannot alter when power arrives. Treat rise onset and full availability separately. Rise onset is our conservative interpretation. Pin voltages remain unmeasured.

## Bounded transient check

The [ngspice sweep](boot.json) starts both linear PMIC ramps together. Each takes 40, 500 or 2,000 µs. Use 1.5 or 2.0 V enable and 0.6, 1.2 or 2.4 ms linear soft start with a 5 pF enable load, no output lag, no trace drop, a 10 kΩ / 100 kΩ divider and fully discharged outputs. Only the divider and setpoint come from the board. [SY8089AAC, page 4](https://datasheet.lcsc.com/datasheet/pdf/b89d9965f449d2e3580efdbdb3cc709b.pdf?productCode=C5187495#page=4) lists 1.5 V enable high and 1.2 ms typical soft start under its test conditions. All sweep bounds are scenarios. This behavioral circuit cannot establish a part-specific guarantee.

At 500 µs on both rails, 1.5 V enable and 1.2 ms soft start, the simulation gives 250.045 µs to enable. F6 reaches 90% at 450 µs and F7 at 1,330.19 µs. F6 reaches 10% first in 50/54 scenarios and 90% first in 45/54. The 90% difference ranges from 3,457.5 µs early to 1,240.075 µs late. These counts have no probability interpretation. Very slow ALDO1 can reverse the 90% crossing while leaving the start order unchanged. Inspect 0–100% rise on both pins and verify at least 40 µs on each. Verify 150 ms from both VDDC and VDDIO availability to the first SDIO access, and at least 10 ms in the joint off state before re-enabling either radio.

## Other startup findings

* [AXP313A §6](https://datasheet.lcsc.com/datasheet/pdf/ace17b6ccf0935eec1dd20b25fd5d623.pdf?productCode=C5365290#page=18) has configurable power-on settings. PWROK follows supply stabilization, but a guaranteed 8 ms to H616 RESET release is missing. The 100 Ω / 1 nF reset path does not establish that delay. Verify actual programmed rail voltages, ramps, T1, T2, T3 and T4 with the exact ordered variant. T1 is a recommendation. Measure the latest 90% crossing of each preceding rail and sustained regulation, clock stability and reset edges. The diagram's core groups share rails on P8.
* [Hynix §3.2.1.1, pp. 13–15](https://datasheet.lcsc.com/datasheet/pdf/8c6bc79fc4ddd7e4f398b954dcc5c828.pdf?productCode=C2912103#page=13) defines Ta as the first 300 mV crossing of any memory supply and Tb as the time all supplies and references are in range. The F1 events refer to the complete supply set. The tINIT0–5 checks use Ta, Tb, release, preceding CKE low, first active CKE, the fifth complete stable boot clock and first MR transaction on both channels. Count clock periods directly. The boot test guarantee is at 18 ns minimum period. A faster boot needs system evidence. Shared VDD2 and VDDQ imply their lumped start order. Still check the VDD1 ramp after RD6, the VDD1 to VDD2 and VDD2 to VDDQ voltage differences through shutdown, ground offsets, pin levels, CS, calibration and training.
* Proposed trial only. Put PG, F6 and all PG pull-ups on the supply at B7/F7. [H616 p. 35](https://linux-sunxi.org/images/3/30/H616_Datasheet_V1.0.pdf#page=35) and CYW43438 Table 24 permit 3.3 V. The reference and 1% R40/R41 bounds alone give 3.208–3.450 V. Check DC loss against 3.0 V functional and above 3.2 V for specified RF performance. The latter has less than 8 mV low-corner margin before PCB loss. Include the feedback current, input variation, regulation and transient terms separately. [H616 user manual §3.13](https://linux-sunxi.org/images/2/24/H616_User_Manual_V1.0_cleaned.pdf#page=276) shows a 10 kΩ external fanout pull-up. P8 lacks it. Address LPO drive, amplitude (200–3,300 mV p-p), ±200 ppm and 30–70% duty before accepting the trial. Confirm bank configuration and SDIO margins.

## Replay

Run from this checkout with REA 8bc37ca, KiCad 10.0.4 and ngspice 36. [Prototype](prototype.json) and [production](critical.json) exit 1, with 205 and 244 errors. Both add one compound conflict and 22 unproven requirements. There is one unproven recommendation. No unrelated check changed. The [KiCad review](../../../../rea/reviews/01.05.md) remains clean. The PCB, all manufacturing files and the previous factory result are unchanged.

```sh
python tools/startup_screen.py > /tmp/p8-startup.json
python -m pytest -q tools/test*.py
python tools/check_design.py --prototype
python tools/check_design.py
```
