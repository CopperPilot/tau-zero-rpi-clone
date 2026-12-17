# Tau Zero · 28 opens · fabrication hold

The 17 December 2026 experiments keep the 65 × 30 mm outline, ten layers, existing drill sizes and three spans. The FPC, USB-C ports, HDMI, header and card socket stay fixed. The two local boards differ at the antenna and nearby escape. Neither replaces the published hardware or fabrication files.

## How Raspberry Pi found space

The [Zero W design account](https://magazine.raspberrypi.com/articles/pi-zero-w-wireless-antenna-design) describes a licensed Proant resonant cavity. The triangular opening between HDMI and USB removes copper on each layer. The nearby passives tune the antenna. [Zero 2 W photos and X-rays](https://www.jeffgeerling.com/blog/2021/look-inside-raspberry-pi-zero-2-w-and-rp3a0-au/) show the edge geometry and dense package connections. A projection superimposes layers, so it cannot establish pair spacing, net assignments or return continuity. Placing components on top still uses internal layers for escape.

[Raspberry Pi's Zero 2 W](https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/) combines the processor and 512 MB SDRAM in RP3A0 and supports 2.4 GHz Wi-Fi. Tau routes a separate 1 GB LPDDR4 package and uses the [12 × 12 mm dual-band AP6256](https://www.ampak.com.tw/product/WiFi-Bluetooth/stamp-type-1T1R/AP6256). Its KiCad file has 36 front and 145 back footprints, including non-assembled items. An integrated antenna would need its own 2.4/5 GHz design, keepout, matching, enclosure detuning and RF validation.

![Top copper and the two antenna sites](edge.png)

The gold sample spans board coordinates x 144.5–151 and y 90.4–93.2 mm in KiCad. It is a congestion probe, not a prescribed antenna size. Tracks intersect F, In2, In3, In6, In7 and B. In1, In4 and In8 each have 15.18 mm² of ground and In5 has 13.49 mm² of 3.3 V in this 18.2 mm² window. Clearing the region would disturb USB, HDMI, power and clocks. U3 and L2 sit immediately beside it. An X.FL site near x 146.1 also runs into CC1 and VBUS and lies over 24 mm in X alone from R10.

## Two independent routing gains

[REA v195](https://github.com/CopperPilot/rea-hardware/pull/60) closes the ED16.4 to J1.11 branch. The central drill hit TX+, AP_WAKE_BT and LINEOUTL and missed WL_REG_ON clearance. Moving the centre 0.20 mm right within the land, reusing the TX+ tee and shifting two inner traces resolves it. A uniform audio shift hit PH10_IR_RX, so the offset starts after that via. The 0.25/0.15 mm filled through via and 0.690 mm front trace reduce TX− from two opens to one. U1.A20 is still isolated. TX+ grows 0.090 mm, AP_WAKE_BT 0.290 mm and LINEOUTL 0.111 mm. Only 60.1% of that short TX− centreline projects onto In1 ground including the via antipad. Pair delay, coupling and impedance remain unresolved.

![Connector and both inner traces](eth.png)

[REA v196](https://github.com/CopperPilot/rea-hardware/pull/61) closes the entire +5 V net. The CPU escape blocked access below U2.20. Its 0.25/0.15 mm via slides 0.207 mm toward U2.1. The new 2.553 mm front path is 0.18 mm wide. Trials at 0.20 mm conflicted with CP6, U60 or PWRON. Check current, heating and switching loop area before acceptance.

![PMIC before and after](power.png)

| KiCad 10.0.4 checkpoint | Opens | Errors | Warnings | Vias |
|---|---:|---:|---:|---:|
| r6 HOLD-FINAL | 30 | 0 | 385 | 837 |
| ED16 branch | 29 | 0 | 385 | 838 |
| U2 power, original U.FL | 28 | 0 | 383 | 838 |
| U2 power, top X.FL trial | 28 | 0 | 382 | 838 |

The counts agree saved and refilled. Both 28-open variants have clean ERC and schematic parity. Replay the two plans in order on a copy of the r6 checkpoint with its project settings. Each command uses a 45 s budget. The plans are in REA's examples directory.

```sh
rea-hw pad-bridge "$pcb" ED16.4 J1.11 --via-xy 119.43 104.20 --size .25 --drill .15 --width .09 --max-seconds 45 --plan examples/tau-ed16-bridge.json
rea-hw path-trial "$pcb" examples/tau-u2-power.json --max-seconds 45
```

## Top-side X.FL trial only

![Top and underside from above](rf-final.png)

The U.FL and J1 lands overlap by 1.4175 mm². X.FL-R-SMT-1(02) at (121.38, 97.81) mm clears the FPC and TYPEC1 by 0.533 and 1.004 mm in nominal unmated STEP models. LW1 moves 1.35 mm left on the back. The receptacle now lies 2.59 mm from the locked position, beyond its 1.5 mm tolerance. A different plug is required. Verify mated cable exit, bend radius, mounting screw and assembly access before accepting this interface.

![Actual front zone fill at the connector](keepout.png)

[Hirose page 8](https://datasheet.lcsc.com/datasheet/pdf/9bfbf3434e6d76626caecaf0b39ef1bf.pdf) prompted a land correction and front keepout. The central 1.4 × 1.4 mm window contained 1.851 mm² of poured ground before correction and zero after refill. ANT1–R10 track total falls from 5.156 to 0.426 mm and R10–U60 from 9.155 to 8.003 mm. The new 0.105 mm external feed estimates 50.7 Ω on uniform sections. The 0.030 mm front section lies wholly over the via antipad and only 26.6% of the back section projects onto In8 ground. The launch needs a field and return-path review. The width estimate cannot validate the transition.

| USB3 route including protection branches | U.FL control | X.FL via above connector | X.FL direct front branch |
|---|---:|---:|---:|
| D+ track mm | 37.219 | 38.440 | 36.092 |
| D− track mm | 31.270 | 31.270 | 31.270 |
| Absolute track difference mm | 5.949 | 7.170 | 4.822 |
| D+ / D− vias | 4 / 3 | 4 / 3 | 3 / 3 |
| REA coupled outside ball field | 26.8% | 27.0% | 20.3% |
| Board geometry errors | 40 | 40 | 39 |

The direct branch improves track mismatch while coupling regresses below the 50% target. F.Cu D+ / D− projected In1 ground coverage changes from 58.0 / 55.4% to 90.2 / 25.4%, including antipads. Comparison uses track totals, not endpoint propagation delay. The earlier coarse proximity measure (85% to 75% within 1 mm) is separate from REA coupling. Preserve both variants. The next USB test should route both protection branches together. All three alternatives still require signal-integrity review.

## Verification and sourcing hold

The two local exports match their respective board replots across all 17 checked Gerbers, including ten copper layers, and four drill files. Both have 59 BOM rows and 176 placements. The U.FL export fails on the overlapping lands. The X.FL package comparison passes with zero overlapping pad pairs and zero placement errors. Its locked connector contract still fails. No supplier DFM acceptance, fabrication or bring-up has taken place.

The X.FL trial still has 28 open items, 16 DDR errors, three USB high-speed errors, 39 route geometry errors, 51 plan errors and seven decoupling errors. The U.FL control has 40 geometry errors. The AM62x-based benchmark does not establish H616 package timing, impedance or signal integrity.

[Supplier snapshot for the X.FL experiment](stock.csv) covers five sets before attrition. JLCPCB lists sufficient assembly stock on all 59 lines. LCSC returned sufficient stock on 56 lines, including 333 X.FL connectors. Direct C25077 stock was zero and C98348 and C98350 returned no product. JLCPCB listed 1,923,526, 35,445 and 51,454 respectively. Resolve the discrepancies and recheck the C50980 header model wording before ordering.

**Estimate only.** At the observed single-unit prices ($1.6296 vs $0.1001), five X.FL receptacles add $7.65 before cables. Pricing the 880 placements at the sampled unit rates gives $255.77 for parts. Carrying forward the [existing estimates](../../fab/QUOTE.md) of $228.78 for boards, $204.20 for assembly and $22.50 shipping gives $711.25 for five. The prior total was $704.07. The difference includes repricing the rest of the BOM. No new process charge assumed. The estimate excludes new cables, attrition, RF testing and any supplier adjustments. There is no confirmed quote.

| Local artifact | SHA-256 |
|---|---|
| U.FL board | `90ccafaecf495974fb798f35ca06f7d4fb59653d7a6d45b7189d2040821168e5` |
| U.FL plot archive | `eb2c1bad3f2dfb59869ea60827a2a2b43f00608db5751493e91bdf5a6e254128` |
| X.FL board | `6446916f7f0bd39ad41c361e90e8e9d235f6ad09b55977b4bc2090a50b1f7d79` |
| X.FL plot archive | `443469acf14a675d6f6cf32f646348ed7b526f3bb38b3bfa83c43e5d9476e4dc` |

## Retain the U.FL cable and move the receptacle

A 0.05 mm placement grid with four rotations screened the original U.FL envelope against fixed front-side components, mounting clearances and the board edge. At the nearest screened location to R10.1, the coaxial axis is at (146.25, 93.50) mm and the rotated signal pad is 26.55 mm from R10.1. The screen approximates bodies and omits the plug. This is a candidate site, not proof of a global optimum.

![U.FL edge placement crossing USB1 and HDMI](edge-ufl.png)

KiCad found 29 opens and 41 errors after the placement-only refill. The errors comprise 15 shorts, 15 solder mask bridges, seven hole clearance violations and four other clearance violations. USB1, HDMI lane 2, TYPEC2_CC1 and DXIN would need attention before routing the RF feed. This trial is rejected. It does not establish that a redesigned edge region is infeasible.

Three 32-second-budget searches from the same 28-open control locked unrelated copper. The router estimated Ethernet joins 3 → 6, PMIC 4 → 5 and Bluetooth 4 → 4. None qualified for acceptance. All three boards retained the exact input hash. The Bluetooth search reported one routed net internally but all four remained open on the preserved board. Target U1.A20 and the ED16.4 branch as fixed endpoints in the next joint TX escape, preserving the new via and measuring both legs.
