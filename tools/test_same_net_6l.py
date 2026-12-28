"""JLCPCB's 0.25 mm between parallel runs of one net, on this board and on planted runs."""
import math

import pytest

from rescope import same_net


def test_no_net_runs_closer_to_itself_than_jlcpcb_allows():
    found = same_net.failures(*same_net.measure(same_net.BOARD))
    assert not found, (len(found), found[:20])


MEANDER = "legs {} mm apart, one leaning by {} mm"
CASES = {  # name: (expected gap or None, layer, paths). All in 0.1 mm tracks of one net.
    **{MEANDER.format(gap, lean): (gap if caught else None, "F.Cu", [[(0, 0), (0, 2), (gap + .1, 2), (gap + .1 + lean, 0)]])
       for gap, lean, caught in ((.24, 0, True), (.25, 0, False), (.2, .05, True), (.08, 0, True), (.1, 1.0, True))},
    **{f"two tracks on {layer}": (.1, layer, [[(0, 0), (0, 2)], [(.2, 0), (.2, 2)]])
       for layer in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")},
    "end facing the side of another track": (.2, "F.Cu", [[(0, 0), (0, 2)], [(.3, 1), (2, 1)]]),
    "end facing an end": (.2, "F.Cu", [[(0, 0), (1, 0)], [(1.3, 0), (2, 0)]]),
    "one short fold": (.15, "F.Cu", [[(0, 0), (1, 0), (1, .5), (1.25, .5), (1.25, 0), (2.25, 0)]]),
    "turning back over a short piece": (.1, "F.Cu", [[(0, 0), (2, 0), (2, .2), (0, 1)]]),
    # Runs cut into pieces of 0.04 mm, shorter than the shortest piece the first version looked at.
    "two tracks in short pieces": (.2, "F.Cu", [[(0, .04 * k) for k in range(51)], [(.3, .04 * k) for k in range(51)]]),
    "a meander leg in short pieces": (.2, "B.Cu", [[*((0, .04 * k) for k in range(51)), *((.3, 2 - .04 * k) for k in range(51))]]),
    "short pieces that wave by 2 um": (.2, "F.Cu", [[(.002 * (k % 2), .04 * k) for k in range(51)], [(.3 + .002 * (k % 2), .04 * k) for k in range(51)]]),
    "a long track beside short pieces": (.15, "In2.Cu", [[(0, 0), (0, 2)], [(.25, .04 * k) for k in range(51)]]),
    "pieces with one of zero length": (.2, "F.Cu", [[(0, 0), (0, 1), (0, 1), (0, 2)], [(.3, 0), (.3, 1), (.3, 1), (.3, 2)]]),
    "half circle of short pieces": (.2, "F.Cu", [[(0, 0), (0, 1), *((.15 - .15 * math.cos(math.pi * k / 12), 1 + .15 * math.sin(math.pi * k / 12)) for k in range(1, 12)), (.3, 1), (.3, 0)]]),
    "straight track in short pieces": (None, "F.Cu", [[(.04 * k, 0) for k in range(51)]]),
    "right angle in short pieces": (None, "F.Cu", [[*((.04 * k, 0) for k in range(26)), *((1, .04 * k) for k in range(1, 26))]]),
    "right angle": (None, "F.Cu", [[(0, 0), (1, 0), (1, 1)]]),
    "sharp corner, directly joined": (None, "F.Cu", [[(0, 0), (2, 0), (0, 1)]]),
    "the same corner with one leg in two pieces": (None, "F.Cu", [[(0, 0), (1.8, 0), (2, 0), (0, 1)]]),
    "chamfered right angle": (None, "F.Cu", [[(0, 0), (1, 0), (1.1, .1), (1.1, 1)]]),
    "longer chamfer": (None, "F.Cu", [[(0, 0), (1, 0), (1.2, .2), (1.2, 1)]]),
    "small sideways step": (None, "F.Cu", [[(0, 0), (1, 0), (1.1, .1), (2, .1)]]),
    "square sideways step": (None, "F.Cu", [[(0, 0), (1, 0), (1, .2), (2, .2)]]),
    "branch": (None, "F.Cu", [[(0, 0), (2, 0)], [(1, 0), (1, 1)]]),
    "chamfered branch": (None, "F.Cu", [[(0, 0), (2, 0)], [(.9, 0), (1, .1), (1, 1)]])}


PLACES = {  # name: (places, runs) of the 0.25 mm rule. A run is one pair of straight tracks, legs and end pieces alike, a place is one spot to redraw.
    "meander of five legs": (1, 12, [[(0, 0), (0, 2), (.3, 2), (.3, 0), (.6, 0), (.6, 2), (.9, 2), (.9, 0), (1.2, 0), (1.2, 2)]]),
    "two folds on one long track": (2, 8, [[(0, 0), (1, 0), (1, .5), (1.25, .5), (1.25, 0), (3, 0), (3, .5), (3.25, .5), (3.25, 0), (4, 0)]]),
    "one long track beside two short ones": (2, 2, [[(0, 0), (4, 0)], [(0, .3), (1, .3)], [(3, .3), (4, .3)]])}


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    """All cases on one copy of the board, 5 mm apart on empty laminate. Net DDR_A1 has no other copper there."""
    text = ""
    rows = [(5 * k, layer, paths) for k, (_, layer, paths) in enumerate(CASES.values())]
    for y, layer, paths in rows + [(-5 * k - 20, "F.Cu", paths) for k, (_, _, paths) in enumerate(PLACES.values())]:
        for path in paths:
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                text += (f'(segment (start {20 + x0:.4f} {y + y0:.4f}) (end {20 + x1:.4f} {y + y1:.4f}) (width 0.1) '
                         f'(layer "{layer}") (net "DDR_A1"))')
    pcb = tmp_path_factory.mktemp("planted") / same_net.BOARD.name
    pcb.write_text(same_net.BOARD.read_text().rstrip().removesuffix(")") + text + "\n)\n")
    return [r for r in same_net.measure(pcb)[0] if r["at"][0] < 30]


@pytest.mark.parametrize("name", CASES)
def test_planted_tracks(planted, name):
    k, (gap, layer, _) = list(CASES).index(name), CASES[name]
    runs = [r for r in planted if 5 * k - 1 < r["at"][1] < 5 * k + 3]
    assert bool(runs) == (gap is not None), runs
    if runs:
        assert {r["layer"] for r in runs} == {layer} and gap - .002 <= min(r["gap_mm"] for r in runs) < gap + .05


@pytest.mark.parametrize("name", PLACES)
def test_runs_at_one_spot_are_one_place(planted, name):
    k, (want, pairs, _) = list(PLACES).index(name), PLACES[name]
    runs = [r for r in planted if -5 * k - 21 < r["at"][1] < -5 * k - 17]
    found = same_net.places(runs)
    assert (len(found), len(runs)) == (want, pairs)
    assert sum(p["runs"] for p in found) == len(runs) and sum(p["mm"] for p in found) == pytest.approx(sum(r["mm"] for r in runs))
    assert all(p["gap_mm"] == min(r["gap_mm"] for r in runs if r["place"] == p["place"]) for p in found)


def test_places_keep_nets_and_layers_apart(planted):
    assert len({r["place"] for r in planted}) == len({(r["place"], r["net"], r["layer"]) for r in planted}) == len(same_net.places(planted))


def test_a_track_near_its_own_land():
    """JLCPCB, "Pad to track clearance (1oz)": min. 0.1 mm, 0.09 mm locally for BGA pads. It does not exempt pads of the same net."""
    entry = dict(net="GND", layer="F.Cu", land="C1.2", gap_mm=.1)
    assert not same_net.failures([], [entry])
    assert same_net.failures([], [entry | {"gap_mm": .0999}])
    assert same_net.failures([], [entry | {"gap_mm": .095, "land": "via at (1.00, 2.00)"}])
    for ref in ("U1.A1", "UD1.B2", "U4.C2", "U5.C2", "U9.C2"):
        assert not same_net.failures([], [entry | {"gap_mm": .09, "land": ref}])
        assert same_net.failures([], [entry | {"gap_mm": .089, "land": ref}])
    assert same_net.failures([], [entry | {"gap_mm": .095, "land": "U61.1"}])


def test_the_bga_parts_are_those_of_the_part_screen():
    from rescope import assembly
    from rescope.make_critical import ROOT, STEM, Design

    # By part code, so that a part of the schematic counts before a layout has it.
    code = Design(ROOT / f"hardware/{STEM}.kicad_sch").code
    shapes, _ = assembly.shapes(assembly.BOARD)
    bga = {code[ref] for parts in shapes.values() for ref, kind, _ in parts if kind == "BGA"}
    assert same_net.BGA == {ref for ref, c in code.items() if c in bga}


@pytest.mark.parametrize("paths, angles", [
    ([[(0, 0), (2, 0)], [(0, 0), (2, 2)]], [45]),
    ([[(0, 0), (2, 0)], [(0, 0), (2, 1)]], [26.6]),
    ([[(0, 0), (2, 0), (0, 1)]], [26.6]),
    ([[(0, 0), (.04, 0), (.08, 0), (2, 0)], [(0, 0), (.04, .02), (2, 1)]], [26.6]),
    ([[(0, 0), (3, 0)], [(1, 0), (2, .5)]], [26.6]),
    ([[(0, 0), (2, 0)], [(0, 0), (1, 1.2)]], []),
    ([[(0, 0), (2, 0), (3, 1)]], []),
    ([[(0, 0), (2, 0), (2, 2)]], []),
    ([[(0, 0), (1, 0), (2, 0)]], [])])
def test_tracks_that_meet_at_a_sharp_angle_are_reported(paths, angles):
    """They touch, so the gap that opens between them is not compared. 45 degrees or less is listed for a look."""
    from types import SimpleNamespace

    tracks = [SimpleNamespace(net="X", layer="F.Cu", a=a, b=b, w=.1, length=math.dist(a, b)) for path in paths for a, b in zip(path, path[1:])]
    assert [round(r["deg"], 1) for r in same_net.sharp(tracks)] == angles
