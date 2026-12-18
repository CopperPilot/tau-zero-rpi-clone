"""Check the engineering exporter against the actual board plus isolated faults."""

import json
from unittest import TestCase
from unittest.mock import patch

from check_kicad import review_rules
from review_package import ROOT, SLUG, build, export_spec, routing


class EngineeringExportTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = routing.load(ROOT / "hardware" / (SLUG + ".kicad_pcb"))
        cls.cfg = json.loads((ROOT / "rea/critical.json").read_bytes())

    def test_selected_hardware(self):
        spec = export_spec(self.board, self.cfg)
        self.assertEqual(len(spec["board"]["placement"]), 6)
        self.assertEqual(spec["fab"]["assembly_sides"], ["top"])
        self.assertEqual(spec["fab"]["hdi"], "1+N+1")

    def test_interface_rotation(self):
        x, y, rot, layer = self.board.footprints["DP40"]
        with patch.dict(self.board.footprints, DP40=(x, y, rot + 180, layer)):
            with self.assertRaisesRegex(ValueError, "DP40"):
                export_spec(self.board, self.cfg)

    def test_small_drill_and_thin_trace(self):
        for obj, key in [(self.board.vias[0], "drill"), (self.board.tracks[0], "w")]:
            with patch.object(obj, key, 0.07), self.assertRaises(ValueError):
                export_spec(self.board, self.cfg)

    def test_exclusion_and_ignored_rule(self):
        config = json.loads((ROOT / "hardware" / (SLUG + ".kicad_pro")).read_bytes())
        review_rules(config)
        with (
            patch.dict(config["erc"]["rule_severities"], pin_to_pin="ignore"),
            self.assertRaises(SystemExit),
        ):
            review_rules(config)
        with (
            patch.dict(config["board"]["design_settings"], drc_exclusions=["warning"]),
            self.assertRaises(SystemExit),
        ):
            review_rules(config)

    def test_no_writes_under_repo(self):
        with self.assertRaises(ValueError):
            build(ROOT / "fab")


def test_plot_timestamp_comparison_keeps_copper_and_version():
    from compare_review import STAMP

    data = (b"%TF.CreationDate,2026-12-18T12:58:55+05:30*%\n"
            b"G04 Created by KiCad (PCBNEW 10.0) date 2026-12-18 12:58:55*\n"
            b"X1232026Y442020D01*\n")

    def norm(v):
        return STAMP.sub(rb"\g<1><date>", v)

    assert norm(data) == norm(data.replace(b"12:58:55", b"12:09:42"))
    for changed in [data.replace(b"10.0", b"10.1"), data.replace(b"D01", b"D02"), data[:-1]]:
        assert norm(data) != norm(changed)
