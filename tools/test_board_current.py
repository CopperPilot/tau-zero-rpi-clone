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
        c.role == "required"
        and c.copper_C == 85
        and c.currents_A["+5V"]["U4.B1"] == 0.5055
    )
    assert c.currents_A["+5V"]["U5.B1"] == 0.0605
    assert abs(c.currents_A["+5V"]["U6.6"] + 1.896) < 1e-9
    assert c.currents_A["GND"]["R49.2"] == -0.0055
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
    assert abs(host["fixed_mV"] - (1.896 * 45 + 0.5055 * 54)) < 1e-9
    assert host["margin_mV"] > 0
    assert m["budgets"]["HDMI 55 mA"]["margin_mV"] > 0
    assert 0 < sum(host["path_mV"].values()) < 210
    assert m["budgets"]["CYW RF F7"]["margin_mV"] > 0
    from rea_hardware import kicad
    from rea_hardware.gates import critical, feedback, protection, mlcc

    cfg = critical.Design.model_validate_json((root / "rea/critical.json").read_bytes())
    assert set(cfg.feedback) == {"U3"}
    f = GateResult("feedback", "electrical", "Regulated supplies")
    f.metrics["dc_drop"] = r.metrics["dc_drop"]
    feedback.check(board, kicad.load_board(board.path).footprints, cfg.feedback, f)
    protection.check(
        board,
        kicad.load_board(board.path).footprints,
        cfg.protection,
        model,
        f,
        cfg.supply,
    )
    paths = f.metrics["protection"]
    assert set(paths["devices"]) == {"U4", "U5", "U6"}
    assert 2.18 < paths["devices"]["U6"]["min_A"] < 2.19
    assert paths["devices"]["U5"]["max_A"] < 0.5
    assert paths["devices"]["U5"]["local"]["U5.B1"]["nominal_uF"] == 10
    usb = paths["paths"][c.name]["USB host 500 mA"]
    assert 0.039 < usb["headroom_A"]["U4"] < 0.040
    assert 0 < usb["extra_source_mohm"] < 100
    assert abs(usb["extra_source_mohm"] * 1.896 - host["margin_mV"]) < 1e-7
    caps = GateResult("mlcc", "electrical", "Fitted bias screen")
    mlcc.check(board, kicad.load_board(board.path).footprints, cfg.mlcc, caps)
    assert caps.status == "PASS"
    scenarios = caps.metrics["mlcc"]["CC7"]["conditions"]
    assert (
        scenarios["bounded"]["effective_uF"] > 1 > scenarios["stress"]["effective_uF"]
    )
    assert not f.findings
    loads = f.metrics["feedback"]["U3"]["cases"][c.name]
    assert set(loads) == {
        "CYW SR",
        "CYW LDO",
        "CYW digital",
        "PG",
        "flash",
        "enable",
        "SD",
        "LPO",
    }
    assert (
        min(
            min(v["worst_high_margin_mV"], v["worst_low_margin_mV"])
            for v in loads.values()
        )
        > 0
    )
    assert loads["CYW LDO"]["min_V"] > 3.28
    assert loads["flash"]["flat_max_V"] < 3.57


def test_shared_supply_timing_uses_fitted_divider():
    import pytest
    from startup_screen import divider

    assert divider(True)[1] == pytest.approx(3.42)
    assert divider(False)[1] == pytest.approx(0.6 * (1 + 100 / 22))
    assert divider(True)[0] > 3.33 and divider(True)[2] < 3.51
