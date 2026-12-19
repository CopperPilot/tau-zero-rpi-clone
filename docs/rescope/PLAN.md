# Tau Zero re-scope: standard JLCPCB process, no HDI · 19 December 2026

Status: proposal. Fabrication hold stays. Nothing ordered, no supplier contacted.

## Why change

The 10-layer, first-order HDI board (v253/v254) routes completely: 0 opens and clean
KiCad DRC. It still fails both release gates with 281 errors. Most of those errors
come from the process, not from routing:

- The saved stack-up does not match any orderable JLC HDI stack (05.01). That blocks
  all 35 impedance errors.
- There are 7 HDI ring, drill and stack errors, 283 in-pad sites below drill + 0.15 mm,
  and 302 front microvias that need manual-quote lamination.
- 48 decoupling errors come from top-only assembly. With every capacitor on the top
  side, none can sit under the BGA.
- The online price was $406.79 for five bare 10-layer HDI boards. It was a manual-quote
  class and excludes assembly.

## What the reference designs show

| Design | SoC + memory | Layers / vias | Size | Sides | Evidence |
|---|---|---|---|---|---|
| [Kononenko-K](https://github.com/Kononenko-K/Allwinner_H616_Devboard) LPDDR4 | H616 + one x32 LPDDR4 BGA-200 | **4L**, through only, 0.35/0.15 mm, 3.5/3.5 mil, 80 µm prepreg | 58 × 66 mm | 121 top / 43 bottom (34 caps + 7 resistors under BGAs) | Assembled board photographed; no LPDDR4 stress report |
| Kononenko-K DDR3 | H616 + DDR3 x16 FBGA96 | 4L, through only, 0.35/0.15 | 26.5 × 72.5 mm | 70 / 55 | Author reports Linux boot |
| [Bogdan8266](https://github.com/Bogdan8266/h616-board) | Fork of Kononenko (LPDDR4 identical) plus a new DDR3 + eMMC board "Nebula" | DDR3: **8L**, through only, 0.4/0.3 | 50 × 50 mm | 69 / 98 | In development |
| [tatakimon](https://github.com/tatakimon/lpddr4_w_allwinner_soc) | The same Kononenko LPDDR4 copper | Restacked to **6L** (JLC06161X-3313) | 58 × 66 mm | 121 / 44 | Author's TDR/S-parameter sim found 4L LPDDR4 poor; moving to 6L |
| [Yuzuki Chameleon](https://github.com/YuzukiHD/YuzukiChameleon) ([OSHWLab](https://oshwlab.com/hawaii0707/yuzuki-chameleon-card-computer-b)) | H616 + DDR3 FBGA96 + eMMC BGA153 + XR829, AXP313A | **6L**, through only; about 640 vias at 0.20 mm drill | 65 × 56 mm | Both | Sold commercially, boots Tina/Ubuntu/Android |

Observations:

1. **No open H616 design uses HDI.** They all escape the 0.65 mm TFBGA284 with dog-bone
   through vias: 0.35/0.15 mm (4L) or about 0.3–0.4/0.2 mm (6L/8L). That is standard JLC
   multilayer capability. 0.15 mm mechanical drill needs JLC confirmation; 0.20 mm is the
   headline minimum.
2. **They all put passives on the bottom.** Decoupling sits directly under the SoC and
   memory balls. That is what frees the top side around the BGA. Our top-only rule is
   the main reason the decoupling errors exist and the escape area is so crowded.
3. **DDR3 x16 is the safe memory.** It has 96 balls (vs 200) and 16 data bits (vs 32),
   needs no CA bus training, and is proven on 4L, 6L and 8L. LPDDR4 x32 is proven only on
   a 58 × 66 mm 4L board with no stress evidence, and its follower moved to 6L after
   simulation.
4. **The 65 × 30 mm Pi Zero form factor already ships without exotic boards.** The
   MangoPi MQ-Quad is H616 + DDR3. The Orange Pi Zero 2W is H618 + LPDDR4: 1.2 mm PCB,
   SPI NOR on the bottom. Neither vendor publishes a layer count, but both are low-cost,
   high-volume boards. Treat the layer count as unknown, not as evidence for 6L.
5. **The H618 is pin-compatible with the H616** (same TFBGA284). Switching CPU this way
   gives more cache but no layout relief.

## Options considered

| | Option | Memory | Layers | Pros | Cons / risk |
|---|---|---|---|---|---|
| **A** | **H616 + LPDDR4 x32, 6L standard** | 1–4 GB, one BGA-200 | 6L, through vias + JLC POFV via-in-pad (free on 6L+) | Keeps capacity and the current schematic. Matches the Zero 2W product. | The tightest routing; 0.65 mm-pitch CA/DQ escape on 4 signal layers is unproven at 65 × 30 mm. Our 15 mm package hits the header (UD1/DP40); needs a rotation or a 14.5 mm part. |
| **B** | **H616 + DDR3L x16, 6L standard** | 512 MB–1 GB (4 Gb or 8 Gb die), one FBGA96 | 6L (4L stretch) | The simplest DDR routing; proven by Yuzuki, MQ-Quad and Kononenko. Mainline u-boot supports H616 DDR3. Cheap and widely stocked. | Max 1 GB with a single x16 part; half the bus width means lower bandwidth. |
| C | Different SoC with in-package DRAM (T113, V853, …) | SiP | 2–4L | No DRAM routing | No HDMI and weaker CPUs. Breaks the interface scope. **Rejected.** |
| D | Keep 10L HDI | as today | 10L HDI | Already routed | Process, cost and the stack mismatch remain. **This is what we are leaving.** |
| E | 4L LPDDR4 | as A | 4L | Cheapest | The reference used twice our area, and its follower's sim says poor SI. **Rejected for 65 × 30.** |

## Recommendation

**Run a short, measured feasibility spike for A and B on the same 6L JLC standard stack,
then commit to the winner.** Default to **B (DDR3L)** if A does not reach full DDR escape
and length match. The spike should take about a day of agent routing.

- **Process:** JLC standard 6-layer impedance stack (pick from the JLC calculator, e.g.
  the 3313 family; 1.2 mm preferred to match the Pi Zero, 1.6 mm acceptable). Stack-up:
  SIG / GND / SIG / PWR / GND / SIG, or SIG / GND / SIG / SIG / PWR / SIG with ground
  reference checks. Through vias only. 0.2/0.4 mm default; 0.15/0.3 mm only inside BGA
  fields and only if JLC confirms. JLC POFV via-in-pad for BGA decoupling. 3.5/3.5 mil
  minimum, inside BGA fields only. No blind, buried or micro vias.
- **Assembly:** standard JLC PCBA with LCSC parts. Top side for all active parts and
  connectors. **Bottom side only for 0201/0402 decoupling under U1/UD1, and only if the
  spike shows we need it.** That adds one side of JLC assembly cost, so measure it.
- **Fixed:** 65 × 30 mm and the Pi Zero / Orange Pi Zero placement of USB-C ×2,
  mini-HDMI, 24-pin FPC, 40-pin header, microSD, Wi-Fi module and antenna.
- **Kept from current work:** schematic pages for PMIC/power, HDMI, USB, SD, GPIO and
  radio. Part audits (02.x), power analysis (03.x) and sequencing work (04.x) all carry
  over. Only the memory page changes under B.

### Spike success metrics (decide A vs B on numbers)

| Metric | Pass |
|---|---|
| Opens after autoroute + agent loop | 0 |
| KiCad DRC (JLC 6L rules), saved and refilled | 0 errors |
| DDR byte-lane length match / CK–DQS / CA | Within the H616 guide and the u-boot operating point |
| DDR signals with more than 2 vias | 0 (H616 guide §2.4 limit) |
| Impedance sections off target on the JLC stack | 0 on DDR, USB, HDMI |
| Decoupling within 1 mm via of each U1 rail ball | 100 % |
| JLC online price, 5 boards, standard 6L | Recorded (calculator observation only, not an order) |
| Bottom-side placements | Count recorded; 0 preferred |

## Plan

1. **Bank the HDI work.** Commit the uncommitted v254 AD5 board and evidence to a branch
   and open its PR as an archive. Tag the 10L HDI design `hdi-final`. Merge nothing that
   changes the release target.
2. **REA pipeline: standard-process profile** (new PIPELINE_VERSION, EXPERIMENTS.md entry,
   test in tests/test_core.py):
   - Add a `jlc-6l-std` fab profile: through-only vias, POFV via-in-pad allowed, JLC 6L
     limits, and reject any blind, buried or micro via.
   - Lock the stack-up to an orderable JLC stack, so 05.01 passes by construction.
   - Treat bottom-side passives as allowed with a cost weight, not as a violation.
   - Keep the H616 vendor screens, DDR via count (≤ 2) and spacing checks.
3. **Spike A and B** (Tau branch `rescope/6l-spike`). The same outline, connectors and
   stack for both. Place, escape and route DDR and the high-speed interfaces first. Record
   the metrics above in `docs/rescope/spike.md`.
4. **Decide** A or B from the spike numbers and present them to you (cost and capacity
   trade-off) before committing.
5. **Full layout** on the chosen option, then the regular verification loop: DRC, ERC,
   REA gates, JLCDFM and package. Each measurable improvement is a PR to rea-hardware
   (version bump + EXPERIMENTS + test) and to tau.
6. **Release package** regenerated once. Then the human items: JLC quote, prototype
   authorization and review sign-offs.

## What needs you now

- **Approve the re-scope direction:** a 6L standard spike for A vs B, with B as default.
- **Is 512 MB–1 GB acceptable** if B wins? If not, A becomes mandatory and we accept more
  layout risk.
- **Is bottom-side decoupling under the BGAs acceptable** if the spike needs it?
  (One-sided is preferred and is the starting point.)
- **Board thickness:** 1.2 mm (Pi Zero match) or 1.6 mm.

Sources: the repos above (cloned 19 Dec 2026), the [JLC BGA guide](https://jlcpcb.com/help/article/bga-design-guidelines---pcb-layout-recommendations-for-bga-packages),
[JLC via-in-pad](https://jlcpcb.com/help/article/via-in-pad-pofv-guide), [JLC capabilities](https://jlcpcb.com/capabilities/Capabilities),
[MangoPi MQ-Quad](https://www.cnx-software.com/2022/08/30/mangopi-mq-quad-sbc-allwinner-h616-raspberry-pi-zero-w/),
[Orange Pi Zero 2W](https://www.cnx-software.com/2023/09/09/orange-pi-zero-2w-raspberry-pi-zero-2w-alterna).
