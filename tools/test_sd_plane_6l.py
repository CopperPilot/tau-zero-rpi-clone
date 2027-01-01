"""GND next to the lines of the SD card and of the radio. H616 Hardware Design Guide V1.0 section 2.9 (PDF p18): "the reference plane of the signal lines is complete"."""
from types import SimpleNamespace as N

import pytest
from shapely.geometry import box

from rea_hardware import routing
from rescope import limits, sd_plane
from rescope.make_critical import ROOT, STEM

PCB = ROOT / f"hardware/{STEM}.kicad_pcb"
FIELD = box(0, 0, 40, 40)
COPPER = ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")


def lines(**layers):
    """One straight track of 20 mm for each line, the clock on In2 as on our board."""
    return [N(net=nets[0], layer=layers.get(name, "In2.Cu"), a=(10., 2. * i + 5), b=(30., 2. * i + 5), w=.1)
            for i, (name, nets) in enumerate(sd_plane.LINES.items())]


def judge(tracks, cut=None, layer="In3.Cu", vias=(), fills=None, waived=None):
    """GND everywhere, less `cut` on one layer"""
    fills = fills or [(on, "GND", FIELD.difference(cut) if cut is not None and on == layer else FIELD, 0) for on in ("In1.Cu", "In3.Cu", "In4.Cu")]
    return sd_plane.failures(sd_plane.measure(N(tracks=tracks, vias=list(vias), copper=COPPER), fills), waived)


def slot(name, mm):
    y = 2. * list(sd_plane.LINES).index(name) + 5
    return box(20 - mm / 2, y - .4, 20 + mm / 2, y + .4), y


def test_a_whole_plane_passes_on_every_layer():
    for layer in ("F.Cu", "In2.Cu", "B.Cu"):
        assert judge(lines(**dict.fromkeys(sd_plane.LINES, layer))) == {}


@pytest.mark.parametrize("name", list(sd_plane.LINES))
def test_a_slot_longer_than_on_the_reference_fails(name):
    limit = sd_plane.LIMIT[name.split()[-1]]
    assert name in judge(lines(), slot(name, limit + .03)[0])
    if limit:
        assert judge(lines(), slot(name, limit - .03)[0]) == {}


def test_ground_on_the_far_neighbour_does_not_heal_the_near_one():
    """In1 is whole here, 0.3 mm away; In3, 0.09 mm away, carries the return."""
    assert set(judge(lines(), slot("SD CLK", 1.59)[0])) == {"SD CLK"}


@pytest.mark.parametrize("net", ["+1V35_VCC_DRAM", "+3V3", ""])
def test_a_supply_plane_is_no_ground(net):
    track = lines(**{"SD CMD": "B.Cu"})
    fills = [("In1.Cu", "GND", FIELD, 0), ("In3.Cu", "GND", FIELD, 0), ("In4.Cu", net, FIELD, 0)]
    found = judge(track, fills=fills)
    assert set(found) == {"SD CMD"} and found["SD CMD"][0].mm == pytest.approx(20)


@pytest.mark.parametrize("in2, in4, passes", [
    ("+3V3", "GND", False), ("GND", "+3V3", True), (None, "GND", True), (None, "+3V3", False), ("GND", None, True)])
def test_on_in3_the_zone_of_in2_decides_and_in4_only_where_there_is_none(in2, in4, passes):
    """In2 is 0.09 mm away, In4 0.3. Planted by the reviewer: GND on In4 hid a supply on In2, and GND on In2 did not count."""
    fills = [(on, net, FIELD, 0) for on, net in (("In1.Cu", "GND"), ("In3.Cu", "GND"), ("In2.Cu", in2), ("In4.Cu", in4)) if net]
    assert ("SD D3" not in judge(lines(**{"SD D3": "In3.Cu"}), fills=fills)) is passes


def test_on_in3_a_small_supply_area_on_in2_is_a_gap():
    cut, _ = slot("SD D3", 1.2)
    fills = [("In1.Cu", "GND", FIELD, 0), ("In3.Cu", "GND", FIELD, 0), ("In4.Cu", "GND", FIELD, 0), ("In2.Cu", "+3V3", cut, 0)]
    gap, = judge(lines(**{"SD D3": "In3.Cu"}), fills=fills)["SD D3"]
    assert gap.mm == pytest.approx(1.2) and gap.over == {"+3V3": pytest.approx(1.2)}


def test_own_via_of_a_line_that_has_none_on_the_reference():
    """D0 and D1 change no layer there, so a gap may only be the exit of an own via, as long as the clock's there."""
    for name in ("SD D0", "SD D1"):
        (_, y), nets = slot(name, 1), sd_plane.LINES[name]
        def via(net):
            return N(net=net, x=20., y=y, size=.3)
        assert judge(lines(), slot(name, .40)[0], vias=[via(nets[0])]) == {}
        assert name in judge(lines(), slot(name, .40)[0], vias=[via("GPIO_PI3")])
        assert name in judge(lines(), slot(name, .50)[0], vias=[via(nets[0])])


def test_both_sides_of_a_series_resistor_are_read():
    for name, nets in sd_plane.LINES.items():
        assert len(nets) == 2
        moved = [N(**{**vars(t), "net": nets[1]}) if t.net == nets[0] else t for t in lines()]
        assert judge(moved) == {} and name in judge(moved, slot(name, 2)[0])


def test_a_line_without_track_is_not_passed():
    assert "SD D3" in judge([t for t in lines() if t.net not in sd_plane.LINES["SD D3"]])


def test_pieces_that_meet_are_one_gap():
    """Two tracks end to end over one slot"""
    tracks = lines()
    clock = tracks.pop(0)
    tracks += [N(**{**vars(clock), "b": (20., clock.a[1])}), N(**{**vars(clock), "a": (20., clock.a[1])})]
    assert "SD CLK" in judge(tracks, slot("SD CLK", .6)[0])


def rows(line, gap, total):
    return dict(zip(sd_plane.names(line), (gap, total)))


SD = [("SD D0", .43), ("SD D1", .43)]
ROWED = [*SD, ("SDIO D2", 1.9)]


@pytest.mark.parametrize("name, most", ROWED)
def test_only_both_rows_of_the_line_itself_widen_it(name, most):
    cut, _ = slot(name, most - .01)
    both = rows(name, most, most)
    assert name in judge(lines(), cut) and judge(lines(), cut, waived=both) == {}
    for limit in both:
        assert name in judge(lines(), cut, waived={limit: both[limit]})
    for other in {n for n, _ in ROWED} - {name}:
        assert name in judge(lines(), cut, waived=rows(other, 9., 9.))


@pytest.mark.parametrize("name, most", ROWED)
def test_the_rows_have_an_end(name, most):
    """No row takes the longest gap over the figure that a source supports, and the sum ends at its own row."""
    assert name in judge(lines(), slot(name, most + .03)[0], waived=rows(name, 9., 9.))
    assert name in judge(lines(), slot(name, most - .01)[0], waived=rows(name, .2, 9.))
    (one, y), two = slot(name, .4), slot(name, .4)[0]
    pair = one.union(box(two.bounds[0] + 5, y - .4, two.bounds[2] + 5, y + .4))
    limit = max(most, sd_plane.LIMIT[name.split()[-1]])
    assert judge(lines(), pair, waived=rows(name, limit, .81)) == {}
    if name != "SDIO D2":      # 0.4 mm is inside its limit without a row
        assert name in judge(lines(), pair, waived=rows(name, limit, .79))
    else:
        assert name in judge(lines(), slot(name, 1.5)[0], waived=rows(name, 3., 1.49))


@pytest.mark.parametrize("name, most", ROWED)
@pytest.mark.parametrize("net", ["+3V3", "+0V9_VDD_CPU", "+1V35_VCC_DRAM", ""])
def test_a_supply_under_a_card_line_is_not_in_its_row(name, most, net):
    """SDIO D2 has three supplies in its row, SD D0 and D1 none."""
    cut, _ = slot(name, .4 if most < 1 else 1.5)
    fills = [("In1.Cu", "GND", FIELD, 0), ("In4.Cu", "GND", FIELD, 0), ("In3.Cu", "GND", FIELD.difference(cut), 0), ("In3.Cu", net, cut, 0)]
    assert (name in judge(lines(), fills=fills, waived=rows(name, 9., 9.))) is not (net in sd_plane.ROWS[name][1])


@pytest.mark.parametrize("name, most", SD)
def test_a_card_line_needs_ground_behind_the_gap(name, most):
    cut, _ = slot(name, .4)
    fills = [(on, "GND", FIELD.difference(cut) if on != "In4.Cu" else FIELD, 0) for on in ("In1.Cu", "In3.Cu", "In4.Cu")]
    assert name in judge(lines(), fills=fills, waived=rows(name, 9., 9.))


def test_no_other_line_reads_a_row_and_a_missing_track_stays_a_fault():
    every = {limit: 99. for line in sd_plane.LINES for limit in sd_plane.names(line)}
    for name in set(sd_plane.LINES) - {n for n, _ in ROWED}:
        assert name in judge(lines(), slot(name, 1.5)[0], waived=every)
    assert "SD D0" in judge([t for t in lines() if t.net not in sd_plane.LINES["SD D0"]], waived=every)


def test_sd_and_sdio_lines_of_this_board():
    board = routing.load(PCB)
    assert not sd_plane.failures(sd_plane.measure(board, routing.filled_zones(PCB)), limits.waived())
