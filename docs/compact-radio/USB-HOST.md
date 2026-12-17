# USB-C host attachment and overload protection

## Selected design

The [probe](README.md) uses the TUSB320LAI in source-only GPIO mode. Both CC lines fit on the existing stack with both protection diodes and the connector fixed in its original position. The SY6280AAC keeps the nominal 0.83 A fault limit. That leaves about 1.67 A at the nominal 2.5 A input limit compared with 0.78 A for the integrated alternative at its typical limit. These are arithmetic margins before tolerances and transients. The port advertises default USB current. Neither fault limit is a promised peripheral load.

![CC routing and controller before and after](usbhostpic.png)

ED14 at x 146.75, y 113.08 blocked the second CC branch. Moving it near U7 freed the branch but the first placement overlapped ED12. Shifting U7 0.42 mm and placing ED14 at x 154.34, y 92.48 cleared the interference. HOST_ID needed access to all six permitted signal layers in the successful search. The three restricted searches using only one inner layer each failed to reach Q2.

| KiCad result | Original | Controller |
| --- | ---: | ---: |
| Opens saved / refilled | 146 / 146 | 137 / 137 |
| Other errors / warnings per pass | 0 / 98 | 0 / 98 |
| CC1 / CC2 | Both open | 18.923 / 19.562 mm, two vias each |
| HOST_ID | Absent | 32.949 mm, five vias |
| USB1_VBUS_EN | 62.708 mm, five vias | 55.148 mm, four vias |
| Total tracks / vias | 2387 / 837 | 2444 / 850 |

ERC and parity were clean. The two circuits have different pad counts. Modeled USB, HDMI and DDR clock and strobe skew stayed unchanged. Projected gaps under PMU_IRQ_N increased 0.0017 mm. DDR still fails with 36 benchmark findings. The 195 unique top placements match all 71 provisional part codes by reference. Five-board parts rose from $242.09 to $248.49 at the refreshed prices. No board process change or supplier quote.

[TI sections 7.2 and 7.3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) describe mode selection and attach signaling. Check the active-low ID to Q2 path, 3.3 V sequencing, bypass and switch behavior on hardware. Legacy Type-C 1.0 dual-role devices have an interoperability limitation. CP26 moved electrically to the switch input and remains remote. At this checkpoint CP27, R45 and power distribution needed routing. The [switch revision](README.md#usb-host-switch) connects R45 and the [output revision](README.md#usb-host-power-and-microsd) connects CP27 and the host supply. Verify capacitance, inrush and discharge before release.

## Earlier comparison

The following results describe the 146-open baseline and initial trials before moving ED14.

## Cable detection

RP3 and RP4 pull the two CC pins up to 3.3 V through 36 kΩ. Each drives the gate of an [AO3401A](https://www.aosmd.com/res/datasheets/AO3401A.pdf). Either transistor can enable U4. A 5.1 kΩ sink termination gives approximately 0.41 V on CC and −2.89 V gate to source. A 1 kΩ cable termination gives 0.089 V and −3.21 V. The second case drives the transistor even harder. This circuit can therefore enable 5 V with only an electronically marked cable attached. This is a circuit analysis, pending bench verification.

A source has to distinguish a cable alone from a sink. See the [USB Type-C specification, source connection states](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf#page=152) and [TI attachment response table 2](https://www.ti.com/lit/ds/symlink/tps25820.pdf). Validate both plug orientations, an empty marked cable, detach discharge, inrush, faults and simultaneous system load on real hardware. Neither option includes a dedicated VCONN supply. Verify cable compatibility before making any compliance claim.

## Initial trial results

![Actual copper for both source-controller trials against the current probe](hostcompare.png)

The same six signal layers and antenna reserve were used with the existing data traces fixed. Each pass had a 35 to 40 second ceiling. The original circuit failed at Q2 and ED14. Routing CC2 first on the integrated switch closed CC2 alone and blocked CC1. No candidate completed both lines.

| Circuit | Opens before CC pass | After | CC1 length | Added routing vias | Other DRC errors saved / refill |
| --- | ---: | ---: | ---: | ---: | --- |
| Original | 146 | 146 | Open | 0 | 0 / 0 |
| Separate controller | 149 | 147 | 18.515 mm | 2 | 0 / 0 |
| Integrated switch | 143 | 142 | 24.230 mm | 2 | 0 / 0 |

These boards have different endpoints. The separate controller joins three CC1 pads including ED13. The integrated switch joins two. Neither changed projected reference coverage under existing USB data lines. Both trials leave unresolved supply and control connections and omit the new local input bypass part from the placement. CP26 was reassigned to the switch input in the trials and still needs placement and inrush review. Neither trial includes the final pad, mask and paste checks against the manufacturer package drawings.

## Selection rationale and initial cost basis

Prefer the separate controller to retain host fault isolation. The [SY6280A current equation](https://atta.szlcsc.com/upload/public/pdf/source/20180731/C207620_213C4AA0F820DFC4FB18E0BAA3E79F47.pdf#page=2) gives 6800 / 8200 ≈ 0.83 A. Configure the [TUSB320LAI](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) for source-only operation in GPIO mode. ID drives Q2, with a 200 kΩ pull-up. PORT uses 4.7 kΩ to VDD. Check the startup ramp and ID timing, EN_N, unused pins, discharge and accessory behavior.

The [TPS25821](https://www.ti.com/product/TPS25821) integrates switching and CC detection. Ground CHG for standard USB advertisement. Its typical short-circuit limit is 1.72 A, with 1.6–1.84 A specified under the datasheet conditions. Only about 0.78 A of the nominal board input limit remains at the typical host limit, before tolerances and transients. This limit does not authorize peripherals to draw 1.72 A. Review the reference resistor tolerance, thermal pad, output capacitance and eFuse coordination.

JLCPCB and LCSC catalog reads on 17 December 2026 showed 1,668 units each for [C132554](https://jlcpcb.com/partdetail/TexasInstruments-TUSB320LAIRWBR/C132554) and 1,150 each for [C2861545](https://www.lcsc.com/product-detail/C2861545.html). Prices below use JLCPCB first-tier USD per piece and [the existing BOM snapshot](provisional.csv).

- The separate option adds C132554 at $1.345, C138163 at $0.0011, C138135 at $0.0012 and C85923 at $0.0165. Remove Q3 and the two original 36 kΩ values. The incremental parts estimate is $6.40 for five boards.
- The integrated option adds C2861545 at $1.2669 and C96446 at $0.0243. Reuse R44 for REF in standard mode. Remove Q2, Q3, RP3, RP4, ED13, ED14, R45, R49 and the old U4, saving $0.3191 per board. The incremental parts estimate is $4.86 for five boards.

No supplier quote or reservation. Figures exclude attrition, setup, assembly, PCB fabrication, shipping and taxes. No HDI change assumed. The published fabrication package is unchanged.
