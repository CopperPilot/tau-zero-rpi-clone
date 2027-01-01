"""Every pin 1 mark has to lie nearest to pin 1 of its own part. JLCPCB turns a part by the silkscreen when it contradicts the CPL."""
from types import SimpleNamespace

from rescope import mark_owner, process_checks


def pad(ref, num, x, y=0., side="F", size=.4, net="n"):
    return SimpleNamespace(ref=ref, num=num, net=net, x=x, y=y, w=size, h=size, rot=0., shape="circle", corner_ratio=None, layers=[f"{side}.Cu"], kind="smd", has_padstack=False, drill_offset=(0., 0.))


PADS = [pad("U2", "1", 0), pad("U2", "2", 1), pad("U2", "10", 0, 3), pad("C5", "1", -2), pad("D1", "1", 0, side="B")]
mark = lambda x, y=0., name="U2.1", side="F": mark_owner.Mark(name, side, (x, y))  # noqa: E731


def found(marks, pads=PADS):
    return {(f.where, f.message.split(" mm")[0].rsplit(" ", 1)[0]) for f in mark_owner.check(marks, pads).findings if f.severity == "error"}


def where(marks, pads=PADS):
    return {f.where for f in mark_owner.check(marks, pads).findings if f.severity == "error"}


def test_a_mark_at_its_own_pin_1_passes():
    assert mark_owner.check([mark(-.5), mark(0, -.6)], PADS).status == "PASS"


def test_a_mark_nearer_to_a_pin_of_another_part_is_found():
    res = mark_owner.check([mark(-1.2)], PADS)
    assert res.status == "FAIL" and [f.where for f in res.findings] == ["U2.1"] and "C5.1" in res.findings[0].message       # a capacitor counts too


def test_a_mark_nearer_to_another_pin_of_its_own_part_is_found():
    assert where([mark(.7)]) == where([mark(0, 2)]) == {"U2.1"}


def test_half_way_between_two_pins_is_not_nearest():
    assert where([mark(.5)]) == {"U2.1"}


def test_only_the_side_of_the_mark_counts_and_a_through_hole_is_on_both():
    assert not where([mark(0, -.5, "D1.1", "B")]) and where([mark(0, -.5, "D1.1", "F")]) == {"D1.1"}
    hole = pad("DP40", "3", -.8)
    hole.layers, hole.kind = ["*.Cu"], "thru_hole"
    assert where([mark(-.5)], [*PADS, hole]) == {"U2.1"}


def test_distance_goes_to_the_edge_of_the_land():
    """CP26's land is long: its middle is far from the mark and its edge near."""
    long = [pad("CP26", "1", 0, size=3.), pad("R1", "1", 2.6, size=.2)]
    assert not where([mark(1.9, 0., "CP26.1")], long)


def test_a_dot_nobody_owns_and_a_pin_that_is_not_there_are_found():
    assert where([mark(-.5, name=None)]) == {"F -0.50, 0.00"} and where([mark(-.5, name="U2.77")]) == {"U2.77"}
    assert mark_owner.check([], PADS).status == "FAIL"


def test_a_record_that_names_another_pin_than_1_is_found():
    """A dot recorded as U2.10 lies nearest to pin 10 and is still no pin 1 mark."""
    res = mark_owner.check([mark(0, 3.2, "U2.10")], PADS)
    assert res.status == "FAIL" and "not pin 1" in res.findings[0].message
    for name in ("U4.A1", "TYPEC1.A1B12"):
        assert mark_owner.check([mark(-.5, name=name)], [pad(*name.split("."), 0)]).status == "PASS"


def test_the_shell_land_1_of_a_usb_socket_is_not_its_pin_1():
    """TYPEC1 and TYPEC2 have lands 1 to 4 at the shell besides A1B12."""
    pads = [pad("TYPEC1", "1", 0), pad("TYPEC1", "A1B12", 3)]
    res = mark_owner.check([mark(-.5, name="TYPEC1.1")], pads)
    assert res.status == "FAIL" and "not pin 1" in res.findings[0].message
    assert mark_owner.pin_1("TYPEC1", pads) == "TYPEC1.A1B12" and mark_owner.pin_1("U2", PADS) == "U2.1"       # for a mark inside the footprint
    assert where([mark(-.5, name=mark_owner.pin_1("TYPEC1", pads))], pads) == {"TYPEC1.A1B12"}
    assert not where([mark(2.5, name=mark_owner.pin_1("TYPEC1", pads))], pads)


def test_a_small_lead_is_listed_and_is_no_error():
    near = mark_owner.check([mark(.46)], PADS)          # .26 mm to pin 1, .34 to pin 2
    assert near.status == "WARN" and near.ok and near.findings[0].where == "U2.1"
    assert all(s in near.findings[0].message for s in ("look at it", "0.260", "U2.2", "0.340"))
    assert mark_owner.check([mark(.44)], PADS).status == "PASS" and mark_owner.check([mark(.497)], PADS).status == "FAIL"


def test_a_reason_is_shown_and_cures_nothing():
    bad = mark_owner.Mark("U2.1", "F", (-1.2, 0.), "no room between U2 and C5")
    res = mark_owner.check([bad], PADS)
    assert res.status == "FAIL" and res.findings[0].severity == "error" and "no room between U2 and C5" in res.findings[0].message


def test_the_arrow_at_the_card_mouth_is_named_and_is_no_pin_1_mark():
    res = mark_owner.check(*mark_owner.read(process_checks.BOARD))
    assert mark_owner.NO_PIN_1_MARK.keys() == {("TF1", "poly")} and res.metrics["not pin 1 marks"] == {"TF1 poly": mark_owner.NO_PIN_1_MARK["TF1", "poly"]}
    assert len(res.metrics["marks"]["TF1.1"]) == 1


def test_every_mark_of_the_board_is_read_and_lies_at_its_own_pin_1():
    marks, pads = mark_owner.read(process_checks.BOARD)
    assert {"U1.A1", "ANT1.1", "J1.1", "CP26.1"} <= {m.name for m in marks}
    assert not where(marks, pads)
