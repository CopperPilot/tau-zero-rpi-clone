"""A saved/refill match, a clean design and a reduction in open markers are different claims."""
from rescope.checkpoint import evaluate, summarize


def test_clean_rejects_open_markers_hidden_splits_and_stale_fills():
    ok = summarize(dict(violations=[], unconnected_items=[], schematic_parity=[]))
    assert evaluate(0, ok, ok, True, False)["kicad_clean"]
    for key in ("warnings", "errors", "opens", "parity"):
        defect = ok | {key: 1}
        assert not evaluate(0, defect, defect, True, False)["kicad_clean"]
        assert not evaluate(0, defect, ok, True, False)["consistent"]
    assert not evaluate(1, ok, ok, True, False)["kicad_clean"]
    assert not evaluate(0, ok, ok, True, True)["consistent"]
    assert not evaluate(0, ok, ok, False, False)["kicad_clean"]


def test_pin_reassignment_only_with_baseline(tmp_path):
    import pytest
    from rescope.checkpoint import measure

    with pytest.raises(ValueError, match="baseline"):
        measure(tmp_path, permutation={"D1.1": {"net": "DP", "to": "D1.4"}})
