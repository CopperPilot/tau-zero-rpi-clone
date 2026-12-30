"""The spacer that README asks for stands clear of the parts on the back (owner condition of 30 Dec)."""
from pathlib import Path

from rescope import spacer


def test_the_size_is_that_of_the_readme():
    text = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    assert f"at most {spacer.LONG:g} mm long and {spacer.DEEP:g} mm wide" in text


def test_place_and_distance():
    for y, want in ((116.49, (140.5, 114., 156.5, 120.)), (93.5, (140.5, 90., 156.5, 96.))):
        assert spacer.place([124.37, 172.63], [y - 1.27, y + 1.27], 90., 120.) == want
    area = (0., 0., 16., 6.)
    assert spacer.distance((3., 3., 4., 4.), area) == 0            # inside
    assert spacer.distance((-5., -5., 20., 20.), area) == 0        # all round it
    assert spacer.distance((19., 10., 20., 11.), area) == 5        # over the corner
