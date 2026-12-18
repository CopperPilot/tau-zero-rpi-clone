import json
from pathlib import Path
from types import SimpleNamespace

from rea_hardware.gates import GateResult, sequence


def reported(supplies):
    cfg = sequence.Profile.model_validate(supplies)
    board = SimpleNamespace(pads=[SimpleNamespace(ref=k.split('.')[0], num=k.split('.')[1], net=v)
                                 for k, v in cfg.pins.items()])
    result = GateResult("startup", "electrical", "Cold start")
    sequence.check(board, cfg, result)
    return result.metrics["startup"]


def test_p8_startup_conflict_and_shared_supply_limit():
    # Replay the P8 evidence independently of subsequent hardware changes.
    p = Path(__file__).resolve().parents[1]/"docs/compact-radio/checks/v238/prototype.json"
    r = json.loads(p.read_text())["metrics"]["startup"]["relations"]
    relations = [{k: v for k, v in x.items() if k not in ("bounds", "status")} for x in r.values()]
    pins = {i.split('@')[0]: "OTHER" for row in relations for i in (row["before"], row["after"])}
    # Give unrelated pins unique names. Bind the four causal nodes under test.
    pins = {k:k for k in pins}
    pins.update({"R39.1":"IO", "U1.D10":"IO", "U1.D12":"PLL", "U60.F6":"PLL",
                 "U60.F7":"VBAT", "L2.2":"VBAT"})
    s = dict(pins=pins, relations=relations)
    assert set(reported(s)["conflicts"][0]) == {"divider", "buck", "io-pll", "radio-start"}
    pins["U60.F6"] = "VBAT"
    v = reported(s)
    assert not v["conflicts"]
    assert v["relations"]["radio-start"]["status"] == "implied"
    assert v["relations"]["ramp-io"]["status"] == "unproven"
    assert v["relations"]["tinit4"]["status"] == "unproven"
