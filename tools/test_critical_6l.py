"""rea/critical.json must be the generated profile of this board, not a leftover of the ten-layer LPDDR4 design."""
import json
from pathlib import Path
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


def test_checklist_describes_this_board():
    """07.02 and 07.03 still asked for 307 laser holes and 0.25 mm in-pad vias."""
    items = {i["id"]: i for i in json.loads(make_critical.CHECKLIST.read_text())}
    text = json.dumps(list(items.values()), ensure_ascii=False)
    assert not re.search(r"L1–L2|\b(HDI|U60|FL1|LPDDR4|307|0\.25 via)\b|laser (?:hole|fill)|top-only", text)
    assert all(w in items["07.02"]["criteria"] for w in ("F.Cu to B.Cu", "no blind, buried or laser", "0.15 mm minimum ring"))
    assert all(w in items["07.03"]["criteria"] for w in ("POFV", "0.30 mm via copper", "JLC06101H-1080B", "process_checks.py"))


def test_no_other_section_is_dropped():
    assert set(CFG) == {
        "supply", "checklist_sha256", "controller_family", "ddr_rules", "groups", "usb", "evidence", "bodies", "startup",
        "filled_reference", "dc_drop", "clock_paths", "land_patterns", "pin_tables", "package_keepouts", "mlcc", "rf_path",
        "line_sections", "feedback", "protection", "local_routes", "clamps"}
    assert CFG["ddr_rules"] == "micron-tn4113-ddr3"
    assert all(row["source"].strip() for row in CFG["startup"]["relations"])
    assert {b["name"] for b in CFG["dc_drop"]["cases"][0]["budgets"]} >= {"USB host 500 mA", "HDMI 55 mA", "Radio VBAT"}


def test_the_radio_bounds_are_those_of_the_firmware():
    """rea/critical.json proves seven steps of the radio with these figures. A shorter wait in the firmware must fail here."""
    row = {r["id"]: r for r in CFG["startup"]["relations"]}
    root = Path(__file__).resolve().parents[1] / "firmware"
    script = [line.split("#")[0].split() for line in (root / "boot/boot.cmd").read_text().splitlines()]
    script = [w for w in script if w]
    assert script[:2] == [["gpio", "clear", "PG18"], ["gpio", "clear", "PG19"]] and script[2][0] == "sleep"
    for name in ("script-wl", "script-bt"):
        assert row[name]["min_ns"] == int(script[2][1]) * 10**9 - 10**8
    # U-Boot's default is 2 s. The built configuration is not in the repository, so it is read only where there is one
    source, built = root / "u-boot/configs/tau-zero_defconfig", root / "out/u-boot.config"
    assert "BOOTDELAY" not in source.read_text() and "MMC_PWRSEQ=y" not in source.read_text()
    if built.exists():
        assert "CONFIG_BOOTDELAY=2\n" in built.read_text() and "CONFIG_MMC_PWRSEQ=y" not in built.read_text()
    assert row["script-after-lpo-supply"]["min_ns"] == 1_900_000_000
    dts = (root / "u-boot/dts/sun50i-h616-tau-zero.dts").read_text()
    wait, = re.findall(r"post-power-on-delay-ms = <(\d+)>", dts)
    assert row["sdio-after-enable"]["min_ns"] == int(wait) * 10**6


def test_no_bound_is_claimed_where_only_a_board_can_tell():
    """These have no published bound. Whoever adds a dependency for one needs a source and a review.
    oscillator: made inside the SoC, and no source promises its 4 ms. radio-restart: the wait of boot.cmd covers only the start of the board.
    Later two Linux drivers switch WL and BT independently, so both can be low for under 10 ms."""
    from rea_hardware.gates import sequence
    rows = [sequence.Relation(**r) for r in CFG["startup"]["relations"]]
    pins = CFG["startup"]["pins"]
    events = {e: (pins[e.split("@")[0]], e.split("@")[1]) for r in rows for e in (r.before, r.after)}
    paths, contradiction = sequence._closure([r for r in rows if r.role == "dependency"], events)
    assert not contradiction
    open_ = {r.id for r in rows if r.role == "requirement" and not all(
        (a, b) in paths and paths[a, b].key >= bound.key for a, b, bound in sequence._edges(r, events))}
    assert open_ == {"oscillator", "radio-restart", "io-pll", "dram-stable", "reset-pll", "reset-io", "reset-sys", "reset-cpu", "reset-dram", "ramp-vbat", "ramp-io",
                     "ddr3-ramp", "ddr3-reset-low", "ddr3-cke-low", "ddr3-cke-active", "ddr3-clock", "ddr3-txpr"}
    assert CFG["clock_paths"]["WL_LPO"]["bounded_jitter_ppm"] is None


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


def test_split_clears_only_what_another_check_measured():
    """A lost feed pad used to be labelled a tool fault."""
    judge = object.__new__(Splitter)
    judge.cfg, judge.nets, judge.pads, judge.parked, judge.power = CFG, set(), set(), set(), {"In4.Cu"}
    judge.net_of, judge.groups, judge.rf = {}, {}, []
    judge.gaps, judge.max_gap = {("DDR_A0", "B.Cu"): .5, ("DDR_A1", "B.Cu"): .51}, .5
    feed = ("ANT1", "[RF] RF terminal inventory differs")
    assert judge(*feed)[0] == "cleared"
    judge.rf = [("UW1.2", "[RF] Feed does not reach its pads")]
    assert judge(*feed)[0] == "real"
    judge.nets = {"/Wi-Fi BT AP6212/RF_LINE"}
    assert judge(*feed)[0] == "unrouted"
    kinds = [judge(f"{net} on B.Cu over In4.Cu at [1, 2]", "[reference] 9 mm projected GND gap")[0] for net in ("DDR_A0", "DDR_A1", "DDR_A2")]
    assert kinds == ["cleared", "real", "real"]


def test_the_prototype_record_names_the_cases_of_the_gate():
    from rea_hardware.gates.critical import PROTOTYPE_CASES
    items = {i["id"] for i in _items(json.loads((make_critical.ROOT / "rea/checklist.json").read_text()))}
    record = json.loads((make_critical.ROOT / "rea/prototype.json").read_text())
    assert tuple(record["cases"]) == PROTOTYPE_CASES
    for name, case in record["cases"].items():
        assert case["evidence"] == f"rea/evidence/{name}.md" and case["show"] and set(case["checklist"]) <= items
        if case["accepted"]:        # who wrote it does not sign it
            assert record["inputs_sha256"] and case["sha256"] and _two_people(case["author"], case["reviewer"])


def _two_people(author, reviewer):
    """Full names of agents, 17 characters. A short one and its full form are one person."""
    return all(re.fullmatch(r"a[0-9a-f]{16}", who) for who in (author, reviewer)) and author != reviewer


def test_nobody_signs_his_own_evidence_under_a_short_name():
    me, other = "abc9d808021527477", "a65091782ca08a87b"
    assert _two_people(me, other)
    assert not any(_two_people(*pair) for pair in ((me, me), ("abc9", me), (me, "abc9"), (me, ""), ("", other)))


def _items(node):
    if isinstance(node, dict):
        yield from [node] if "id" in node else []
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            yield from _items(child)
