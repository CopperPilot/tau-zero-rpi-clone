"""Supplier pads of parts whose paste is drawn as windows of their own: U2 and U61, rea/jlc-pads-paste-6l.json.

The pipeline (v420, fab.jlc_rotations) counts every pad of a footprint, so it refuses a supplier pad map as soon as the part has paste windows, which
have no number. Without a map it exports KiCad's angle. So these maps stand in a file of their own. Here the pipeline's own rule is run on the numbered
lands alone, and the angle must be KiCad's, because that is the one that is exported. Only unnumbered pads on a paste layer and on no other are left out.
"""
from dataclasses import replace
import json
from pathlib import Path
import tempfile

from rea_hardware import fab, kicad
from rea_hardware import sexpr as sx

RECORD = "jlc-pads-paste-6l.json"


def windows(pcb):
    """{part: number of its paste windows}"""
    result = {}
    for fp in sx.children(sx.load(pcb), "footprint"):
        ref, = [sx.value(p, 2) for p in sx.children(fp, "property") if sx.value(p) == "Reference"]
        result[ref] = sum(sx.value(p) == "" and {str(n) for n in sx.child(p, "layers")[1:]} in ({"F.Paste"}, {"B.Paste"}) for p in sx.children(fp, "pad"))
    return result


def angles(root, pcb, name="tau-zero-rpi-clone"):
    """{part: angle}. ValueError where a record does not fit the part, or gives another angle than KiCad's."""
    items, board = json.loads((Path(root) / "rea" / RECORD).read_text()), kicad.load_board(pcb)
    fitted, extra = fab._rows_for_bom(board), windows(pcb)
    face = {f.ref: f.side for f in fitted}
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "rea").mkdir()
        for item in items.values():
            item["bottom_refs"] = [r for r in item["refs"] if face.get(r) == "bottom"]
        (Path(folder) / "rea" / f"{name}.jlc-pads.json").write_text(json.dumps(items))
        found = fab.jlc_rotations(Path(folder), name, [replace(f, pads=f.pads - extra[f.ref]) for f in fitted], pcb)
    for f in fitted:
        if f.ref in found and found[f.ref] != round(f.rot) % 360:
            raise ValueError(f"{f.ref}: the supplier's pads need {found[f.ref]} degrees, but the export has KiCad's {f.rot:g}")
    return found
