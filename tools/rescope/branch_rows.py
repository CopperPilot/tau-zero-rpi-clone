"""The six rows for docs/WAIVERS.md behind the limits of control_paths.py, with the lengths of a board filled in.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/branch_rows.py [BOARD.kicad_pcb] [--first NUMBER]

Prints drafts only: whoever accepts a row pastes it and writes ACCEPTED for DRAFT. A row that the board does not meet, or cannot be measured on, is not printed: what is over goes to stderr
and the exit code is 1. Sources and the comparison with the reference board: docs/fab/electrical/BRANCHES.md, C1 to C6.
"""
import argparse
import re
import sys
from pathlib import Path

if __package__:
    from . import control_paths as cp
else:
    import control_paths as cp

TEST = "`tools/test_control_paths_6l.py`"
RESET = ["U1.A16-RS1.1", "U1.A16-RS7.2", "RS1.1-CS3.1"]
# limit, old, new, source, risk. The measured value goes between the last two
ROWS = {
    "C1": (f"Static, slow and open-drain branches, OUTLINE_MM in tools/rescope/control_paths.py ({TEST})", "1.5 to 73 mm, lengths of board 84fc3205",
           f"at most {cp.OUTLINE_MM:g} mm per branch and for all track of a net, our own cap, from no source. LRADC {cp.QUIET_MM:g} mm (QUIET_MM), our choice too, only with CS20 at most {cp.NEAR_OWN['1 nF at LRADC']:g} mm from the ball. **New: copper on the net at most 15 to 146 pF, LRADC {cp.NET_PF['U1.L18']:.0f} pF** (NET_PF)",
           "The capacitance is what the sources ask for, not the length: table Sources in [BRANCHES.md](fab/electrical/BRANCHES.md)",
           "Slow edges. Measure PMIC I2C at 400 kHz first"),
    "C2": (f"Reset branches U1 to RS1, U1 to RS7 and RS1 to CS3 ({TEST})", "9, 4.5 and 1 mm", "37.4, 11.1 and 30.8 mm. U2 to RS1 stays 7 mm, CS3 to U1 8 mm",
           "Kononenko-K H616_DDR3 boots with these three lengths ([BRANCHES.md](fab/electrical/BRANCHES.md))", "A false reset by noise"),
    "C3": (f"SPI NOR, SD and SDIO branches and the whole SD clock, STORAGE_MM in tools/rescope/control_paths.py ({TEST})", "1.6 to 47 mm; SD clock U1 to the slot 35 mm",
           f"at most {cp.STORAGE_MM:g} mm per branch, per clock from U1 to its end, and **new: for all track of the net**, our own cap; 24 to 30 pF",
           "H616 data sheet table 5-11 with the 14 ns of card and radio; W25Q128JV 6 ns at 30 pF; SD v2.00 table 6-4; CYW43438 table 42", "Start SD at 25 MHz"),
    "C4": (f"U1 to the series resistor of the SDIO clock, SERIES_MM in tools/rescope/control_paths.py ({TEST})", "3 mm", f"{cp.SERIES_MM:g} mm",
           "Allwinner H616 Hardware Design Guide V1.0 s2.9, PDF p18: 300 mil", "Ringing on the clock. R33 can be changed"),
    "C5": (f"Supply ends of four pull-ups and of WP of the flash, FEEDS in tools/rescope/control_paths.py ({TEST})", "1.2 to 21 mm of track", "joined, by track or plane",
           "0.33 mA through 10k: 0.3 mV per ohm of copper", "None"),
    "C6": (f"SDIO data and CMD against the clock, SDIO_OFF_MM in tools/rescope/control_paths.py ({TEST})", "1.27 mm asked by the guide s2.10, was measured by nothing",
           f"{cp.SDIO_OFF_MM:g} mm, only at 50 MHz and 3.3 V. 1.27 mm stays the aim",
           "Allwinner H616 Hardware Design Guide V1.0 s2.9 (500 mil, same controller); H616 data sheet table 5-11: 858 ps of skew, 12.7 mm are 87 ps",
           "Wi-Fi errors. Lower the SDIO clock"),
}


def values(report):
    """{row: ([(name, value, limit)], unit)}. A value of None was not measured."""
    legs = {name: (name, row.get("mm"), row["max_mm"]) for name, row in report["routes"].items()}

    def held(mm):
        """Every leg and every net total that this limit holds, whatever its first pin."""
        return [v for v in legs.values() if v[2] == mm] + [(f"all track of {net}", row["mm"], row["max_mm"]) for net, row in report["tracks"].items() if row["max_mm"] == mm]

    def load(clocked):
        return [(row["net"], row["pf"], row["max_pf"]) for pin, row in report["nets"].items() if (pin in cp.CLOCKED) == clocked]

    joined = {tuple(row["pads"]): row["connected"] for row in report["refill"]["connections"]}
    return {
        "C1": held(cp.OUTLINE_MM) + held(cp.QUIET_MM),
        "C1 pF": load(False),
        "C2": [legs[name] for name in RESET],
        "C3 pF": load(True),
        "C3": held(cp.STORAGE_MM) + [(f"clock {name}", row["mm"], row["max_mm"]) for name, row in report["clocks"].items()],
        "C4": held(cp.SERIES_MM),
        "C5": [("-".join(pair), 0. if joined.get(pair) else None, 0.) for pair in cp.FEEDS],
        "C6": [(name, None if row["off_mm"] is None else abs(row["off_mm"]), row["max_mm"]) for name, row in report["matched"].items() if row["max_mm"] == cp.SDIO_OFF_MM and row["port"] != "SD card"],
    }


def over(rows):
    return [f"{name} " + ("not measured or open" if mm is None else f"{mm:.2f}, at most {most:g}") for name, mm, most in rows if mm is None or mm > most]


def measured(row, found):
    top, most = max(found[row], key=lambda v: v[1]), ""
    if f"{row} pF" in found:
        load = max(found[f"{row} pF"], key=lambda v: v[1] / v[2])
        most = f"; closest to its load {load[0]}, {load[1]:.1f} of {load[2]:g} pF"
    if row == "C1":
        return f"at most {top[1]:.1f} mm ({top[0]}){most}"
    if row == "C2":
        return ", ".join(f"{v[1]:.1f}" for v in found[row]) + " mm"
    if row == "C5":
        return "all five joined on the refilled copper"
    if row == "C3":
        clocks = ", ".join(f"{name} {mm:.1f} mm" for name, mm, _ in found[row] if name.startswith("clock"))
        return f"at most {top[1]:.1f} mm ({top[0]}); {clocks}{most}"
    return f"{'at most ' if row == 'C6' else ''}{top[1]:.1f} mm ({top[0]})"


def table(report, first):
    """(rows in order of C1 to C6, what keeps the others out)"""
    found, rows, wrong = values(report), [], []
    for i, (row, (limit, old, new, source, risk)) in enumerate(ROWS.items()):
        faults = over(found[row]) + over(found.get(f"{row} pF", []))
        if faults:
            wrong += [f"{row}: {fault}" for fault in faults]
        else:
            rows.append(f"| {first + i} DRAFT | {limit} | {old} | {new} | {source} | {measured(row, found)}. Board {report['board_sha256'][:12]} | {risk} |")
    return rows, wrong


def next_number(text):
    return 1 + max(int(n) for n in re.findall(r"^\| *(\d+) ACCEPTED *\|", text, flags=re.M))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("board", nargs="?", type=Path, default=cp.BOARD)
    cli.add_argument("--first", type=int, help="number of the first row, by default the next free one")
    args = cli.parse_args()
    lines, faults = table(cp.inspect(args.board), args.first or next_number((cp.BOARD.parents[1] / "docs/WAIVERS.md").read_text()))
    print(*lines, sep="\n")
    print(*faults, sep="\n", file=sys.stderr)
    sys.exit(bool(faults))
