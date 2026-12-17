"""Run KiCad against the selected Hynix body in an isolated project copy.

The historical pad library has a 14.5 mm body. Use nominal 15.0 mm for
the selected part. Do not modify a pad, silk, track, drill or rule.
"""

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    project = Path(tmp) / "hardware"
    shutil.copytree(
        root / "hardware",
        project,
        ignore=shutil.ignore_patterns("*.lck", "*.kicad_prl"),
    )
    (pcb,) = project.glob("*.kicad_pcb")
    (lib,) = (project / "lcsc.pretty").glob("FBGA-200_L14.5-W10.0_*.kicad_mod")
    for target in [pcb, lib]:
        text = target.read_text()
        start = text.index("FBGA-200_L14.5-W10.0_")
        end = text.index('(pad "A1"', start)
        part = text[start:end]
        for original, selected in [("7.25", "7.5"), ("7.33", "7.58")]:
            part, count = re.subn(
                r"((?:start|end|center) -?)" + re.escape(original) + " ",
                r"\g<1>" + selected + " ",
                part,
            )
            if count < 4:
                raise ValueError("Body definition changed. Recheck the drawing.")
        target.write_text(text[:start] + part + text[end:])
    failed = False
    for label, flags in [("saved", []), ("refill", ["--refill-zones"])]:
        path = Path(tmp) / "report.json"
        subprocess.run(
            [
                "kicad-cli",
                "pcb",
                "drc",
                "--severity-all",
                "--schematic-parity",
                "--format",
                "json",
                *flags,
                "-o",
                path,
                pcb,
            ],
            check=True,
        )
        report = json.loads(path.read_text())
        print(label, json.dumps(report, indent=2))
        failed |= any(
            report[k]
            for k in (
                "violations",
                "unconnected_items",
                "schematic_parity",
                "ignored_checks",
            )
        )
    raise SystemExit(int(failed))
