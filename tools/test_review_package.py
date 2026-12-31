"""The KiCad settings behind the release check, and the comparison of two factory exports."""
import json
from pathlib import Path

import pytest
from check_kicad import NAME, ROOT, custom_rules, review_rules

HARDWARE = Path(ROOT) / "hardware"


def test_exclusion_and_ignored_rule():
    config = json.loads((HARDWARE / f"{NAME}.kicad_pro").read_text())
    board = config["board"]["design_settings"]
    ours = board["rules"]["min_silk_clearance"]
    board["rules"]["min_silk_clearance"] = .10
    review_rules(config)
    for part, change in ((config["erc"]["rule_severities"], {"pin_to_pin": "ignore"}), (board, {"drc_exclusions": ["warning"]}),
                         (board["rules"], {"min_silk_clearance": .05})):
        before = dict(part)
        part.update(change)
        with pytest.raises(SystemExit):
            review_rules(config)
        part.clear()
        part.update(before)
    assert ours >= .10, f"The project asks for {ours} mm silkscreen clearance"


def test_custom_rules_cannot_go_below_the_process():
    text = (HARDWARE / f"{NAME}.kicad_dru").read_text()
    assert "no_hdi_vias" in custom_rules(text)
    for old, new in (("(min 0.075mm)", "(min 0.05mm)"), ("clearance (min 0.09mm)", "clearance (min 0.08mm)"),
                     ('(rule "no_hdi_vias"', '(rule "no_hdi_vias" (severity ignore)'), ("disallow via", "assertion via"),
                     ("clearance (min 0.09mm)", "clearance (opt 0.09mm)"),
                     ("hole_clearance (min 0.28mm)", "hole_clearance (min 0.27mm)")):
        assert old in text
        with pytest.raises(SystemExit):
            custom_rules(text.replace(old, new, 1))


def test_plot_timestamp_comparison_keeps_copper_and_version():
    from review_package import STAMP

    data = (b"%TF.CreationDate,2026-12-18T12:58:55+05:30*%\n"
            b"G04 Created by KiCad (PCBNEW 10.0) date 2026-12-18 12:58:55*\n"
            b"X1232026Y442020D01*\n")

    def norm(v):
        return STAMP.sub(rb"\g<1><date>", v)

    assert norm(data) == norm(data.replace(b"12:58:55", b"12:09:42"))
    for changed in [data.replace(b"10.0", b"10.1"), data.replace(b"D01", b"D02"), data[:-1]]:
        assert norm(data) != norm(changed)
