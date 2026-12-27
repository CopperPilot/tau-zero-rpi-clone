"""JLCPCB's 0.25 mm between parallel runs of one net, on this board and on planted runs."""
import pytest

from rescope import same_net


def test_no_net_runs_closer_to_itself_than_jlcpcb_allows():
    found = same_net.failures(*same_net.measure(same_net.BOARD))
    assert not found, (len(found), found[:20])


def planted(tmp_path, *paths, layer="F.Cu"):
    """Runs found among 0.1 mm tracks of one net, given as corner points, on empty laminate."""
    pcb = tmp_path / same_net.BOARD.name
    pcb.write_text(same_net.BOARD.read_text().rstrip().removesuffix(")") + "".join(
        f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width 0.1) (layer "{layer}") (net "DDR_A1"))'
        for path in paths for a, b in zip(path, path[1:])) + "\n)\n")
    return [r for r in same_net.measure(pcb)[0] if r["at"][0] < 30]


@pytest.mark.parametrize("gap, lean, caught", [(.24, 0, True), (.25, 0, False), (.20, .05, True), (.08, 0, True), (.10, 1.0, True)])
def test_planted_meander(tmp_path, gap, lean, caught):
    """Two legs, 2 mm long, joined at one end. The last one opens to 27 degrees and is still too close at its root."""
    x = 20 + gap + .1
    runs = planted(tmp_path, [(20, 20), (20, 22), (x, 22), (x + lean, 20)])
    assert bool(runs) == caught, runs
    assert not caught or (runs[0]["net"], round(min(r["gap_mm"] for r in runs), 2)) == ("DDR_A1", gap)


@pytest.mark.parametrize("layer", ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"])
def test_every_copper_layer(tmp_path, layer):
    assert planted(tmp_path, [(20, 20), (20, 22)], [(20.2, 20), (20.2, 22)], layer=layer)


@pytest.mark.parametrize("name, caught, paths", [
    ("end facing the side of another track", True, [[(20, 20), (20, 22)], [(20.3, 21), (22, 21)]]),
    ("end facing an end", True, [[(20, 20), (21, 20)], [(21.3, 20), (22, 20)]]),
    ("right angle", False, [[(20, 20), (21, 20), (21, 21)]]),
    ("sharp corner, directly joined", False, [[(20, 20), (22, 20), (20, 21)]]),
    ("the same corner with one leg in two pieces", False, [[(20, 20), (21.8, 20), (22, 20), (20, 21)]]),
    ("chamfered right angle", False, [[(20, 20), (21, 20), (21.1, 20.1), (21.1, 21)]]),
    ("longer chamfer", False, [[(20, 20), (21, 20), (21.2, 20.2), (21.2, 21)]]),
    ("small sideways step", False, [[(20, 20), (21, 20), (21.1, 20.1), (22, 20.1)]]),
    ("branch", False, [[(20, 20), (22, 20)], [(21, 20), (21, 21)]])])
def test_what_counts_as_joined(tmp_path, name, caught, paths):
    assert bool(planted(tmp_path, *paths)) == caught, name


def test_a_track_near_its_own_land():
    entry = dict(net="GND", layer="F.Cu", land="C1.2", gap_mm=.09)
    assert not same_net.failures([], [entry])
    assert same_net.failures([], [entry | {"gap_mm": .089}])
