"""The list of what is set by hand in the package and in the release run: rescope/set_by_hand.py."""
import jlc_angles
import release
from rescope import set_by_hand


def text(rows):
    return "\n".join(" | ".join(r) for r in rows)


def test_every_table_is_in_the_list():
    rows = set_by_hand.rows()
    said = text(rows)
    assert all(len(r) == 4 and all(isinstance(c, str) and c for c in r) for r in rows)
    for name in [*jlc_angles.BOTTOM_TURN, *jlc_angles.HALF_TURN, *release.NOT_OURS, *release.INFORMATION, "ED11.5", "DP40 (40-pin header)", "Route all four board edges", "TF1"]:
        assert name in said, name
    waived = release.re.findall(r"^\| *(\d+) ACCEPTED", (release.ROOT / "docs/WAIVERS.md").read_text(), release.re.M)
    assert [r[1].split(":")[0] for r in rows if r[1].startswith("row ")] == [f"row {n}" for n in waived]
    assert "NOT ENTERED" not in said


def test_a_new_entry_shows_up_and_without_a_source_the_run_fails(tmp_path, monkeypatch):
    monkeypatch.setitem(jlc_angles.BOTTOM_TURN, "C1", 90)
    (tmp_path / "out").mkdir()
    rel = release.Release(release.ROOT, tmp_path / "out", tmp_path)
    release.by_hand(rel)
    assert not rel.rows[-1].ok and "C1" in rel.rows[-1].result
    rel.write([])
    assert "| CPL | C1 | turned by 90 degrees" in (rel.out / "RELEASE.md").read_text()


def test_without_the_list_the_run_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(set_by_hand, "rows", lambda root: 1 / 0)
    rel = release.Release(release.ROOT, tmp_path, tmp_path)
    release.by_hand(rel)
    assert not rel.rows[-1].ok
