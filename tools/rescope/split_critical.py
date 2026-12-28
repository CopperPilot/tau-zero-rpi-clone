"""Run board.critical and split its errors by what can clear them.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/split_critical.py [workspace] [--json out.json]

  unrouted   needs copper or placement that is not there yet: KiCad reports an open connection on a net or pad that the
             finding depends on, or the part is still parked outside the outline
  real       wrong on the copper, parts or schematic that exist now
  evidence   needs a review, a measurement or a datasheet value, not a layout change
  cleared    board.critical cannot judge this case on this board, and a measurement made here that can passes. It is named.
             Two cases are here: the RF feed with its unfitted tuning pads, and DDR tracks over the DRAM supply plane. The others and the
             accepted waivers are in answers.py.
             When that check fails, or was not run, the error is not cleared

Nothing is hidden: every error lands in one class, and "real" is the default. This is a report. It changes no result.
check_design.py accepts board.critical when every error is cleared.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from shapely import Point

import yaml

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, ddr, reference, run_gates
from rea_hardware.spec import DDRFill, HighSpeedGroup

if __package__:
    from . import antenna, answers
else:
    import answers
    import antenna

ROOT = Path(__file__).resolve().parents[2]
PAD = re.compile(r"[Pp]ad (\S+) \[([^\]]*)\] of (\S+)")
NET = re.compile(r"\[([^\]]+)\]")
EVIDENCE = ("[checklist]", "[evidence]", "[sequence] unproven", "Missing or stale channel evidence", "[spacing] Spacing unverified")


def opens(pcb):
    """Nets and pads with a missing connection in a fresh KiCad DRC."""
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", out, pcb],
                       check=True, capture_output=True, timeout=600)
        rows = json.loads(out.read_text())["unconnected_items"]
    nets, pads = set(), set()
    for row in rows:
        for item in row["items"]:
            text = item["description"].replace("{slash}", "/")
            if m := PAD.search(text):
                pads.add(f"{m[3]}.{m[1]}")
                nets.add(m[2])
            elif m := NET.search(text):
                nets.add(m[1])
    return nets, pads, len(rows)


class Splitter:
    answers = staticmethod(lambda *_: None)

    def __init__(self, root):
        pcb, = (root / "hardware").glob("*.kicad_pcb")
        self.cfg = json.loads((root / "rea/critical.json").read_text())
        self.nets, self.pads, self.open_items = opens(pcb)
        board = routing.load(pcb)
        outline = board.outline
        self.net_of = {f"{p.ref}.{p.num}": p.net for p in board.pads if p.num}
        self.parked = {f.ref for f in kicad.load_board(pcb).footprints
                       if outline is not None and not outline.covers(Point(f.x, f.y))}
        self.groups = {g["name"]: g["nets"] for g in self.cfg["groups"]}
        planes = yaml.safe_load((root / "rea/spec.yaml").read_text())["board"]["ddr_fill"]["planes"]
        self.power = {name for name, net in planes.items() if net != "GND"}
        self.rf = [(f["where"], f["message"]) for f in antenna.screen(pcb)["findings"] if f["severity"] in ("error", "warning")]
        self.gaps = self.ddr_gaps(root, pcb)
        self.max_gap = self.cfg["filled_reference"]["max_gap_mm"]
        self.answers = answers.Answers(root)

    @staticmethod
    def ddr_gaps(root, pcb):
        """Longest uncovered length per DDR net and layer, with both kinds of reference plane. Empty when it did not run."""
        spec = yaml.safe_load((root / "rea/spec.yaml").read_text())
        board, result = ddr.load(pcb), GateResult("fill", "electrical", "DDR fill")
        signals, _ = ddr.ddr_nets(board, [HighSpeedGroup.model_validate(g) for g in spec["electrical"]["high_speed"]])
        reference.check_ddr(sexpr.load(pcb), board.st, board.segs, signals, DDRFill.model_validate(spec["board"]["ddr_fill"]), result)
        return {(row["net"], row["layer"]): row["longest_mm"] for row in result.metrics["ddr_fill"]["rows"]}

    def nets_in(self, text):
        """Known nets named in the text, longest first so that a name inside another one does not count."""
        found = set()
        for net in sorted({n for n in self.net_of.values() if n}, key=len, reverse=True):
            if re.search(rf"(?<![\w+~./-]){re.escape(net)}(?![\w~])", text):
                found.add(net)
                text = text.replace(net, " ")
        return found

    def used(self, where, message):
        """Nets the finding is computed from."""
        nets = self.nets_in(f"{where} {message}")
        for name, members in self.groups.items():
            if where == name:
                nets |= set(members)
        for port in self.cfg["usb"]:
            if any(where == f"{port['connector']}.{p}/{n}" for p, n in port["contacts"]) or where == "/".join(port["nets"]):
                nets |= set(port["nets"])
        for case in self.cfg["dc_drop"]["cases"]:
            for budget in case["budgets"]:
                if where == f"{case['name']} / {budget['name']}":
                    nets |= set(budget["path"])
        for m in re.finditer(r"\b([A-Z]+\d+)\.(\w+)\b", f"{where} {message}"):
            if net := self.net_of.get(m[0]):
                nets.add(net)
        for name, link in self.cfg["local_routes"].items():
            if where == name:
                nets.add(link["net"])
        return nets

    def __call__(self, where, message):
        if message.startswith(EVIDENCE):
            said = self.answers("board.critical", where, message) if message.startswith("[spacing]") else None
            return ("cleared", said[1]) if said and said[0] else ("evidence", "")
        refs = {r for r in re.split(r"[^A-Z0-9a-z]+", where) if r}
        if refs & self.parked:
            return "unrouted", f"parked {', '.join(sorted(refs & self.parked))}"
        if message == "[RF] RF terminal inventory differs":
            # The gate wants exactly two pads on the feed. antenna.py takes off the unfitted tuning pads, nothing else.
            if not self.rf:
                return "cleared", "the feed has only its unfitted tuning pads more: tools/rescope/antenna.py passes"
            gaps = {net for net in antenna.config()["shunts"].values() if net in self.nets}
            if gaps:
                return "unrouted", f"open {', '.join(sorted(gaps))}"
            return "real", f"tools/rescope/antenna.py: {self.rf[0][1]} {self.rf[0][0]}"
        if message.startswith("[reference]") and where.startswith("DDR_") and any(f"over {p} " in where for p in self.power):
            net, layer = where.split(" over ")[0].split(" on ")
            gap = self.gaps.get((net, layer))
            if gap is not None and gap <= self.max_gap:  # the limit of this section, not the wider one of board.ddr_fill
                return "cleared", f"DDR also uses its supply plane. Over both planes the longest gap is {gap} mm, limit {self.max_gap}"
            return "real", f"longest gap over both planes: {gap} mm"
        said = self.answers("board.critical", where, message)
        if said:
            return "cleared" if said[0] else "real", said[1]
        if message.startswith("[decoupling]"):
            # Distance is placement. A missing via matters only once the pad is connected.
            pads = {p for p in self.pads if p.split(".")[0] == where}
            if "no via" in message and pads:
                return "unrouted", f"open pad {', '.join(sorted(pads))}"
            return "real", ""
        if message.startswith(("[lands]", "[pin table]", "[heuristic]", "[defect]", "[requirement]", "[spacing]", "[load]", "[clock]", "[sequence]",
                               "[reference]")):
            if "copper missing" not in message and "No routed segments" not in message:
                return "real", ""
        if re.search(r" is about [\d.]+ ohm| miss [\d.]+ ohm|outside the .*geometry screen|closer than|edge spacing", message):
            return "real", ""  # a property of the copper that is there
        gaps = self.used(where, message) & self.nets
        if not message.startswith(("[dc]", "[protection]", "[feedback]", "[local power]")):
            gaps -= {"GND"}  # named as a reference there, its own open pads do not matter
        if gaps:
            return "unrouted", f"open {', '.join(sorted(gaps)[:4])}"
        return "real", ""


def split(root):
    result, = run_gates(root, only=["board.critical"], offline=True)["results"]
    judge = Splitter(root)
    rows = []
    for f in result["findings"]:
        if f["severity"] == "error":
            kind, why = judge(f["where"], f["message"])
            rows.append(dict(kind=kind, where=f["where"], message=f["message"], why=why))
    return dict(status=result["status"], errors=len(rows), kinds=dict(Counter(r["kind"] for r in rows)),
                open_connections=judge.open_items, could_not_run=sorted(result["metrics"].get("could_not_run", {})), rows=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("workspace", nargs="?", type=Path, default=ROOT)
    cli.add_argument("--json", type=Path)
    args = cli.parse_args()
    report = split(args.workspace.resolve())
    if args.json:
        args.json.write_text(json.dumps(report, indent=1))
    print({k: v for k, v in report.items() if k != "rows"})
    for kind in ("real", "cleared", "unrouted", "evidence"):
        sections = Counter(re.match(r"\[?([\w -]+?)[\]:. ]", r["message"] + " ")[1] for r in report["rows"] if r["kind"] == kind)
        print(f"{kind}: {dict(sections.most_common())}")
