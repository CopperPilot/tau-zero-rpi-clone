"""A lower-priority pour does not cut the DDR reference plane; an equal or higher one does."""
import pytest
from rea_hardware import hispeed, sexpr as sx


def zone(net, prio, x0, x1):
    pts = f"(xy {x0} 0) (xy {x1} 0) (xy {x1} 10) (xy {x0} 10)"
    return f'(zone (net_name "{net}") (layer "In4.Cu") (priority {prio}) (polygon (pts {pts})))'


@pytest.mark.parametrize("other, clear", [(97, 100.0), (105, 100.0), (107, 50.0)])
def test_only_higher_priority_pour_cuts(tmp_path, other, clear):
    f = tmp_path / "b.kicad_pcb"
    f.write_text(f'(kicad_pcb {zone("+1V35_VCC_DRAM", 105, 0, 10)} {zone("+3V3", other, 5, 20)})')
    z = {n: g for _, n, g, _ in hispeed.load_poured_zones(sx.load(f), ["B.Cu", "In4.Cu"])}
    assert z["+1V35_VCC_DRAM"].area == pytest.approx(clear)
    lost = z["+1V35_VCC_DRAM"].intersection(z["+3V3"]).area
    assert lost == pytest.approx(50.0 if other == 105 else 0.0)  # equal priority: still an overlap, so still a cut
