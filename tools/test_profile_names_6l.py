"""Every part and pin that a profile in rea/ names exists in the schematic. A misspelt one is a check of nothing."""
import json
import re

import pytest
import yaml

from rescope.make_critical import ROOT, STEM, Design

SCH = Design(ROOT / f"hardware/{STEM}.kicad_sch")
REFS = {p.split(".")[0] for p in SCH.net}
PIN = re.compile(r"[A-Z]{1,5}\d{1,3}\.[A-Z]{0,2}\d{1,2}[A-Z]?\d{0,2}")
FILES = sorted(p.name for p in (ROOT / "rea").iterdir() if p.suffix in (".json", ".yaml"))


def strings(node):
    """Every key and text of a profile."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)
    elif isinstance(node, str):
        yield node


def unknown(profile):
    """Pins such as U9.B1, also the two of a route "U9.B1-C50.1", and parts named in a "parts" or "refs" section, that the schematic lacks."""
    out = set()
    for text in strings(profile):
        ends = re.split("[-@]", text)
        if PIN.fullmatch(ends[0]):  # not the P0.40 inside the name of a footprint
            out.update(e for e in ends if PIN.fullmatch(e) and e not in SCH.net)

    def parts(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "parts" and isinstance(v, dict):
                    out.update(r for r in v if re.fullmatch(r"[A-Z]{1,5}\d{1,3}", r) and not re.fullmatch(r"C\d{4,}", r) and r not in REFS)
                if k == "refs" and isinstance(v, list):
                    out.update(r for r in v if r not in REFS)
                parts(v)
        elif isinstance(node, list):
            for v in node:
                parts(v)
    parts(profile)
    return out


def load(name):
    text = (ROOT / "rea" / name).read_text()
    return yaml.safe_load(text) if name.endswith(".yaml") else json.loads(text)


@pytest.mark.parametrize("name", FILES)
def test_every_name_exists(name):
    assert not unknown(load(name))


def test_a_misspelt_name_is_found():
    row = {"switches": {"U9": {"local": {"U9.B1": {"hot": "CU9.1", "cold": "CU9.2"}}}}, "routes": {"U9.B1-C599.1": {}}, "lands": {"a": {"parts": {"R599": "C1"}}}}
    assert unknown(row) == {"CU9.1", "CU9.2", "C599.1", "R599"}
