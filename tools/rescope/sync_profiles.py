"""Bring the placement-dependent fields of the rea/ manifests in line with the board.

Only the face of a part and the position of its pin 1 dot are read from the board. Part codes, supplier pads, drawings
and limits are never touched, and a part or dot that is missing stops the run. The dots are found by UUID, so a dot that
was not moved with its part stays wrong here and fails test_orientation_6l.py.
Run after a placement change: python tools/rescope/sync_profiles.py [--check]
"""
import argparse
import json
from pathlib import Path

from rea_hardware import kicad, sexpr as sx

ROOT = Path(__file__).resolve().parents[2]
STEM = "tau-zero-rpi-clone"


def update(root=ROOT):
    """{file name: (old, new)} for the three manifests."""
    pcb = root / "hardware" / f"{STEM}.kicad_pcb"
    fitted = {f.ref: f for f in kicad.load_board(pcb).footprints}
    dots = {sx.value(sx.child(o, "uuid")): o for o in sx.children(sx.load(pcb), "gr_circle")}
    side = {ref: "B" if f.side == "bottom" else "F" for ref, f in fitted.items()}
    result = {}

    def manifest(kind):
        name = f"{STEM}.{kind}.json"
        old = json.loads((root / "rea" / name).read_text())
        new = json.loads(json.dumps(old))
        result[name] = old, new
        return new

    for item in manifest("jlc-pads").values():
        bottom = [ref for ref in item["refs"] if side[ref] == "B"]
        item.pop("bottom_refs", None)
        if bottom:
            item["bottom_refs"] = bottom
    for ref, land in manifest("mask-web")["common_lands"].items():
        land["side"] = side[ref]
    for mark in manifest("legend")["marks"]:
        ref, pin = mark["ref"].rsplit(".", 1)
        center = sx.child(dots[mark["uuid"]], "center")
        mark.update(layer=side[ref], xy=[round(sx.num(center, i), 6) for i in (1, 2)],
                    pad=[round(v, 6) for v in fitted[ref].pad_xy[pin]])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true", help="report stale manifests without writing")
    args = parser.parse_args()
    stale = [name for name, (old, new) in update(args.root).items() if old != new]
    print("stale:", ", ".join(stale) or "none")
    if args.check:
        raise SystemExit(1 if stale else 0)
    for name in stale:
        path = args.root / "rea" / name
        path.write_text(json.dumps(update(args.root)[name][1], indent=2, ensure_ascii=False) + "\n")
