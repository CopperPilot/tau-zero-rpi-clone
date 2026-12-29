"""The release gate must ask for measurements that board.critical takes on this board, and miss none that is dropped."""
import json

import pytest

from rea_hardware.gates import run_gates

import check_design
from check_hdmi_lands import audit


@pytest.fixture(scope="module")
def metrics():
    result, = run_gates(check_design.ROOT, only=["board.critical"], offline=True)["results"]
    assert not result["metrics"].get("could_not_run"), result["metrics"]["could_not_run"]
    return result["metrics"]


def test_every_required_measurement_is_taken(metrics):
    assert not check_design.missing(metrics)


def test_a_dropped_section_is_named(metrics):
    for name in check_design.MEASURED:
        assert check_design.missing({k: v for k, v in metrics.items() if k != name})[0] == name
    cut = json.loads(json.dumps(metrics))
    del cut["filled_reference"]["local_pours"], cut["decoupling"]["decoupling:main"]["verified_feeds"]
    assert check_design.missing(cut) == ["decoupling.verified_feeds", "filled_reference.local_pours"]


def test_every_audit_exists_and_the_ten_layer_ones_are_gone():
    names = [a[0] for a in check_design.AUDITS]
    assert all((check_design.ROOT / "tools" / n).is_file() for n in names)
    assert {"rescope/j1_case.py", "rescope/rail_case.py", "rescope/process_checks.py", "rescope/ddr_limits.py", "rescope/data_vias.py", "rescope/ball_vias.py", "rescope/limits.py", "rescope/make_critical.py", "rescope/same_net.py", "rescope/fb_clearance.py", "rescope/u8_capacitors.py", "rescope/bulk_place.py", "rescope/converter_caps.py", "rescope/dram_caps.py"} <= set(names)


def test_only_cleared_errors_are_passed_over():
    kinds = {"feed": "cleared", "short": "real", "gap": "unrouted", "review": "evidence"}

    def left(status, *names, **metrics):
        result = dict(status=status, metrics=metrics, findings=[dict(severity="error", where=n, message=n) for n in names])
        return [w for w, _ in check_design.uncleared(result, lambda where, _: (kinds[where], ""))]

    assert left("PASS") == left("FAIL", "feed") == []
    assert left("FAIL", *kinds) == ["short", "gap", "review"]
    assert left("FAIL") and left("ERROR", "feed") and left("WARN") and left("FAIL", "feed", could_not_run={"dc": "x"})


def test_hdmi_clamp_lands():
    pcb, = (check_design.ROOT / "hardware").glob("*.kicad_pcb")
    assert len(audit(pcb)) == 8
