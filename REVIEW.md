# Response to the first external review (December 2026)

**Historical review.** See the [current project](hardware/) and [new verification report](docs/compact-radio/README.md) for the top-only revision. Warning and open counts below refer to earlier boards.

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

- All lines carried LCSC codes in the original review. See the later direct stock comparison for exceptions.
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

## 17 December 2026 · Ethernet branches and overlapping drills

**Do not fabricate.** The experimental whole board has 32 unconnected items. The published files
in `fab/` correspond to a separate, earlier layout. The [placement comparison](docs/routing-v189/moves.csv)
shows 42 changed positions, including eight rotations. All 176 published BOM references match the
published placement list, with no side changes in the experiment. Feeder orientation still needs review.

### Whole board

[REA v189](https://github.com/CopperPilot/rea-hardware/pull/54) joins the back-side ED16.2 land
to front-side J1.9 with a 0.38/0.15 mm filled and capped through via and 0.89 mm of straight
0.10 mm copper. RX+ still needs U1.B20. Existing tracks stay fixed. Trying the same geometry at
ED16.4 shorts TX+, LINEOUTL and AP_WAKE_BT and misses WL_REG_ON clearance. That edit was discarded.

![RX branch before and after](docs/routing-v189/rx-final.png)

| KiCad 10.0.4, saved and refilled | Opens | Errors | Warnings | Hole spacing warnings |
| --- | ---: | ---: | ---: | ---: |
| v187 | 33 | 0 | 393 | 5 |
| RX branch | 32 | 0 | 393 | 5 |
| Consolidate four redundant power vias | 32 | 0 | 386 | 0 |

The retained holes are at (128.675, 99.4), (141.4, 100.715) and (145.205, 105.9) mm.
The other choice of sites left two extra dangling traces. Check rail current capacity before
accepting the reduced via count. No new drill spans. The 65 × 30 mm ten-layer board retains
the first-order HDI process. The change in supplier price is unknown.

![Drill clusters before and after](docs/routing-v189/drills.png)

Three negotiated trials kept HDMI, USB, Ethernet and DDR fixed. None improved the verified board.
Both PCM signals need room at TYPEC1_VBUS and WL_SDIO_D1. The UART and wake trial and the four
expansion signals also failed to converge. The 95 second search target was exceeded inside rounds.
The electrical checks still report 17 DDR, four high-speed, 40 geometry and 17 decoupling errors.
The routing plan has 51 errors. ERC has one XS1 library mismatch warning and zero errors.
The TI timing benchmark does not validate H616 package timing or signal integrity.

### Separate early routing experiment

The prior 346-open checkpoint had two TX+ drills only 0.071 mm apart. Removing the duplicate
at (119.22, 104.70) leaves the existing via at (119.27, 104.75). A 0.25/0.15 mm through via
at (119.23, 104.20) now joins ED16.4 to existing TX− copper. Both TX nets connect. KiCad
reports 345 opens and zero errors saved and refilled. This result cannot be added to the whole-board gain.

![TX branches before and after](docs/routing-v189/tx-early.png)

TX+ and TX− track totals remain 25.016 and 28.334 mm, a 3.318 mm difference including branches.
Via counts change from 3/2 to 2/3. The prototype sampled 95% of TX+ points within a 1 mm gap
of TX− on shared layers, with median gap 0.185 mm and standard deviation 0.114 mm.
That loose proximity test does not prove coupling. At 0.09 mm width and that median gap,
the stack model estimates 104.4 Ω on F.Cu and 97.9 Ω on In2.Cu. Actual skew and continuity
over filled references remain unverified.

### Sourcing snapshot for five boards

The [17 December inventory comparison](docs/routing-v189/inventory.csv) records separate JLCPCB and
LCSC responses. JLCPCB had sufficient catalog quantities on 59/59 lines, before attrition.
Direct LCSC confirmed quantity on 56/59. C25077 showed zero for ten needed. C98348 and C98350
returned no product detail. Stock is not reserved. JLCPCB quantity breaks yield $248.14 in parts
before attrition. The [original $704.07 estimate](fab/QUOTE.md) includes $248.59 for parts,
$228.78 assumed PCB cost, $204.20 assembly and $22.50 shipping. No supplier quote has been received.

## 17 December 2026 · DQS0 tuning and a local fabrication check

The ordinary tuner could not extend DQS0+ along the 12.25 mm parallel run because
DM0 and DQS0− occupy its sides. [REA v190](https://github.com/CopperPilot/rea-hardware/pull/55)
can replace a named chain on each leg. Run `rea-hw pair-trial board.kicad_pcb docs/routing-v189/plan.json --max-seconds 45`
on the 32-open experimental checkpoint before tuning. The [plan](docs/routing-v189/plan.json)
requires the old tracks to match. The published layout has different copper.

![DQS0 tuning at the two ends](docs/routing-v189/dqs0.png)

| Board measurement | Before | After |
| --- | ---: | ---: |
| DQS0− path | 23.772 mm | 22.819 mm |
| DQS0+ path | 22.163 mm | 22.809 mm |
| Absolute delay difference | 11.131 ps | 0.067 ps |
| In6 length within 0.36 mm of mate, + / − | 95.6% / 91.0% | 92.3% / 95.8% |
| In6 centreline over filled In8 ground, + / − | 97.08% / 97.35% | 97.15% / 97.22% |
| DDR / high-speed errors | 17 / 4 | 16 / 3 |

The N detour disappeared and P gained a 0.47 mm high correction near the DRAM via.
The new location crowds the escape. The 0.09 mm width, 0.11 mm main gap and two vias
per leg are unchanged. The model estimates 94.3 Ω on the parallel run. The adjacent
In5 fill under the pair changes between +3.3 V and DRAM power. Ground coverage on In8
does not rule out a return path discontinuity there. Proximity is a geometry proxy.
H616 package delays and SI still need validation. A timeout and a skew regression
both left the original file hash intact.

**Experimental package on hold.** KiCad 10.0.4 found zero DRC errors, 386 warnings and
32 unconnected items saved and refilled. ERC still warns on XS1. [REA v191](https://github.com/CopperPilot/rea-hardware/pull/56)
replotted a refilled copy and matched all 17 Gerbers and four Excellon files against
the local ZIP. A negative control changed only the front-to-In1 drill from 0.10 to
0.15 mm and was rejected. The local BOM has 59 lines and the new CPL has 176 positions.
This confirms plot fidelity only. No order, quote, fabrication or bring-up has occurred.

Experimental board SHA-256 `eaaaee27faafe4a976b1e9c956709027db28f3071df75a77fb1e9d5b13fef48b`.
Local ZIP SHA-256 `e42ad45798aefe87ea407d40beb768af004529c643fdca9d26bef67a5c342825`.

## 17 December 2026 · CD8 and nine placement refinements

The original DDR_ODT1 track blocked the last connection from CD8 to the DRAM supply.
Moving its bend through the gap between two drill rows and rotating CD8 on B.Cu
at (155.21, 97.85) mm puts the rail pad 0.688 mm from the through via, down from
0.977 mm. The ground microvia moved with pad 2 to (155.21, 97.37) mm. The first
rotation overlapped RD2's courtyard and was discarded. ODT1 gains 0.315 mm of
track (24.971 to 25.286 mm) and three segments, with the same two vias. Its
0.09 mm track passes between 0.15 mm drills on 0.64 mm pitch, right at the
0.20 mm hole-to-track rule. This needs fabrication review.

![CD8, CP4 and CS12 before and after](docs/routing-v189/caps.png)

The rotation and new supply trace took the board from 32 to 31 opens and reduced
decoupling findings from 17 to 16. [REA v192](https://github.com/CopperPilot/rea-hardware/pull/57)
then replayed [nine small shifts](docs/routing-v189/offsets.json) on that checkpoint,
reducing the count to seven. A direct move of CS12 failed hole clearance. Moving it
0.12 mm left and 0.08 mm up worked. CD2, CD5, CS14, CS6, CP7, CP3 and CS13
still lack a nearby rail via. No change to the 16 DDR, three high-speed or 40
geometry errors. The 51 routing-plan errors also remain open.

**Still on hold.** The new private checkpoint has 31 opens, zero DRC errors and
386 warnings saved and refilled. All 17 Gerbers and four drill files matched a
fresh plot of this version. Its 176 placement entries supersede the previous trial.
Published manufacturing files are unchanged.

Board SHA-256 `7b9320256dabc32ad2d1debee2c7f192ae1ac803f45a04964b2763a19df0021c`.
Local ZIP SHA-256 `d7ede145ebd789872f5c8bb5e653b88e529ea4bd57c02e6034cc9f6f8775590d`.

## 17 December 2026 · Assembly hold at 30 opens

**Do not order this board.** The held 65 × 30 mm, ten-layer reroute has 30 opens,
zero DRC errors and 385 warnings both as saved and freshly filled. KiCad reports zero
schematic parity differences. XS1 uses a local symbol for its stacked ground pins
because the installed Device library separates those pins. ERC now reports zero
errors and warnings. The XML netlist exporter emitted an annotation warning on
both versions, but all 312 net names and their pin memberships are identical,
including XS1.2 and XS1.4 on GND. The published manufacturing package is unchanged.

### ED11 and R49

R49 overlapped two same-net lands on U4, undetected by electrical DRC.
Moving R49 by (−0.55, −0.13) mm separated them and made room for an ED11
+5 V connection to the In3 track. The first trial isolated ground. A new
In8-to-back stitch at ED2 fixed it. Moving ED2 by (−0.060, +0.035) mm kept
the original 0.20 mm TYPEC1_VBUS branch width. USB data copper was untouched.
The board went from 31 to 30 opens, with the same three drill spans.

![ED11 and R49 change](docs/routing-v189/ed11.png)

[REA v193](https://github.com/CopperPilot/rea-hardware/pull/58) caught three overlapping
land pairs before this edit and one afterward. All 17 Gerbers and four Excellon
files in the held ZIP match a fresh export. The 59 BOM lines and 176 placement
records match the design, including position, side and rotation. Component feeder
orientations and the actual assembly still need supplier review. The gate rejects
the package because ANT1.3 overlaps J1.26 by 1.4175 mm².

### Connector interference

Two earlier placement probes were rejected. The underside option shortened ANT1 to
R10 from 5.156 to 0.980 mm and displaced LW1. It left 32 opens and 31 DRC errors.
The top option moved TYPEC1 2.2 mm and left 39 opens and 160 errors. These are
placement probes before rerouting. All connector locations remain fixed.

![Placement probes](docs/routing-v189/antenna.png)

The supplied STEP model locates the U.FL mating axis at (120.250, 98.212) mm.
We aligned two compact receptacle models to this same axis and checked their
solid intersections with the existing J1 model. All four cardinal orientations
collided for both alternatives. The values below are nominal CAD intersections,
before adding a plug, cable, tolerances or service access.

| Receptacle model | Smallest intersection tested | Orientation |
| --- | ---: | ---: |
| Existing U.FL | 0.6811 mm³ | as placed |
| Hirose X.FL-R-SMT-1 (C434819 model) | 0.0984 mm³ | 270° |
| I-PEX 20449-001E-03 (C2856301 model) | 0.0798 mm³ | 90° |

![Fixed-axis model intersections](docs/routing-v189/rf-fit.png)

The [X.FL](https://www.hirose.com/en/product/document?clcode=&documentid=en_X.FL_CAT&documenttype=Catalog&lang=en&productname=&series=X.FL)
and [MHF 4](https://www.i-pex.com/sites/default/files/downloads/pdf/CATALOG_MHF_4L_K.pdf)
families require compatible cables. No substitution was made. The available X.FL
variant C3173110 showed 333 units at LCSC and a JLCPCB single-unit price of $1.6296.
Its exact model was unavailable. Compared with $0.0999 per original ANT1 this would
add about $7.65 for five before cables and assembly, with no change to PCB process
assumed. This is an estimate only. It is not evidence that the part fits.

### Remaining checks

Routing Ethernet TX ahead of completion and then prioritizing the Wi-Fi and header
signals cut the early count from 345 to 338 in either group order. Pasting those
six completed routes into the 31-open layout yielded 25 opens and 136 DRC errors.
[Matched completion runs](https://github.com/CopperPilot/rea-hardware/pull/59) without FreeRouting finished at 66 opens and zero
errors for the control, versus 75 opens and a hole clearance error between
a DRAM supply trace and ground via for the joint escape. Neither replaced the
30-open checkpoint. DDR still has 16 errors, high-speed three, geometry 40,
decoupling seven and the routing plan 51. No H616 package timing or SI sign-off.

Local board SHA-256 `8cf8ea29da4a0bcc13bc3b39308f9d276ee835eb7ebd2e39a3790c78b9d893e2`.
Held ZIP SHA-256 `8062ae6e3733cd0c47296f8ad3b9944496bad704c2cadc122a1fe411f0cec397`.

## 17 December 2026 · 28 opens and a top-side antenna experiment

[Board views, Raspberry Pi Zero W and Zero 2 W comparisons, replay plans, procurement data and limitations](docs/routing-v196/README.md)

The Ethernet protection branch and PMIC feed reduce 30 opens to 28. Both local variants have
zero KiCad errors saved and after refill, zero ERC findings and zero parity differences.
The original U.FL conflicts with J1. A top-side X.FL clears the lands and passes package
comparison but requires a different cable, fails the locked position and reduces USB coupling.
The manufacturing hold remains in effect. Published hardware and fabrication files are unchanged.

## Top-only assembly · 17 December 2026

[Placement tests, KiCad counts, spacing failures and supply limits](docs/top-only/README.md).
Both 28-open boards fail the new single-sided requirement. The compact placement is an
unrouted experiment with radio space reserved. The fabrication hold remains in force.
