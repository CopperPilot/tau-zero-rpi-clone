"""The antenna needs its ground loop: strip, slit and feed patch of the makers' drawings (tools/rescope/antenna.py, loop)."""
import re
import shutil
import sys
from pathlib import Path

import pytest

from rea_hardware import routing

if __package__:
    from .rescope import antenna, same_net
else:
    from rescope import antenna, same_net

FEED = "/Wi-Fi BT AP6212/ANT_FEED"


def cut(text, kind, uuid):
    text, n = re.subn(r"\n\t\(" + kind + r"\b(?:(?!\n\t\)).)*?\(uuid \"" + uuid + r"\"\)(?:(?!\n\t\)).)*?\n\t\)", "", text, flags=re.S)
    assert n == 1, (kind, uuid)
    return text


def own_loop(board):
    """Copper of the board itself at the place of the loop, as (kind, uuid): GND along the strip and the slit, its vias at the far end, the wide tracks of the patch."""
    for t in board.tracks:
        (x, y), (u, v) = t.a, t.b
        if t.layer == "F.Cu" and max(y, v) < 91.8 and (
                t.net == "GND" and max(y, v) < 90.8 and max(x, u) > 146.1 or t.net == FEED and t.w > .2 and min(x, u) > 145.5 and max(x, u) < 147):
            yield "segment", t.uuid
    for v in board.vias:
        if v.net == "GND" and 149.5 < v.x < 152.5 and v.y < 92.5:
            yield "via", v.uuid


def draw(source, target, *, strip=.4, start=146.78, near=146.12, end=151.4, vias=((151.3, 90.5), (151.3, 91.0)), joined=False, patch=(91.15, 91.35, 91.55), extra=()):
    """A copy of a board whose antenna stands as on D (centre 146.45, 90.85, on the front), with the drawn copper
    in place of its own loop, if it has one.

    Fills are not redone and other nets are not moved: on the committed board the strip crosses the via of TYPEC2_CC2 at (150.92, 90.52).
    """
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(source.with_suffix(ext), target.with_suffix(ext))
    text = source.read_text()
    for kind, uuid in own_loop(routing.load(source)):               # otherwise the board's own loop hides a planted fault
        text = cut(text, kind, uuid)
    items = [("GND", (start, 90.5), (end, 90.5), strip)] if strip else []
    items += [("GND", (near, 90.5), (145.28, 90.5), .4), ("GND", (145.28, 90.5), (145.2305, 90.5505), .4)]
    items += [("GND", (near, 90.5), (start, 90.5), .3)] if joined else []
    items += [("GND", vias[0], v, .3) for v in vias[1:]] if strip else []
    items += [(FEED, (145.6, y), (146.85, y), .3) for y in patch] + list(extra)
    new = "".join(f'\t(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {w}) (layer "F.Cu") (net "{net}") (uuid "00000000-0000-4000-8000-{k:012d}"))\n'
                  for k, (net, a, b, w) in enumerate(items))
    new += "".join(f'\t(via (at {x} {y}) (size 0.4) (drill 0.2) (layers "F.Cu" "B.Cu") (net "GND") (uuid "00000000-0000-4000-8000-{k + 900:012d}"))\n'
                   for k, (x, y) in enumerate(vias))
    target.write_text(text.rstrip()[:-1] + new + ")\n")
    return target


def judged(pcb):
    out = antenna.screen(pcb)
    return [f["message"] for f in out["findings"]], out["metrics"]["loop"]


def loop_only(messages):
    return [m for m in messages if any(k in m for k in ("strip", "slit", "patch", "ground vias"))]


def base_messages():
    """What the committed board fails apart from the loop. The new copper must add nothing and may cure nothing else."""
    return [m for m in judged(antenna.BOARD)[0] if m not in loop_only(judged(antenna.BOARD)[0])]


@pytest.fixture
def board(tmp_path):
    frame = antenna.Frame.of(antenna.BOARD, "ANT1")
    if (frame.x, frame.y, frame.layer) != (146.45, 90.85, "F.Cu"):
        pytest.skip("The drawn copper of this test is for the antenna place of layout D")
    return lambda **kw: draw(antenna.BOARD, tmp_path / "b.kicad_pcb", **kw)


def test_the_board_has_the_loop():
    messages, _ = judged(antenna.BOARD)
    assert not loop_only(messages), messages


def test_drawn_loop_passes(board):
    messages, row = judged(board())
    assert not loop_only(messages), messages
    assert row["slit_mm2"] == row["track_slit_mm2"] == 0 and row["strip_vias"] == 2 and row["near_vias"] >= 1 and row["gap_mm"] == .3
    assert row["strip_width_mm"] == [.4, .4]
    assert messages == base_messages(), messages


@pytest.mark.parametrize("change, words", [
    (dict(strip=0, vias=()), ["ground vias", "narrowest"]),
    (dict(joined=True), ["slit"]),
    (dict(start=146.6), ["slit"]),
    (dict(start=146.7), ["slit of 0.25 mm"]),
    (dict(near=146.2), ["slit of 0.25 mm"]),
    (dict(strip=.3), ["narrowest"]),
    (dict(vias=((151.3, 90.5),)), ["ground vias"]),
    (dict(end=149.), ["ground vias", "narrowest"]),
    (dict(extra=[("GND", (148., 90.45), (149., 90.45), .5)]), ["changes its width"]),
    (dict(patch=()), ["feed patch"]),
    (dict(patch=(91.15, 91.35)), ["feed patch"]),
    (dict(extra=[(FEED, (146., 91.05), (146.8, 91.05), .2)]), ["between the feed patch"]),
])
def test_each_fault_is_seen(board, change, words):
    messages = " | ".join(judged(board(**change))[0])
    assert all(w in messages for w in words), messages


def test_the_drawn_slit_meets_jlcs_row(board):
    runs, _ = same_net.measure(board())
    assert not [r for r in runs if r["net"] == "GND" and r["layer"] == "F.Cu" and 146 < r["at"][0] < 147 and r["at"][1] < 91], runs


def test_other_copper_in_the_window_still_fails(board):
    messages, _ = judged(board(extra=[("GND", (148., 92.), (149., 92.), .2)]))
    assert any("unexpected copper" in m for m in messages)


if __name__ == "__main__":
    print("\n".join(judged(Path(sys.argv[1]))[0]) or "PASS")
