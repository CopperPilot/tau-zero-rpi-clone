"""tools/review_drafts.py: a draft never counts as a review, no part with a direction lacks its data sheet row, and every file a draft names exists."""
import json

import pytest

import jlc_preview as jp
import review_drafts as rd
from rea_hardware.gates import checklist

PCB = rd.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    board = jp.routing.load(PCB)
    unfitted = {f.ref for f in rd.kicad.load_board(PCB).footprints if f.dnp}
    refs = [r for r in jp.pin_names(PCB.with_suffix(".kicad_sch")) if r in board.footprints and r not in unfitted and not r.startswith(("TP", "FID")) and (not r.startswith("H") or r == "HDMI1")]
    cpl = tmp_path_factory.mktemp("cpl") / "cpl.csv"
    cpl.write_text("Designator,Layer,Rotation\n" + "".join(f"{r},{'Top' if board.footprints[r][3] == 'F.Cu' else 'Bottom'},{board.footprints[r][2] % 360}\n" for r in refs))
    return rd.drafts(PCB, cpl)


def test_every_design_item_has_one_and_says_draft(pages):
    items = {i["id"] for i in json.loads((rd.ROOT / "rea/checklist.json").read_text()) if i["stage"] == "design"}
    assert set(pages) == items and all("DRAFT, NOT SIGNED" in text and "Reviewer: ____" in text for text in pages.values())


def test_a_draft_in_the_repository_is_never_signed():
    for path in rd.OUT.glob("*.md"):
        if "DRAFT, NOT SIGNED" in path.read_text():
            assert not path.with_suffix(".json").exists(), path.name
            assert checklist._status(rd.OUT, type("Item", (), dict(id=path.stem)), "x") == "missing"


def test_every_part_with_a_direction_has_its_sheet_and_picture(pages):
    text = pages["02.06"]
    for ref in ("U1", "UD1", "UW1", "J1", "DP40", "D1", "D2", "D17", "CP26", "XS1", "YW1", "Y3", "ANT1", *(f"ED{n}" for n in range(20, 28))):
        row, = [line for line in text.splitlines() if line.startswith(f"| {ref} | C")]
        assert f"| {ref}.png |" in row and row.count("|") == 12
    assert "NCD0402R1 |" in text and "NCD0402G1 |" in text
    need = text.split("## Need the picture")[1].split("## Parts that may")[0]
    first = next(line for line in need.splitlines() if line.startswith("U10") or ", U10" in line)
    assert {"U2", "U4", "U5", "U9", "Y3", "Q4", "Q5", "DP40", "J1"} <= set(first.split(". ")[0].split(", ")) and "Q4 and Q5: a wrong view swaps gate and source" in need
    assert all(f"ED{n}" in need for n in (7, 9, 10, 15, 17, *range(20, 28))) and "TF1" in need and "Reel orientation" in need and "Top mark" in need
    assert "stale file" not in text


def test_named_files_exist():
    for item, (state, files, command, missing) in rd.MAP.items():
        assert state in {"ready", "partly", "none"} and missing
        assert all((rd.ROOT / f).exists() for f in files), item
        for part in command.split(";"):
            words = part.split()
            assert len(words) < 2 or not words[1].startswith(("tools/", "firmware/")) or (rd.ROOT / words[1]).exists(), (item, part)


def test_ranges_and_new_codes():
    row = "| ED20-ED22, U9 (new) | C1 | X | f | PASS | sheet p1 | n | PASS. top |\n"
    assert set(rd.audit(row)) == {"ED20", "ED21", "ED22", "U9"}
