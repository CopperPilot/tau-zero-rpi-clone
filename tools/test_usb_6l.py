"""Guard the two routed reversible connectors without claiming full channel validation."""
from rescope import usb


def test_usb_c_physical_paths_and_sections():
    report = usb.measure(usb.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    assert set(report["ports"]) == {f"USB{i}_DP/USB{i}_DM" for i in range(4)}
    for i in (0, 1):
        pair = f"USB{i}_DP/USB{i}_DM"
        row = report["ports"][pair]
        assert row["status"] == "PASS", row["findings"]
        data = row["metrics"]
        assert data["vias"] == [2, 2]
        assert {(q["p"], q["n"]) for q in data[pair]["orientations"]} == {("A6", "A7"), ("B6", "B7")}
        assert data["impedance"]["modeled_mm"] > (9.0 if i == 0 else 3.0)
        assert data["impedance"]["outside_mm"] == 0
        for leg in pair.split("/"):
            assert len(data[leg]["returns"]) == 2
            assert any("In4.Cu" in r["layers"] for r in data[leg]["returns"])
    assert report["geometry_screen_passed"] == all(r["status"] == "PASS" for r in report["ports"].values())
