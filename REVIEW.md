# Response to the first external review (December 2026)

A hardware engineer reviewed this board shortly after it was published and raised four points. Thank you: each one was
checked against the files, and three of the four are real design problems. This page records what we found, what this
update fixes, what is still open, and the checks we added to CopperPilot's pipeline so these are caught before a board
is published.

## The four points

| Review point | Verdict | In this update | Still open |
|---|---|---|---|
| Too many via types; keep the stack-up simple | **True.** The board used 8 drill spans: through, F.Cu to In1/In2/In3, In6/In7/In8 to B.Cu, buried In3-In6. Three are mechanical blind holes through two or three dielectrics. | Documented. | A re-route that uses only through vias plus one laser microvia (F.Cu-In1, In8-B.Cu) is in progress. It is at 3 spans (see below). |
| Several unrouted nets | **True as published, but not a routing gap.** The routing was complete; the saved board carried zone fills from before a clean-up pass. Opened in KiCad it showed 15 unconnected items and 718 clearance errors, and the Gerbers had been plotted from those stale fills. | **Fixed.** Zones refilled and saved, Gerbers, drill files, BOM, placement, STEP and PDF regenerated from the refilled board. As saved: 0 unconnected, 0 DRC errors, and every copper layer of the Gerber zip matches a fresh plot of the board. | none |
| No proper DDR clock pair or impedance control | **True.** The pairs were routed coupled, but at the 0.09 mm default width (98 to 109 ohm differential), and lengths were not matched. | Documented. | The re-route sets 50 ohm single-ended / 100 ohm differential widths for the stack-up and length-matches against TI's LPDDR4 rules (SPRAD06C). |
| Decoupling not to standard practice | **True.** 44 of 65 capacitor GND pads had no via within 1 mm; the DRAM's 1.8 V capacitors sat 5.9 and 31 mm from their balls. | Documented. | The re-route places every high-frequency capacitor within 3 mm of its balls, with a via in each pad. |

## Measured: published board vs. work in progress

Both columns are measured with the same checks (CopperPilot's `rea-hw gates`, electrical and package stages, with
DRC run on the board as saved and with zones refilled).

| | As published | This update (published routing, refilled) | Re-route in progress |
|---|---:|---:|---:|
| DRC errors as saved | 718 | **0** | 0 (after a refill) |
| Unconnected items as saved | 15 | **0** | 34 |
| Gerbers match the board | no | **yes** | - |
| Drill spans (via types) | 8 | 8 | **3** |
| DDR rule violations (TI SPRAD06C) | 62 | 64 | **28** |
| High-speed (HDMI/USB/DDR pair) violations | 19 | 19 | **6** |
| Decoupling violations | 45 | 45 | **17** |
| Failing pipeline gates | 11 | 9 | 6 |

The work-in-progress board does not yet route completely: 34 connections around the left side of the SoC stay open
(Wi-Fi SDIO, PMIC lines, the Ethernet PHY pairs to the expansion FPC, SPI/UART to the GPIO header). The 65 x 30 mm
outline, the 12 mm Wi-Fi module and the FPC connector leave no escape room there. It will be published when it routes
completely and passes its gates, not before.

## Bill of materials and cost at JLCPCB

- Every BOM line has an LCSC part that is in stock today (`sourcing.bom` gate, live catalogue).
- The DRAM's value said Micron MT53E256M32D2DS-053 while its part number and LCSC code are SK hynix
  H9HCNNN8KUMLHR-NME (C2912103). Both are JEDEC LPDDR4 x32, 200-ball, same ball map; the value now matches the part
  that is ordered.
- Swapped to JLCPCB basic parts where the circuit allows it: 2 k for the 1.8 k LED and HDMI DDC pull-ups (HDMI allows
  1.5 to 2 k), 10 k for the 27 k SDIO pull-ups, 100 k / 22 k for the SY8089 feedback divider (3.33 V; was 232 k /
  49.9 k for 3.39 V), and a basic 22 uF 0603 on 3.3 V. 60 BOM lines became 59. Exact-value parts stay as they are: the
  240 ohm DRAM ZQ resistors, the 27 k HDMI CEC pull-up, the CC, current-limit and PHY reference resistors.
- Estimate for 5 assembled boards: about $704 ($141 each; likely $523 to $885). The circuit board line is a guess
  because JLCPCB prices HDI boards only after an engineering review. See [fab/QUOTE.md](fab/QUOTE.md).

## What changed in CopperPilot's pipeline

These checks now run on every board CopperPilot designs (rea-hardware v184 and v185):

- **Stale fills:** DRC also runs on the board as saved; fills that differ from a refill are an error. Fabrication
  outputs are plotted only after a refill, and the Gerber copper is compared with a fresh plot.
- **Publishing:** a board cannot be published while its gates fail.
- **Via structure:** the spec declares the build (through only, or 1/2/3 orders of HDI); any via outside the declared
  spans, or outside the fab's laser and drill limits, is an error.
- **DDR:** lengths measured along the copper, branch by branch (T-junctions to both DRAM channels), against a named
  vendor rule set (TI AM62x LPDDR4: CK/DQS pair skew, byte-lane window, CA vs CK, via counts and spacing). Impedance is
  computed from the actual stack-up and widths.
- **Decoupling:** each high-frequency capacitor within 3 mm of its balls (bulk within 12 mm), a via of its net in or
  beside each pad, and capacitor coverage for every BGA power rail.
- **Courtyards:** footprints whose pads extend outside their courtyard are reported (36 LCSC footprints on this board).
- **Cost:** boards with blind, buried or micro vias are quoted as HDI.
