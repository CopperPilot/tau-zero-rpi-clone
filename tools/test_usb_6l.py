"""Guard the two routed reversible connectors without claiming full channel validation."""
from rescope import usb
from rescope.frame import layer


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
    pair = "USB3_DP/USB3_DM"
    row = report["ports"][pair]
    data = row["metrics"]
    assert data["impedance"]["modeled_mm"] > 5
    assert data["impedance"]["outside_mm"] == 0
    for leg in pair.split("/"):
        assert data[leg]["longest_gap_mm"] <= 0.1
        assert any(layer("In4.Cu") in r["layers"] for r in data[leg]["returns"])
        assert all(r["distance_mm"] <= usb.RETURN_MM for r in data[leg]["returns"])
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
