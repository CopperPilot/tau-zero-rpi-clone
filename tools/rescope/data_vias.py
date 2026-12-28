"""Hold DRAM byte 0 at a via difference of 0 and report the via count of every DDR line. For any board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/data_vias.py [board.kicad_pcb]

The DDR gate has one limit for both bytes (data_via_diff). If a waiver ever raises it for byte 1, this check still holds byte 0,
where the working reference board has no difference. Only byte 0 can fail here. The rest is reported and judged by ddr_limits.py.

Lines are found by their DRAM ball, not by name (Samsung K4B4G1646E Rev 1.1, x16 ball table). Two numbers must both be equal: all vias
of the net, and those where the shortest path from the SoC to the DRAM changes layer. A line without a complete path fails.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from rea_hardware import hispeed
from rea_hardware.gates import ddr

BOARD = Path(__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_pcb"
BALLS = {  # DQ0 to DQ7 of the byte, mask, strobe P and N
    0: "E3 F7 F2 F8 H3 H8 G2 H7 E7 F3 G3".split(),
    1: "D7 C3 C8 C2 A7 A2 B8 A3 D3 C7 B7".split(),
}
LIMIT = 0  # difference inside byte 0


def names(byte):
    return [f"DDR_DQ{byte * 8 + i}" for i in range(8)] + [f"DDR_DM{byte}", f"DDR_DQS{byte}_P", f"DDR_DQS{byte}_N"]


def count(board, net):
    """(all vias of the net, layer changes on its path or None without a path)"""
    changes = {}
    if net not in board.land_errors:
        ddr.paths(board, net, transitions=changes)
    want = {f"{p.ref}.{p.number}" for p in board.pads if p.dram and p.net == net}
    path = max(map(len, changes.values())) if changes and set(changes) == want else None
    return sum(v.net == net for v in board.vias), path


def measure(board):
    """Counts by group, and the faults of byte 0."""
    at, faults = {}, []
    for p in board.pads:
        if p.dram:
            at.setdefault(p.number, set()).add(p.net)
    groups = {}
    for byte, balls in BALLS.items():
        lines = groups[f"byte {byte}"] = {}
        for ball, name in zip(balls, names(byte), strict=True):
            nets = at.get(ball, set())
            net = next(iter(nets)) if len(nets) == 1 else ""
            if byte == 0 and hispeed.bare(net) != name:
                faults.append(f"DRAM ball {ball} is on {sorted(nets) or 'nothing'}, wanted {name}")
            if hispeed.bare(net).startswith("DDR_"):
                lines[net] = count(board, net)
    data = {n for lines in groups.values() for n in lines}
    # The gate holds the first of these groups to ca_via_diff and has no limit for the second.
    for group, roles in {"commands and clock": ("ca", "cs", "cke", "ck"), "ODT and reset": ("odt", "reset")}.items():
        groups[group] = {n: count(board, n) for n in sorted(board.dram_nets - data)
                         if (d := ddr.classify(hispeed.bare(n))) and d.role in roles}
    spread = {}
    for group, lines in groups.items():
        spread[group] = {}
        for i, what in enumerate(("vias", "layer changes")):
            seen = [row[i] for row in lines.values()]
            spread[group][what] = max(seen) - min(seen) if seen and None not in seen else None
    for net, (_, path) in groups["byte 0"].items():
        if path is None:
            faults.append(f"{net} has no complete path from the SoC to the DRAM ({board.land_errors.get(net, 'open')})")
    for i, (what, diff) in enumerate(spread["byte 0"].items()):
        if diff is not None and diff > LIMIT:
            rows = groups["byte 0"]
            odd = Counter(row[i] for row in rows.values()).most_common(1)[0][0]
            faults.append(f"{what} in byte 0 differ by {diff}, limit {LIMIT}: "
                          + ", ".join(f"{n} {row[i]}" for n, row in rows.items() if row[i] != odd) + f", the others {odd}")
    if not groups["byte 0"]:
        faults.append("byte 0 not found")
    return dict(ok=not faults, faults=faults, difference=spread, limit=dict.fromkeys(("byte 0",), LIMIT),
                lines={g: {n: dict(vias=v, layer_changes=p) for n, (v, p) in rows.items()} for g, rows in groups.items()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    report = measure(ddr.load(cli.parse_args().pcb))
    print(json.dumps(report, indent=1))
    raise SystemExit(not report["ok"])
