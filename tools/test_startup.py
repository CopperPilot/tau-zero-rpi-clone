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


def test_radio_supply_and_sleep_clock():
    from rea_hardware import routing as rt, kicad
    from rea_hardware.gates import clock

    root = Path(__file__).resolve().parents[1]
    cfg = json.loads((root / "rea/critical.json").read_text())
    pcb = next((root / "hardware").glob("*.kicad_pcb"))
    board = rt.load(pcb)
    pins = {f"{p.ref}.{p.num}": p.net for p in board.pads}
    pg = "U60.F7 U60.B7 U60.F6 U1.D7 R5.1 R6.1 RW1.2 RW2.2 RW3.2 RW4.2 RW5.2 C11.1 C12.1"
    assert {pins[k] for k in pg.split()} == {"+3V3"}
    assert pins["U1.C8"].startswith("unconnected-") and pins["U1.D12"] == "+1V8"
    seq = reported(cfg["startup"])
    assert not seq["conflicts"]
    for name in ("radio-start", "radio-up"):
        assert seq["relations"][name]["status"] == "implied"
    for name in ("lpo-before-wl", "lpo-before-bt"):
        assert seq["relations"][name]["min_ns"] >= 5_000_000
    model = clock.Clock.model_validate(cfg["clock_paths"]["WL_LPO"])
    r = GateResult("clock", "electrical", "Radio clock")
    clock.check(board, kicad.load_board(pcb).footprints, {"WL_LPO": model}, r)
    m = r.metrics["clock_paths"]["WL_LPO"]
    assert 0 < m["length_mm"] < 12 and m["vias"] <= 2
    assert m["load_pF"] < 10 and m["accuracy_margin_ppm"] > 150
    assert 1.6 < m["swing_Vpp"][0] < m["swing_Vpp"][1] < 2.7
    assert m["jitter_margin_ppm"] is None
    assert [f.message for f in r.findings] == ["[evidence] Missing bounded period jitter"]
