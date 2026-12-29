"""tools/rescope/sense.py: where the feedback inputs of U2 join their rails, with each fault planted once."""
import json
from types import SimpleNamespace

import pytest
from shapely import box

from rea_hardware import routing
from rescope import sense

NET, LAYERS = "RAIL", ["F.Cu", "B.Cu"]
PROFILE = {"dc_drop": {"cases": [{"budgets": [{"name": "LOAD U1.A1", "available_mV": 27., "path": {NET: ["U2.1", "U1.A1"], "GND": ["U1.B1", "U2.9"]}}]}]}}
WANT = {"U2.1": (NET, "L1.2", "U1")}


def pad(name, x, y=0., net=NET, layer="F.Cu"):
    ref, num = name.split(".")
    shape = box(x - .2, y - .2, x + .2, y + .2)
    return SimpleNamespace(ref=ref, num=num, x=x, y=y, net=net, on=lambda n: n == layer, geom=lambda: shape)


def run(track_to=(18., 0.), pours=((9.5, -2, 21, 2),), pads=(), tracks=(), pin_net=NET, profile=PROFILE, pin_track=True):
    """Pin at 0, inductor at 10, output capacitor at 12, ball at 20. One pour joins them, the pin hangs on a track of its own on the other face."""
    lands = [pad("U2.1", 0, net=pin_net), pad("L1.2", 10), pad("C1.1", 12), pad("U1.A1", 20), *pads]
    way = [routing.Track(NET, "B.Cu", .1, (0., 0.), track_to)] if pin_track else []
    vias = [routing.Via(NET, 0., 0., .4, .2), routing.Via(NET, *track_to, .4, .2)] if pin_track else []
    board = SimpleNamespace(copper=LAYERS, pads=lands, tracks=[*way, *tracks], vias=vias, span=lambda v: LAYERS)
    return sense.check(board, [("F.Cu", NET, box(*p), False) for p in pours], profile, WANT)


def test_remote_sense_passes_without_a_note():
    rows, bad, notes = run()
    assert not bad and not notes and rows["U2.1"]["load"] == "U1.A1" and rows["U2.1"]["tap"] == (18, 0)


def test_a_joint_at_the_output_capacitor_is_a_note_with_its_budget():
    rows, bad, (note,) = run(track_to=(12.8, 0.))
    assert not bad and "not remote" in note and "LOAD U1.A1" in note and "27 mV" in note and rows["U2.1"]["load_mm"] > 3


@pytest.mark.parametrize("change, words", [
    (dict(track_to=(5., 5.)), "open, no copper"),
    (dict(pin_track=False), "open, no copper"),
    (dict(pin_net="OTHER"), "U2.1 not on RAIL"),
    (dict(track_to=(10.3, 0.)), "before the output capacitor"),
    (dict(profile={"dc_drop": {"cases": [{"budgets": []}]}}), "no voltage budget"),
    # a second joint in another pour: the rail would run through the sense track
    (dict(pours=((9.5, -2, 14, 2), (17, -2, 21, 2)), tracks=[routing.Track(NET, "F.Cu", .1, (0., 0.), (12.5, 0.))]), "at 2 places")])
def test_each_fault_is_found(change, words):
    _, bad, _ = run(**change)
    assert any(words in b for b in bad), bad


def test_two_contacts_in_one_pour_are_one_joint():
    _, bad, _ = run(tracks=[routing.Track(NET, "F.Cu", .1, (0., 0.), (17., 0.))])
    assert not any("places" in b for b in bad)


def test_the_pins_of_this_board_and_the_old_demand_is_gone():
    root = sense.ROOT
    profile, routes = (json.loads((root / "rea" / f).read_text()) for f in ("critical.json", "local-routes-6l.json"))
    assert set(sense.SENSE) == {"U2.1", "U2.16", "U2.4"}
    for pin, (net, coil, load) in sense.SENSE.items():
        held = sense.budgets(profile, pin, net)
        # the DRAM rail has two loads: the memory, where the feedback belongs, and the balls VCC_DRAM of the SoC (TABLES.md 1a)
        assert {name.split()[1].split(".")[0] for name in held} == ({load, "U1"} if pin == "U2.4" else {load})
        assert f"{pin}-{coil}" not in routes and f"{pin}-{coil}" not in profile["local_routes"]


def test_it_runs_with_the_other_checks():
    import check_design
    import layout_report
    import release
    script = "rescope/sense.py"
    assert [script] in check_design.AUDITS and script in release.AUDITS and script in layout_report.TOOLS and "sense.py" in release.PROVES["R4.01"][1]
