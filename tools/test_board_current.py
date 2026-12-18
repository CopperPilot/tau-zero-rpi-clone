import json
from pathlib import Path

from board_current import profile
from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, dc_drop


def test_physical_current_path():
    root = Path(__file__).resolve().parents[1]
    board = rt.load(next((root / "hardware").glob("*.kicad_pcb")))
    model = profile(board)
    assert json.loads((root / "rea/critical.json").read_text())[
        "dc_drop"
    ] == model.model_dump(mode="json")
    c = model.cases[0]
    assert (
        c.role == "required" and c.copper_C == 85 and c.currents_A["+5V"]["U4.5"] == 0.5
    )
    assert len(model.rails) == 12 and len(c.budgets) >= 86
    assert all(abs(sum(a.values())) < 1e-9 for a in c.currents_A.values())
    r = GateResult("dc", "electrical", "Power")
    dc_drop.check(board, model, r)
    m = r.metrics["dc_drop"][c.name]
    assert all("[dc] required voltage margin" in f.message for f in r.findings)
    assert set(m["rails"]) == set(model.rails)
    assert len(m["budgets"]) == len(c.budgets)
    assert all(
        row["loss_mW"] > 0 and row["residual_A"] < 1e-6 for row in m["rails"].values()
    )
    host = m["budgets"]["USB host 500 mA"]
    assert host["available_mV"] == 250 and "GND" in host["path_mV"]
    assert 0 < sum(host["path_mV"].values()) < 210
    assert m["budgets"]["CYW RF F7"]["margin_mV"] > -37
