# Tau Zero: fabrication-ready brief

Re-read this file at the start of every run and after every context compaction.

## Goal

A Raspberry Pi Zero-class board (Allwinner H616 + DDR3L), ready to order from JLCPCB with assembly.
You own the engineering: layout strategy, experiments, sub-agents and tooling. Decide, record and continue.

## Where things stand (27 Dec; verify before acting)

- Design repo: `/home/aditya/Projects/tau-zero-rpi-clone` (your folder). `main` is an old 10-layer board; do not
  build on it: fetch and branch from `origin/rescope/6l-ddr3`. An older checkout of the same repo is at
  `/media/NG/hs-routing-2026-12-04/r5/tau`; treat it as read-only.
- The earlier agent thread is broken and abandoned. Do not wait for it or resume it; you are the only run.
- Notes from the earlier work (tool paths, gotchas, JLC login): 
  `/home/aditya/.claude/projects/-home-aditya-copper-pilot-tech/memory/tau-zero-6l-rescope-dec-2026.md`.
  Paths under `/tmp` and `/dev/shm` in it may be gone.
- A. Real board: branch `rescope/6l-ddr3`, board md5 prefix 84fc3205. 22 unconnected (8 are HDMI), DRC 0,
  ERC 0. DDR is connected but fails its gate; USB skew/impedance fail.
- B. "B-lite" scratch (DRAM moved 2 mm south):
  `/media/NG/hs-routing-2026-12-04/b-lite-scratch/usb-bulk61/usb-58.kicad_pcb`. HDMI and the DDR signal nets
  are connected; about 59 unconnected, including parts of SD and USB3. DDR length and impedance not verified.
  Low-speed channels on In3 (which helped board A) have no record of being tried here.
- C. Re-architecture (DRAM on the back under the SD socket): branch `rearch/u1-rot-ddr-bottom` (aca094a),
  scratch in `/media/NG/hs-routing-2026-12-04/rearch-scratch/re`. DDR alone 41 of 49. The SD socket's
  no-copper strip blocks the top layer over the DRAM.
- Evidence and history: `docs/rescope/` (LOG.md, one folder per experiment).
- Pipeline: rea-hardware (CopperPilot/rea-hardware), checkout at `/home/aditya/Projects/rea-hardware`. Work in your
  own git worktree of it.

None of A, B or C is privileged. Start from whichever scores best, or make a new placement.
Older stop instructions and pending questions about single experiments are replaced by this brief.

## Where work lives

Create one working branch (`fab/tau-6l`) from `rescope/6l-ddr3`. This brief (`docs/BRIEF.md`), `docs/STATE.md`,
`docs/WAIVERS.md`, the checklist and the best board live there. Bring a scratch or other-branch layout in when
it becomes the best. Keep a fallback tag on the current real board.

## Hard constraints (only the owner changes these)

1. 65 x 30 mm, JLC standard 6-layer stackup, through vias only. No HDI, blind, buried, micro or laser vias.
   The 0.15 mm drill / 0.30 mm via surcharge option is accepted. Filled and capped through via-in-pad is
   allowed where JLC offers it in its standard 6-layer process.
2. Every part from LCSC; fabrication and assembly fully at JLCPCB with standard processes. Parts on both
   sides are allowed.
3. Layout like Raspberry Pi Zero / Orange Pi Zero / MangoPi MQ-Quad: mini-HDMI, two USB-C, 40-pin header,
   microSD, ribbon (FPC) connector, mounting holes. The 40-pin header and mounting holes do not move.
4. H616 SoC, 512 MB to 1 GB DDR3L, Wi-Fi/Bluetooth, and working HDMI, both USB ports, SD and FPC.
5. No orders, cart, payment or external messages. Never print or read back a password.

## You may do these without asking

- Move any chip or passive; change copper, pours and layer use within the 6 layers.
- Swap a part for an equivalent with the same function that is in JLC assembly stock (SD socket, USB-C
  receptacle, Wi-Fi module, regulators, CC controller, and so on). Verify symbol, footprint and pinout.
- Move a connector other than the 40-pin header by up to 3 mm along its board edge.
- Drop Ethernet, line audio or composite video if they block routing.
- Swap memory pins or reassign SoC pins, including the U-Boot or device-tree patch that needs, but only where
  the H616 hardware and driver source show it works (for DDR: data bits within a byte keeping DQ0 and DQ8;
  command/address only through the PHY address map). Check schematic and firmware tables against each other.
- Change an engineering limit (vias per net, spacing, length match, impedance, neck width) under the rule below.

### Changing an engineering limit

A limit set by an earlier agent or by the pipeline is not a specification. You may loosen one only if a
datasheet, a JEDEC or interface standard, or a working H616 board measured on the same parameter supports
the new value, and our measured value is inside it. Before using it, add a line to `docs/WAIVERS.md`: limit,
old value, new value, source, our measured value, risk at bring-up. If you cannot find support, keep the
limit and solve it another way. Connectivity, shorts, ERC and JLC's published manufacturing limits are
never waived.

The rule covers every way of moving a gate: net classes, DRC severities and exclusions, stackup or package
delay assumptions, and pipeline thresholds. Do not hide a finding by any of them. Change a checker only to fix
a demonstrated wrong result, with a failing test first and a review by a sub-agent that did not write the fix.
A missing or unmeasured result counts as a fail.

## How to decide

1. Inside the hard constraints and the list above: decide yourself. Do not ask.
2. Can it be tried on a scratch copy? Try it rather than debating it.
3. Between working options prefer, in order: passes more gates; fewer waivers; closer to the Pi Zero layout;
   lower cost; less work.

## How to run experiments

- You are the orchestrator. Keep your context small: sub-agents do the routing, searching and checking and
  return at most 15 lines plus file paths.
- Keep `docs/STATE.md`: current best board, the scorecard, and a ledger with one row per experiment
  (hypothesis, change, time limit, kill condition, result). Update it after every experiment. It is how you
  resume.
- Run at most 4 experiments in parallel, each in its own directory and worktree
  (usually 2 to 4). Never experiment on the real
  board. You alone merge results. Do not duplicate a run that is already active.
- Use Sonnet for searches, sweeps and checks; use a stronger model where layout judgement matters.
- Scorecard, on all critical nets together: unconnected by class (DDR, HDMI, USB, SD, power, other), DRC
  errors, DDR length and impedance failures, HDMI and USB failures, waivers. Do not finish one interface in
  a way that was never checked against the others: earlier layouts solved DDR or HDMI and then could not fit
  the rest.
- Before investing in a placement, run a cheap capacity check: count the nets that must cross each narrow
  region and compare with what fits. Keep at least two different placements alive until one passes
  DDR + HDMI + SD + USB together.
- If three experiments in a row on one line do not improve its score, park it and change the level of the
  attempt: copper, then pin assignment, then part choice, then placement.

## Improve rea-hardware as you go

Note every time you (or a sub-agent) did the same manual step twice, or lost time on something a check could
have predicted. Examples: a pre-flight check for routing capacity; placing a via by pushing and shoving
nearby tracks. Give these to a separate tooling sub-agent so layout work is not blocked. Open and merge the PR
yourself (version bump, EXPERIMENTS.md entry and test; the repo has no CI, so run the tests locally, add no new
failures and put the output in the PR) once a before/after on a real board shows a
measurable gain: nets closed, errors avoided or time saved. Record the gain in the PR.

## Definition of done

The checklist is `docs/rescope/CHECKLIST.md` (stages R0 to R8) on `rescope/6l-ddr3`. First task: bring it up
to date and add anything below that is missing. You may add or clarify items. Never remove one; only its numeric
limit may change, under the waiver rule. R9 (order and bring-up) belongs to the owner.

All of these on one commit. From a clean checkout, keep the committed copper (no re-placing or re-routing),
refill zones, rerun every check and re-export every fab file.

Board
- 0 unconnected (dropped optional features removed from the schematic, not left open).
- ERC 0; DRC 0 errors and no unexplained warnings after save and refill; schematic parity 0.
- DDR, HDMI, USB and reference-plane gates pass. The only exceptions are limit changes that meet the waiver
  rule. State the DRAM clock the board is designed for; DDR timing, including package delays, must hold at it.
- JLCDFM: nothing outside JLC's published 6-layer capability; every remaining finding explained.
- Every symbol, footprint and pin checked against its datasheet; rotation and polarity checked in JLC's
  assembly preview, with screenshots saved.

Works as a computer
- Pass/fail tables, each with sources and no open blocker, for: rail current against regulator rating, power
  sequencing and decoupling; USB-C CC, input limit, ESD and back-feed; clocks, reset and boot straps; SoC
  temperature at full load; antenna keep-out per the module datasheet.
- A boot image builds from committed source: DRAM settings for the fitted chip, PMIC rails, any pin remap,
  device tree, Wi-Fi/Bluetooth.
- Bring-up access: UART console, FEL recovery over USB, reset, test points on the rails, and a written bring-up
  procedure.
- 3D check: part heights on both sides, connector overhang and plug clearance, SD insertion, FPC latch,
  positions against Pi Zero drawings. List any connector nudge and whether a Pi Zero case still fits.

Order package
- Every BOM line in JLC assembly stock for 5 boards plus attrition, with the date checked.
- Gerbers, drill, BOM and CPL match the checked board; fab/ and README describe this board.
- A 5-board PCB + assembly quote from JLCPCB, saved in the repo. Uploading for quote and preview is fine; do
  not save to cart, check out or pay. If something cannot be obtained that way, report it as blocked, not done.

Verification: a fresh sub-agent that did none of the work, given only the commit and this brief, reruns the
checks and marks every item pass or fail. Any fail means you are not done.

Use the CopperPilot MCP tools for JLCPCB and JLCDFM.

## Talking to the owner

At each checklist stage, post a short status and keep going without waiting: gate status, what changed,
decisions you made (including waivers), blockers. If nothing changed, say nothing.

Stop and wait only for: a change to a hard constraint; money or an order; a login or captcha; or the stop
rule. While waiting on a login, continue all other work. Do not open a question just because a turn or a
scheduled wake-up ended.

There is no time limit. Include in each status the best score and how many experiments ran since it improved.

Stop rule: report "STOP" only when all of these are true. At least three placements (B and C may count) have
each been worked on all critical nets with copper, pin-assignment and part changes, not one token attempt each.
The last 12 experiments did not improve the best score. A fresh sub-agent reading STATE.md cannot name an
untried option inside the constraints that has a concrete reason to beat that score. STOP means the goal
failed: give the best board, what still fails and why, and the one constraint change most likely to fix it,
with evidence.

## Owner decisions, 28 Dec

The goal and the rest of the brief stay as they are.

1. Part distances: approved for these eight `local_routes` rows only. For them, the chip maker's evaluation board plus JLC's 1.0 mm part spacing count as support under the waiver rule. New maximums; the final routed length must be within them:
   - U4.C2-R45.1, U5.C2-RH12.1, U9.C2-R54.1: 1.40 mm
   - U4.C1-CU4.2, U9.C1-C50.2: 1.55 mm
   - U5.C1-RH12.2: 1.95 mm
   - U8.10-C45.1, U8.6-C46.1: 2.00 mm, only if the copper from each capacitor to U8 is at least 0.8 mm wide (a pour counts for width; narrow it only as far as the U8 pad requires; length is still measured on a track) and there are ground vias at U8 pin 8 and at each capacitor

   Record them in docs/WAIVERS.md, and add the U8 voltage-spike measurement to BRINGUP.md. Every other row follows the normal rule.

2. Pi Zero case: a fit is not required. Mini-HDMI stays where it is; say so in the README. The 2.7 mm mounting holes and the 0.31 mm USB-C move are approved.

3. Heat: sustained full speed without a heatsink is not required. Slowing down is fine. R7.01 and R7.04 pass before ordering when:
   - the built firmware has the 1008 MHz cap, slowdown from 70 °C, 105 °C shutdown and the 3.9 µs DRAM refresh, confirmed by the firmware checks
   - the temperature table is redone for the final copper, with sources and assumptions, marked "calculated, not measured"
   - the README gives the heatsink advice and lists any operating condition calculated above a limit; such a condition does not block these two items

4. First-board measurements: accepted. In TABLES.md section 8, rows 2, 3, 6a, 8, 8a, 9, 11 (LW1 only), 12, 15 and 16 can only be closed on a real board. They move to R9 and don't block R1–R8, if each has a BRINGUP.md step with a pass or stop limit. The owner accepts that the PMIC voltage risk (row 2) could cost one board. The shortfalls already stated in rows 2, 8 and 12 (channel 13 only) are accepted. Every other layout or calculation check, including row 12's antenna layout, must still pass before ordering.

5. Keep as designed: no powering the board through the 40-pin header, and our own pin order on ribbon connector J1. Orange Pi compatibility is not required. Keep the warnings and the "NOT ORANGE PI" marking.

No order, cart or payment.

## Owner decisions, 29 Dec

Answers to the six open questions: yes to all. The goal and the rest of the brief stay as they are.

1. JLC assembly terms: you may tick "I agree to the Terms and Conditions of JLCPCB assembly Service" for this board, only to reach the BOM and placement preview and the quote. You may repeat this for M, D and the release board. No cart, order or payment.

2. 1.40 mm limit: it also applies to `protection.switches.U4/U5/U9.max_track_mm`. The final routed length must be within it. Record it in docs/WAIVERS.md. No other protection limit changes.

3. USB dip on TYPEC2 when a device is plugged in behind an adapter (TABLES.md section 8, row 6): accepted at the size now calculated there. No circuit change.

4. Two USB devices at 0.5 A each on J1 (row 13): not required. The present power budget stays.

5. USB over-current limited in hardware but not reported to software (row 18): accepted.

6. First-board measurements: these three move to R9 and don't block R1–R8, if each has a BRINGUP.md step with a pass or stop limit:
   - VCC_IO and VCC_PLL start timing
   - PMIC and U3 efficiency at full load
   - PMIC restart after an undervoltage

   The owner accepts that a bad result could cost one board ("I accept that a bad result could cost one board.").

State 3, 4 and 5 as known limits in the README, in plain words, with what the user would notice. Then update the matching rows in TABLES.md and CHECKLIST.md (R4.04, R4.05, R4.06, R4.08, R4.10). These answers close only the points named here; every other check must still pass before ordering.

### Added later on 29 Dec: automatic power-on

Owner answer to the open question: yes. "Automatic power-on at plug-in" (TABLES.md section 2a) moves to R9 and doesn't block R1–R8. The goal and the rest of the brief stay as they are. Don't stop or restart routing for this.

1. Test: add an R9 row and a BRINGUP.md step with your proposed limit: 20 of 20 plug-ins must start the board, without touching TP13.

2. Risk: I accept that the factory setting of our AXP313A lot is unknown. If the board doesn't start by itself, I accept having to touch TP13 to GND for about 1 s at each plug-in. Keep the warnings in BRINGUP.md: no permanent strap, and never hold it for 6 s or more.

3. No circuit change and no bench test of a loose chip are needed for this. Stop the paper study of a PWRON pulse circuit, if it is still running.

4. README: say in plain words that starting at plug-in is expected but not yet tested, and what to do if it doesn't start.

Then update the matching rows in TABLES.md and CHECKLIST.md (R4.08, R4.10). This closes only the automatic power-on point. Any other open row in R4.08 or R4.10 stays open, and every other check must still pass before ordering.

## Owner decisions, 30 Dec

Owner answers: yes to both first-board checks, and yes to the 1.0 mm board. The goal and the rest of the brief stay as they are. Don't stop or restart running work for this. Carry these into fab/release.

1. "DDR3L start" (TABLES.md section 2a) moves to R9 and doesn't block R1–R8. Add an R9 row and a BRINGUP.md step, as you proposed: measure the +1V35 rise time against the 200 ms limit, then run a memory test with 0 errors. State what to do if the rise is over 200 ms but the memory test passes.

2. "AVCC off while the PMIC is off" (section 2a) moves to R9 and doesn't block R1–R8. Add an R9 row and a BRINGUP.md step, as you proposed: board off, display connected, measure AVCC. You proposed 0 V; write it as a limit in mV that a meter can check, and give its source or mark it as our own choice.

   For 1 and 2, I accept that a bad result could cost one board. No further circuit change or bench test is needed for them before ordering.

3. 1.0 mm board (JLC06101H-1080B): accepted, including that it bends more easily than 1.6 mm. Conditions:
   - The README says in plain words: support the header when fitting a HAT, hold the board at the header when pulling one off, and don't bend plugged-in USB-C cables sideways.
   - The spacer position and size are rechecked on the release board.
   - The board file, fab files, impedance table, JLC preview and quote all say 1.0 mm.

Then update the matching rows in TABLES.md and CHECKLIST.md (R4.08, R4.10, and the rows that name the thickness or stackup). These answers close only the points named here. The memory timing, the DDR exceptions and every other check still follow the normal rules before ordering.

No reply needed beyond your usual status updates.

## Owner decisions, 30 Dec, second set

Owner answers to your two question letters of 30 Dec (09:07 and 11:18). Numbers are the ones in those chat messages, not the ones in owner_list.txt. The goal and the rest of the brief stay as they are. Don't stop or restart running work for this. Add this text word for word to docs/BRIEF.md under "Owner decisions, 30 Dec, second set", and carry it into fab/release.

A. Yes to these. They move to R9 and don't block R1–R8, each with a BRINGUP.md step and limit:
- Q1: +3V3 rise time at the radio (also covers ramp-io and ramp-vbat)
- Q2: 32 kHz clock jitter
- Q3: USB at 480 Mbit/s, including the impedance that rests on assumed chip values
- Q4: HDMI picture at 720p60 and 1080p60
- Q5: AVCC load step
- Q6: copper and parts near the radio module
- Q7: SoC RESET while +1V35 is still at the PMIC's default
- Q11: input voltage at U6 when a live cable is plugged in, with the README advice
- Q14: UD1 ball lands of 0.350 mm (test: the memory test of Q12; name it in that R9 row)

B. Q8, header beside the radio module: the 0.14 mm gap is accepted and moves to R9. One condition for the order, not for R1–R8: JLCPCB confirms that it will hold the header away from the module while soldering. I will ask JLCPCB myself. Put a ready-to-send text in your next letter, and add the condition to R9.01. If JLCPCB says no, ask me.

C. Q9a (24 MHz clock start) and Q9b (short radio off time): accepted as permanent known limits. List both in the README.

D. Q12, memory timing: yes. This replaces my earlier answer that it must pass the normal rules before ordering.
- I accept that it can't be proven, because Allwinner doesn't publish the drive and termination values. This includes the calculated cases that fail with a too weak (60 ohm) or too strong output. I accept that this could cost the whole first batch.
- Before ordering, the calculated margins must still be positive on the release board, at the shipped settings and the assumed values that TABLES.md uses today.
- Finish the ground via experiment and use what fits without making anything else worse. Draft row 30 is not accepted here. If vias are still over the limit, ask me in the next letter, with the figures.
- The proof moves to R9 and doesn't block R1–R8. After the boards arrive: the memory test of BRINGUP.md section 5 on two boards, cold and warm, with 0 errors. Add an R9 row for it.

E. Q13, SD card and Wi-Fi data lines: not answered. Your figures changed after you asked. Send the new wording with h15's figures, as you planned.

For A to D I accept that a bad result could cost the first boards. No further proof is needed for them before ordering, except the condition in B and the margins and ground vias in D. For the definition of done and the final check by a fresh sub-agent, these points count as closed by the owner, even if an automatic check stays red only because of them. Report them as "accepted by the owner, not proven", never as passed. Don't loosen any check to turn it green.

These answers close only the points named here. Your planned questions 5b, 15 and 16, row 30, and the Wi-Fi loss while HDMI runs at 720p60 (not the picture, which is Q4) stay open until I answer them. Send them in one letter with h15's figures, each with your recommendation and what happens if I say no.

Then update the matching rows in TABLES.md, CHECKLIST.md, WAIVERS.md and BRINGUP.md. No reply needed beyond your usual status updates.
