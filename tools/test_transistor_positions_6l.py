"""Transistor terminals by where the lead sits, not by its number. Makers number the same package differently."""
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

HW = Path(__file__).resolve().parents[1] / "hardware"
# Seen from above the part, turned so the single lead is on top: (bottom left, bottom right, top).
# 2SK3018: Rohm, 2SK3018 Rev.B p1, UMT3: (1) source bottom right, (2) gate bottom left, (3) drain.
# AO3401A: Alpha & Omega, Rev 3.1 p1, SOT23 top view: gate bottom left, source bottom right, drain.
LEADS = {"Q2": "GSD", "Q4": "GSD", "Q5": "GSD"}


def by_position(footprint):
    """{(bottom left, bottom right, top): pad number} of a three-lead footprint, front side, KiCad y down."""
    lib, name = footprint.split(":")
    text = (HW / f"{lib}.pretty" / f"{name}.kicad_mod").read_text()
    pads = {n: (float(x), -float(y)) for n, x, y in
            re.findall(r'\(pad "?(\w+)"? smd.*?\(at (-?[\d.]+) (-?[\d.]+)', text, re.S)}
    assert len(pads) == 3, (footprint, pads)
    def far(n):
        return min((pads[n][0] - pads[m][0]) ** 2 + (pads[n][1] - pads[m][1]) ** 2 for m in pads if m != n)
    top = max(pads, key=far)
    a, b = (n for n in pads if n != top)
    ux, uy = (pads[top][i] - (pads[a][i] + pads[b][i]) / 2 for i in (0, 1))
    # With the single lead up, right is (uy, -ux).
    left, right = sorted((a, b), key=lambda n: pads[n][0] * uy - pads[n][1] * ux)
    return left, right, top


@pytest.fixture(scope="module")
def netlist(tmp_path_factory):
    out = tmp_path_factory.mktemp("net") / "n.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out,
                    HW / "tau-zero-rpi-clone.kicad_sch"], check=True, capture_output=True)
    return ET.parse(out)


def nodes(netlist, ref):
    return {n.get("pin"): (n.get("pinfunction").split("_")[0], net.get("name").split("/")[-1])
            for net in netlist.iter("net") for n in net.iter("node") if n.get("ref") == ref}


@pytest.mark.parametrize("ref", LEADS)
def test_every_lead_lands_on_its_own_terminal(netlist, ref):
    comp = next(c for c in netlist.iter("comp") if c.get("ref") == ref)
    pins = nodes(netlist, ref)
    assert "".join(pins[p][0] for p in by_position(comp.findtext("footprint"))) == LEADS[ref]


@pytest.mark.parametrize("ref, low, high", [("Q4", "HSCL", "HDMI_SCL"), ("Q5", "HSDA", "HDMI_SDA")])
def test_ddc_shifter_gate_sits_on_the_low_side_supply(netlist, ref, low, high):
    """Gate on 3.3 V, source on the SoC side, drain on the 5 V side."""
    comp = next(c for c in netlist.iter("comp") if c.get("ref") == ref)
    pins = nodes(netlist, ref)
    assert [pins[p][1] for p in by_position(comp.findtext("footprint"))] == ["+3V3_VCC_IO", low, high]


def test_the_stock_and_the_project_footprint_are_mirrored():
    """The trap: the stock SOT-323 has pad 1 bottom left, the project's own one has pad 2 there."""
    assert by_position("lcsc:SOT-323_L2.0-W1.3-P1.30-LS2.1-TR") == ("2", "1", "3")
