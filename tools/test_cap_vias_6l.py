"""tools/rescope/cap_vias.py and its limits in answers.py: which capacitor may be answered by a row, and which never."""
import pytest

from rescope import answers as an
from rescope import cap_vias, limits

GND, IO, CPU, DRAM = "GND", "+3V3_VCC_IO", "+0V9_VDD_CPU", "+1V35_VCC_DRAM"


@pytest.mark.parametrize("rail, uF, net, name", [
    (IO, .1, IO, "decoupling.io.supply_via_mm"), (IO, 1., GND, "decoupling.io.gnd_via_mm"), ("+3V3", 10., "+3V3", "decoupling.bulk.supply_via_mm"),
    (CPU, .1, CPU, None), ("+0V9_VDD_SYS", .1, GND, None), (DRAM, 10., DRAM, None), ("+3V3", None, "+3V3", None)])
def test_supply_ground_and_bulk_have_their_own_limit_and_core_rails_none(rail, uF, net, name):
    assert cap_vias.limit_name(rail, uF, net) == name


def answer(ref, net, waived):
    out = an.Answers(waived=waived, pcb="none.kicad_pcb")
    out.__dict__["vias"] = ({("CS18", IO): 1.72, ("CS18", GND): .28, ("CS17", IO): .55, ("CS17", GND): 1.04, ("CS19", IO): None, ("CP10", DRAM): 3.86, ("CP10", GND): .1},
                            {"CS18": (IO, .1), "CS17": (IO, .1), "CS19": (IO, .1), "CP10": (DRAM, 10.)})
    said = out.waiver("board.decoupling", ref, f"{ref} {net} pad has no via contacting refilled copper within 0.7 mm (nearest 9.17 mm)")
    return bool(said and said[0])


def test_a_row_answers_only_its_own_kind_and_only_up_to_its_value():
    supply, ground, every = "decoupling.io.supply_via_mm", "decoupling.io.gnd_via_mm", {f"decoupling.{k}.{n}_via_mm": 99. for k in ("io", "bulk") for n in ("supply", "gnd")}
    assert not answer("CS18", IO, {}) and answer("CS18", IO, {supply: 1.75}) and not answer("CS18", IO, {supply: 1.71}) and not answer("CS18", IO, {ground: 9.})
    assert answer("CS17", GND, {ground: 1.05}) and not answer("CS17", GND, {supply: 9.})
    assert not answer("CS19", IO, every)       # no via found: nothing to accept
    assert not answer("CP10", DRAM, every)     # the output capacitor of DCDC3 stands on the face opposite LP3 and needs its vias


def test_no_row_is_in_force():
    assert not [name for name in limits.waived() if name.startswith("decoupling.")]
