"""rea/critical.json must be the generated profile of this board, not a leftover of the ten-layer LPDDR4 design."""
import json
import re

from rescope import make_critical
from rescope.split_critical import Splitter

PCB = make_critical.ROOT / f"hardware/{make_critical.STEM}.kicad_pcb"
CFG = json.loads(make_critical.OUT.read_text())


def test_profile_is_current():
    new = make_critical.build(PCB)
    assert not [k for k in new.keys() | CFG.keys() if new.get(k) != CFG.get(k)]


def test_no_item_of_the_old_board_is_left():
    text = json.dumps(CFG)
    assert not re.search(r"\bU60\b|VDD18_LPDDR|DDR_DQS[23]|DDR_CKE1|DDR_CS1|In[5-8]\.Cu|lpddr4", text)
    assert "jlc_hdi" not in CFG and set(CFG["package_keepouts"]) == {"TF1"}


def test_no_other_section_is_dropped():
    assert set(CFG) == {
        "supply", "checklist_sha256", "controller_family", "ddr_rules", "groups", "usb", "evidence", "bodies", "startup",
        "filled_reference", "dc_drop", "clock_paths", "land_patterns", "pin_tables", "package_keepouts", "mlcc", "rf_path",
        "line_sections", "feedback", "protection", "local_routes", "clamps", "plane_paths"}
    assert CFG["ddr_rules"] == "micron-tn4113-ddr3"
    assert all(row["source"].strip() for row in CFG["startup"]["relations"])
    assert {b["name"] for b in CFG["dc_drop"]["cases"][0]["budgets"]} >= {"USB host 500 mA", "HDMI 55 mA", "Radio VBAT"}


def test_split_hides_nothing():
    """Unknown errors count as real. A named open net is the only way to "unrouted"."""
    judge = object.__new__(Splitter)
    judge.cfg, judge.nets, judge.pads, judge.parked, judge.power = CFG, set(), set(), set(), set()
    judge.net_of, judge.groups = {"U1.A1": "+1V8"}, {}
    assert judge("U1", "something new")[0] == "real"
    assert judge("x", "[dc] required voltage margin on +1V8")[0] == "real"
    judge.nets = {"+1V8"}
    assert judge("x", "[dc] required voltage margin on +1V8")[0] == "unrouted"
    assert judge("x", "+1V8 is about 40 ohm")[0] == "real"
