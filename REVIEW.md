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
| No proper DDR clock pair or impedance control | **True.** The pairs were routed coupled, but at the 0.09 mm default width (98 to 109 ohm differential), and lengths were not matched. | Documented. | The prototype uses 50 ohm single-ended / 100 ohm differential targets and has passed three of the four previously failing CK and DQS pair-skew checks. The remaining DQS0 skew and other DDR checks are below. |
| Decoupling not to standard practice | **True.** 44 of 65 capacitor GND pads had no via within 1 mm; the DRAM's 1.8 V capacitors sat 5.9 and 31 mm from their balls. | Documented. | The prototype reduces decoupling findings from 45 to 17. Pad access, placement and rail coverage still need work. |

## Routing benchmark

The original board had 718 DRC errors and 15 unconnected items as saved, caused by stale zone fills. The board in
this repository has fresh fills and regenerated manufacturing files. The separate HDI prototype is evaluated below.
Both boards were refilled and saved before measurement. Both use rea-hardware v185's TI AM62x-based LPDDR4 profile
for this comparison. The earlier review mixed results from the Rockchip default and TI profiles.

| Check | Published board after refill | HDI prototype before tuning | HDI prototype after tuning |
|---|---:|---:|---:|
| KiCad DRC errors as saved | 0 | 0 | 0 |
| KiCad unconnected items as saved | 0 | 34 | 34 |
| Drill spans | 8 | 3 | 3 |
| DDR findings | 19 | 25 | 22 |
| High-speed findings | 19 | 6 | 4 |
| Decoupling findings | 45 | 17 | 17 |
| Route geometry findings | 24 | 45 | 44 |

The first-order HDI prototype uses through vias and ground-only laser microvias. The Wi-Fi module and expansion
connector constrain SoC escape on the left, where PMIC, Ethernet, Wi-Fi and header connections remain open. DDR lane
layer changes, uneven via counts and long runs at reduced spacing still need work. The release checks hold the
prototype while those issues remain.

### DQS1 on In2.Cu

![DQS1 before tuning. The cyan P leg and orange N leg turn together here, but the N path is shorter overall.](docs/images/dqs1-before-tuning.png)

![DQS1 after tuning. A local length correction on the orange N leg.](docs/images/dqs1-after-tuning.png)

The v185 tuner added 0.55 mm to the shorter N leg and reduced its skew from 3.80 ps to under 0.01 ps in the
board model. On the identical input v184 added 0.60 mm and reached 0.35 ps. The two tuned copies had the same
gate counts and zero KiCad DRC errors. DQS0 remains at 7.95 ps because adjacent copper blocks the tuning area.

TI's AM62x layout guide provides the screening thresholds used here. Tau Zero uses an Allwinner H616, so its
package delays, DDR signal integrity and board bring-up remain unverified.
[TI SPRAD06C, Tables 3-6 and 3-7](https://www.ti.com/lit/an/sprad06c/sprad06c.pdf).

### Unused via cleanup

The v186 cleanup removed 13 unused signal vias from the HDI prototype. DQ20 had a through via at a junction
where the signal stayed on F.Cu. The via punched through the stack and required clearance on other layers.
Removing it left DQ20 with its two functional vias.

![DQ20 on F.Cu before cleanup, with a redundant through via on the cyan route.](docs/images/dq20-before-via-cleanup.png)

![DQ20 on F.Cu after cleanup. The cyan path stays connected at the marked location.](docs/images/dq20-after-via-cleanup.png)

| Check on the same tuned prototype | v185 cleanup | v186 cleanup |
|---|---:|---:|
| KiCad DRC errors as saved | 0 | 0 |
| KiCad unconnected items as saved | 34 | 34 |
| KiCad DRC warnings | 409 | 393 |
| DDR findings | 22 | 17 |
| Route geometry findings | 44 | 40 |

The five fewer DDR findings come from removing unused copper. Byte lane 2 still changes layers unevenly.
The SoC and connector escapes still need work. A trial that stripped HDMI lane 2 to make way for the Ethernet
RX pair left the Ethernet pair open and also lost HDMI connectivity.

### HDMI ground return

A routing channel separated a small F.Cu ground pour by HDMI1 from the rest of the ground network. The original
through-via stitcher found no clear drill path through the whole stack. The v187 repair added one laser microvia
to the adjacent In1.Cu ground plane. It uses an existing drill span.

![HDMI ground before stitching. The marked position is on the isolated F.Cu fill.](docs/images/hdmi-ground-before-stitch.png)

![HDMI ground after stitching. A laser microvia at the marked position connects the fill to In1.Cu.](docs/images/hdmi-ground-after-stitch.png)

Fresh and saved KiCad DRC agree at **0 design-rule errors and 33 unconnected items**, down from 34. The prototype
still has three drill spans, 17 DDR findings, four high-speed findings and 40 route geometry findings. The remaining
opens include the Ethernet, PMIC and SoC escape clusters. This is a routing experiment. The published fabrication
package is still the refilled board documented above.

### Early Ethernet routing trial

On a checkpoint before low-speed completion, routing Ethernet TX earlier while preserving HDMI closed three of
its four opens. The checkpoint went from 349 to 346 unconnected items with zero DRC errors. The remaining TXN
branch is at ED16 pad 4, on the opposite side from the connector. The previous router report had counted both TX
nets as routed. v188 reports one complete net, one partial net and the remaining open connection from KiCad.

![Ethernet TX contacts at the expansion connector before the early routing trial.](docs/images/ethernet-tx-before.png)

![Ethernet TX copper at the connector after the trial. The circle marks ED16 pad 4 on the opposite side.](docs/images/ethernet-tx-after.png)

Moving HDMI lane 2 aside at this earlier checkpoint left four Ethernet opens and seven new HDMI opens after
attempted restoration. The routed sections do not yet make a viable replacement for the 33-open whole-board
candidate. The Ethernet and HDMI escape paths need to be planned together before the remaining signals use them.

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
