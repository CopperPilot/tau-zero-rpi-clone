"""Run the DDR screen with the stricter of two limit sets: the pipeline's DDR3 set and the ten-layer board's own limits.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/ddr_limits.py [board.kicad_pcb]

board.critical and board.ddr select a rule set by name. micron-tn4113-ddr3 is stricter than the old ti-am62x in most
rows, but looser for the CK pair, the DQS pair, the spacing to other groups, the order of CK and DQS and the report of
nets that have only a supply plane as reference. Those five stay at their old value here (section "ddr" of rea/critical-limits.json) until docs/WAIVERS.md accepts a new one.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

import yaml

from rea_hardware.gates import GateResult, ddr
from rea_hardware.spec import HighSpeedGroup

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
NAME = "tau-zero-6l"


def rules():
    """The pipeline set the board selects, tightened. A kept limit that would loosen it is an error."""
    spec = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["electrical"]
    base = dict(ddr.NAMED_RULES[spec["ddr_rules"]])
    kept = json.loads((ROOT / "rea/critical-limits.json").read_text())["ddr"]["values"]
    larger = {"space_other", "ck_leads_dqs"}  # the larger value is the stricter one
    for key, value in kept.items():
        now = base.get(key, False)
        if (value < now) if key in larger else (value > now):
            raise ValueError(f"{key} {value} is looser than the pipeline value {now}")
    groups = [HighSpeedGroup.model_validate(g) for g in spec["high_speed"]]
    return base | kept | {"src": f"{base['src']}; stricter TI SPRAD06C rows kept in rea/critical-limits.json"}, groups


def screen(board):
    limits, groups = rules()
    result = GateResult("board.ddr", "electrical", "DDR3L with the kept limits")
    ddr.NAMED_RULES[NAME] = limits  # only for this call
    try:
        if not ddr.check(result, board, groups, NAME):
            result.error("Required DRAM interface missing")
    finally:
        del ddr.NAMED_RULES[NAME]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    report = screen(ddr.load(cli.parse_args().pcb))
    print(json.dumps(asdict(report), indent=1, default=str))
    raise SystemExit(report.status not in ("PASS", "WARN"))
