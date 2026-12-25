# Re-scope progress log

## 19 Dec 2026

Decisions (Aditya): option B, H616 + DDR3L x16, 512 MB–1 GB, bottom decoupling allowed, thickness our choice (1.6 mm).

| Step | Commit | Result |
|---|---|---|
| Bank HDI work | ee81f5e, tag `hdi-final` | v254 AD5 archived on `engineering/ports254` |
| DDR3L schematic | 2a7e7aa | K4B4G1646E-BYMA (C2940213); H616 DDR3 remap from Kononenko + Yuzuki boards; ERC 0 |
| 6-layer skeleton | 71a9829 | JLC06161H-3313 stack saved exactly; F / GND / sig / GND / PWR / B; net classes from a quasi-TEM solve |
| Radio swap | f7b80cd | CYW43438 WLBGA (0.4 mm, needs HDI) → AMPAK AP6212 module + AMPAK reference circuit; ERC 0 |
| Placement v2 | 3aacaf1 | UD1 beside U1 (rot 180), power-switch column right of UD1, AP6212 left with PMIC row above, 84 small parts on the bottom |
| Fan-out | ce1d056 | U1 175 + UD1 63 dog-bone vias, 0.3/0.15 mm through; parity 0 |
| DDR routing | 021794c… | CK, DQS0/1, both bytes (≤ 2 vias) routed; CA routed in passes, 3–9 nets open depending on order |
| CK cap | 340fa84 | CD16 2.2 pF across CK near U1 (H616 guide) |

Trace geometry on JLC06161H-3313 (rea quasitem): F.Cu 50 Ω at 0.155 mm, In2 50 Ω at 0.13 mm; 100 Ω pairs 0.10/0.15 (F.Cu 100.7 Ω, In2 94.8 Ω); 90 Ω pairs 0.10/0.10.

Open engineering problems:

1. **DDR command/address.** Half the CA balls are on UD1's far columns. A sequential router seals the U1 corner (V20/T20/U20). Capacity: about 28 exits on F.Cu + In2 + B.Cu for 27 CA/CK nets, so it needs a near-optimal assignment. A FreeRouting trial on a scratch copy is measuring whole-board routability.
2. **Top band conflict.** HDMI pairs need an F.Cu corridor over U1's top edge (y ≈ 96–97.3) to reach HDMI1. CA routes must stay off it.
3. **Length tuning.** Bytes span 7.5–22 mm, against REA v255's ±22 ps (≈ ±3.3 mm) DQ–DQS budget.

REA: v255 (`engineering/ddr3-255`, e79e520): board.ddr now checks DDR3 (Micron TN-41-13 budget, H616 guide geometry). On this board: 0 → 74 findings.

## 19 Dec 2026, later

| Step | Result |
|---|---|
| REA v255 (#120, merged) | board.ddr checks DDR3: 0 → 74 findings on this board |
| REA v256 (#121, merged) | FreeRouting export drops DRC-only rule areas: 2444 → 172 violations on load, 220 → 470 pins escaped |
| REA v257 (#122, merged) | `plane-taps`: 251 pad-to-plane vias, unconnected 499 → 342, GND opens 174 → 17, DRC errors 0 |
| Placement v3 | power-switch column (3.3 V buck, USB/HDMI switches) moved to the bottom under TYPEC2/HDMI1; UD1 2 mm right, 0.4 mm down; U1–UD1 channel 3.45 → 5.2 mm |
| In4 power split | `powerplane.split`: +3V3 1342 mm², VCC_DRAM 198, VDD_CPU 51, VDD_SYS 39 |
| HDMI | 4/4 pairs, USB 4/4 pairs |
| DDR | CK, DQS0/1, byte 0 done; byte 1 7/9; CA 18/25 |

Open: 8 DDR nets (A3, A7, A6, A10, BA1, RAS_N, DQ14, DM1) plus VREF/ZQ/RST local nets; about 200 signal connections; 100 power pads with no plane spot; length tuning; DFM; package. FreeRouting still loads with fixed violations from class-clearance mismatch (now aligned at 0.09 mm, to re-run).

## 20 December · Drill gaps and saved fill · REA v260

KiCad 10.0.4 on 2266a48 had 499 opens and 675 warnings saved,
408 opens and 692 warnings with fresh fill. The old saved zones obscured
the routing baseline. Use 408 for comparisons. No connectivity gain claimed.

![Actual via and hole diameters at ANT1 and DQ4](drills-v260.png)

Nine redundant via instances accounted for 11 coincident pairs. After
collapsing them, ten distinct drill gaps still failed. Shared nearby taps
where possible and moved ANT1 pad 2's via 0.105 mm right. Merging those
two antenna ground vias added a GND open. Keeping the other GND via at
DQ4 increased its nearest return distance from 0.553 to 0.638 mm and
the REA advisory count from 56 to 57. Both trials rejected. Removed
zero-length track records and one orphan +3V3 via they masked. Check
filled and capped pad construction, current sharing and RF before release.

Board SHA-256 a47fc50295539a8bd5ef6340e62f619583f84f8530b70b9cff31781a99d8fa2a.
ERC 0. KiCad parity 0, DRC errors 0, 408 opens and 670 warnings in both
saved and refilled runs. Both drill warning categories now zero.
Remaining warnings include 372 silk, 113 isolated copper, 103 dangling
vias, 63 dangling tracks and 19 off-centre tracks. REA DDR messages
identical across the edit for 51 nets. Matching geometry cannot establish
boot timing or waive impedance. Next protect differential escapes, rebuild
plane support and connect the 64 remaining GND items. Hold fabrication.

## 20 December · Ground returns · REA v261

Board SHA-256 `8f6dd92ff0a9095cddfdcc0a1b0a1b61d9c3d01a16593984494a646c330464a3`.
Engineering only. From 876d400, one GND pass, radius 1.2 mm, stub width
0.2 mm and 140 s timeout. Each trial starts with 408 opens, 64 on GND.

| Trial | Opens | GND | Added vias | New drill disks touching pads | Warnings |
|---|---:|---:|---:|---:|---:|
| Existing placement algorithm | 374 | 30 | 36 | 27 | 675 |
| REA v261 with 0.10 mm drill-to-land margin | 377 | 33 | 32 | 0 | 671 |
| Drop CP7 tap | 378 | 34 | 31 | 0 | 670 |
| Reuse nearby ground via for CP7 | 377 | 33 | 31 | 0 | 670 |

![In4 CPU pour and CP7 ground connection](cp7-v261.png)

Both raw trials split the CPU pour. Moving CP7's via south or east caused
shorts. Two other legal offsets retained the split. Kept the B.Cu connection
from (144.48,112.22) through (144.3544,112.0944) to the existing via
at (144.3544,111.1459) mm. In the plotted window the CPU copper went
from one 4.241 mm² region through two totaling 3.742 to one of 4.082.
The remaining reduction requires PDN review. The margin is an engineering
screen. Existing via-in-pad construction still needs separate review.

KiCad 10.0.4 ERC 0, schematic parity 0, saved and refilled DRC errors 0.
Both checks have identical per-net open counts and the same warning
breakdown as v260. Only GND improved. REA DDR findings unchanged on
51 nets. No impedance waiver or electrical signoff inferred.
Next inspect the 19 remaining GND pad identities and loose track ends,
protect HDMI and USB escapes, and rebuild the In4 distribution.

## 20 December · Ground connectivity and detached tracks · REA v262

From 20c186d, six-layer engineering draft, fabrication hold.
Board SHA-256 `96fc8818ae97a53c13037236d1a0c94dd173c68a2aec86acf47de6ef97131ab0`.

| Trial | Opens | Warnings | GND opens |
|---|---:|---:|---:|
| Starting refill | 377 | 670 | 33 |
| REA tidy --isolated-only | 371 | 664 | 29 |
| Existing via trial | 366 | 664 | 24 |
| Broader island joins, rejected | 356 | 661 | 14 |
| Main ground connections | 359 | 663 | 17 |
| After redundant stub removal, saved and refilled | 359 | 639 | 17 |

![H616 ground connections before and after](returns-v262.png)

Four GND and two +1V35_VCC_DRAM fragments were completely detached.
Removing them connected zero pads. The DDR_A10 spacing screen no longer
reports a sub-2W neighbour, but still flags 15.3 mm of tight spacing
(previously 15.6 mm). DDR signal copper unchanged.

KiCad connectivity after refill confirmed returns to the main GND component
for ED18.2, R15.2, CD9.2, ED7.3, CD13.2, CD3.2, ED11.2, U1.T8,
U1.T3, U1.V12, UD1.G1 and UW1.20. Omitted a redundant U1.U13 path,
two floating-to-floating joins and an R46 path through the R41 divider
ground. Removed 25 redundant GND stubs in two passes with no other
objects lost from the main ground component. Added 21 segments totaling
13.724 mm. Via count remains 518. UW1.20 uses a 2.174 mm long 0.09 mm
return requiring RF and impedance review. No process change.

KiCad 10.0.4 ERC, parity and DRC errors zero. Warnings comprise 372 silk,
113 isolated copper, 103 dangling vias, 33 dangling tracks and 18 off-centre
tracks. No non-ground pad connection gained. No new manufacturing files.

Remaining ground pads are UD1.T1, U1.V1, U1.T15, U1.U6, U1.V5, U1.V21,
U1.N6, U1.N18, U1.T1, U1.T17, U1.V19, R46.2, ED12.2, RD6.2, CD12.2,
ED10.3 and ED10.8. Next test local escape vias against plane integrity
and HDMI/USB routing space. Keep R46 off the feedback return.

## 20 December · ED12 containment and ground escapes · REA v263

Board SHA-256 `c57d7b7f79a362bf4a816786e913d263c9ff16a92f5730e5b91629d5fca74df2`.
Engineering draft only. Do not fabricate.

![ED12 placement and connector projection](ed12-v263.png)

4671e2e passed edge clearance with ED12.1–3 entirely off board.
A ground trace to ED12.2 triggered three edge errors. The placement
search now checks pad centres against the closed outline in addition
to checking boundary collisions. REA #128 checks modeled land area.
Only ED12 moved, from F.Cu (149.137499,90.096499) to B.Cu (140,96.8)
under TYPEC2. No lands outside or crossing the outline. Nearest USB
data pad projection fell from 9.254 to 0.578 mm. Check USB breakout,
orientation, bottom CPL and assembly clearance before release.

| Trial | Opens | GND | DRC errors |
|---|---:|---:|---:|
| Starting refill | 359 | 17 | 0 |
| Direct ground taps including off-board ED12 | 349 | 7 | 3 |
| ED12 repositioned and grounded | 349 | 7 | 0 |
| V5 and RD6 tied to existing returns | 347 | 5 | 0 |
| T17 via and stub cleanup | 346 | 4 | 0 |
| T15 via at old stub end | 345 | 3 | 1 |
| T15 via at (147.5924,102.0339) | 345 | 3 | 0 |

Only GND improved. 518 to 530 vias, using the existing 0.30/0.15 mm
through geometry. T15 originally had 0.1913 mm to DDR_CKE against
0.20 mm. Shifted 12 µm towards the ball on both axes. DDR signal
routes retained. REA's 0.635 mm return proximity advisory improved
from 56 to 55 misses. The T17 return increased DDR_A14 close spacing
from 15.1 to 15.9 mm. Eleven alternative parallel offsets failed the
clearance screen. Keep this open for SI review.

KiCad 10.0.4 ERC and schematic parity zero. Saved and fresh refill both
345 open items, 0 DRC errors, 632 warnings (372 silk, 113 isolated
copper, 103 dangling vias, 26 dangling tracks, 18 off-centre tracks).
No factory review or release package generated for this revision.

Remaining GND sites and probe conflicts on this checkpoint

- U1.V21 stub end (148.9044,97.4959) intersects DDR_A0 on In2.
- U1.V19 trial (148.9044,98.7959) intersects DDR_A10 on F.Cu
  and misses DDR_ODT drill clearance on In2.
- CD12.2 centre (155.03,100.5) conflicts with front DDR_A11.
  The nearest screened off-pad via could not be reached by the local
  bottom route. Try capacitor rotation or translation first.

Retest DDR timing and plane support after any local escape edits.

## 20 December · Local DDR3L supply connections · REA v264

Engineering draft, fabrication hold. PCB SHA-256
`31e74d44d7dd00d596c2f645eddebb756fce1d57a14617e1581fd943ff70c29e`.

![Before and after local supply and CD12 routing](power-v264.png)

From 396b9b3, the extended surface search (5.5 mm goal radius, 55 s
timeout) could not join U1.V19, U1.V21 or CD12.2. A bottom-side
placement sweep around existing ground and DRAM via pairs put CD12
at (158.041054,99.92091), 270 degrees. Two 0.20 mm links of 0.392 and
0.408 mm reach the existing vias. Reload and refill verified connection
to UD1.R1 and N1 and the main ground group. Opens 345 to 343.

The first bottom feed to CP15 crossed ground, producing seven errors.
Two separate taps passed DRC but left two dangling vias. The first
In4 link created an extra isolated I/O pour. Moving the output via
west to (134.6,98.4) kept the warning count unchanged. The selected
route uses 0.45/0.25 and 0.30/0.15 mm through vias, a 0.45 mm In4 link,
a short LX3 connection and a local feedback trace. Check regulator
layout, DC drop, transient response and thermal performance before release.

[Physical pad groups](rail-v264.json) from
`rea-hw rail-islands BOARD --net +1V35_VCC_DRAM --source LP3.2`
and the same command with `--refill` agree. The 41 pads now occupy
14 groups, down from 18. The source reaches U2.4, CP10.1 and CP15.1.
**No memory ball reaches LP3.2 yet.** Next connect the In4 supply
groups without cutting I/O power or the DDR reference, then verify all
41 pads and re-run PDN checks. U1.V19 and V21 still need ground escapes.

KiCad 10.0.4 ERC and parity zero. Saved and refilled DRC both 0 errors,
632 warnings and 339 opens. Four fewer DRAM supply opens, one fewer
ground and one fewer LX3. REA DDR report unchanged. No package update.

## 20 December · DDR3L rail connected · REA v265

Engineering draft from a9b91ff. PCB SHA-256
`836d7f8e52ab7713d9079155c4a01fae8c9c839d6e675e23dc3df5c48a8af974`.
Fabrication hold. [Connectivity and solver output](rail-v265.json).

![In4 supply copper comparison](rail-v265.png)

LP3.2 now reaches all 41 pads, including every U1 and UD1 rail ball.
Run `rea-hw rail-islands BOARD --net +1V35_VCC_DRAM --source LP3.2`
with and without `--refill`. Both show one group, previously 14.
The first two corridors reached 32 pads. Local links and three 0.30/0.15
mm taps closed the rest. The widest pour split the CPU and system rails,
adding four opens each despite zero DRC errors. Rejected. The selected
north corridor adds a 0.45/0.25 mm feed via and preserves every prior
group of connected pads. Compared KiCad refill connectivity by UUID
across 1,062 net-assigned pads, 644 groups to 631. No change in the REA
DDR geometry report. This does not establish timing or reference integrity.

| Supply-only trial | Reached | Worst drop |
|---|---:|---:|
| South, diagnostic | 32 | 51.11 mV |
| North, diagnostic | 32 | 33.86 mV |
| North, complete rail, single feed | 41 | 34.03 mV |
| Two feeds | 41 | 29.03 mV |
| Two feeds and adjusted corridor | 41 | 23.45 mV |

REA dc_drop.extract and Mesh.solve with saved copper, LP3.2 reference,
85 °C copper and 20 µm assumed via wall. Normalize to 1 A total, split
equally over connected U1 and UD1 pins. Diagnostic rows use 19 loads
and 0.15 mm mesh pitch. Complete rows use all 23 and 0.09 mm pitch with
the strict solver. Compare within each group. These assumptions exclude
ground return, regulator tolerance, dynamics, thermal feedback and actual
workload. Verify a realistic current distribution before signoff.

KiCad 10.0.4 saved and refilled both 326 opens, 599 warnings, zero
DRC errors and parity issues. ERC zero. Only DRAM rail opens fell.
Remaining warnings include 372 silk, 80 isolated copper, 103 dangling
vias, 26 dangling tracks and 18 off-centre tracks. Next protect the
new distribution while completing CPU and system power, U1.V19/V21
ground escapes and high-speed routes. No manufacturing package change.

## 20 December · CPU and system output distribution · REA v266

Engineering draft from 8fdd422. Fabrication hold. Board SHA-256
`4755bd11d3d5c6badaffad81daea9de3ef851b1abefe16d16f40cb31d499004f`.

![In4 CPU and system supply geometry](rail-v266.png)

KiCad reaches all 13 CPU pads from LP2.2 and all 17 system pads from
LP1.2, up from one and two. All 41 DDR3L pads remain connected.
**The switch nodes U2.18 to LP1.1 and U2.19 to LP2.1 are still open.**
The output connectivity result does not establish regulator operation.

| Trial | Opens | Reason for decision |
|---|---:|---|
| A | 318 | Split 3.3 V at UW1.9, CW23, CW24 and U61.3 |
| B | 320 | Also split DDR3L |
| D | 315 | Preserved all existing groups, CPU drop 37.01 mV in partial model |
| M | 308 | Wider CPU path and local connections, no prior groups split |

The western boundary now leaves room for 3.3 V. Removed two In4 sliver
warnings by changing the southern boundary. CP5 moved on B.Cu to
(135.65,108), 90 degrees, sharing the local SYS and ground vias.
Added seven 0.30/0.15 mm through vias. The CPU feedback trace uses In2
between USB routes. Check coupling and loop noise before accepting SI.

[Regression and DC evidence](rail-v266.json). Run `rea-hw pad-regressions
BEFORE AFTER` with and without `--refill`. Both preserve every previous
connection across 1,062 net-assigned pads. Groups fall from 631 to 613.
KiCad 10.0.4 ERC, parity and DRC errors zero. Saved and refilled results
both 308 opens and 543 warnings. Eight CPU and ten system opens closed.
Warnings include 372 silk, 90 dangling vias, 37 isolated copper, 26
dangling tracks and 18 off-centre tracks. REA DDR findings unchanged.

Strict DC solver on saved copper at 0.09 mm mesh pitch, 85 °C, 20 µm
via wall and 1 A per independent rail split equally among its connected
U1 and UD1 contacts. Peak supply drops are 25.64 mV CPU, 10.25 mV SYS
and 23.92 mV DDR3L. Alternative N reduced DDR3L to 23.70 mV but raised
CPU to 26.65 mV. Previous DDR3L result was 23.45 mV. At 0.15 mm pitch,
D and M used the same CPU ball loads, giving 37.01 and 25.46 mV.
Normalized supply-only comparisons exclude ground, actual workload,
regulator dynamics and thermal validation.

Next plan the two switch loops with the input capacitors, preserve USB,
recheck U1.V19/V21 returns and rerun the physical pad comparison.
No manufacturing package changes.

## 20 December · U1 ground returns · REA v267

![Selected DDR tracks and ground balls](gnd267.svg)

Starting from f25943d, centered 0.30/0.15 mm through vias alone shorted
BA2 and violated A0 clearance. A uniform shift also failed drill clearance.
Instead move the BA2 run locally on B.Cu and add a short 45° A0 detour on
In2.Cu. Remove the old V21 stub and center the RD6 ground connection
on the new via to clear two new off-center warnings. Keep filled and
capped via-in-pad processing, including the bottom RD6 land overlap.

A0 copper length 15.182 → 15.248 mm, BA2 13.981 → 13.955 mm, no signal
via change. The DDR screen's count of vias lacking a ground via within
0.635 mm fell from 55 to 54. This is a heuristic. A10 spacing exposure
15.3 → 15.2 mm remains flagged. BA2 still lacks continuous reference
coverage. No DDR signoff.

[Verification](gnd267.json) on 1,062 pads using REA 1dc4009
pad-regressions with repeated --require-connected for U1.V19,
U1.V21 and RD6.2 each to U1.V12. The first two failed before.
All three passed saved and refilled, 613 → 611 groups without splits.
ERC 0, DRC errors 0, parity 0, opens 308 → 306 and warnings 543 → 542.
Next route LX1 U2.18 to LP1.1 and LX2 U2.19 to LP2.1 with their
input bypass loops. Hold fabrication and keep fab/ unchanged.

## 20 December · USB-C pull-ups and local DFM · REA v268–269

[Review evidence and next steps](u7-v269/README.md). Moved RP3 and RP4,
connected two control branches, preserved all existing physical pad groups.
The online supplier review requires login. No release package change.

## 20 December · Plane taps and FreeRouting graft · REA v270

[Evidence](route-v270/README.md). Opens 304 → 193 with DRC errors 0,
parity 0, no pad-group splits and the DDR gate unchanged. FreeRouting's
import rewrote existing copper, so only its new non-HS items were grafted.
Next: HDMI TMDS and USB1 pairs with `hs-route`, SDIO/SD, the 24 MHz crystal,
and plane reach for the remaining power pads. Fabrication hold.

## 20 December · JLCDFM feedback and radio branches

[Trial details](dfm-9cc2732/README.md) and [verification](dfm-9cc2732/verification.json).
193 → 190 opens. No formerly connected pad group split. Online DFM remains open.

## 20 December · Control routing and assembly export

[Routing, power comparison and supplier map checks](control-v273/README.md).
190 → 179 opens, 13 requested pad pairs verified saved and refilled.
Four complete nets and two partial nets. The scratch export passes
local checks. Keep the six-layer design separate from the published fab/.

## 20 December · REA v274

[Drill audit, live DFM and rejected switch-node trials](drills-v274/README.md). Keep 47db2c13 and fabrication hold.

## 20 December · REA v275

[PCM input, duplicate cleanup and supplier detail](pcm-v275/README.md). 178 opens, 545 warnings. Hold fabrication.

## 20 December · REA v276

[Silkscreen plots and matched supplier runs](silk-v276/README.md). 178 opens and 173 warnings. Keep fabrication on hold.

## 20 December · REA v277

[DRAM cleanup and control routes](control-v277/README.md). 174 opens and 156 warnings. Review SD returns, PMIC escapes and fresh DFM. Fabrication hold.

## 20 December · REA v278

[Return vias and rail inventory](returns-v278/README.md). 174 opens, 156 warnings. Keep fabrication on hold. Prioritize 52 opens on four power rails and repeat supplier review.

## 20 December · REA v279

[Partial PMIC feed](feed-v279/README.md). 169 opens and 155 warnings. U2.2 is still isolated. JLCDFM added six danger and four warning flags. Hold fabrication.

## 20 December · REA v280

[USB0 detour and PMIC pin 2](usb-v280/README.md). 168 opens, 155 warnings. Investigate TYPEC1_VBUS and supplier spacing. Fabrication hold.

## 20 December · REA v281

[USB-C input feed](input-v281/README.md). 163 opens and 155 warnings. Recheck factory results, PMIC switch loops and VREF. Fabrication hold.

## 20 December · REA v282

[VREF and fill cleanup](vref-v282/README.md). 162 opens, 126 warnings. JLCDFM remains open. Prioritize LX1 and LX2. Fabrication hold.

## 20 December · REA v283

[LX1 and U2 audit](lx1-v283/README.md). 161 opens and 126 warnings. SYS drop and supplier flags worsened. Resolve LX2 and SYS together, check converter widths and inspect supplier flags. Hold fabrication.

## 20 December · REA v284

[LX2 and SYS bridge](lx2-v284/README.md). 160 opens and 126 warnings. The additional connection costs CPU and SYS copper. JLCDFM rose to 878 danger and 823 warning flags. Both plated-hole danger flags map to same-net copper. Compare the 0.30 mm trial with a direct via tie and shorten LX2 while restoring output copper. Draft only, fabrication on hold.

## 21 December · REA v285

[Direct supply ties and endpoint precision](ties-v285/README.md). 160 opens, 108 warnings, zero ERC and DRC errors. JLCDFM 874 danger, 825 warning. Two plated-hole danger flags cleared. Restore CPU and SYS copper, connect the 12 detached 5 V pins and verify the separate 97-warning trial before adoption. Fabrication hold.

## 21 December · REA v286

[USB switch feeds and 3.3 V bridge](feeds-v286/README.md). 157 opens and 97 warnings on 82376297. JLCDFM 875 danger and 842 warning. Seven 5 V pins remain detached. Evaluate the separate five-feed trial, investigate the factory regressions and check current density before promotion. Fabrication remains on hold.

## 21 December · REA v287

[Supply feeds and factory clearance](decap-v287/README.md). 89f11f15 has 155 opens, 96 warnings, 37 decoupling findings, 875 JLCDFM danger and 854 warning flags. The separate 153-open trial needs a Wi-Fi power comparison and JLCDFM. Investigate ED11.5 with USB0 and RP2, plus six remaining via-to-pad danger locations. Fabrication hold.

## 21 December · REA v288

[Complete +5V pad connectivity and bottom-side audit](feeds-v288/README.md). 155 → 152 opens, 96 warnings, no ERC or DRC errors. The additional Wi-Fi drop is 0.77 mV under the selected load. Next target the 17 +3V3_VCC_IO and 12 +3V3 unconnected items, checking the existing supplies for splits and voltage regression. Keep R8 blocked until JLCDFM and assembly review on matching files. No fabrication authorization.

## 21 December · REA v289

[PMIC escape and recovered factory checks](io-v289/README.md). 151 opens. Keep U2.12 to CP3.1 and reject the In4 crossing that split SYS and CPU. Next test an In2 escape with a transfer beyond the regulators. Fabrication remains on hold.

## 21 December · REA v290

[U2 to E18 via In2 and rear copper](io-v290/README.md). 150 opens, 92 warnings. The D10 extension broke the DRAM supply and was rejected. JLCDFM unchanged. Fabrication hold.

## 21 December · REA v291

[Rear 1.8 V groups and DRAM bridge comparison](rail-v291/README.md). 147 opens, 87 warnings. U2.15 is isolated. The D10 bridge exceeded the comparative DC limit on 23 loads. JLCDFM added one via-within-pad warning with unchanged vias. Fabrication hold.

## 21 December · REA v292

[U2.15 to CP2 and the second ground return](rail-v292/README.md). 146 opens, 87 warnings. JLCDFM found three additional warnings. The D11 extension split CPU and SYS. H17 to L14 is a separate trial. Fabrication hold.

### 2026-12-21 · [Processor 1.8 V distribution](rail-v293/README.md)

146 → 142 opens and 87 → 85 warnings on saved and refilled boards. U2.15 remains disconnected from the nine-pad load group. JLCDFM 876 danger flags and 862 warnings. Investigate the changed routing and mask markers and rebuild the supply crossing without splitting CPU copper. Fabrication hold.

### 2026-12-21 · [1.8 V source and TYPEC2 clearance](rail-v294/README.md)

f09cfa74 reaches all 11 pads from U2.15. 141 opens, 85 warnings, zero ERC findings and DRC errors. Mask exposure 58 → 57. Factory counts 876/862 → 906/888 → 905/887 → 891/876. SYS drop and DFM regressed against the parent. Hold. Next recover the regulator crossing, resolve 27 remaining 3.3 V opens and port the failing six-layer checks. Separate Y3 trial at 140 opens.

### 2026-12-21 · [Y3 enable and land verification](lands-v295/README.md)

9dccea40 closes Y3.1. Saved and refilled 140 opens, 85 warnings, no ERC findings or DRC errors. JLCDFM 891/876 unchanged. REA v295 verifies 124 placements against registered drawings including 75 on the rear. Review the remaining 74, the 11 spacing pairs and the remaining 26 opens on +3V3 and IO. Fabrication hold.

### 2026-12-21 · [Wi-Fi 3.3 V distribution and stencil inset](wifi-v296/README.md)

7bf9007b reaches 40 of 50 +3V3 pads. 137 opens, 85 warnings, no ERC findings or DRC errors. Factory 891 danger and 878 warnings, two additional warnings. D3 via trial excluded due to RW5.2 hole overlap. Investigate mask markers and reroute D3 without adding a via in pad. Fabrication hold.

### 2026-12-21 · [Routed closures, 0.10 mm floor and JLCDFM thresholds](route-v297/README.md)

983d1f36 closes LRADC, three EPHY lines, TYPEC1_CC1 and RESET ([REA v297 #163](https://github.com/CopperPilot/rea-hardware/pull/163) route --clearance/--nets). 137 → 131 opens, 85 warnings, zero ERC findings and DRC errors saved and refilled. Pad groups 442 → 436 with no splits, DDR gate 79 → 78. 1,989 tracks raised to 0.10 mm. JLCDFM 891/878 → 900/881: the increase is in spacing around the new EPHY/CC1 copper. JLCDFM marks width ≤ 0.10 mm as danger (warning < 0.13) and caps markers at 50 per layer (153 shown = 375 real), and gaps shown as 0.10 mm are danger. Default-threshold "DFM clean" is unreachable for a 0.65 mm BGA; the remainder needs a disposition against JLC's 0.09/0.09 capability. Fabrication hold.

## 21 Dec 2026: parts at the board edge (owner review)

- The owner found passives between the header and the bottom edge. 39 parts are within 1 mm of the edge (closest
  0.25 mm), and no gate checked this. REA v298-v301 (#164-#167) add the edge gate, the THT-to-SMD gate, wider SMD
  spacing coverage, `move-part --flip` and placer fixes. Silk-to-pad is fixed at export (JLCDFM 900/881 → 798/829).
- Candidate placement 58441be7: 35 parts moved (29 to the bottom), 4 left. 0 DRC errors, 179 opens (main board
  983d1f36 has 131). Evidence: [edge-v299](edge-v299/README.md).

### 23 Dec 2026 · [Orientation dots and factory legend clearance](legend-v311/README.md)

6f723ce2 clears all listed silk to hole and silk line width findings. Only the two ink layers changed. JLCDFM still reports 730 dangers and 834 warnings. The board has 105 opens and 59 dangling via warnings. Fabrication hold.

### 23 Dec 2026 · [VCC_PG, wireless enable and escape cleanup](enable-v312/README.md)

125ba5bc brings 105 → 98 opens, 59 → 0 warnings and 719 → 665 through vias. ERC, parity and rule errors are zero on saved and refilled copper. The separate 23-point control connectivity test passes. JLCDFM returns 728 dangers and 775 warnings. Hold fabrication.

### 23 Dec 2026 · [Two USB-C routes and ST clamp checks](usb-v315/README.md)

9d72caad reduces opens from 98 to 90 with no new errors, warnings, parity issues or pad splits. USB0/1 pass both contact orientations. USB2/3 and full channel evidence remain open. JLCDFM rose from 728/775 to 731/783 danger/warning findings. Nominal fitted parts for five are estimated at $216.77. Fabrication stays on hold.

### 23 Dec 2026 · [USB-C shunt routing and mask review](cc-v317/README.md)

All four CC signal and return paths pass the local budgets. The full configuration routing fell from 119.45 to 42.60 mm. JLCDFM moved from 731/783 to 720/792 dangers/warnings. No splits or new rule errors. Still 90 opens. Next close RTCLDO, ILIM and CU7 and rerun the power and clearance checks. Fabrication remains on hold.

### 23 Dec 2026 · [Input programming, RTC and host controller](power-v320/README.md)

e10d3553 closes three of 90 opens with no splits and no other KiCad violations. Four factory reviews link the 720 dangers and 789 warnings to the retained board. The combined power gate still fails U4 and U5 layout. Manufacturing remains on hold.

### 23 Dec 2026 · [Buck loop and both load switches](switches-v321/README.md)

5e290101 retains 87 opens with no splits or other KiCad findings. LX drops from 8.832 mm to 3.093 mm including barrel distance. The prior three switch layout failures clear. The verified new bypass costs $0.0685 for five at captured component rates. JLCDFM processed the intermediate 49cececd board at 714/780. The 5e290101 result is pending. Fabrication remains on hold.

### 23 Dec 2026 · [I²C2 header and rejected CPU cuts](gpio-v322/README.md)

ba6206fe takes 87 → 85 opens and retains zero saved/refilled rule and parity violations, warnings and ERC findings. U1.D5 and L5 reach header pins 28 and 27. Reject a nominal 80-open state because the CPU supply splits four ways. The radio aperture and factory analysis remain open. Fabrication hold.

### 23 Dec 2026 · [Protect the lower 3.3 V path](plane-v324/README.md)

38c18f79 restores 0.338 mm between the header pins without changing connectivity. The 500 mA DC sensitivity case falls from 44.721 to 21.160 mV. The prior 5e290101 DFM result was recovered at 714 dangers and 775 warnings. Fabrication remains on hold.

### 23 Dec 2026 · [Fixed antenna window and Q2 assembly dot](antenna-v325/README.md)

474c1338 clears all six layers and restores the seven connections affected by the move. It retains 85 opens including the radio feed. Plotted marks pass 20/20. The antenna keepout costs 15.631 mV in the 500 mA model. JLCDFM reports 712 dangers and 775 warnings. Fabrication hold.

### 23 Dec 2026 · [Bulk capacitor and HDMI shell](bulk-v326/README.md)

36cf0076 replaces a generic symbol and wide land gap with the KEMET polarized case B pattern. Moving HDMI power around the negative land clears a 0.0575 mm mask gap. REA still flags both USB connectors. The viewer reports 711 dangers and 774 warnings. 85 opens, fabrication hold.

### 23 Dec 2026 · [USB-C lands and shield slots](typec-v327/README.md)

24215716 improves the two mask webs to 0.20 mm. Host coupling increases to 54.9% with both plug orientations passing the geometry screen. The two protection branches grow slightly. All 24 nominal contact projections fit. Eight plated slots and four peg holes pass the new drawing checks. JLCDFM drops to 702 dangers and 770 warnings. Mating depth, plated fill and two antenna bridge flags need further review. 85 opens remain. Hold.

### 23 Dec 2026 · [RF feed and processor bypass](rf-v328/README.md)

ce0853ce closes six nets, taking the saved and refilled board from 85 to 79 opens. The 20.509 mm radio feed stays on the front with a continuous reference. LX3 exposure falls from 4.328 mm to 2.226 mm within 0.50 mm. The return beside CS9 now clears its land by 0.18974 mm. JLCDFM reports 695 dangers and 795 warnings. Verify the six-layer process and continue with the open boot, radio and port connections. Fabrication remains on hold.

### 23 Dec 2026 · [Array bores and the DDR supply return](process-v332/README.md)

43b7b684 moves three processor bores off the lands and cuts the longest gap in actual DDR reference fills from 13.700 to 0.551 mm while retaining the 0.270 mm passage to CS13. 79 opens remain. JLCDFM moves from 695 dangers and 795 warnings to 693 and 789. The full DDR gate still has 75 errors. No release.

### 23 Dec 2026 · [Control paths and header clearance](controls-v333/README.md)

fb17f815 completes six nets and improves three, taking 79 opens to 66 without splitting previous contacts. The explicit card-detect junction and 34 contacts pass. All ten moved resistors clear the 2.03 mm plated-land screen. JLCDFM returns 692 dangers and 786 warnings. Next close HDMI CEC bias and plan the three congested PMIC exits. Hold fabrication.

### 23 Dec 2026 · [CEC pull-up, cathode mark and mirrored placements](cec-v334/README.md)

49ca7956 puts D17 and RH7 together and corrects both lands to the CJ drawing. The anode now connects in 1.480 mm, down from an uncommitted 23.624 mm proposal. One fewer via and 65 opens remain. Both copper faces now have explicit angle checks. The portal counters hold at 692 dangers and 786 warnings. The PMIC escapes and the three Murata inductor lands need joint review.

### 23 Dec 2026 · [PMIC lands, switch current paths and PWRON](pmic-v335/README.md)

f63c51ef corrects all three Murata footprints, closes PWRON and improves the CPU and SYS copper. 64 opens remain. The KiCad saved and refilled checks agree. Partial land contacts fall from 38 to 32 and decoupling findings from 34 to 33. The factory viewer moves from 692 dangers and 786 warnings to 693 and 780. Continue the signal escapes, inductor sizing and power integrity checks. Fabrication stays on hold.

### 23 Dec 2026 · [Socket exclusions and LED polarity](socket-v336/README.md)

140c0dc9 clears five foreign copper sites in Hirose's no-pattern regions. The two permitted mounting-tab borders match the drawing. The change keeps 64 opens and zero other KiCad issues. The portal shifts two through-hole spacing alerts from danger to warning. Next check close via lands and the long microSD ESD branches. Hold fabrication.

### 23 Dec 2026 · [Through-via land and power comparison](vias-v337/README.md)

39b877fd clears all 31 partial bore contacts and removes eight vias.
39 fewer pad-spacing dangers account for most of the change from 691
dangers and 782 warnings to 651 and 778 on the live viewer. The extra
fully contained bores still require fill and cap. 64 opens remain.
Check the RCLAMP drawing and move the SD protection to the socket.

## 23 Dec · [Six protection arrays and single ground apertures](arrays-v338/README.md)

8ebfa538 adds 60 matched pin checks. The first land correction violated
ED7.1 clearance and the first two aperture trials added factory findings.
The selected geometry reaches 0.123454 mm at SDA and removes the new
aperture alerts. The completed viewer has 647 dangers and 782 warnings,
including four through-hole findings reclassified to warnings. Retain
the hold, 64 opens, 27 assembly-spacing reviews and the unchanged BOM cost.

## 23 Dec · [Correlated factory sites](sites-v339/README.md)

16b438dc moves eight vias with all original diameters and drill sizes.
CopperPilot verified zero via-to-pad dangers and two pad-spacing dangers
at ANT1. Overall dangers dropped from 647 to 639 and warnings rose
from 782 to 789. Keep the hold. 64 opens remain.

## 23 Dec · [Signal closures and SPI return](routes-v340/README.md)

bca604f4 takes 64 opens to 57 with six new complete nets and a partial
FEL branch. The protected RF margin and I²C2 geometry pass. Both KiCad
states have zero other violations. JLCDFM moved from 639/789 to 668/798
dangers/warnings. Keep this as a routing checkpoint on the draft branch.

## 23 Dec · [PMIC data and clock](pmu-v342/README.md)

44f3a44f takes 57 opens to 54 and retains 60 checked control contacts.
The clock pull-up grows to 4.471 mm. One through via added. JLCDFM
reported 667 dangers and 795 warnings. Widen the clock-to-data gap
and review the mask opening at the power connection. Hold fabrication.

## 23 Dec · [microSD protection and data](sd-v343/README.md)

da7c93e6 closes both remaining SD data connections, taking 54 opens to
52 with no other KiCad violations. Moved ED9 closer to the socket, gave
its central ground a filled return and removed three vias overall.
The assembly review fell to 26 pairs. JLCDFM shows 667 dangers and 786
warnings. Three unnamed rows report truncated coverage. Continue reset
routing and factory review. Fabrication remains on hold.

## 23 Dec · [Reset, recovery and separate I/O taps](reset-v345/README.md)

d61d97ee brings 52 opens to 49. A recovery path across the memory
supply raised its estimated drop by 7.99 mV/A. A rear route and two
separate taps keep the increase to 0.26 mV/A. KiCad and 78 control
checks confirm the three joins. JLCDFM shows 662 dangers and 789
warnings with incomplete detail coverage. Continue with boot flash.
Fabrication remains on hold.

## 23 Dec · [Boot flash and clock clearance](flash-v347/README.md)

cbe24989 closes two links and retains all 85 control checks. The new
data-in escape avoids a CPU plane cut. Widening two clock gaps took
JLCDFM from 663 dangers and 787 warnings to 661 and 789. The remaining
47 opens prevent release. Next inspect PC5 and both interrupt legs.

## 23 Dec · [Assembly allowance and retail shortages](catalog-v349/README.md)

Enabled REA v349 on the six-layer branch. The JLC inventory snapshot
covers 1,797 planned pieces for 995 placements. Three lines fail the
independent retail inventory requirement. No component substitutions.

## 23 Dec · [Boot strap, interrupt and R4 clearance](pc5-v350/README.md)

2914f468 takes 47 opens to 45, completing PC5 and the pull-up leg of PMU_IRQ_N.
U2.11 remains isolated. Moving R4 away from the indicator via first violated the
header clearance. The revised move clears both locations. Five JLCDFM runs
end at 657 dangers and 788 warnings, down four and one. Fabrication hold.

## 23 Dec · [USB protection and the radio escape](usb-v352/README.md)

18257d36 has 39 opens, down from 45. Both KiCad passes retain zero
other errors, warnings or parity findings. ERC is clean. The four
factory uploads ended at 652 dangers and 791 warnings. The fresh
export and all 40 six-layer tests pass. Keep the fabrication hold.
Next work targets SDIO D2, Bluetooth RX and CTS, the rear command/data
gap and the remaining two front pad-spacing locations.

## 23 Dec · [SDIO D2 and command clearance](sdio-v355/README.md)

8ce11911 has 38 opens. Both KiCad passes retain zero other errors,
warnings or parity findings. ERC is clean. JLCDFM counted 649 dangers
and 793 warnings. The re-export and all 40 six-layer tests pass.
Keep the fabrication hold. Next work targets Bluetooth RX and CTS,
the HDMI and I²C spacing runs and power-plane continuity.

## 23 Dec UTC · [Bluetooth RX and CPU decoupling](uart-v356/README.md)

d5329c26 has 37 opens, zero other errors, warnings or parity differences
in both states and clean ERC. Rear CS5 clears two decoupling findings
and one component spacing flag. JLCDFM reports 649 dangers and 800
warnings. All 40 tests pass and clean regeneration matches. Keep the
fabrication hold. Check PWM4 and Bluetooth corridors against the CPU
supply and DDR reference before retaining any new trace.

## 23 Dec UTC · [PWM4 and the BGA clearance rule](pwm-v358/README.md)

0b636ee5 has 36 opens in both board states. ERC, warnings, other DRC
errors and schematic differences are zero. All 40 tests pass and
regeneration matches. The scoped rule removed 67 close object-to-fill
pairs. JLCDFM reports 616 dangers and 858 warnings. Keep the hold.
Investigate PI3 without cutting through the CPU supply or extending
UART0. Recheck R19, the local 3.3 V feed and the header contact.

## 23 Dec UTC · [PI3, R19 and the 3.3 V crossing](pi3-v360/README.md)

c0a20d3f has 35 opens saved and refilled. No other errors, warnings
or parity issues. ERC zero. Matched regeneration and 40 passing tests.
JLCDFM reports 616 dangers and 865 warnings. The revised bridge recovered
four front-layer margins. Track the cumulative CPU drop and PI3 return,
then free a passage for HDMI SCL while preserving HPD. Hold fabrication.

## 24 Dec 2026 · HDMI clock

[HSCL and hot-plug escape](hscl-v361/README.md) at f486b2d1 joins Q4
and RH13. Opens fell from 35 to 34 with zero ERC, parity, warnings or
other rule errors. Rejected a partial R49 bore. JLCDFM found 616 dangers
and 876 warnings on the revised geometry. Fresh outputs matched and
40 tests passed. The cumulative CPU drop change of +0.624 mV fails
the fixed reference comparison. Rebuild the local pour with PI1.
Fabrication remains on hold.

## 24 Dec 2026 · PI1 and CPU supply

[PI1 to header pin 12](pi1-v363/README.md) brings 1ba619f2 from 34
to 33 opens. The first connected layout failed two tests. The final
layout restores the clock width, avoids array lands, and recovers
1.460 mV of modeled forward CPU drop at 1 A. Forty board tests and the
independent replot pass. JLCDFM reports 614 dangers and 880 warnings.
The wider audit still has profile conflicts and open electrical checks.
Keep the hold.

## 24 Dec 2026 · Clock flight and spacing

[The c30870c8 checkpoint](clock-v365/README.md) keeps the two clock
vias on each leg, reduces CK skew from 4.292 to 0.192 ps and removes
11 CA flight errors using the same v366 pin model. KiCad still finds
33 opens. The 615th JLCDFM danger is on the unchanged back layer.
Repair the repeated A15 turns and check the other rows separately.
Keep the fabrication hold.

## 24 Dec 2026 · A15 tuning and same-net spacing

[The dfcab2de checkpoint](addr-v367/README.md) removed 11 JLCDFM
dangers. The second trace spacing row now has 50, the first still has
60. There are 604 dangers and 880 warnings overall. Moving A15 to In2
retained 33 opens and 685 through vias. Its front escapes and the new
unused barrel lengths need electrical review. Checking each routed width
keeps 74 DDR errors open. Next, repair A1 and protect the CPU plane
when crossing to the expansion header. Fabrication remains on hold.

## 24 Dec 2026 · A1 escape and nominal impedance

[The dd2edb45 checkpoint](a1-v368/README.md) removes eight more
spacing dangers. JLCDFM now has 596 dangers and 880 warnings.
A1 stays on the front over ground, cuts out 4.214 mm of copper
and reduces the estimate outside 45–55 Ω by 15.760 mm. The
narrower escapes still need review. The next target is Bluetooth
CTS with continuous CPU copper and a 23 mm SPI chip-select limit.
Keep fabrication on hold with 33 opens.

## 24 Dec 2026 · Bluetooth CTS

[39f962d2](cts-v369/README.md) joins U1.C4 and R6.2 to UW1.44.
32 opens remain. The first joined route exceeded the existing SPI
chip select limit by 0.123 mm. The accepted route clears it by 0.050 mm.
JLCDFM reports 596 dangers and 882 warnings, up two warnings. Preserve
the system rail in the next experiments. Check the long SD clock detour
and use the space it occupies to escape the GPIO group. Fabrication hold.

## 24 Dec 2026 · SD clock

[fcca3a9d](sd-v370/README.md) moves RS4 closer to U1, shortens the
clock by 16.831 mm and opens a bottom corridor. D0 and D2 lag the
clock more. JLCDFM reports 595 dangers and 883 warnings. 32 opens
remain. Test the PI0 and PI16 escapes and the 17 nominal clearance
shortfalls. Fabrication hold.

## 24 Dec 2026 · Two GPIO escapes

[db6506eb](pi-v371/README.md) closes PI0 and PI16 and shortens PI15
by 3.119 mm. 30 opens remain. Three through vias added. The worst CPU
drop change is +0.3884 mV at 1 A. Investigate two new rear danger
flags and close the 17 drill clearance deficits. Fabrication hold.

## 24 Dec 2026 · Drill clearance and DRAM return

[852423ab](gaps-v372/README.md) clears 17 nominal drill-to-track
deficits and three factory DQ14 spacing dangers. A new A14 danger on
the intermediate trial cleared after centering the T17 ground escape.
The 33 JLCDFM checks still show 594 dangers and 885 warnings. 30 opens
remain. Continue the status LED escape and protect the power feeds.

## 24 Dec 2026 · Status LED and CPU supply loss

[89a61ac5](led-v373/README.md) joins U1.G3 to R7.1. Saved and refilled
opens fall from 30 to 29. JLCDFM goes from 594 / 885 to 590 / 899
dangers / warnings with two In2 spacing dangers cleared. The proposed
PWM2 crossing adds 5.229 mV at one CPU ball at 1 A. Exclude that route
and try PWM1 beside the SD escape. Fabrication hold.

## 24 Dec 2026

[55fdbedb](dq7-v375/README.md) shortens DQ7 by 1.005 mm. Board
delay relative to mean DQS0 falls from +5.787 to +0.014 ps.
Six segment pairs clear 0.102 mm. The 29 opens and 590 JLCDFM
dangers remain. Warnings fall from 899 to 898 at an unchanged
C17.2 via. Keep the local bore inventory and fabrication hold.

## 24 Dec 2026 · Left audio and via-in-pad reconciliation

[d8800b34](audio-v377/README.md) joins G19 to ED17.4 and J1.22.
Opens fall from 29 to 28. JLCDFM moves from 590 / 898 to 589 / 905.
The C17.2 warning returns on unchanged copper. Track all 142 bore
faces and mitigate the increase in estimated video coupling from
0.196 to 0.582 pF. Keep the fabrication hold.

## 24 Dec 2026 · PWM1 and factory-led clearance repairs

[db985286](pwm1-v384/README.md) takes the six-layer board from
28 to 27 opens with clean ERC, no other DRC errors or warnings and
the ID bus intact. The first acceptable KiCad route created factory
dangers at U1.L4 and C43.2. A second pass removed both. JLCDFM
changes from 589 dangers and 905 warnings to 585 and 919. Keep
the two antenna pad flags and both top silk warnings open. Check
the analog flex connections next. Fabrication stays on hold.

## 2026-12-24 — LRADC flex branch and widened new copper (cbfc9b15)
[Evidence](docs/rescope/flex-v387/README.md). 27 → 26 opens; saved and refilled zero errors and warnings; ERC and parity zero; 157 contacts and 121 paths pass. REA v383 `widen` (#248) raised 25 new 0.10 mm segments. JLCDFM 593/950 (db985286 585/919). Hold.

## 24 Dec 2026 · Why the 26 opens resist the router
Board unchanged (cbfc9b15, 26 opens, 0 errors and warnings, ERC and parity 0). `why-open` splits the opens into HDMI (8, chained to HDMI_CEC), low-speed left of U1 (12, chained to UART0_TX_PH0) and 6 blocked by fixed power or RF copper. `join`, `hs-route` and FreeRouting were tried on scratch copies; none closed HDMI. FreeRouting sees 655–773 false violations on this board and made it worse. Geometry: the HDMI corner of U1 faces TYPEC2 with ~0.9 mm of usable copper that the RF line already uses, and the clamp GND via row seals the connector end. REA v384 (#249) makes `fanout` name each skipped ball's blockers; with it, 6 of 8 HDMI balls got vias after unrouting the named signal nets. [Evidence](docs/rescope/hdmi-v384/README.md). Next: option A (RF to In2 at the crossing, clamp via row, TMDS on In2) or B (re-place U1/DDR). Hold.

## 24 Dec 2026 · HDMI option A tested
Scratch only; board stays at cbfc9b15. All 8 HDMI balls fanned out (REA v385 #250 empty-site via, D21 in C21 after moving the +3V3_VCC_IO feed). Clamp GND vias realigned under their pads. With USB1 off In2.Cu, HTX1, HTX2 and HTXC each route alone as In2.Cu striplines. No two pairs fit together: the lane order reverses over the north-east-south arch, and the S path south of the clamps runs through DDR CA (ODT, A0) and the SD bus. HDMI waits on an owner decision: re-place U1/DDR (B) or reroute DDR CA/SD south of the connector (extended A). [Evidence](docs/rescope/hdmi-v384/README.md). Hold.

## 24 Dec 2026 · Boot, DRAM rail and Wi-Fi LPO
Board unchanged (cbfc9b15). Datasheet and U-Boot source review. The fitted LPO oscillator totals ±43 ppm against the AP6212's ±30 ppm; the Epson TG-3541CE (C1987384, ≈ ±10.4 ppm) replaces it at placement time, with WL_REG_ON held low ≥ 1 s for its start-up. AXP313A DCDC3 default is OTP-customized; SPL sets it before DRAM init, and the AXP313 Kconfig default (1100 mV) is too low, so a draft defconfig based on the YuzukiHD Chameleon sets 1500 mV first (the K4B4G1646E is 1.35/1.5 V dual rated), then 1360. [Evidence](docs/rescope/boot-v385/README.md). Hold.

## 24 Dec 2026 · Still-air thermal estimate
Board unchanged (cbfc9b15). Lumped model: θBA ≈ 19 °C/W (two-sided convection and radiation; 6L copper gives fin efficiency 0.9). At 25 °C ambient, SoC Tj is 43 °C idle, 68 °C typical and 112 °C at 3.5 W full load (40 °C ambient: 127 °C). Sustained full load needs mainline throttling or a U1 heatsink; the board would otherwise pass the DRAM's 85 °C limit. Not a PCB change. Power figures are assumptions to measure at bring-up. [Evidence](docs/rescope/thermal-v385/README.md). Hold.

## 24 Dec 2026 · B-lite trial
Scratch only; board stays at cbfc9b15. UD1 and 15 bottom parts moved 2.0 mm south: 0 DRC errors, DDR reroutes 49/49 with `hs-route`. HDMI's connector end needed the clamps 0.6 mm south and an F.Cu GND strip instead of the via row; then 3 of 4 pairs route in lane order with DDR unrouted. HTX2_P (U1.C19) stays sealed in every order, and the routes use In2 over UD1 that DDR needs. A pair-order search in REA was tried and not merged (no gain, 8× time). [Evidence](docs/rescope/b-lite-v385/README.md). Hold.
