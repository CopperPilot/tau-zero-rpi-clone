"""The numbers in docs/fab/ddr-limits/TIMING.md come from tools/rescope/ddr_timing.py."""
from pathlib import Path

import yaml

from rescope import ddr_timing as t

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "docs/fab/ddr-limits/TIMING.md").read_text()


def test_document_has_the_calculated_numbers():
    for lo, hi, _ in t.K14["bytes"].values():
        assert "**{:.0f} / {:.0f}**".format(*t.write(lo, hi)) in TEXT
    assert "**{:.0f} / {:.0f}**".format(*(t.read(lo, hi) for lo, hi, _ in t.K14["bytes"].values())) in TEXT
    assert "**{:.0f} / {:.0f}**".format(*t.command(*t.K14["ca"])) in TEXT


def test_more_skew_leaves_less():
    assert t.write(-20, 0)[1] < t.write(-10, 0)[1] and t.write(0, 20)[0] < t.write(0, 10)[0]
    assert t.read(-20, 5) < t.read(-10, 5) and t.command(0, 30)[0] < t.command(0, 0)[0]


def test_limit_is_unchanged():
    def groups(node):
        if isinstance(node, dict):
            if "tolerance_mm" in node:
                yield node.get("name"), node["tolerance_mm"]
            node = list(node.values())
        for item in node if isinstance(node, list) else ():
            yield from groups(item)
    found = dict(groups(yaml.safe_load((ROOT / "rea/spec.yaml").read_text())))
    assert found["DDR_BYTE0"] == found["DDR_BYTE1"] == 1.25
