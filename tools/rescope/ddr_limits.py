"""Run the DDR screen with the stricter of two limit sets: the pipeline's DDR3 set and the ten-layer board's own limits.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/ddr_limits.py [board.kicad_pcb]

board.critical and board.ddr select a rule set by name. micron-tn4113-ddr3 is stricter than the old ti-am62x in most
rows, but looser for the CK pair, the DQS pair, the spacing to other groups and the order of CK and DQS. Those four stay
at their old value here (section "ddr" of rea/critical-limits.json) until docs/WAIVERS.md accepts a new one.

Waiver 2 allows a DDR track over +1V35 instead of GND, if that plane is unbroken. The planes are KiCad's own refill, not
the zone outlines. The pipeline only warns about a hole of three or more joined antipads. Over +1V35 it is an error here.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from shapely import LineString
import yaml

from rea_hardware import hispeed, pours
from rea_hardware.gates import GateResult, ddr
from rea_hardware.spec import HighSpeedGroup

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
SUPPLY = "+1V35_VCC_DRAM"
KEPT = "stricter TI SPRAD06C rows kept in rea/critical-limits.json"


def _spec():
    return yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["electrical"]


def rules():
    """The pipeline set the board selects, tightened. A kept limit that would loosen it is an error."""
    spec = _spec()
    base = dict(ddr.NAMED_RULES[spec["ddr_rules"]])
    kept = json.loads((ROOT / "rea/critical-limits.json").read_text())["ddr"]["values"]
    larger = {"space_other", "ck_leads_dqs"}  # the larger value is the stricter one
    for key, value in kept.items():
        now = base.get(key, False)
        if (value < now) if key in larger else (value > now):
            raise ValueError(f"{key} {value} is looser than the pipeline value {now}")
    groups = [HighSpeedGroup.model_validate(g) for g in spec["high_speed"]]
    return base | kept | {"src": f"{base['src']}; {KEPT}"}, groups


def supply_faults(board):
    """What the pipeline lets through once a supply plane counts: a hole of joined antipads in +1V35 under a DDR track
    that has no GND on its other side, and a plane of any other supply."""
    rows = [(hispeed.bare(net), f"Waiver 2 is for {SUPPLY} only, but this plane on {layer} would count as DDR reference")
            for layer, net, _, rule in board.zones
            if not rule and ddr._DDR_SUPPLY.match(hispeed.bare(net)) and hispeed.bare(net) != SUPPLY]
    copper = pours.load(board.refill)
    if copper is None:
        return [("", "KiCad returned no filled copper")]

    def nets(layer, wanted):
        return frozenset(n for n in copper.fills.get(layer, {}) if wanted(hispeed.bare(n)))

    for layer in board.st.copper:
        holes = [h for _, h in copper.clusters(layer, nets(layer, lambda n: n == SUPPLY))]
        for s in board.segs:
            net, refs = hispeed.bare(s.net), hispeed.reference_layers(board.st, s.layer)
            if not net.startswith("DDR_") or layer not in refs or not s.length:
                continue
            track = LineString([s.a, s.b]).buffer(s.width / 2)
            for hole in holes:
                part = track.intersection(hole)
                if part.area and not any(copper.reference(r, nets(r, ddr._GND.match), None, True).covers(part) for r in refs if r != layer):
                    x, y = hole.centroid.coords[0]
                    rows.append((net, f"Track on {s.layer} runs over joined antipads in the {SUPPLY} plane on {layer} at ({x:.2f}, {y:.2f})"))
    return sorted(set(rows))


def screen(board, pcb=BOARD):
    """``pcb`` is the file ``board`` was read from. Its zones are refilled in a copy."""
    limits, groups = rules()
    board.refill = Path(pcb)
    result = GateResult("board.ddr", "electrical", "DDR3L with the kept limits")
    # The pipeline also switches rules by the name of the set: "ddr3" in it selects the rule for joined antipads. So ours stands in
    # for the set of the spec under the same name, only for this call.
    name = _spec()["ddr_rules"]
    original, ddr.NAMED_RULES[name] = ddr.NAMED_RULES[name], limits
    try:
        if not ddr.check(result, board, groups, name):
            result.error("Required DRAM interface missing")
    finally:
        ddr.NAMED_RULES[name] = original
    for net, message in supply_faults(board):
        result.error(message, net)
    # A value that an accepted row of docs/WAIVERS.md allows. answers.py imports this module through limits.py, so it is asked here
    if __package__:
        from .answers import Answers
    else:
        from answers import Answers
    accepted = Answers(ROOT, pcb=pcb)
    for finding in result.findings:
        if finding.severity == "error" and (said := accepted.waiver("board.ddr", finding.where, finding.message.replace(f"; {KEPT}", ""))):
            finding.severity, finding.message = "info", f"{finding.message}: {said[1]}"
    if result.status == "FAIL" and not any(f.severity == "error" for f in result.findings):
        result.status = "WARN"
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    path = cli.parse_args().pcb
    report = screen(ddr.load(path), path)
    print(json.dumps(asdict(report), indent=1, default=str))
    raise SystemExit(report.status not in ("PASS", "WARN"))
