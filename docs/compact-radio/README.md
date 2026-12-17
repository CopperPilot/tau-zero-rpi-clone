# Top-side radio and LPDDR4 routing experiment · 17 December 2026

**Fabrication hold.** The [KiCad probe](probe/) has 378 unconnected items. It has no synchronized schematic. Its provisional values, library fields and net names include placeholders and inherited data. Do not generate a BOM or assembly files from it. The published hardware and fabrication files are unchanged.

The working design keeps the 65 × 30 mm outline, existing external ports, ten copper layers and first-order HDI process. It trades 5 GHz for a top-side 2.4 GHz radio with Bluetooth and an onboard antenna. All 193 prospective component placements are on top. TP1 is bare underneath. A smaller radio removes the need to mate a cable beside J1. See the [original Zero W comparison](../assembly-stock/README.md) for the different antenna technology.

## Power, USB and clock checkpoint

The preceding 404-open board is preserved in [PR 15](https://github.com/CopperPilot/tau-zero-rpi-clone/pull/15). This revision closes 26 gaps and adds 70 warnings. It has 1,069 segments, 621 vias and 2,059.201 mm of planar traces. The new RF feed measures 35.504 mm with continuous projected In1 ground. The routing results below the checkpoint describe earlier trials.

![Relocating three inductors](pmic.png)

The original inductor placements left switch connections up to 39.73 mm away. The first local layout shortened LX1–3 to 1.31, 3.11 and 1.97 mm but the nearest input capacitors were 9.53–11.00 mm from VIN.

![Repacking the input capacitors](vin.png)

The revised VIN distances are 1.03, 1.20 and 2.04 mm to the closest capacitor. VIN3 is 2.67 mm from CP9. LX1–3 now run 3.95, 5.66 and 1.97 mm on top. Check the unfinished return loops, regulator feedback, copper width and thermal performance against the [AXP313A layout guidance](https://widora.cn/_media/axp313a_datasheet_v0.1-20201105.pdf#page=28). CW3 uses C335103 in 0201. Check DC bias. ED11 uses [USBLC6-2P6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf) C15999.

![Crystal feedback relocation](xo.png)

RS3 moved between the load capacitors. The SPI flash stays at 16 MB. An In7-only SPI clock trial failed after [REA v204](https://github.com/CopperPilot/rea-hardware/pull/69) corrected layer enforcement. Explicit In2 routing connected U61.6 to U1.B1 in 14.063 mm with no additional vias.

Both expansion USB pairs reach J1 and ED15. Moving USB3 from In3 to In6 separates it from USB2 on In2. The main-layer estimates are 90.65 and 90.49 Ω with 0.11 mm median edge gaps. Projected plane coverage is 96.6% and 94.8%. In6 faces a split power layer. Both pairs miss the 0.25 mm matching target with 1.135 mm mismatch to J1 and have long unequal protection branches. Ethernet TX and RX mismatch to J1 measures 0.048 and 0.103 mm respectively with 95.6% projected plane coverage. These geometric checks leave signal integrity unresolved.

## Radio escape

We checked the [CYW43438](https://www.lcsc.com/product-detail/C2951523.html) ball map against all 63 symbol pins. Four rotations completed the seven-net bus and clock test after [REA v200](https://github.com/CopperPilot/rea-hardware/pull/65) began attaching branches to the actual simplified copper. The shortest rotation was 270°. The earlier run left two incomplete nets including U60.H7. Closing both cost 2.156 mm and no extra vias.

![SDIO branch comparison](branches.png)

The [Johanson mounting drawing](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3) guided the SMD lands and 5 × 3 mm window. [REA v201](https://github.com/CopperPilot/rea-hardware/pull/66) enforced the reserved area on the 25-second F.Cu trial. RF_LINE overlap fell from 0.09402 mm² to zero. Moving R10 another 0.12 mm initially left a 36.205 mm feed with 0.108 mm width. The In1 ground fill covers its projected copper. This check excludes the intentional antenna connection beyond R10. A simple microstrip estimate gives approximately 50 Ω. Confirm with the fabricator and evaluate insertion loss, matching and enclosure effects. The long feed and absence of optional matching pads remain risks.

![RF feed at the antenna](antenna.png)

## Memory and power

The radio and ground checkpoint had 518 opens. Clock and strobe routing brought it to 506. Adding 29 data and mask nets brought it to 477. Command and address routing reached 452. An 85-second budget with six signal layers recovered DQ6, DQ29 and DQ31 in 10.4 seconds. Three layers recovered only DQ29. DQ3, DQ10, DQ11 and DM1 still lack paths to UD1. Try escaping these before the adjacent byte routes.

![Strobe tuning comparison](mem.png)

Tuning added 2.685 mm across three pairs without changing the 525 vias or 449 opens. DQ13, DQ15, DQ6 and DQ7 constrain DQS0_P on In3. DQS3 still has two more vias on N than P. The CK pair reaches both destinations but its estimated P/N delay differences are 3.993 and 42.014 ps by destination. The TI AM62x comparison limits of 0.75 ps for CK and 1.5 ps for DQS are provisional. Byte timing, coupling, H616 package delays and signal integrity remain unresolved.

Adding through vias to all 67 DRAM supply pads after routing created 78 errors, including shorts to CS1 and ODT1. Keeping 25 legal sites and the In5 supply pour closed 24 gaps. The initial probe has 789 segments, 550 vias and 1,502.352 mm of planar traces. We used 0.25/0.15 mm through vias and 0.25/0.10 mm F to In1 microvias. Via filling and capping require process confirmation.

Verify from this directory with KiCad 10.0.4 and its Python bindings.

    sha256sum -c SHA256SUMS
    kicad-cli pcb drc --format json -o /tmp/saved.json probe/tau.kicad_pcb
    kicad-cli pcb drc --format json --refill-zones -o /tmp/refill.json probe/tau.kicad_pcb
    /usr/bin/python3 -c "import pcbnew as k; b=k.LoadBoard('probe/tau.kicad_pcb'); print(b.GetConnectivity().GetUnconnectedCount(False))"

Both reports now have 378 opens, 458 warnings and zero other errors. For earlier dense probes the CLI stopped at 499 listed opens. [REA v199](https://github.com/CopperPilot/rea-hardware/pull/64) uses KiCad connectivity to recover the full count.

## Supply and electrical limits

The [provisional crosswalk](provisional.csv) records a stock snapshot for 965 placements across five boards. All 69 exact codes met nominal demand separately at JLCPCB and LCSC. The radio showed 32 at each and ANT1 showed 88 and 13 respectively. First-tier component prices total about $236.55 before attrition, board fabrication, setup, assembly, freight and tax. No inventory is reserved. The previous $704 estimate covered a different configuration. Neither figure is a quote.

Validate reduced passive ratings and effective capacitance, particularly C3 on 5 V and C4 on 3.3 V with 6.3 V parts. Review CP11 on RTCLDO, U61 exposed pad, radio straps, regulators, crystal drive, firmware and RF tuning. Reconcile the schematic and footprints before ERC, parity, placement verification, DFM and supplier review. No fabrication or bring-up has occurred.

## Boot strap and memory drill repair

[CYW43438 tables 18–20](https://www.infineon.com/assets/row/public/documents/30/49/infineon-yw43438-single-chip-ieee-802-11-b-g-n-mac-baseband-radio-with-integrated-bluetooth-5-datasheet-en.pdf#page=56) describe SDIO selection and the debug modes. RW4 pulls SDIO D2 high. GPIO1 has a pull-down. GPIO2 is listed without a pull in the Bluetooth-only strap state. An external 10 kΩ pull-down on L5 selects normal operation with GPIO1 low and JTAG_SEL low. RW6 reuses C106225 and adds $0.0075 across five boards before fees. The dedicated crystal makes the shared-clock request unnecessary. Confirm boot sequencing and firmware on hardware.

![Wake trace and GPIO2](strap.png)

The new through via hit WL_WAKE_AP on In7. Replacing that signal shortened it from 11.382 to 10.247 mm. The new GPIO2 trace measures 6.882 mm. [REA v202](https://github.com/CopperPilot/rea-hardware/pull/67) removed a duplicate drill. A second trial using B.Cu left a dangling end after cleanup and was rejected.

![DDR_CA1 drill clearance](joint.png)

The two holes on CA1 had only 0.062 mm between edges. Extending In2 to the other via removed one transition while retaining 13.329 mm of planar trace and connectivity to J2 and P2 on UD1. The resulting checkpoint had 425 opens and 352 warnings.

## Expansion Ethernet

![Ethernet endpoints](eth.png)

With a 75-second budget per attempt, both layer selections completed all four nets including ED16. The 38.6-second F/B/In7 run reduced opens from 425 to 417 with 12 additional vias. The six-layer run used In2 and In3 for its long runs and saved 0.262 mm overall. The first run gave lower TX mismatch at J1 (0.28 versus 1.26 ps) with RX at 1.20 ps in both. It was retained. Main-layer differential estimates are 103.6 and 94.7 Ω, sampled median edge gap 0.155 mm and projected ground coverage 95.5% and 95.6%. The much larger ED16 branch skews of about 54 and 60 ps still warrant moving protection closer to J1. TXN now connects U1.A20, ED16.4 and J1.11.

## HDMI protection, routing and tuning

![HDMI relocation](hd.png)

The initial three-layer attempt failed every pair in 34 seconds. ED5 and ED6 were over 33 mm from the connector. Direct relocation caused 29 errors. We moved CD2, CD4–7 and CC1 and rerouted DQ24. That net went from 25.369 mm and five vias to 18.564 mm and three vias. Three previously connected DRAM rail pads lost their connections. Recheck the decoupling distances and power integrity. Shifting the horizontal RF_LINE run by 0.05 mm cleared two SoC drills with unchanged length and projected ground coverage.

The rotated protection arrays use the four channel pads facing HDMI and leave 6, 7, 9 and 10 isolated. The active channels are reversed within each array. The schematic must reflect that permutation. Verify the [actual C907837 part](https://www.lcsc.com/product-detail/C907837.html) before signoff. The eight signal connections terminate about 1.2 mm from the HDMI pad centers. All four pairs connected when pre-escaped at both ends. The three-layer group used 580 board vias, a broader pass used 576 and independent per-pair layers used 575. All reached 404 opens. Preserve the final via sites when comparing layer choices.

| Pair | Layer | Connector mismatch before → after tuning (mm) | Estimate (Ω) | Adjacent plane coverage |
|---|---|---:|---:|---:|
| Data 2 | B | 1.406 → 0.038 | 104.8 | 97.8% |
| Data 1 | In7 | 0.894 → 0.057 | 98.8 | 97.7% |
| Data 0 | In2 | 0.304 → 0.103 | 98.1 | 97.9% |
| Clock | In6 | 0.915 → 0.083 | 98.3 | 97.9% |

The path comparison uses U1 to HDMI1 with layer depth included, excluding the protection stubs. Each conductor has two transitions. Main traces are 0.09 mm with 0.095 mm local branches. The clock references the In5 DRAM pour, which needs return-path review. Coverage measures centerline projected onto filled copper including via clearances. The geometry estimates do not establish signal integrity. The final probe has 944 segments, 1,822.374 mm of planar copper, 575 vias and 388 warnings including 32 dangling vias. No new process or supplier quote.
