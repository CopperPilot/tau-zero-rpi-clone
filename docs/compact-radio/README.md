# Top-side radio and LPDDR4 routing experiment · 17 December 2026

**Fabrication hold.** The [KiCad probe](probe/) has 425 unconnected items. It has no synchronized schematic. Its provisional values, library fields and net names include placeholders and inherited data. Do not generate a BOM or assembly files from it. The published hardware and fabrication files are unchanged.

The working design keeps the 65 × 30 mm outline, existing external ports, ten copper layers and first-order HDI process. It trades 5 GHz for a top-side 2.4 GHz radio with Bluetooth and an onboard antenna. All 192 prospective component placements are on top. TP1 is bare underneath. A smaller radio removes the need to mate a cable beside J1. See the [original Zero W comparison](../assembly-stock/README.md) for the different antenna technology.

## Radio escape

We checked the [CYW43438](https://www.lcsc.com/product-detail/C2951523.html) ball map against all 63 symbol pins. Four rotations completed the seven-net bus and clock test after [REA v200](https://github.com/CopperPilot/rea-hardware/pull/65) began attaching branches to the actual simplified copper. The shortest rotation was 270°. The earlier run left two incomplete nets including U60.H7. Closing both cost 2.156 mm and no extra vias.

![SDIO branch comparison](branches.png)

The [Johanson mounting drawing](https://www.johansontechnology.com/docs/4417/Antenna-2450AT07A0100001T.pdf#page=3) guided the SMD lands and 5 × 3 mm window. [REA v201](https://github.com/CopperPilot/rea-hardware/pull/66) enforced the reserved area on the 25-second F.Cu trial. RF_LINE overlap fell from 0.09402 mm² to zero. Moving R10 another 0.12 mm left a 36.205 mm feed with 0.108 mm width. The In1 ground fill covers its projected copper. This check excludes the intentional antenna connection beyond R10. A simple microstrip estimate gives approximately 50 Ω. Confirm with the fabricator and evaluate insertion loss, matching and enclosure effects. The long feed and absence of optional matching pads remain risks.

![RF feed at the antenna](antenna.png)

## Memory and power

The radio and ground checkpoint had 518 opens. Clock and strobe routing brought it to 506. Adding 29 data and mask nets brought it to 477. Command and address routing reached 452. An 85-second budget with six signal layers recovered DQ6, DQ29 and DQ31 in 10.4 seconds. Three layers recovered only DQ29. DQ3, DQ10, DQ11 and DM1 still lack paths to UD1. Try escaping these before the adjacent byte routes.

![Strobe tuning comparison](mem.png)

Tuning added 2.685 mm across three pairs without changing the 525 vias or 449 opens. DQ13, DQ15, DQ6 and DQ7 constrain DQS0_P on In3. DQS3 still has two more vias on N than P. The CK pair reaches both destinations but its estimated P/N delay differences are 3.993 and 42.014 ps by destination. The TI AM62x comparison limits of 0.75 ps for CK and 1.5 ps for DQS are provisional. Byte timing, coupling, H616 package delays and signal integrity remain unresolved.

Adding through vias to all 67 DRAM supply pads after routing created 78 errors, including shorts to CS1 and ODT1. Keeping 25 legal sites and the In5 supply pour closed 24 gaps. The resulting probe has 789 segments, 550 vias and 1,502.352 mm of planar traces. We used 0.25/0.15 mm through vias and 0.25/0.10 mm F to In1 microvias. Via filling and capping require process confirmation.

Verify from this directory with KiCad 10.0.4 and its Python bindings.

    sha256sum -c SHA256SUMS
    kicad-cli pcb drc --format json -o /tmp/saved.json probe/tau.kicad_pcb
    kicad-cli pcb drc --format json --refill-zones -o /tmp/refill.json probe/tau.kicad_pcb
    /usr/bin/python3 -c "import pcbnew as k; b=k.LoadBoard('probe/tau.kicad_pcb'); print(b.GetConnectivity().GetUnconnectedCount(False))"

Both reports have 425 opens, 350 warnings and zero other errors. For earlier dense probes the CLI stopped at 499 listed opens. [REA v199](https://github.com/CopperPilot/rea-hardware/pull/64) uses KiCad connectivity to recover the full count.

## Supply and electrical limits

The [provisional crosswalk](provisional.csv) records a stock snapshot for 960 placements across five boards. All 68 exact codes met nominal demand separately at JLCPCB and LCSC. The radio showed 32 at each and ANT1 showed 88 and 13 respectively. First-tier component prices total about $235.15 before attrition, board fabrication, setup, assembly, freight and tax. No inventory is reserved. The previous $704 estimate covered a different configuration. Neither figure is a quote.

Validate reduced passive ratings and effective capacitance, particularly C3 on 5 V and C4 on 3.3 V with 6.3 V parts. Review CP11 on RTCLDO, U61 exposed pad, radio straps, regulators, crystal drive, firmware and RF tuning. Reconcile the schematic and footprints before ERC, parity, placement verification, DFM and supplier review. No fabrication or bring-up has occurred.
