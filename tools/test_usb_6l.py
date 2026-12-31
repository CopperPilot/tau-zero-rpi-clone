"""Guard the two routed reversible connectors without claiming full channel validation."""
import math

from rea_hardware import routing

from rescope import limits, usb
from rescope.frame import layer

J1_ROW = "usb.USB3.longest_gap_mm"      # draft B15 of docs/WAIVERS.md


def j1_gap(waived):
    """Longest piece of a line of USB port 3 without GND under it, mm. 0.1 is from the old layout; only an accepted row changes it, and to at most 0.35."""
    return min(waived.get(J1_ROW, .1), .35)


def test_the_gap_of_port_3_follows_the_accepted_row_only():
    assert j1_gap({}) == .1 and j1_gap({J1_ROW: .35}) == .35 and j1_gap({J1_ROW: .5}) == .35
    assert j1_gap(limits.waived()) in (.1, .35)


def back_vias(board, net):
    """Vias of the net that a track of it leaves on the face away from the SoC, seen at the ends of the tracks"""
    ends = [e for t in board.tracks if t.net == net and t.layer == layer("B.Cu") for e in (t.a, t.b)]
    return [(v.x, v.y) for v in board.vias if v.net == net and any(math.dist((v.x, v.y), e) < v.size / 2 for e in ends)]


def return_faults(rows, back):
    """Every via of a line needs a GND via in reach that joins the planes beside its layers: In1 and In3, and In4 where the line goes on to B.Cu.
    Which layers the route takes is free: port 3 was on B.Cu until December, now it is on F.Cu and In2.Cu and has no plane on In4 beside it."""
    out = []
    for r in rows:
        need = {layer("In1.Cu"), layer("In3.Cu")} | ({layer("In4.Cu")} if tuple(r["via"]) in back else set())
        if set(r["layers"]) != need or r["distance_mm"] is None or r["distance_mm"] > usb.RETURN_MM:
            out.append(tuple(r["via"]))
    return out


def test_a_missing_plane_or_a_far_ground_via_is_seen():
    inner, all3 = [layer(n) for n in ("In1.Cu", "In3.Cu")], [layer(n) for n in ("In1.Cu", "In3.Cu", "In4.Cu")]
    def row(layers, mm):
        return dict(via=[1., 2.], layers=layers, distance_mm=mm)
    assert return_faults([row(inner, .9)], []) == [] == return_faults([row(all3, .9)], [(1., 2.)])
    for rows, back in (([row(inner, 1.1)], []), ([row(inner, None)], []), ([row(inner[:1], .9)], []), ([row(inner, .9)], [(1., 2.)])):
        assert return_faults(rows, back) == [(1., 2.)]


def test_usb_c_physical_paths_and_sections():
    report = usb.measure(usb.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    assert set(report["ports"]) == {f"USB{i}_DP/USB{i}_DM" for i in range(4)}
    for i in (0, 1):
        pair = f"USB{i}_DP/USB{i}_DM"
        row = report["ports"][pair]
        assert row["status"] == "PASS", row["findings"]
        data = row["metrics"]
        assert {(q["p"], q["n"]) for q in data[pair]["orientations"]} == {("A6", "A7"), ("B6", "B7")}
        assert data["impedance"]["modeled_mm"] > (9.0 if i == 0 else 3.0)
        assert data["impedance"]["outside_mm"] == 0
        for leg in pair.split("/"):
            assert len(data[leg]["returns"]) == 2
            assert any(layer("In4.Cu") in r["layers"] for r in data[leg]["returns"])
    # Allwinner H616 Hardware Design Guide V1.0 section 2.6 (PDF p18): at most two vias on a USB line.
    vias = {pair: row["metrics"]["vias"] for pair, row in report["ports"].items()}
    assert all(p == n <= 2 for p, n in vias.values()), vias
    # J1 to ED15 can pass before the controller end of USB port 3.
    # Retain these screens when the complete path becomes available.
    pair, board = "USB3_DP/USB3_DM", routing.load(usb.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    row = report["ports"][pair]
    data = row["metrics"]
    assert data["impedance"]["modeled_mm"] > 5
    assert data["impedance"]["outside_mm"] == 0
    for leg in pair.split("/"):
        assert data[leg]["longest_gap_mm"] <= j1_gap(limits.waived())
        rows = data[leg]["returns"]
        assert rows and return_faults(rows, back_vias(board, leg)) == []
    paths = data[pair]
    if paths.get("scope") == "partial":
        assert row["status"] == "FAIL"
        orientation, = paths["orientations"]
        assert orientation["measured_skew"]["protectors"]["ps"] <= 1
        for leg, pin, end in zip(orientation["legs"], ("J1.4", "J1.3"), ("ED15.2", "ED15.1"), strict=True):
            clamp, = leg["protectors"]
            assert leg["contact"] == pin and clamp["terminal"] == end
            assert clamp["reachable"] and len(clamp["transitions"]) == 1
    else:
        assert row["status"] == "PASS", row["findings"]
    assert report["geometry_screen_passed"] == all(r["status"] == "PASS" for r in report["ports"].values())
