"""The list of what is set by hand in the package and in the release run: rescope/set_by_hand.py."""
import jlc_angles
import release
from rescope import control_paths, edge_rails, set_by_hand


def text(rows):
    return "\n".join(" | ".join(r) for r in rows)


def test_every_table_is_in_the_list():
    rows = set_by_hand.rows()
    said = text(rows)
    assert all(len(r) == 4 and all(isinstance(c, str) and c for c in r) for r in rows)
    for name in [*control_paths.UNUSED, *edge_rails.OVERHANG, *release.PROVES, "R0.01", "bga_neckdown", "escape_pour_spacing", "rea/evidence", *jlc_angles.BOTTOM_TURN, *jlc_angles.HALF_TURN, *release.NOT_OURS, *release.INFORMATION, "ED11.5", "DP40 (40-pin header)", "Route all four board edges", "TF1"]:
        assert name in said, name
    waived = release.re.findall(r"^\| *(\d+) ACCEPTED", (release.ROOT / "docs/WAIVERS.md").read_text(), release.re.M)
    assert [r[1].split(":")[0] for r in rows if r[1].startswith("row ")] == [f"row {n}" for n in waived]
    assert "NOT ENTERED" not in said


def test_every_table_with_a_board_mark_says_whether_its_figures_are_compared():
    import test_waiver_rows_6l
    mark, = [m for m in test_waiver_rows_6l.test_the_tables_of_the_copper_were_calculated_on_this_board.pytestmark if m.name == "parametrize"]
    assert {f"{name} {heading}".strip(" .") for name, heading in mark.args[1]} == set(set_by_hand.TABLES)


def test_paste_that_is_set_for_a_footprint_in_use_is_named(tmp_path):
    lib = tmp_path / "hardware/lcsc.pretty"
    lib.mkdir(parents=True)
    (tmp_path / "hardware/a.kicad_sch").write_text('(property "Footprint" "lcsc:BGA") (property "Footprint" "lcsc:QFN") (property "Footprint" "lcsc:PLAIN") (property "Footprint" "own:SON")')
    own = tmp_path / "hardware/libs/own.pretty"
    own.mkdir(parents=True)
    window = '(pad "" smd rect (at 0 0) (size 1 1) (layers "F.Paste"))'
    land = '(pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask" "F.Paste"))'
    for name, body in (("BGA", "(solder_paste_margin 0.022)" + land), ("QFN", land + 4 * window), ("PLAIN", land), ("NOT_USED", window)):
        (own / f"{name}.kicad_mod").write_text(f'(footprint "{name}" {window})')     # the same name in another library is another footprint
        (lib / f"{name}.kicad_mod").write_text(f'(footprint "{name}" {body})')
    (own / "SON.kicad_mod").write_text(f'(footprint "SON" {land} {window})')
    assert dict(set_by_hand.stencil(tmp_path)) == {"BGA": "paste margin 0.022 mm", "QFN": "4 openings of their own", "SON": "1 openings of their own"}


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
