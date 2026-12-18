"""Replay a bounded clock/flash experiment from trial N with system Python and KiCad 10."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess

import pcbnew as k


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(src, out, variant):
    recipes = Path(__file__).resolve().parents[1] / "docs/compact-radio/checks/v233"
    delta = json.loads((recipes / f"{variant}-recipe.json").read_text())
    board, = (src / "hardware").glob("*.kicad_pcb")
    if digest(board) != delta["source"]:
        raise ValueError("Expected the original trial N board, without prior clock shifts")
    out.mkdir(parents=True, exist_ok=False)
    hw = out / "hardware"
    shutil.copytree(board.parent, hw, ignore=shutil.ignore_patterns("*.lck", "*.kicad_prl"))
    path = hw / board.name
    b = k.LoadBoard(str(path))
    copper = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
    for ref, xy in delta["positions_nm"].items():
        b.FindFootprintByReference(ref).SetPosition(k.VECTOR2I(*xy))
    for uid, (a, z) in delta["edits_nm"].items():
        item = copper[uid]
        if isinstance(item, k.PCB_VIA):
            if a != z:
                raise ValueError(uid)
            item.SetPosition(k.VECTOR2I(*a))
        else:
            item.SetStart(k.VECTOR2I(*a))
            item.SetEnd(k.VECTOR2I(*z))
    for uid in delta["delete"]:
        b.Remove(copper[uid])
    for uid, (name, layer, width, a, z, drill) in delta["add"].items():
        if drill or uid in copper:
            raise ValueError(uid)
        item = k.PCB_TRACK(b)
        item.m_Uuid.Clone(k.KIID(uid))
        item.SetNet(b.FindNet(name))
        item.SetLayer(b.GetLayerID(layer))
        item.SetWidth(width)
        item.SetStart(k.VECTOR2I(*a))
        item.SetEnd(k.VECTOR2I(*z))
        b.Add(item)
    k.SaveBoard(str(path), b)
    for stage, args in [
        ("fill", ["--refill-zones", "--save-board"]),
        ("saved", []),
        ("refill", ["--refill-zones"]),
    ]:
        report = out / (stage + ".json")
        subprocess.run(["kicad-cli", "pcb", "drc", "--schematic-parity", "--format", "json",
                        "--severity-all", "--output", report, *args, path], check=True, timeout=90)
        data = json.loads(report.read_bytes())
        if any(data[k] for k in ("violations", "unconnected_items", "schematic_parity", "ignored_checks")):
            raise ValueError("See " + str(report))
    if digest(path) != delta["result"]:
        raise ValueError(f"Unexpected output hash {digest(path)}")
    print(variant, digest(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("trial", choices=("V", "Z", "ZA"))
    options = parser.parse_args()
    replay(options.source, options.output, options.trial)
