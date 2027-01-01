"""Keep independent source tables separate from schematic generation inputs."""
import json
import shutil
from pathlib import Path

import pytest

from rea_hardware import fab, kicad
from rescope import parts
from rescope.frame import Frame, layer
from rescope.frame import parts as fitted

PCB = parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb")


def face(ref):
    return fitted(PCB)[ref].layer[0]


def test_fitted_pin_and_land_tables():
    result = parts.audit()
    assert result.status == "PASS", result.findings
    diodes = {"ED2", "ED3", "ED4", "ED13", "ED14"}
    assert {k: row["matched"] for k, row in result.metrics["pin_tables"].items()} == {
        "D17": 2, "CP26": 2, "U3": 5, "L2": 2, "U4": 6, "U5": 6, "U9": 6, "U8": 10, "U10": 7, "L3": 2, "U7": 12, "UD1": 96, "UW1": 47, **dict.fromkeys(("ED11", "ED12", "ED28", "ED29", "ED30"), 2), "TYPEC1": 16, "TYPEC2": 16, **dict.fromkeys(diodes, 2),
        "LP1": 2, "LP2": 2, "LP3": 2, "TF1": 14, "D1": 2, "D2": 2,
        "ED7": 10, "ED9": 10, "ED10": 10, "ED15": 10, "ED17": 10}
    socket = result.metrics["package_keepouts"]["TF1"]
    assert socket["pins"] == 14 and socket["registration_mm"] == 0
    assert socket["basis"] == "dimensions" and socket["margin_mm"] >= 0.1
    for name, region in socket["regions"].items():
        assert not region["findings"]
        if name in ("side_start", "side_middle"):
            assert region["shared_edges_mm"] == {"TF1.10": .75}
            assert region["other_gap_mm"] >= .10
        else:
            assert region["gap_mm"] >= .10
    assert diodes <= set(result.metrics["spacing_screen"]["evaluated_refs"])
    assert {"D17", "LP1", "LP2", "LP3", "U7", "UW1", "ED11", "ED12", "ED28", "ED29", "ED30"} <= set(result.metrics["spacing_screen"]["evaluated_refs"])
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    samsung = data["pin_tables"]["UD1"]["pins"]
    assert samsung["M7"] == dict(name="NC", kind="passive", net="DDR_A15")
    assert samsung["B7"]["net"] == "DDR_DQS1_N"
    assert samsung["C7"]["net"] == "DDR_DQS1_P"
    assert samsung["D3"]["kind"] == samsung["E7"]["kind"] == "input"
    radio = data["pin_tables"]["UW1"]["pins"]
    for key in ("4", "37", "38", "39", "40", "45", "46"):
        assert radio[key]["name"] != "NC" and radio[key]["net"] is None


def test_jlc_6l_placement_axes():
    pcb = Path(parts.ROOT) / "hardware" / (parts.STEM + ".kicad_pcb")
    placements = fab._rows_for_bom(kicad.load_board(pcb))
    angles = fab.jlc_rotations(parts.ROOT, parts.STEM, placements, pcb)
    # These library footprints keep the supplier's orientation, so the angle is the fitted one on either face.
    for ref in ("UW1", "UD1", "CS15"):
        assert angles[ref] == round(fitted(PCB)[ref].rot) % 360, ref
    drawings = json.loads((parts.ROOT / "rea/lands-6l.json").read_text())
    assert {ref for d in drawings.values() for ref in d["parts"]} <= {f.ref for f in placements}


def test_lot_prices_and_failing_retail_inventory():
    from decimal import Decimal

    import pytest
    from rea_hardware.lcsc import PartInfo
    from rescope import availability

    row = {"LCSC Part #": "C123", "Designator": "R1,R2"}
    p = PartInfo("C123", True, stock=10, tiers=[dict(price=.4, **{"from": 1}),
                                                 dict(price=.31, **{"from": 10}),
                                                 dict(price=.25, **{"from": 20})],
                 min_purchase_num=8, least_patch_number=15, loss_number=5)
    result = availability.line(row, p, 9, "snapshot")
    assert result["dollars_five"] == Decimal("3.10") and result["jlc_enough"] and not result["retail_enough"]
    assert result["plan"] == 20 and result["margin"] == -10 and not result["plan_enough"]
    assert result["dollars_plan"] == Decimal("5") and result["plan_tier_from"] == 20
    p.loss_number = None
    with pytest.raises(ValueError, match="loss"):
        availability.line(row, p, 20, "snapshot")
    with pytest.raises(ValueError):
        availability.line(row, p, None, "snapshot")
    with pytest.raises(ValueError):
        availability.check([row, row])


USB1_VBUS = "/Dual USB-C Power and Data, Status LEDs/USB1_VBUS"


def test_one_clamp_on_each_usb_c_line():
    """Since h15g: one Nexperia PESD5V0R1BSF on each data line, a TPD1E05U06 on USB1_VBUS. Its pin 1 is the line, turned round it conducts."""
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    for ref, net in {"ED11": "USB0_DM", "ED28": "USB0_DP", "ED12": "USB1_DM", "ED29": "USB1_DP", "ED30": USB1_VBUS}.items():
        table, last = data["pin_tables"][ref], ref == "ED30"
        assert (table["lcsc"], table["mpn"]) == (("C436349", "TPD1E05U06DPYR") if last else ("C461221", "PESD5V0R1BSFYL"))
        assert table["pins"] == {"1": dict(name="IO" if last else "1", kind="passive", net=net), "2": dict(name="GND" if last else "2", kind="passive", net="GND")}
    four = data["land_patterns"]["Nexperia PESD5V0R1BSF on the DFN0603-2 land"]
    assert four["parts"] == dict.fromkeys(["ED11", "ED12", "ED28", "ED29"], "C461221") and four["bottom_refs"] == "any"
    assert four["lands"] == {"1": dict(at=[0, -.2], size=[.3, .25]), "2": dict(at=[0, .2], size=[.3, .25])}
    assert four["separate_paste"] == {"1": dict(at=[0, -.2], size=[.27, .24]), "2": dict(at=[0, .2], size=[.27, .24])}
    one = data["land_patterns"]["TI DPY0002A"]
    assert one["parts"] == {"ED30": "C436349"} and one["basis"] == "recommendation"
    assert [one["lands"][n]["at"] for n in "12"] == [[-.35, 0], [.35, 0]] and all(x["size"] == [.3, .5] for x in one["lands"].values())
    assert not any("RClamp0502A" in name for name in data["land_patterns"])


def test_no_open_rail_pin_is_declared_any_more():
    """ED11.5 was the only one. A single clamp has no rail pin."""
    from rea_hardware.spec import Spec

    import yaml

    spec = Spec.model_validate(yaml.safe_load((parts.ROOT / "rea/spec.yaml").read_text()))
    assert spec.electrical.open_rail_pins == []


def test_cc_diodes_and_ground_returns():
    from rescope import clamps

    result = clamps.measure(parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb"))
    assert result.status == "PASS", result.findings
    assert set(result.metrics["profile"]["planes"]) == {layer(p) for p in ("In1.Cu", "In3.Cu", "In4.Cu")}
    assert len(result.metrics["clamps"]) == 4
    for row in result.metrics["clamps"].values():
        assert 0 < row["contact_mm"] <= 5 and 0 <= row["return_mm"] <= 1
        assert row["load_mm"] > 0 and row["signal_vias"] <= 2
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    drawing = data["land_patterns"]["Nexperia PESD24VF1BL SOD882"]
    assert drawing["parts"] == dict.fromkeys(["ED2", "ED3", "ED4", "ED13", "ED14"], "C2443373")
    assert drawing["bottom_refs"] == "any"
    for i, x in (("1", -.35), ("2", .35)):
        assert drawing["lands"][i] == dict(at=[x, 0], size=[.4, .7], shape="roundrect", corner_ratio=.125)
        assert drawing["mask_margin_mm"][i] == .02         # h15g, the maker has .05
        assert drawing["separate_paste"][i] == dict(at=[x, 0], size=[.3, .6])


def test_switches_and_silergy_map():
    import subprocess
    import sys

    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    rows = data["pin_tables"]
    for ref in ("U4", "U5", "U9"):
        pins = rows[ref]["pins"]
        assert pins["C1"]["net"] == "GND" and pins["C2"]["name"] == "ILIM"
        assert pins["B1"]["net"] == "+5V1" and pins["B2"]["kind"] == "power_out"
        assert pins["A1"]["name"] == "ON" and pins["A2"]["net"] is None
    assert rows["U3"]["pins"]["3"]["net"] == rows["L2"]["pins"]["1"]["net"] == "Net-(U3-LX)"
    assert rows["L2"]["pins"]["2"]["net"] == "+3V3"
    subprocess.run([sys.executable, str(parts.ROOT / "tools/check_pinmaps.py"), "--shared-six-layer"],
                   check=True, stdout=subprocess.DEVNULL)


def test_kemet_bulk_positive_stripe_and_density_b():
    """KEMET T520, case B, T2076 p37 Table 2 (the land of T490). Board pin 1 is the striped terminal."""
    from rea_hardware import sexpr as sx

    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    cp = data["pin_tables"]["CP26"]
    assert cp["mpn"] == "T520B107M010ATE070" and cp["lcsc"] == "C600583"
    assert cp["pins"] == {"1": dict(name="+", kind="passive", net="+5V"),
                          "2": dict(name="-", kind="passive", net="GND")}
    drawing = data["land_patterns"]["KEMET T490 B 3528-21 density B"]
    assert drawing["sha256"] == cp["sha256"] and drawing["parts"] == {"CP26": "C600583"}
    assert drawing["lands"] == {str(k): dict(shape="rect", at=[x, 0], size=[1.8, 2.23])
                                for k, x in [(1, -1.46), (2, 1.46)]}
    root = sx.load(parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb"))
    fp, = [f for f in sx.children(root, "footprint") if sx.value(f).endswith("KEMET_T490_B_3528_21_DensityB")]
    ends = {tuple(sx.num(sx.child(line, k), i) for i in (1, 2))
            for line in sx.children(fp, "fp_line") if sx.value(sx.child(line, "layer")) == face("CP26") + ".CrtYd"
            for k in ("start", "end")}
    assert ends == {(x, y) for x in (-2.61, 2.61) for y in (-1.75, 1.75)}
    legend = json.loads((parts.ROOT / "rea" / (parts.STEM + ".legend.json")).read_text())
    assert [m["layer"] for m in legend["marks"] if m["ref"].startswith("CP26.")] == [face("CP26")]
    assert any(m["ref"] == "CP26.1" for m in legend["marks"])


def test_hro_reversible_contacts_and_plated_shield_slots():
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    drawing = data["land_patterns"]["HRO TYPE-C-31-M-12"]
    assert drawing["basis"] == "engineering choice"
    assert drawing["parts"] == {"TYPEC1": "C165948", "TYPEC2": "C165948"}
    shell = {"1": [.65, 1.7], "2": [.65, 1.4], "3": [.65, 1.4], "4": [.65, 1.7]}
    assert drawing["plated_drills_mm"] == shell
    assert drawing["lands"]["B1A12"] == {"at": [3.2, -2.32], "size": [.6, 1.14]}
    for i, ref in enumerate(("TYPEC1", "TYPEC2")):
        table = data["pin_tables"][ref]
        assert table["sha256"] == drawing["sha256"]
        assert (table["lcsc"], table["mpn"]) == ("C165948", "TYPE-C-31-M-12")
        assert set(table["plated_pins"]) == shell.keys()
        assert table["locating_holes"] == len(drawing["locating_holes"]) == 2
        pins = table["pins"]
        for k in (*shell, "A1B12", "B1A12"):
            assert pins[k]["net"] == "GND"
        for side, index in (("A", 1), ("B", 2)):
            for pad, function, line in (("6", "DP", "DP"), ("7", "DN", "DM")):
                assert pins[side + pad] == dict(name=function + str(index), kind="passive", net=f"USB{i}_{line}")
            assert pins[side + "5"]["net"].endswith(f"/{ref}_CC{index}")
            assert pins[side + "8"]["net"] is None
        assert pins["A4B9"] == pins["B4A9"]
        assert pins["A4B9"]["net"].endswith("/USB1_VBUS" if i else "/TYPEC1_VBUS")


# Order codes with a pad map of JLCPCB's library. A part that gets another code leaves the map with it: CS7 and CS19 (1 uF, 29 and 30 Dec).
MAPPED = set("C970028 C2940213 C2798300 C85923 C130719 C130723 C50980 C907837 C2905641 C5362158 C2849424 C15127 C113315 C49260564 C5365289 C5365290 C3662799 "
             "C190862 C5210655 C136078 C231329".split())


def without_angle(placements, angles):
    """Fitted parts with a mapped order code that the map does not name."""
    return sorted(f.ref for f in placements if fab.lcsc_of(f.fields) in MAPPED and f.ref not in angles)


def test_supplier_orientation_maps_cover_mixed_sides():
    pcb = parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb")
    placements = fab._rows_for_bom(kicad.load_board(pcb))
    angles = fab.jlc_rotations(parts.ROOT, parts.STEM, placements, pcb)
    maps = json.loads((parts.ROOT / "rea" / f"{parts.STEM}.jlc-pads.json").read_text())
    assert MAPPED <= maps.keys() and not without_angle(placements, angles)
    ref = next(r for r in maps["C85923"]["refs"])                                  # the check sees one lost capacitor
    assert without_angle(placements, {k: v for k, v in angles.items() if k != ref}) == [ref]
    assert {"Q2", "Q4", "Q5", "U1", "U2", "U61", "XS1", "YW1"} <= angles.keys()
    for ref in ("Q4", "Q5", "U1", "U2", "XS1", "YW1"):
        assert angles[ref] == round(fitted(PCB)[ref].rot) % 360, ref


def test_manifest_faces_and_dots_follow_the_board():
    from rescope import sync_profiles

    stale = [name for name, (old, new) in sync_profiles.update().items() if old != new]
    assert not stale, f"run tools/rescope/sync_profiles.py: {stale}"


def rotations(root):
    pcb = root / "hardware" / (parts.STEM + ".kicad_pcb")
    return fab.jlc_rotations(root, pcb.stem, kicad.load_board(pcb).footprints, pcb)


def test_placement_export_finds_the_angle_of_every_part():
    """rea-hw fab stopped at UD1 on a layout whose SoC, DRAM and radio had changed face: the pad map still had the old faces."""
    assert len(rotations(parts.ROOT)) >= 60, "run tools/rescope/sync_profiles.py"


def test_a_part_that_changed_face_stops_the_export_until_the_map_is_synced(tmp_path):
    from rescope import sync_profiles

    shutil.copytree(parts.ROOT / "rea", tmp_path / "rea")
    shutil.copytree(parts.ROOT / "hardware", tmp_path / "hardware")
    for name, (_, new) in sync_profiles.update(tmp_path).items():
        (tmp_path / "rea" / name).write_text(json.dumps(new))
    good = rotations(tmp_path)
    path = tmp_path / "rea" / (parts.STEM + ".jlc-pads.json")
    pads = json.loads(path.read_text())
    item = next(i for i in pads.values() if "UD1" in i["refs"])
    item["bottom_refs"] = [] if item.get("bottom_refs") else ["UD1"]
    path.write_text(json.dumps(pads))
    with pytest.raises(ValueError, match="UD1"):
        rotations(tmp_path)
    path.write_text(json.dumps(sync_profiles.update(tmp_path)[path.name][1]))
    assert rotations(tmp_path) == good and "UD1" in good


def test_cec_bias_pin_identity_and_placement_mark():
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    cathode = data["pin_tables"]["D17"]["pins"]["1"]
    assert cathode["name"] == "K" and cathode["net"].endswith("/HDMI_CEC")
    assert data["pin_tables"]["D17"]["pins"]["2"]["name"] == "A"
    marks = json.loads((parts.ROOT / "rea" / (parts.STEM + ".legend.json")).read_text())["marks"]
    assert [m["layer"] for m in marks if m["ref"] == "D17.1"] == [face("D17")]


def test_axp_buck_inductor_patterns_and_connections():
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    drawing = data["land_patterns"]["Cybermax CMLO252010T"]
    assert drawing["basis"] == "recommendation"
    assert drawing["parts"] == dict.fromkeys(("LP1", "LP2", "LP3"), "C5122469")
    assert drawing["lands"] == {
        "1": {"at": [-.95, 0], "size": [.9, 2.1]},
        "2": {"at": [.95, 0], "size": [.9, 2.1]},
    }
    for i, rail in enumerate(("+0V9_VDD_SYS", "+0V9_VDD_CPU", "+1V35_VCC_DRAM"), 1):
        row = data["pin_tables"][f"LP{i}"]
        assert row["mpn"] == "CMLO252010T1R0MTT"
        assert row["pins"]["1"]["net"] == f"Net-(U2-LX{i})"
        assert row["pins"]["2"]["net"] == rail


def test_socket_hatches_align_with_native_copper_rules():
    from rea_hardware import sexpr as sx

    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    profile = data["package_keepouts"]["TF1"]
    pcb = sx.load(parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb"))
    actual = {}
    prefix = "TF1 Hirose note 3 "
    for zone in sx.children(pcb, "zone"):
        name = sx.value(sx.child(zone, "name")) or ""
        if not name.startswith(prefix):
            continue
        area = name[len(prefix):]
        assert area not in actual and sx.value(sx.child(zone, "layer")) == fitted(PCB)["TF1"].layer
        block = sx.child(zone, "keepout")
        for kind in ("tracks", "vias", "copperpour"):
            assert sx.value(sx.child(block, kind)) == "not_allowed"
        pts = sx.child(sx.child(zone, "polygon"), "pts")
        actual[area] = [(sx.num(p), sx.num(p, 2)) for p in sx.children(pts, "xy")]
    # Register the drawing on contact 1 in the land frame, then project it through the fitted part.
    frame, land = Frame.of(PCB, "TF1"), data["land_patterns"]["Hirose DM3AT-SF-PEJM5"]["lands"]["1"]["at"]
    dx, dy = (a - b for a, b in zip(land, profile["grid"]["1"], strict=True))
    expected = {key: [frame.board((x + dx, y + dy)) for x, y in corners]
                for key, corners in profile["regions"].items()}
    assert actual.keys() == expected.keys()
    for key, corners in expected.items():
        assert max(max(abs(a - c), abs(b - d)) for (a, b), (c, d)
                   in zip(actual[key], corners, strict=True)) <= 1e-5, key
    assert profile["shared_edges_mm"] == {"side_start": {"10": .75}, "side_middle": {"10": .75}}
    pins = data["pin_tables"]["TF1"]["pins"]
    assert [pins[str(i)]["net"] for i in range(1, 10)] == [
        "TF_D2", "TF_D3", "TF_CMD", "+3V3", "SDC0_CLK", "GND",
        "TF_D0", "TF_D1", "SDC0_DET_N"]
    assert pins["11"]["name"] == "SW_A" and pins["11"]["net"] == "GND"


def test_nationstar_cathode_and_independent_drawings():
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    marks = json.loads((parts.ROOT / "rea" / (parts.STEM + ".legend.json")).read_text())["marks"]
    for ref, mpn in (("D1", "NCD0402R1"), ("D2", "NCD0402G1")):
        spec = data["pin_tables"][ref]
        assert spec["mpn"] == mpn
        assert spec["pins"]["1"] == dict(name="K", kind="passive", net="GND")
        assert spec["pins"]["2"] == dict(name="A", kind="passive", net=f"Net-({ref}-A)")
        assert [a["layer"] for a in marks if a["ref"] == ref + ".1"] == [face(ref)]
        drawing = data["land_patterns"]["Nationstar " + mpn]
        assert drawing["sha256"] == spec["sha256"] and drawing["tolerance_mm"] <= .005
        assert drawing["lands"]["1"] == {"at": [-.375, 0], "size": [.35, .5]}
        assert drawing["lands"]["2"] == {"at": [.375, 0], "size": [.35, .5]}


def test_tech_public_array_pinout_and_single_reference_land():
    from rea_hardware.gates.mask_web import Profile

    expected = {"ED7", "ED9", "ED10", "ED15", "ED17"}
    data = json.loads((parts.ROOT / "rea/parts-6l.json").read_text())
    drawing = data["land_patterns"]["TECH PUBLIC RCLAMP0524P DFN2510-10"]
    assert drawing["basis"] == "recommendation"
    assert drawing["parts"] == dict.fromkeys(expected, "C907837")
    assert drawing["bottom_refs"] == "any"
    assert drawing["coincident_pins"] == {"8": "3"}
    # h15g: lands 0.25 mm wide for JLCPCB, the maker has 0.20. The paste stays the maker's
    for n in set("124567") | {"9", "10"}:
        assert drawing["lands"][n]["size"] == [.25, .675] and drawing["separate_paste"][n] == dict(at=drawing["lands"][n]["at"], size=[.2, .675])
    assert drawing["lands"]["3"]["size"] == [.4, 1.55] and not {"3", "8"} & drawing["separate_paste"].keys()
    path = parts.ROOT / "rea/tau-zero-rpi-clone.mask-web.json"
    profile = Profile.model_validate_json(path.read_bytes())
    assert profile.minimum_mm >= .1 and profile.common_lands.keys() == expected
    for ref, common in profile.common_lands.items():
        table = data["pin_tables"][ref]
        assert table["sha256"] == drawing["sha256"] == common.sha256
        assert common.side == face(ref)
        assert common.size_mm == (.40, 1.55)
        assert common.net == "GND" and set(common.pins) == {"3", "8"}
        pins = table["pins"]
        # Channels 3 and 4 of ED17 protected line audio, which is dropped.
        spare = {"4", "5"} if ref == "ED17" else set()
        assert {n for n, p in pins.items() if p["net"] is None} == {"6", "7", "9", "10"} | spare
        assert {n for n, p in pins.items() if p["net"] == "GND"} == {"3", "8"}
        assert [pins[n]["name"] for n in "1245"] == ["I/O1", "I/O2", "I/O3", "I/O4"]
    lands = drawing["lands"]
    for i in range(1, 6):
        for pin, sign in ((i, 1), (11 - i, -1)):
            land = lands[str(pin)]
            assert land["at"] == [(i - 3) * .5, sign * (0.0 if i == 3 else .4375)]
            assert land["size"] == ([.4, 1.55] if i == 3 else [.25, .675])
