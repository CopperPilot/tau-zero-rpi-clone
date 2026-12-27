"""Start-up order of the rails and of the radio, from the supply nets of this board."""
import json
from types import SimpleNamespace

from rea_hardware import kicad, routing
from rea_hardware.gates import GateResult, clock, sequence
from rescope.make_critical import ROOT, STEM

PCB = ROOT / f"hardware/{STEM}.kicad_pcb"
CFG = json.loads((ROOT / "rea/critical.json").read_text())


def reported(pins):
    cfg = sequence.Profile.model_validate(CFG["startup"] | {"pins": pins})
    board = SimpleNamespace(pads=[SimpleNamespace(ref=k.split(".")[0], num=k.split(".")[1], net=v) for k, v in cfg.pins.items()])
    result = GateResult("startup", "electrical", "Cold start")
    sequence.check(board, cfg, result)
    return result.metrics["startup"]


def test_startup_conflict_and_shared_supply_limit():
    """The radio IO on +1V8 rises with the IO rail, before +3V3 can: that wiring once passed and cannot work."""
    pins = CFG["startup"]["pins"]
    assert pins["UW1.9"] == pins["UW1.22"] == pins["L2.2"] == "+3V3"
    planted = reported(pins | {"UW1.22": "+1V8"})
    assert {"divider", "buck", "io-pll", "radio-start"} in [set(row) for row in planted["conflicts"]]
    good = reported(pins)
    assert not good["conflicts"]
    assert {k: good["relations"][k]["status"] for k in ("radio-start", "radio-up")} == dict.fromkeys(("radio-start", "radio-up"), "implied")
    # Never claimed as proven from the wiring alone.
    assert {good["relations"][k]["status"] for k in ("ramp-io", "ramp-vbat", "oscillator")} == {"unproven"}


def test_radio_supply_and_sleep_clock():
    pins = {f"{p.ref}.{p.num}": p.net for p in routing.load(PCB).pads}
    supply = "UW1.9 UW1.22 U1.D7 R5.1 R6.1 RW1.1 RW2.1 RW3.1 RW4.1 RW5.1 C11.1 C12.1 RW22.1"
    assert {pins[k] for k in supply.split()} == {"+3V3"} and pins["U1.D12"] == "+1V8"
    assert {pins[k] for k in ("RW22.2", "CW27.1", "Y3.1", "Y3.2", "Y3.3")} == {"/Wi-Fi BT AP6212/WL_LPO_VCC"}
    assert all(pins[k] == v for k, v in CFG["startup"]["pins"].items())
    relations = {row["id"]: row for row in CFG["startup"]["relations"]}
    # Epson: 3 s start-up, and 1 to 10 ms/V from 0 to 1.6 V.
    assert min(relations[k]["min_ns"] for k in ("lpo-before-wl", "lpo-before-bt")) >= 3_000_000_000
    need, have = relations["tcxo-ramp"], relations["tcxo-rc"]
    assert (need["min_ns"], need["max_ns"]) == (1_600_000, 16_000_000)
    assert need["min_ns"] <= have["min_ns"] < have["max_ns"] <= need["max_ns"]


def test_sleep_clock_path():
    model = clock.Clock.model_validate(CFG["clock_paths"]["WL_LPO"])
    result = GateResult("clock", "electrical", "Radio clock")
    clock.check(routing.load(PCB), kicad.load_board(PCB).footprints, {"WL_LPO": model}, result)
    assert [f.message for f in result.findings] == ["[evidence] Missing bounded period jitter"]
    row = result.metrics["clock_paths"]["WL_LPO"]
    # AMPAK allows 30 ppm. The oscillator of the ten-layer board was judged against 200 ppm.
    assert model.max_error_ppm == 30 and row["accuracy_margin_ppm"] >= 19 and row["jitter_margin_ppm"] is None
    assert .4 < 1.3 < row["swing_Vpp"][0] < row["swing_Vpp"][1] < 2.7
    # Epson TG-3541CE (pp 3-5) rates the output for 30 pF. AMPAK AP6212 p15 asks for 30 to 70 % duty and 0.4 to 3.3 V.
    assert model.source_load_pF == 30 and 0 < row["length_mm"] and 0 < row["load_pF"] <= 30
    assert tuple(model.receiver_duty) == (.3, .7) and .3 <= row["duty"][0] < row["duty"][1] <= .7
