"""Check the actual 15 mm Hynix library and saved PCB, then run both KiCad passes."""

from pathlib import Path
import re

import check_kicad

root = Path(__file__).resolve().parents[1] / "hardware"
name = "FBGA-200_L15.0-W10.0_H9HCNNN8KUMLHR-NME"
pcb, = root.glob("*.kicad_pcb")
for path in [pcb, root / "lcsc.pretty" / (name + ".kicad_mod")]:
    text = path.read_text()
    start = text.index('(footprint "' + ("lcsc:" if path == pcb else "") + name + '"')
    part = text[start:text.index('(pad "A1"', start)]
    if path == pcb and '(property "Reference" "UD1"' not in part:
        raise SystemExit("UD1 footprint assignment changed")
    for layer, x, y in [("F.CrtYd", 7.58, 5.08), ("F.Fab", 7.5, 5.0)]:
        vertices = set()
        for line in re.split(r"\(fp_(?:line|rect|circle|arc)\b", part)[1:]:
            if f'(layer "{layer}")' in line:
                vertices.update((float(a), float(b)) for a, b in re.findall(
                    r"\((?:start|end) (-?[\d.]+) (-?[\d.]+)\)", line
                ))
        required = {(i*x, j*y) for i in (-1, 1) for j in (-1, 1)}
        if not required <= vertices:
            raise SystemExit(f"Recheck {layer} corners in {path.name}")
check_kicad.main()
