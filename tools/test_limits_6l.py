"""Limits come from a sourced file, none is looser than on the ten-layer board, and the checks that hold them see planted faults."""
from dataclasses import replace
import json
import math
import re
import shutil

import pytest
from shapely import LineString

from rea_hardware import hispeed, pours, routing
from rea_hardware.gates import ddr

from rescope import ddr_limits, limits, make_critical, process_checks, set_rules

PCB = make_critical.ROOT / f"hardware/{make_critical.STEM}.kicad_pcb"
CFG = json.loads(make_critical.OUT.read_text())
OLD = json.loads(limits.BASELINE.read_text())


def failing(now, *gone):
    """What an edit breaks. The board itself has no open row."""
    return limits.failures(OLD, now, *gone)


def test_no_limit_is_looser_without_a_waiver():
    assert not limits.failures(OLD, limits.current())


def test_the_old_limit_of_the_5v_pins_is_in_the_baseline():
    assert OLD["supply.rail_floor_V"]["value"] == 4.75
    now = limits.current()
    for pin in ("DP40.2", "DP40.4"):
        assert OLD[f"load_floor.{pin}.min_V"]["value"] == now[f"load_floor.{pin}.min_V"]["value"] == 4.75
        assert now[f"dc_drop.5 V {pin}.available_mV"]["value"] <= OLD[f"dc_drop.5 V {pin}.available_mV"]["value"]
    # A rail is recorded at the value it has, so that it cannot grow back unseen.
    assert OLD["dc_drop.U8 start.available_mV"]["value"] == now["dc_drop.U8 start.available_mV"]["value"]


@pytest.mark.parametrize("name, value", [
    ("groups.DDR_CTRL.tolerance_mm", 50.), ("ddr.ck_pn", 2.), ("ddr.dqs_pn", 2.), ("ddr.space_other", 3.), ("ddr.ck_leads_dqs", 0.),
    ("dc_drop.DRAM UD1.B2.available_mV", 36.), ("dc_drop.VCC_DRAM U1.L9.available_mV", 36.), ("reference.max_gap_mm", 5.), ("supply.rail_floor_V", 3.),
    ("usb.USB1.min_coupling", .01), ("sections.tolerance", .4), ("mlcc.vbat.minimum_uF", .067), ("process.slot_ring_mm", .1), ("process.hole_track_mm", .2), ("process.hole_inner_copper_mm", .2), ("process.hole_hole_mm", .4), ("process.via_part_hole_mm", .1), ("process.pad_track_mm", .09), ("process.land_mm", .2), ("process.land_land_mm", .1), ("process.mask_track_mm", .05),
    ("bodies.C85923.CS13.minimum_gap_mm", .01), ("feedback.SD.limits_V", [1, 9]), ("startup.oscillator.min_ns", 0)])
def test_a_loosened_limit_is_seen(name, value):
    now = limits.current()
    now[name] = {**now[name], "value": value}
    assert failing(now) == [(name, OLD[name]["value"], value, "looser")]


HEAD = "| # | Limit | Old | New | Source | Measured | Risk |\n|---|---|---|---|---|---|---|\n"
ROW = "| 10 ACCEPTED | The floor (`supply.rail_floor_V`) | 4.75 | 4.4 | a source | 4.5 V | a risk |\n"
DOC = "# Title\nIntro.\n\n"


@pytest.mark.parametrize("name, text, waives", [
    ("accepted", DOC + HEAD + ROW, True),
    ("no ACCEPTED", DOC + HEAD + ROW.replace(" ACCEPTED", ""), False),
    ("accepted in lower case", DOC + HEAD + ROW.replace("ACCEPTED", "accepted"), False),
    ("REFUSED", DOC + HEAD + ROW.replace("ACCEPTED", "REFUSED"), False),
    ("NOT ACCEPTED", DOC + HEAD + ROW.replace("10 ACCEPTED", "10 NOT ACCEPTED"), False),
    ("ACCEPTED and open", DOC + HEAD + ROW.replace("ACCEPTED", "ACCEPTED, open"), False),
    ("two names", DOC + HEAD + ROW.replace("(`supply.rail_floor_V`)", "(`supply.rail_floor_V`, `ddr.ck_pn`)"), False),
    ("a second name after not", DOC + HEAD + ROW.replace("(`supply.rail_floor_V`)", "(`supply.rail_floor_V`) but not `ddr.ck_pn`"), False),
    ("value in backticks", DOC + HEAD + ROW.replace("| 4.4 |", "| at least `4.4` V |"), True),
    ("states a tighter value", DOC + HEAD + ROW.replace("| 4.4 |", "| 4.5 |"), False),
    ("states no value", DOC + HEAD + ROW.replace("| 4.4 |", "| lower |"), False),
    ("no source", DOC + HEAD + ROW.replace("a source", " "), False),
    ("too few cells", DOC + HEAD + "| 10 | `supply.rail_floor_V` |\n", False),
    ("draft number", DOC + HEAD + ROW.replace("| 10 ACCEPTED |", "| D2 |"), False),
    ("superscript number", DOC + HEAD + ROW.replace("| 10 ACCEPTED |", "| \u00b2 |"), False),
    ("name in another column", DOC + HEAD + ROW.replace("(`supply.rail_floor_V`)", "").replace("a source", "`supply.rail_floor_V`"), False),
    ("escaped pipe shifts the columns", DOC + HEAD + ROW.replace("The floor (`supply.rail_floor_V`)", "a \\| b").replace("4.75", "`supply.rail_floor_V`"), False),
    ("wildcard", DOC + HEAD + ROW.replace("supply.rail_floor_V", "supply.*"), False),
    ("rejected", DOC + HEAD + ROW.replace("The floor", "REJECTED. The floor"), False),
    ("rejected in the risk column", DOC + HEAD + ROW.replace("a risk", "Rejected 28 Dec"), False),
    ("after the table", DOC + HEAD + "\nText\n" + ROW, False),
    ("second table", DOC + HEAD + "\nProposals, NOT applied\n\n" + HEAD + ROW, False),
    ("drafts, heading 1", DOC + "# Drafts, NOT applied\n" + HEAD + ROW, False),
    ("drafts, heading 2", DOC + HEAD + "\n## Drafts, NOT applied\n" + HEAD + ROW, False),
    ("drafts, heading 3", DOC + "### Drafts, NOT applied\n" + HEAD + ROW, False),
    ("drafts, indented heading", DOC + " ## Drafts, NOT applied\n" + HEAD + ROW, False),
    ("drafts, underlined heading", DOC + "Drafts, NOT applied\n---\n" + HEAD + ROW, False),
    ("comment", DOC + HEAD + "<!--\n" + ROW + "-->\n", False),
    ("whole table in a comment", DOC + "<!--\n" + HEAD + ROW + "-->\n", False),
    ("open comment", DOC + "<!--\n" + HEAD + ROW, False),
    ("code", DOC + "```\n" + HEAD + ROW + "```\n", False)])
def test_only_an_accepted_row_waives_and_only_its_own_value(name, text, waives, tmp_path, monkeypatch):
    now = limits.current()
    now["supply.rail_floor_V"] = {**now["supply.rail_floor_V"], "value": 4.4}
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/WAIVERS.md").write_text(text)
    monkeypatch.setattr(limits, "ROOT", tmp_path)
    assert ("supply.rail_floor_V" not in {r[0] for r in limits.failures(OLD, now)}) == waives


@pytest.mark.parametrize("name, stated, value", [
    ("supply.rail_floor_V", "`[10]`", None), ("supply.rail_floor_V", "10-20", None), ("supply.rail_floor_V", "`10-20`", None), ("supply.rail_floor_V", "`[4.4`", None),
    ("supply.rail_floor_V", "`[4.4, ]`", None), ("supply.rail_floor_V", ".5", None), ("supply.rail_floor_V", "-", None), ("supply.rail_floor_V", "4.4 to 4.5", None),
    ("supply.rail_floor_V", "`4.4` or `4.5`", None), ("supply.rail_floor_V", "9" * 400, None), ("h616.single_gap_widths", "`[1, 2]`", None), ("supply.rail_floor_V", "4.4", 4.4),
    ("INSIDE", "`[1, 2]`", [1, 2]), ("INSIDE", "`[1]`", None), ("INSIDE", "1", None), ("INSIDE", "`[NaN, NaN]`", None), ("INSIDE", '`["1", "2"]`', None)])
def test_a_value_that_is_none_waives_nothing_and_says_so(name, stated, value, tmp_path, monkeypatch, capsys):
    name = next(k for k, v in OLD.items() if v["sense"] == "inside") if name == "INSIDE" else name
    now = limits.current()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/WAIVERS.md").write_text(DOC + HEAD + ROW.replace("supply.rail_floor_V", name).replace("| 4.4 |", f"| {stated} |"))
    monkeypatch.setattr(limits, "ROOT", tmp_path)
    assert limits.waived() == ({} if value is None else {name: value})
    said = capsys.readouterr().err
    assert (f"row 10 waives nothing: {name}" in said) is (value is None) and bool(said) is (value is None)
    limits.failures(OLD, now)      # does not crash


@pytest.mark.parametrize("name", [k for k, v in OLD.items() if "/" in k and type(v["value"]) is float][:2] + ["clamps./No such sheet/X", "tools/rescope/usb.py.max"])
def test_a_limit_with_a_slash_in_its_name_is_read_like_any_other(name, tmp_path, capsys):
    (tmp_path / "docs").mkdir()
    for stated, value in (("4.4", {name: 4.4}), ("10-20", {})):
        (tmp_path / "docs/WAIVERS.md").write_text(DOC + HEAD + ROW.replace("supply.rail_floor_V", name).replace("| 4.4 |", f"| {stated} |"))
        assert limits.waived(tmp_path) == value
        assert (f"row 10 waives nothing: {name}" in capsys.readouterr().err) is (not value)


def test_a_limit_written_in_a_test_is_passed_over_silently(tmp_path, capsys):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/WAIVERS.md").write_text(DOC + HEAD + ROW.replace("supply.rail_floor_V", "tools/test_usb_6l.py"))
    assert not limits.waived(tmp_path) and not capsys.readouterr().err


def test_every_row_of_the_real_file_is_understood(capsys):
    assert limits.waived() and not capsys.readouterr().err


def test_no_name_is_waived_by_accident_in_the_real_file():
    rows = [line for line in (limits.ROOT / "docs/WAIVERS.md").read_text().split("\n\n")[1].splitlines()[2:] if line.startswith("|")]
    accepted = [r for r in rows if r.split("|")[1].strip().endswith("ACCEPTED")]
    assert len(accepted) >= 3 and all(r.split("|")[1].strip().split()[0].isdigit() for r in accepted)


def test_the_waivers_of_this_board():
    assert limits.waived() == {"groups.DDR_CA.tolerance_mm": 10., "ddr.supply_ref_ok": 1.0, "supply.rail_floor_V": 4.634} | {
        f"protection.{ref}.max_track_mm": 1.4 for ref in ("U4", "U5", "U9")} | {
        f"local_routes.{k}.max_mm": v for k, v in {"U8.4-R50.2": 1.65, "U4.C2-R45.1": 1.4, "U5.C2-RH12.1": 1.4, "U9.C2-R54.1": 1.4, "U4.C1-CU4.2": 1.55,
                                                   "U9.C1-C50.2": 1.55, "U5.C1-RH12.2": 1.95, "U8.10-C45.1": 2.0, "U8.6-C46.1": 2.0}.items()} | {
        # in force since 1 Jan 2027 with the figures of h15f. Row 30, ddr.return_via_mm, is not: the owner accepted the risk on 1 Jan, and the limit stays
        "h616.single_gap_widths": 1.025, "h616.command_gap_widths": 1.016, "h616.pair_gap_widths": 2.0, "route_quality.DDR_CA.detour": 3.74,
        "groups.DDR_BYTE0.tolerance_mm": 3.0, "groups.DDR_BYTE1.tolerance_mm": 3.0, "ddr.data_via_diff": 2.0, "ddr.ca_via_diff": 2.0,
        "route_quality.DDR_CA.main_layer": 65.9, "critical.ddr_plane_hole_mm": 2.28, "sd_card.clock_layer_changes": 3.0,
        "decoupling.CS19.ball_way_mm": 1.5, "decoupling.CS13.supply_via_mm": 1.3, "decoupling.C54.ball_mm": 4.1,
        "vref.GND.gap_widths": .656, "vref.+1V35_VCC_DRAM.gap_widths": 1.012, "vref.signal_copper.gap_mm": .14, "vref.signal_pad.gap_mm": .103,
        "vref.plane.gap_mm": .254, "vref.land.gap_mm": .2, "usb.USB3.longest_gap_mm": .35, "rf.CS8.track_mm": 2.7, "reference.HTXC.uncovered_mm": 1.5}


def profile_with(edit):
    changed = json.loads(json.dumps(CFG))
    edit(changed)
    assert changed != CFG
    return [(r[0], r[3]) for r in failing(limits.current(changed))]


@pytest.mark.parametrize("edit, gone", [
    (lambda d: d["usb"].pop(2), "usb.USB2."), (lambda d: d["evidence"].remove("usb1-eye"), "evidence.usb1-eye"),
    (lambda d: d["supply"]["cases"].pop(1), "supply.3 W at 150 mOhm."), (lambda d: d["mlcc"]["requirements"].pop("CU4"), "mlcc.CU4."),
    (lambda d: d["dc_drop"]["cases"][0]["budgets"].remove(next(b for b in d["dc_drop"]["cases"][0]["budgets"] if b["name"] == "CPU U1.H8")), "dc_drop.CPU U1.H8."), (lambda d: d["startup"]["relations"].pop(3), "startup."),
    (lambda d: d["groups"].pop(2), "groups.DDR_DQS1.")])
def test_a_removed_limit_fails(edit, gone):
    found = profile_with(edit)
    assert found and all(kind == "gone" and name.startswith(gone) for name, kind in found)


def test_one_loosened_row_among_equals_is_seen():
    """Rows with the same name used to overwrite each other, so only the last ball or part counted."""
    def ball(d):
        next(b for b in d["dc_drop"]["cases"][0]["budgets"] if b["name"] == "CPU U1.H8")["available_mV"] = 60.
    assert profile_with(ball) == [("dc_drop.CPU U1.H8.available_mV", "looser")]
    assert profile_with(lambda d: d["bodies"]["C12"].update(minimum_gap_mm=.05)) == [("bodies.C85923.C12.minimum_gap_mm", "looser")]
    assert profile_with(lambda d: d["groups"][3]["nets"].remove("DDR_A7")) == [("groups.DDR_CA.DDR_A7", "gone")]
    with pytest.raises(ValueError, match="twice"):
        profile_with(lambda d: d["usb"].append(d["usb"][0]))


@pytest.mark.parametrize("edit, row", [
    (lambda d: d["supply"].update(limit_A=9), ("supply.limit_A", "looser")),
    (lambda d: d["supply"].update(source_V=6), ("supply.source_V", "looser")),
    (lambda d: d["land_patterns"].pop("Epson TG-3541CE"), ("lands.Epson TG-3541CE", "gone")),
    (lambda d: d["land_patterns"]["Yageo RC0201"]["lands"]["1"].update(size=[.2, .2]), ("lands.Yageo RC0201", "looser")),
    (lambda d: d["land_patterns"]["Yageo RC0201"].update(tolerance_mm=.025), ("lands.Yageo RC0201", "looser")),
    (lambda d: d["land_patterns"]["Yageo RC0201"]["parts"].pop("RE2"), ("land_part.RE2", "gone")),
    (lambda d: d["local_routes"]["U4.C2-R45.1"].update(max_mm=11.), ("local_routes.U4.C2-R45.1.max_mm", "looser")),
    (lambda d: d["local_routes"].pop("U4.C2-R45.1"), ("local_routes.U4.C2-R45.1.max_mm", "gone")),
    (lambda d: d["clamps"].update(max_contact_mm=50.), ("clamps.max_contact_mm", "looser")),
    (lambda d: d["clamps"].update(max_return_mm=10.), ("clamps.max_return_mm", "looser")),
    (lambda d: d["clamps"]["branches"].popitem(), ("clamps./Dual USB-C Power and Data, Status LEDs/TYPEC2_CC2", "gone")),
    (lambda d: d.update(clamps={}), ("clamps.max_contact_mm", "gone")),
    (lambda d: d["protection"]["switches"]["U6"].update(gain_A=33.), ("protection_model.U6", "looser")),
    (lambda d: d["package_keepouts"].pop("TF1"), ("package_keepouts.TF1", "gone")),
    (lambda d: d["bodies"]["C12"].update(size_mm=[.1, .1]), ("body.C12", "looser")),
    (lambda d: d["dc_drop"]["cases"][0]["currents_A"]["+5V1"].update({"U4.B1": .1}), ("dc_load.+5V1", "looser")),
    (lambda d: d["dc_drop"]["cases"][0]["currents_A"]["+5V"].update({"U8.10": .1}), ("dc_load.+5V", "looser")),
    (lambda d: d["protection"]["paths"]["USB host 500 mA"].update(max_V=9.), ("protection.USB host 500 mA.max_V", "looser")),
    (lambda d: d["dc_drop"]["rails"]["GND"].update(pitch_mm=1.), ("dc_pitch.GND", "looser")),
    (lambda d: d["dc_drop"]["rails"]["+5V"].update(pitch_mm=.151), ("dc_pitch.+5V", "looser")),
    (lambda d: d["dc_drop"]["rails"]["GND"]["equipotential"].append(["U1.A1", "UD1.A9"]), ("dc_drop.equipotential", "looser")),
    (lambda d: d["dc_drop"]["rails"]["GND"]["equipotential"][0].append("U1.A1"), ("dc_drop.equipotential", "looser")),
    (lambda d: d["dc_drop"]["rails"]["+3V3"].update(equipotential=[["L2.2", "UW1.9"]]), ("dc_drop.equipotential", "looser")),
    (lambda d: d["dc_drop"]["rails"].update({"+5V9": {"pitch_mm": .15, "equipotential": [["X1.1", "X2.1"]]}}), ("dc_drop.equipotential", "looser")),
    (lambda d: d["dc_drop"]["rails"].pop("+3V3"), ("dc_pitch.+3V3", "gone")),
    (lambda d: d["dc_drop"]["rails"].update({"+5V9": {"pitch_mm": .5, "equipotential": []}}), ("dc_pitch.+5V9", "looser")),
    (lambda d: d["mlcc"]["parts"]["C315248"].update(rated_V=63), ("mlcc_part.C315248", "looser")),
    (lambda d: d["clock_paths"]["WL_LPO"]["error_ppm"].update(stability=0), ("clock.model", "looser")),
    (lambda d: d["protection"]["paths"]["USB host 500 mA"]["loads_A"].update({"TYPEC2.A4B9": .1}), ("protection.USB host 500 mA.load_A", "looser")),
    (lambda d: d["feedback"]["U3"].update(max_delta_K=6), ("feedback_model.U3", "looser")),
    (lambda d: d["pin_tables"].popitem(), None)])
def test_every_section_of_the_profile_is_watched(edit, row):
    found = profile_with(edit)
    assert found if row is None else row in found, found


def test_a_new_ball_or_part_is_held_to_its_family():
    now = limits.current()
    now["bodies.C85923.C999.minimum_gap_mm"] = dict(value=.05, sense="min")
    now["dc_drop.CPU U1.Z9.available_mV"] = dict(value=60., sense="max")
    assert {(r[0], r[3]) for r in failing(now)} == {
        ("bodies.C85923.C999.minimum_gap_mm", "looser"), ("dc_drop.CPU U1.Z9.available_mV", "looser")}


@pytest.mark.parametrize("edit,name,kind", [
    (lambda d: d["paths"]["DP40_15_16"].update(min_width_mm=.29), "DP40_15_16.min_width_mm", "looser"),
    (lambda d: d["paths"]["DP40_15_16"].update(net="GND"), "DP40_15_16.net", "looser"),
    (lambda d: d["paths"]["DP40_15_16"].update(start="DP40.1"), "DP40_15_16.start", "looser"),
    (lambda d: d["paths"]["DP40_15_16"]["ends"].pop("DP40.17"), "DP40_15_16.DP40.17", "gone"),
    (lambda d: d["paths"].pop("CS13_1V8"), "CS13_1V8.min_width_mm", "gone"),
    (lambda d: d["paths"]["CS13_1V8"].update(max_length_mm=3.6), "CS13_1V8.max_length_mm", "looser"),
    (lambda d: d["paths"]["CS13_1V8"].pop("max_length_mm"), "CS13_1V8.max_length_mm", "gone"),
    (lambda d: d["header"].update(load_A=.1), "header.load_A", "looser"),
    (lambda d: d["header"].update(min_V=3.0), "header.min_V", "looser")])
def test_the_supply_paths_keep_their_limits(edit, name, kind, monkeypatch):
    cfg = limits.supply_crossing.profile()
    edit(cfg)
    monkeypatch.setattr(limits.supply_crossing, "profile", lambda: cfg)
    assert (f"plane_paths.{name}", kind) in {(r[0], r[3]) for r in failing(limits.current())}


def test_a_finer_mesh_of_the_dc_model_is_fine():
    """The pitch sets how well the DC model sees a neck. The ten-layer board had the same pitch on every rail that both boards have."""
    assert not profile_with(lambda d: [r.update(pitch_mm=.1) for r in d["dc_drop"]["rails"].values()])
    assert not profile_with(lambda d: d["dc_drop"]["rails"].update({"+5V9": {"pitch_mm": .15, "equipotential": []}}))


def test_the_order_of_the_tied_contacts_does_not_matter():
    assert not profile_with(lambda d: [(r["equipotential"].reverse(), [g.reverse() for g in r["equipotential"]]) for r in d["dc_drop"]["rails"].values()])


def test_removal_list_names_only_what_is_gone():
    names = limits.removed()
    assert len(names) >= 30 and not names & limits.current().keys() and names <= OLD.keys()
    # An entry for a limit that is still there would let it go later without a word.
    assert ("usb.USB0.skew_ps", OLD["usb.USB0.skew_ps"]["value"], OLD["usb.USB0.skew_ps"]["value"], "listed as removed") in \
        limits.failures(OLD, limits.current(), names | {"usb.USB0.skew_ps"})


@pytest.fixture(scope="module")
def board():
    return ddr.load(PCB)


def errors(result, text):
    return {f.where for f in result.findings if f.severity == "error" and text in f.message}


def test_pair_skew_keeps_the_old_limits(board, monkeypatch):
    """1 ps on CK and 1.8 ps on DQS0 pass the pipeline's 2 ps and must fail here."""
    rules = ddr_limits.rules()[0]
    assert (rules["ck_pn"], rules["dqs_pn"], rules["dq_dqs"], rules["ca_ck"]) == (.75, 1.5, 22., 44.)
    assert not errors(ddr_limits.screen(board), "P/N skew")
    real, shift = ddr.measure, {"DDR_CK": 1., "DDR_DQS0": 1.8}

    def measure(b, net):
        found = real(b, net)
        if net.endswith("_N") and net[:-2] in shift:
            found = replace(found, ps=real(b, net[:-1] + "P").ps + shift[net[:-2]])
        return found

    monkeypatch.setattr(ddr, "measure", measure)
    assert len(errors(ddr_limits.screen(board), "P/N skew")) == 2


def test_spacing_to_other_groups_keeps_five_widths(board):
    """A foreign track at 4 w beside all of one address net passes 3 w and must fail here."""
    extra = []
    for s in board.segs:
        if s.net == "DDR_A1" and s.length > 0:
            nx, ny = (-(s.b[1] - s.a[1]) / s.length * 4 * s.width, (s.b[0] - s.a[0]) / s.length * 4 * s.width)
            extra.append(replace(s, net="PLANTED", a=(s.a[0] + nx, s.a[1] + ny), b=(s.b[0] + nx, s.b[1] + ny)))
    assert sum(s.length for s in extra) > 12.7
    text = "of track closer than"
    new = errors(ddr_limits.screen(replace(board, segs=board.segs + extra)), text) - errors(ddr_limits.screen(board), text)
    assert "DDR_A1" in new  # a neighbour of the planted track may be hit too


@pytest.mark.parametrize("edit", [
    lambda d: d["filled_reference"].update(max_gap_mm=5), lambda d: d["line_sections"].update(tolerance=.4),
    lambda d: d["usb"][0].update(min_coupling=.01), lambda d: d["supply"].update(bus_floor_V=3.), lambda d: d["evidence"].pop(),
    lambda d: d["bodies"]["CS13"].update(minimum_gap_mm=.01), lambda d: d["mlcc"]["requirements"]["CC7"].update(minimum_uF=.1),
    lambda d: d["feedback"]["U3"]["loads"]["SD"].update(limits_V=[1, 9]), lambda d: d["land_patterns"]["Yageo RC0201"].update(basis="x")])
def test_an_edited_profile_is_stale(edit, fresh):
    changed = json.loads(json.dumps(CFG))
    edit(changed)
    assert changed != CFG and fresh != changed


@pytest.fixture(scope="module")
def fresh():
    """The profile does not depend on the file it replaces."""
    patch = pytest.MonkeyPatch()
    patch.setattr(make_critical, "OUT", make_critical.ROOT / "rea/absent.json")
    try:
        return make_critical.build(PCB)
    finally:
        patch.undo()


def test_every_limit_has_a_reference(tmp_path, monkeypatch):
    raw = json.loads(make_critical.LIMITS.read_text())
    raw["supply"]["reference"] = " "
    monkeypatch.setattr(make_critical, "LIMITS", tmp_path / "limits.json")
    make_critical.LIMITS.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="without a reference.*supply"):
        make_critical.limits()


@pytest.mark.parametrize("pin", ["U1.F5", "U1.H8", "UD1.R9", "U1.H18", "UW1.33"])
def test_a_supply_ball_off_its_rail_stops_the_build(pin, monkeypatch):
    class Lost(make_critical.Design):
        def __init__(self, sch):
            super().__init__(sch)
            self.net[pin] = "unconnected-(planted)"

    monkeypatch.setattr(make_critical, "Design", Lost)
    with pytest.raises(ValueError, match=rf"missing \['{pin}'\]"):
        make_critical.build(PCB)


def test_only_the_approval_step_accepts_a_changed_checklist(tmp_path, monkeypatch, capsys):
    approved = json.loads(make_critical.APPROVAL.read_text())["sha256"]
    assert make_critical.checklist_hash() == approved == CFG["checklist_sha256"] and not capsys.readouterr().err
    text = make_critical.CHECKLIST.read_text()
    for name in ("CHECKLIST", "APPROVAL"):
        monkeypatch.setattr(make_critical, name, tmp_path / name)
    make_critical.APPROVAL.write_text(json.dumps(dict(sha256=approved)))
    make_critical.CHECKLIST.write_text(text.replace("Freeze one candidate", "Skip this"))
    assert make_critical.checklist_hash() == approved and "Review it" in capsys.readouterr().err
    with pytest.raises(ValueError):
        make_critical.approve(" ")
    make_critical.approve("test")
    assert make_critical.checklist_hash() != approved and not capsys.readouterr().err


@pytest.fixture(scope="module")
def copper():
    return routing.load(PCB)


@pytest.fixture(scope="module")
def fills():
    return routing.filled_zones(PCB)


@pytest.fixture(scope="module")
def process(fills):
    margins = process_checks.mask_margins(PCB)
    return lambda board, fills=fills, margins=margins: process_checks.check(board, process_checks.limits(), fills, margins)


def test_slot_ring_of_hdmi_tab(copper, process):
    """HDMI1.20 cut to a 0.09 mm ring."""
    assert not errors(process(copper), "slot ring")
    cut = [replace(p, w=(p.drill if p.slot_axis == "y" else p.slot_length) + .18, h=(p.slot_length if p.slot_axis == "y" else p.drill) + .18)
           if (p.ref, p.num) == ("HDMI1", "20") else p for p in copper.pads]
    assert errors(process(replace(copper, pads=cut)), "slot ring") == {"HDMI1.20"}


def test_drill_edge_and_ball_gap(copper, process):
    """A via on the edge of C40.1 and a track 0.05 mm from ball U1.H8."""
    before = process(copper).metrics
    pad, = [p for p in copper.pads if (p.ref, p.num) == ("C40", "1")]
    ball, = [p for p in copper.pads if (p.ref, p.num) == ("U1", "H8")]
    via = replace(copper.vias[0], x=pad.x + (pad.w / 2 if pad.rot % 180 == 0 else pad.h / 2), y=pad.y, net=pad.net, uuid="planted")
    face = "F.Cu" if ball.on("F.Cu") else "B.Cu"
    y = ball.y + ball.w / 2 + .05 + .045
    track = replace(copper.tracks[0], a=(ball.x - .05, y), b=(ball.x + .05, y), w=.09, layer=face, net="PLANTED")
    found = process(replace(copper, vias=[*copper.vias, via], tracks=[*copper.tracks, track])).metrics
    new = [r["pad"] for r in found["drill_edge_crossings"] if r["via"] == "planted"]
    assert "C40.1" in new
    assert set(found["bga_trace_gap_mm"]) - set(before["bga_trace_gap_mm"]) == {"U1.H8"}
    assert math.isclose(found["bga_trace_gap_mm"]["U1.H8"], .05, abs_tol=1e-6)


INNER = ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu")
HOLES = [("DP40", "23"), ("HDMI1", "20"), ("TYPEC1", "4")]      # a round hole and two slots


def beside(copper, name, mm):
    """(pad, the two ends of a short piece whose middle line is `mm` from the long wall of its hole)"""
    pad, = [p for p in copper.pads if (p.ref, p.num) == name]
    (x0, y0), (x1, y1) = pad.slot_centerline() if pad.slot_length else ((pad.x - .1, pad.y), (pad.x + .1, pad.y))
    u, off = ((x1 - x0) / math.dist((x0, y0), (x1, y1)), (y1 - y0) / math.dist((x0, y0), (x1, y1))), pad.drill / 2 + mm
    return pad, [(pad.x - u[1] * off + s * .02 * u[0], pad.y + u[0] * off + s * .02 * u[1]) for s in (-1, 1)]


def seen(result, pad, layer, net):
    return [r[0] for r in result.metrics["part_hole_to_copper_mm"] if r[1:] == (f"{pad.ref}.{pad.num}", net, layer)]


@pytest.mark.parametrize("layer", ["F.Cu", *INNER, "B.Cu"])
@pytest.mark.parametrize("name", HOLES)
def test_a_track_near_the_hole_of_a_part_fails_on_every_layer(copper, process, name, layer):
    """31 Dec: I2C2_SDA on In3, 0.220 mm from the hole of DP40.23. KiCad asked for 0.20 only. JLCPCB: 0.28 mm to a track, 0.3 to copper of an inner layer."""
    least = .3 if layer in INNER else .28
    def planted(mm, own=False):
        pad, (a, b) = beside(copper, name, mm + .05)
        net = pad.net if own else "PLANTED"
        return seen(process(replace(copper, tracks=[*copper.tracks, replace(copper.tracks[0], a=a, b=b, w=.1, layer=layer, net=net)])), pad, layer, net)
    assert planted(least - .01) == [round(least - .01, 4)] and not planted(least + .001) and not planted(.1, own=True)


@pytest.mark.parametrize("name", HOLES)
def test_a_fill_and_a_via_near_the_hole_of_a_part_fail_on_the_inner_layers(copper, process, fills, name):
    """31 Dec: every inner plane came to 0.2005 mm of the holes of DP40."""
    for layer in ("F.Cu", *INNER, "B.Cu"):
        for mm in (.29, .301):
            pad, (a, b) = beside(copper, name, mm + .05)
            found = process(copper, fills=[*fills, (layer, "PLANTED", LineString([a, b]).buffer(.05), "")])
            assert bool(seen(found, pad, layer, "PLANTED")) is (layer in INNER and mm < .3), (layer, mm)
    pad, (a, _) = beside(copper, name, .29 + .15)
    via = replace(copper.vias[0], x=a[0], y=a[1], size=.3, net="PLANTED", uuid="planted")
    found = process(replace(copper, vias=[*copper.vias, via]))
    assert all(seen(found, pad, layer, "PLANTED") for layer in INNER) and found.status == "FAIL"


def test_a_board_without_part_holes_or_fills_is_not_passed(copper, process):
    assert errors(process(replace(copper, pads=[p if p.kind != "thru_hole" else replace(p, drill=0., slot_length=0.) for p in copper.pads])), "part hole")
    assert errors(process(copper, fills=[]), "fill")


def test_round_part_holes_have_the_ring_of_a_slot(copper, process):
    cut = [replace(p, w=p.drill + .28, h=p.drill + .28) if (p.ref, p.num) == ("DP40", "5") else p for p in copper.pads]
    assert errors(process(replace(copper, pads=cut)), "part ring") == {"DP40.5"}
    result = process(copper)
    assert not any("part ring" in f.message for f in result.findings) and result.metrics["least_mm"]["ring of a round part hole"][0][0] >= .2


def test_two_part_holes_need_their_web(copper, process):
    """JLCPCB: 0.45 mm. Moved away from the other pins, because DP40 has a pin every 2.54 mm."""
    place = {"5": 300., "7": 300. + next(p.drill for p in copper.pads if (p.ref, p.num) == ("DP40", "5"))}
    def at(mm, kind="thru_hole"):
        pads = [replace(p, x=place[p.num] + (mm if p.num == "7" else 0.), y=300., kind=kind) if p.ref == "DP40" and p.num in place else p for p in copper.pads]
        return errors(process(replace(copper, pads=pads)), "between the holes")
    assert at(.44) == at(.44, "np_thru_hole") == {"DP40.5, DP40.7"} and not at(.451)


@pytest.mark.parametrize("kind", ["thru_hole", "np_thru_hole"])
@pytest.mark.parametrize("name", HOLES)
def test_a_via_bore_near_the_hole_of_a_part_fails_on_its_own_net_too(copper, process, name, kind):
    """1 Jan: a GND via 0.016 mm from the slot HDMI1.20, also GND. No check saw it."""
    def at(mm):
        pad, (a, b) = beside(copper, name, mm + .075)
        via = replace(copper.vias[0], x=(a[0] + b[0]) / 2, y=(a[1] + b[1]) / 2, size=.3, drill=.15, net=pad.net, uuid="planted")
        pads = [replace(p, kind=kind) if p is pad else p for p in copper.pads]
        return errors(process(replace(copper, pads=pads, vias=[via])), "bore of a via")
    assert [where.split(",")[0] for where in at(.19)] == [".".join(name)] and not at(.201)


def test_every_via_bore_of_the_board_keeps_off_the_holes_of_parts(copper, process):
    assert not errors(process(copper), "bore of a via")


def test_two_lands_of_different_nets_need_their_gap(copper, process):
    """JLCPCB: 0.15 mm between SMD lands of different nets. ED20 has exactly that."""
    one, two = [p for p in copper.pads if p.ref == "ED20" and p.num in ("1", "2")]
    apart = math.dist((one.x, one.y), (two.x, two.y))
    def at(nearer, **other):
        moved = replace(two, x=two.x - nearer * (two.x - one.x) / apart, y=two.y - nearer * (two.y - one.y) / apart, **other)
        return errors(process(replace(copper, pads=[moved if p is two else p for p in copper.pads])), "between the lands")
    assert at(.01) == {"ED20.1, ED20.2"} and not at(0.) and not at(.01, net=one.net)


def track_beside(copper, pad, mm, layer, net):
    """A short track `mm` above the upper edge of a land"""
    y = pad.y + (pad.w if pad.rot % 180 else pad.h) / 2 + mm + .05
    return replace(copper.tracks[0], a=(pad.x - .01, y), b=(pad.x + .01, y), w=.1, layer=layer, net=net)


@pytest.mark.parametrize("name, layer", [(("DP40", "11"), layer) for layer in ("F.Cu", *INNER, "B.Cu")] + [(("C40", "1"), None)])
def test_a_track_near_the_land_of_another_net_fails(copper, process, name, layer):
    """1 Jan: 73 places between 0.0900 and 0.0993 mm on h15f, none of them at a ball. JLCPCB: 0.1 mm, 0.09 only "locally for BGA pads"."""
    pad, = [p for p in copper.pads if (p.ref, p.num) == name]
    layer = layer or ("F.Cu" if pad.on("F.Cu") else "B.Cu")
    def at(mm, net="PLANTED"):
        return errors(process(replace(copper, tracks=[track_beside(copper, pad, mm, layer, net)])), f"between a land and a track on {layer}")
    assert at(.095) == {".".join(name) + ", PLANTED"} and not at(.101) and not at(.095, pad.net)


def test_a_ball_land_may_have_its_track_at_the_drc_gap(copper, process):
    """U4, U5 and U9. U1 and UD1 have their own row, 0.1 mm."""
    ball = next(p for p in copper.pads if p.ref == "U4")
    near = track_beside(copper, ball, .095, "F.Cu" if ball.on("F.Cu") else "B.Cu", "PLANTED")
    assert not errors(process(replace(copper, tracks=[near])), "between a land and a track")


def test_every_track_of_the_board_keeps_off_the_lands_of_other_nets(copper, process):
    assert not errors(process(copper), "between a land and a track")


def test_a_fill_or_a_via_land_near_a_mask_opening_fails(copper, process, fills):
    """1 Jan: ED3.2, 0.0638 mm to a fill. The page says "neighboring traces" only, so this is our stricter reading."""
    pad, = [p for p in copper.pads if (p.ref, p.num) == ("C40", "1")]
    layer = "F.Cu" if pad.on("F.Cu") else "B.Cu"
    top = pad.y + (pad.w if pad.rot % 180 else pad.h) / 2
    def planted(mm):
        via = replace(copper.vias[0], x=pad.x, y=top + mm + .15, size=.3, drill=.15, net="PLANTED", uuid="planted")
        shape = LineString([(pad.x - .01, top + mm + .05), (pad.x + .01, top + mm + .05)]).buffer(.05)
        return ["C40.1, PLANTED" in errors(r, "mask opening to a fill or via") for r in
                (process(replace(copper, vias=[via])), process(copper, fills=[*fills, (layer, "PLANTED", shape, "")]))]
    assert planted(.08) == [True, True] and planted(.095) == [False, False]


def test_every_mask_opening_of_the_board_keeps_off_the_fills_and_vias(copper, process):
    assert not errors(process(copper), "mask opening to a fill or via")


def test_a_wider_mask_opening_counts_against_the_neighbouring_track(copper, process):
    """JLCPCB: 0.09 mm from an opening in the mask to a track of another net."""
    margins = process_checks.mask_margins(PCB)
    assert len(margins) == len(copper.pads) and max(m for p, m in zip(copper.pads, margins) if p.ref == "U7") == .02
    pad, = [p for p in copper.pads if (p.ref, p.num) == ("C40", "1")]
    at = pad.y + (pad.w if pad.rot % 180 else pad.h) / 2 + .05 + .1      # a track 0.1 mm from the land: more than 0.09, less with an opening 0.02 mm wider
    near = replace(copper, tracks=[*copper.tracks, replace(copper.tracks[0], a=(pad.x - .05, at), b=(pad.x + .05, at), w=.1, layer="F.Cu" if pad.on("F.Cu") else "B.Cu", net="PLANTED")])
    def found(margin):
        return "C40.1, PLANTED" in errors(process(near, margins=[margin if p is pad else m for p, m in zip(copper.pads, margins)]), "mask opening")
    assert not found(0.) and found(.02)


def test_kicad_has_the_same_limits_for_part_holes():
    text, cfg = (make_critical.ROOT / "hardware/tau-zero-rpi-clone.kicad_dru").read_text(), process_checks.limits()
    for name, layer, other, limit in (("part_hole_to_outer_track", "outer", "B.Type == 'Track'", "hole_track_mm"), ("part_hole_to_inner_copper", "inner", "B.Type != 'Via'", "hole_inner_copper_mm")):
        rule = re.search(rf'\(rule "{name}"\n  \(layer {layer}\)\n  \(condition "([^"]+)"\)\n  \(constraint hole_clearance \(min ([\d.]+)mm\)\)\)', text)
        assert rule[1] == f"A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && {other}" and float(rule[2]) == cfg[limit]
    assert set_rules.DRU_TEXT.count("part_hole_to_") == 2


def test_process_of_this_board(copper, process):
    result = process(copper)
    assert result.status in ("PASS", "WARN"), result.findings


def rect(layer, x0, y0, x1, y1):
    points = " ".join(f"(xy {x:.4f} {y:.4f})" for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    return (f'(zone (net 0) (net_name "") (layers "{layer}") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.1) '
            '(keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed) (footprints allowed)) '
            f'(fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {points})))')


@pytest.fixture(scope="module")
def supply_track(board):
    """The longest DDR track that has only a +1V35 plane next to it and no plane error, with the layer of that plane. Reset is
    static and not judged. The planes differ between the layouts, so nothing here names a layer."""
    copper = pours.load(PCB)
    faults = {f.where for f in ddr_limits.screen(board).findings if f.severity == "error" and ("plane" in f.message or "antipad" in f.message)}
    found = []
    for side in ("F.Cu", "B.Cu"):
        layer, = hispeed.reference_layers(board.st, side)
        plane = copper.reference(layer, frozenset({"+1V35_VCC_DRAM"}), None, True).buffer(-.4)
        found += [(s, layer) for s in board.segs if s.layer == side and s.net.startswith("DDR_") and s.net not in {"DDR_RST_N", *faults}
                  and s.length and plane.covers(LineString([s.a, s.b]))]
    return max(found, key=lambda row: row[0].length)


@pytest.mark.parametrize("fault, message", [
    ("none", None), ("gap", "no solid GND"), ("slot", "no solid GND"), ("split", "no solid GND"), ("joined antipads", "joined antipads")])
def test_supply_plane_must_be_unbroken(supply_track, tmp_path, fault, message):
    """Waiver 2: +1V35 may be the reference, but a break in it under the track fails. KiCad refills each planted board."""
    s, layer = supply_track
    x, y = (s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2
    via = '(via (at {:.4f} {:.4f}) (size 0.35) (drill 0.2) (layers "F.Cu" "B.Cu") (net "GND"))'
    planted = {"none": "", "gap": rect(layer, x - .3, y - .3, x + .3, y + .3), "slot": rect(layer, x - .08, y - 1.5, x + .08, y + 1.5),
               "split": rect(layer, x - .08, y - 40, x + .08, y + 40),
               "joined antipads": "\n".join(via.format(x, y + d) for d in (-.42, 0, .42))}[fault]
    pcb = tmp_path / PCB.name
    pcb.write_text(PCB.read_text().rstrip().removesuffix(")") + planted + "\n)\n")
    for suffix in (".kicad_pro", ".kicad_dru"):
        shutil.copy(PCB.with_suffix(suffix), tmp_path)
    found = [f.message for f in ddr_limits.screen(ddr.load(pcb), pcb).findings if f.severity == "error" and f.where == s.net
             and ("plane" in f.message or "antipad" in f.message)]
    assert not found if message is None else any(message in m for m in found), found


def test_the_kept_limits_use_the_antipad_rule_of_the_spec(board, monkeypatch):
    """The pipeline picks the DDR3 rule for joined antipads by the name of the limit set. A private name got the LPDDR4 rule, which is not ours."""
    asked, original = [], pours.Pours.reference
    monkeypatch.setattr(pours.Pours, "reference", lambda self, layer, nets, own=None, merged=False:
                        asked.append(merged) or original(self, layer, nets, own, merged))
    before = json.dumps(ddr.NAMED_RULES, sort_keys=True)
    kept = ddr_limits.screen(board)
    assert asked and all(asked)
    assert json.dumps(ddr.NAMED_RULES, sort_keys=True) == before, "the pipeline's own set must come back"
    # Our limits tighten board.ddr. They add no plane finding of their own except for +1V35.
    spec, groups = make_critical.yaml.safe_load((make_critical.ROOT / "rea/spec.yaml").read_text())["electrical"]["ddr_rules"], ddr_limits.rules()[1]
    plain = ddr.GateResult("board.ddr", "electrical", "as the spec asks")
    board.refill = PCB
    assert ddr.check(plain, board, groups, spec)
    assert errors(kept, "no solid GND/DDR-supply plane") == errors(plain, "no solid GND/DDR-supply plane")
    assert kept.metrics["ddr_antipad_slots"] == plain.metrics["ddr_antipad_slots"]


def test_only_the_dram_rail_may_replace_gnd(board):
    zone = next(z for z in board.zones if z[1] == "+1V35_VCC_DRAM")
    other = replace(board, zones=[*board.zones, (zone[0], "+1V5_VCC_DDR", *zone[2:])])
    assert "+1V5_VCC_DDR" in errors(ddr_limits.screen(other), "Waiver 2 is for")
