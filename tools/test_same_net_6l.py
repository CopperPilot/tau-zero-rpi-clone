"""JLCPCB's 0.25 mm between parallel runs of one net, on this board and on planted runs."""
import pytest

from rescope import same_net


def test_no_net_runs_closer_to_itself_than_jlcpcb_allows():
    found = same_net.failures(*same_net.measure(same_net.BOARD))
    assert not found, (len(found), found[:20])


@pytest.mark.parametrize("gap, lean, caught", [(.24, 0, True), (.25, 0, False), (.20, .05, True), (.08, 0, True)])
def test_planted_meander(tmp_path, gap, lean, caught):
    """Two 0.1 mm legs, 2 mm long, joined at one end, on empty laminate. A leg that leans by 1.4 degrees still counts."""
    x = 20 + gap + .1
    path = [(20, 20), (20, 22), (x, 22), (x + lean, 20)]
    legs = "".join(f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width 0.1) (layer "F.Cu") (net "DDR_A1"))' for a, b in zip(path, path[1:]))
    pcb = tmp_path / same_net.BOARD.name
    pcb.write_text(same_net.BOARD.read_text().rstrip().removesuffix(")") + legs + "\n)\n")
    runs = [r for r in same_net.measure(pcb)[0] if r["at"][0] < 25]
    assert bool(runs) == caught, runs
    assert not caught or (runs[0]["net"], round(runs[0]["gap_mm"], 3)) == ("DDR_A1", gap)


def test_a_track_near_its_own_land():
    entry = dict(net="GND", layer="F.Cu", land="C1.2", gap_mm=.09)
    assert not same_net.failures([], [entry])
    assert same_net.failures([], [entry | {"gap_mm": .089}])
