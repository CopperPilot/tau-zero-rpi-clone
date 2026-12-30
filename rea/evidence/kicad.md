# KiCad: ERC, DRC, parity and refill

**DRAFT, NOT SIGNED.** Author: the release agent. Lines marked **h13** are filled on the final commit.

## Settled now

- Tool: `kicad-cli` 10.0.4, used by `tools/release.py` and `tools/check_kicad.py`.
- No ERC and no DRC check is set to "ignore", and there are no exclusions. 27 DRC and 4 ERC checks are warnings, but every run asks for all severities, so a warning would be counted too.
- The schematic as of 36968c6: 0 ERC findings, all severities.
- What a run covers: the board as saved, and again after a refill of all zones. The refill must change no copper. Netlist against board (parity) in both states.

## Rehearsal on h12b (not the board to be ordered)

Release run on commit c7541c3, board h12b, 30 Dec 2026: ERC 0 on 7 of 7 sheets; DRC 0 and parity 0, saved and refilled; 0 unconnected; the refill changed nothing. The gates kicad.drc, erc, models, refs and rules pass.

`kicad.parts` passes with a warning: the EasyEDA footprints of C24383011, C5122469 and C851667 could not be fetched, so these three were not compared.

## To fill in

- **h13** Commit, MD5 and SHA-256 of the board: ____________
- **h13** ERC, DRC saved and refilled, parity, unconnected: ____________
- **h13** Did the refill change copper: ____________
- **h13** Each remaining warning, with its reason: ____________
- **h13** Footprints not compared by `kicad.parts`, and who read them by hand: ____________

## Both REA paths on the same inputs (01.06)

`tools/release.py` runs board.prototype, board.critical and fab.package from one commit with one pinned pipeline (v420, eca7457). On h12b, 30 Dec 2026, before this record was written: board.critical **FAIL**, 164 errors; board.prototype **FAIL**, 157 errors; fab.package: that run had not reached it. Which findings no copper can cure is in `docs/rescope/FINDINGS.md`. A pass of the package alone releases nothing.

- **h13** Fingerprint of the inputs, the same for all three: ____________
- **h13** board.prototype, board.critical, fab.package, with errors, warnings, skipped checks and missing files: ____________
- **h13** Each error left, and who accepted it: ____________

## What this does not show

DRC holds the rules of the project file. JLCPCB's process limits, the DDR and USB rules and the supply widths are other checks: `fabrication.md`, `ddr-bringup.md`, `usb-channel.md`, `sensitivity.md`.
