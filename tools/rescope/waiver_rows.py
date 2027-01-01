"""Every row in force in docs/WAIVERS.md was measured on the board in the repository, and its figure is the one that the checks measure now.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/waiver_rows.py [--marks]

A row in force has "<number> ACCEPTED" in its first cell. Its cell "Our measured value" has to name the board, as "md5 xxxxxxxx" (the first eight
characters of md5sum), and no other board. Where a check prints the figure, the cell has to begin with it. The tool compares the two at the last
digit of the cell. It lists the other rows by number: somebody has to read them on the release commit. --marks looks at the md5 only, in no time.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD = "hardware/tau-zero-rpi-clone.kicad_pcb"
NUMBER = r"-?\d+(?:\.\d+)?"
SAID = re.compile(rf"docs/WAIVERS\.md accepts (\S+) ({NUMBER}(?:e-?\d+)?), measured ({NUMBER}(?:e-?\d+)?)")
# No check prints the figure of these rows: somebody reads them on the release commit. Any other row without a figure is an error, so that no row
# comes here silently when a check stops printing
BY_HAND = {"2", "3", "4", "5", "6", "8", "9", "10", "12", "21", "25", "26", "38", "39"}
GATES = "board.critical,board.high_speed,board.ddr,board.decoupling,board.route_quality,board.edge_clearance"


def rows(text):
    """[(number, limit name or None, measured cell)] of the rows in force. Only the first table, as limits.waived() reads it."""
    table = text.partition("\n|")[2]
    out = []
    for line in ("|" + table).splitlines():
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if cells and re.match(r"\S+ ACCEPTED\b", cells[0]):
            if len(cells) != 7:
                raise ValueError(f"row {cells[0]} has {len(cells)} cells, wanted 7")
            names = [n for n in re.findall(r"`([^`]+)`", cells[1]) if not n.startswith("tools/")]
            out.append((cells[0].split()[0], names[0] if len(names) == 1 else None, cells[5]))
    return out


def unmarked(found, mark):
    """What is wrong with the marks of the rows."""
    for number, _, cell in found:
        named = set(re.findall(r"\bmd5 `?([0-9a-f]{8,32})\b", cell))
        if not named:
            yield f"row {number} names no board: its measured value needs \"md5 {mark}\""
        elif {n[:8] for n in named} != {mark}:
            yield f"row {number} was measured on {', '.join(sorted(n[:8] for n in named))}, the board in the repository is {mark}"


def differences(found, measured):
    """([what is wrong], [rows compared], [rows to be read by somebody])"""
    bad, same, read = [], [], []
    for number, name, cell in found:
        if name not in measured:
            read.append(number)
            if number not in BY_HAND:
                bad.append(f"row {number}: no check printed a figure for {name or 'it'}, and it is not in BY_HAND")
            continue
        stated = re.match(rf"\W*?({NUMBER})", cell)
        if not stated or not cell.lstrip("* ").startswith(stated[1]):
            bad.append(f"row {number}: the measured value has to begin with the figure, {measured[name]:.4g}")
            continue
        step = 10. ** -len(stated[1].partition(".")[2])
        if abs(float(stated[1]) - measured[name]) > step * 1.001:       # one unit of the last digit: some gates round, and answers.py adds what they may have cut
            bad.append(f"row {number} says {stated[1]}, {name} measures {measured[name]:.4g} on this board")
        else:
            same.append(number)
    return bad, same, read


def said(texts):
    """{limit name: the figure nearest to its limit} in what answers.py says"""
    out = {}
    for name, limit, value in SAID.findall(texts):
        value, limit = float(value), float(limit)
        if name not in out or abs(value - limit) < abs(out[name] - limit):
            out[name] = value
    return out


def from_copper(critical):
    """Rows 49, 51 and 52, which only a test reads, by the measurements of tools/test_usb_6l.py, test_rf_6l.py and test_reference.py. The worse line of a pair."""
    from rea_hardware import routing
    from rescope import usb

    board, port = routing.load(ROOT / BOARD), usb.measure(ROOT / BOARD)["ports"]["USB3_DP/USB3_DM"]["metrics"]
    dxldo, = {p.net for p in board.pads if (p.ref, p.num) == ("CS8", "1")}
    nets = critical["filled_reference"]["nets"]
    return {
        "usb.USB3.longest_gap_mm": max(port[leg]["longest_gap_mm"] for leg in ("USB3_DP", "USB3_DM")),
        "rf.CS8.track_mm": sum(math.dist(t.a, t.b) for t in board.tracks if t.net == dxldo),
        "reference.HTXC.uncovered_mm": max(nets[n]["uncovered_mm"] for n in ("HTXC_N", "HTXC_P")),
    }


def measure():
    """{limit name: figure of this board} from the gates, their answers and the tools that print a figure."""
    from rescope.answers import Answers, left

    run = subprocess.run([sys.executable, "-m", "rea_hardware", "gates", "--offline", "--json", "--only", GATES, "."], cwd=ROOT, capture_output=True, text=True)
    results = {g["id"]: g for g in json.loads(run.stdout)["results"]}
    if missing := set(GATES.split(",")) - results.keys() or {i for i, g in results.items() if g["status"] in ("ERROR", "SKIP")}:
        raise RuntimeError(f"no result of {', '.join(sorted(missing))}")
    answers, texts = Answers(ROOT), []
    for gate, g in results.items():
        judged = left(gate, g["findings"], answers)[1] if gate != "board.critical" else [a[1] for f in g["findings"] if (a := answers(gate, f.get("where") or "", f["message"]))]
        texts += judged
    for script in ("sd_plane.py", "vref_space.py", "command_space.py"):
        texts.append(subprocess.run([sys.executable, str(ROOT / "tools/rescope" / script)], cwd=ROOT, capture_output=True, text=True).stdout)
    out = said("\n".join(texts))
    critical = results["board.critical"]["metrics"]
    out |= {f"local_routes.{k}.max_mm": r["mm"] for k, r in critical["local_power"]["routes"].items() if r.get("mm") is not None}
    out |= {f"protection.{k}.max_track_mm": r["track_mm"] for k, r in critical["protection"]["devices"].items() if r.get("track_mm") is not None}
    out |= {f"groups.{k}.tolerance_mm": g["spread_mm"] for k, g in results["board.high_speed"]["metrics"].items() if isinstance(g, dict) and "spread_mm" in g}
    out |= from_copper(critical)
    if named := [float(v) for v in re.findall(rf"^named: \S+ to .*?, ({NUMBER}) mm", texts[-2], re.M)]:
        out["vref.land.gap_mm"] = min(named)
    return {k: v for k, v in out.items() if math.isfinite(v)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--marks", action="store_true")
    args = parser.parse_args()
    found = rows((ROOT / "docs/WAIVERS.md").read_text())
    bad = list(unmarked(found, hashlib.md5((ROOT / BOARD).read_bytes()).hexdigest()[:8])) or ([] if found else ["no row in force was found"])
    if not args.marks:
        wrong, same, read = differences(found, measure())
        bad += wrong
        print(f"Compared with this board: rows {', '.join(same) or 'none'}.\nNo check prints their figure, to be read by hand: rows {', '.join(read) or 'none'}.")
    print("\n".join("ERROR " + b for b in bad) or f"PASS {len(found)} rows in force")
    return bool(bad)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools"))
    sys.exit(main())
