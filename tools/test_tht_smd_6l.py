"""The record of SMD parts beside plated lands: a new or closer part fails, and so does a joint nobody described."""
import json

import pytest

from rescope import tht_smd as ts

JOINTS = {"J1": {"joint": "pins", "process": "by hand"}}


def row(smd, tht, gap, side="B.Cu", band="below_min"):
    return dict(smd=smd, tht=tht, gap_mm=gap, side=side, band=band)


def record():
    return dict(under_mm=2.03, joints=JOINTS, parts={})


def test_the_nearest_land_of_a_part_counts_and_the_review_band_does_not():
    rows = [row("R1.1", "J1.3", .9), row("R1.2", "J1.3", .5), row("R1.2", "J1.4", 1.), row("R2.1", "J1.4", 2.5, band="review"),
            row("R1.1", "J1.3", 1.4, side="F.Cu")]
    assert ts.measured(rows) == {"R1 B.Cu": {"J1.3": .5, "J1.4": 1.}, "R1 F.Cu": {"J1.3": 1.4}}


@pytest.mark.parametrize("parts, word", [
    ({"R9 B.Cu": {"J1.3": .5}}, "R9 B.Cu beside J1.3: 0.5 mm, not in the record"),
    ({"R1 F.Cu": {"J1.3": .9}}, "R1 F.Cu beside J1.3: 0.9 mm, not in the record"),
    ({"R1 B.Cu": {"J1.4": .9}}, "R1 B.Cu beside J1.4: 0.9 mm, not in the record"),
    ({"R1 B.Cu": {"J1.3": .499}}, "R1 B.Cu beside J1.3: 0.499 mm, recorded 0.5"),
])
def test_a_new_or_closer_part_fails(parts, word):
    bad, _ = ts.compare(parts, record() | {"parts": {"R1 B.Cu": {"J1.3": .5}}}, 2.03)
    assert len(bad) == 1 and word in bad[0]


def test_the_same_place_passes_and_a_part_that_moved_away_is_a_note():
    rec = record() | {"parts": {"R1 B.Cu": {"J1.3": .5}, "R2 B.Cu": {"J1.4": 1.}}}
    bad, gone = ts.compare({"R1 B.Cu": {"J1.3": .5}}, rec, 2.03)
    assert bad == [] and gone == ["R2 B.Cu beside J1.4"]
    bad, gone = ts.compare({"R1 B.Cu": {"J1.3": .7}}, rec, 2.03)
    assert bad == [] and "R1 B.Cu beside J1.3" in gone


@pytest.mark.parametrize("joints", [{}, {"J1": {"joint": "pins"}}, {"J1": {"joint": "pins", "process": " "}}])
def test_a_joint_without_its_process_fails(joints):
    rec = dict(under_mm=2.03, joints=joints, parts={"R1 B.Cu": {"J1.3": .5}})
    bad, _ = ts.compare({"R1 B.Cu": {"J1.3": .5}}, rec, 2.03)
    assert bad == ["J1: joint and process are not described"]


def test_a_record_for_another_distance_fails():
    bad, _ = ts.compare({}, record() | {"under_mm": 1.5}, 2.03)
    assert bad == ["the record is for parts under 1.5 mm, the check looks under 2.03 mm"]


def test_distances_are_rounded_down():
    assert ts.measured([row("R1.1", "J1.3", .5009)]) == {"R1 B.Cu": {"J1.3": .5}}


def test_a_plain_run_never_writes(tmp_path, monkeypatch):
    path = tmp_path / "record.json"
    path.write_text(json.dumps(record()))
    before = path.read_bytes()
    monkeypatch.setattr(ts, "RECORD", path)
    monkeypatch.setattr(ts, "read", lambda pcb: ({"R1 B.Cu": {"J1.3": .5}}, 2.03))
    assert ts.main([]) == 1 and path.read_bytes() == before
    assert ts.main(["--write"]) == 0 and json.loads(path.read_text())["parts"] == {"R1 B.Cu": {"J1.3": .5}}
    assert ts.main([]) == 0


def test_write_does_not_invent_a_joint(tmp_path, monkeypatch):
    path = tmp_path / "record.json"
    path.write_text(json.dumps(record()))
    before = path.read_bytes()
    monkeypatch.setattr(ts, "RECORD", path)
    monkeypatch.setattr(ts, "read", lambda pcb: ({"R1 B.Cu": {"J7.3": .5}}, 2.03))
    assert ts.main(["--write"]) == 1 and path.read_bytes() == before


@pytest.mark.parametrize("now", [{"R1 B.Cu": {"J1.3": .7}}, {}])
def test_for_a_release_the_record_is_the_board(tmp_path, monkeypatch, now):
    from release import AUDITS

    path = tmp_path / "record.json"
    path.write_text(json.dumps(record() | {"parts": {"R1 B.Cu": {"J1.3": .5}}}))
    monkeypatch.setattr(ts, "RECORD", path)
    monkeypatch.setattr(ts, "read", lambda pcb: (now, 2.03))
    assert ts.main([]) == 0 and ts.main(["--exact"]) == 1
    assert "rescope/tht_smd.py --exact" in AUDITS
