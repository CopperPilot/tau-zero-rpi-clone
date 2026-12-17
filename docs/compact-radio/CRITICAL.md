# Critical design gate • fabrication hold

Run `python3 tools/check_design.py` with KiCad 10 and [REA v217](https://github.com/CopperPilot/rea-hardware/pull/82) installed. The command first checks every sheet, saved and refilled copper, parity and project exclusions. It then requires `board.critical` to pass. For a fast electrical trial use `rea-hw gates . --only board.critical --offline --json`. The [profile](../../rea/critical.json) records each endpoint and limit. Only one main PCB is supported.

## Baseline and first intervention

Compare the [33b02ab measurements](checks/critical-before.json) with [the trial](checks/critical.json) using the same code and limits. Each electrical run took under eight seconds locally. None of the following rows may be waived by a clean KiCad result.

| Check | Before | After | Required |
|---|---:|---:|---|
| JLCPCB spacing pairs below guidance | 41 | 34 | 0 |
| Unclassified footprints | 35 | 35 | Resolve every applicable part |
| DDR geometry and timing findings | 33 | 33 | 0 plus vendor margins |
| USB path findings across four pairs | 18 | 18 | 0 plus eye evidence |
| Group checks | 2 | 2 | 0 |
| Decoupling findings | 46 | 45 | 0 plus power integrity evidence |
| Missing channel and power cases | 11 | 11 | 0 |

![Top copper before and after](critical.png)

The first seven placement changes left one CD8/CD9 courtyard overlap and four hole-clearance violations. Moving CD8 with CD9 cleared the overlap. The UART5 RX and 3.3 V vias needed a 0.047 mm shift on each axis. Moving CS11 left then fouled HSDA and ground. Moving it up 0.075 mm cleared the pair. CS10, CS12, CS13, CS15, R18, R33 and CD9 meet the screened setback. CS12 is slightly farther from its supply ball. The two BGA bodies leave 4.92883 mm across the U4/U5 corridor. A 3 mm body with 1 mm each side requires 5 mm. Centering alone falls short by 0.07117 mm.

CD4 kept its direct connection to UD1. A 0.25/0.15 mm plated through via in the existing trace lands inside the In5 DRAM fill. Pad-to-via distance fell from 1.088 to 0.299 mm. The adjacent GND void under the supply trace grew by 0.574 mm. No change in projected gaps on high-speed nets or in DDR and USB gate metrics. Total vias rose from 1,064 to 1,065. The same 1+8+1 stack, ten layers, 65 × 30 mm outline, BOM and connector positions remain. No extra manufacturing process assumed. No quote.

KiCad ERC, schematic parity, saved and refilled DRC have no findings. Local rehearsal matched 17 Gerbers and three drills against independent exports, including 302 front microvias, 803 plated through holes, 12 plated slots and 10 nonplated holes. The [package](checks/package.json) and [live sourcing](checks/live.json) checks passed. Published fabrication files remain historical.

## Acceptance criteria and evidence limits

- Screen land and body edges against [JLCPCB spacing guidance](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). Unclassified parts remain visible. Some, including the bare test point, require assembly applicability checks.
- [REA v216](https://github.com/CopperPilot/rea-hardware/pull/81) recognizes 38 audited capacitors instead of 18 after separating stencil apertures from terminals. Thirty exceed 3 mm, nine pads lack a rail via within 0.7 mm, and six array rails fall short of the 5 mm coverage target. Distance alone cannot establish loop inductance or PDN impedance. Review rail ownership before moving shared-rail bulk capacitors.
- Use the TI AM62x benchmark as a layout screen. The remaining DDR flags cover via count, lane transitions and spacing. The control spread is 20.08 mm against 15 mm. H616 package delays, operating rate, training, process corners and LPDDR4 read, write and command margins still need validation.
- Local USB review limits are 0.25 mm and 2 ps within each orientation, 50% minimum weaker-leg coupling outside the ball field, 90 Ω nominal and 2 mm maximum estimated branch. These are project screening criteria. The graph measures all protector pads, including the far one. USB1 has 6.1% coupling, 16.35 ps worst skew, a 14.16 mm maximum branch and unresolved impedance. The earlier study reported only the nearest protection pad. Measure eye margins using the actual termination, package, protection, connector and channel.
- The profile lists eleven simulation cases. REA checks the input digest, declared margins, units, model identifiers and report hashes. This validates supplied evidence metadata only. It does not run a solver or review the report. No results were supplied. Require model-backed analysis and independent review before release. No physical build or bring-up has occurred.
