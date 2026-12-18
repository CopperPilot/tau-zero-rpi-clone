"""Run all KiCad checks on an isolated copy. Return failure for any ignored or excluded check."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "tau-zero-rpi-clone"


def main():
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory) / "hardware"
        shutil.copytree(ROOT / "hardware", project, ignore=shutil.ignore_patterns("*.kicad_prl", "*.lck"))
        config = json.loads((project / f"{NAME}.kicad_pro").read_text())
        settings = config["board"]["design_settings"]
        if settings.get("drc_exclusions") or config.get("erc", {}).get("erc_exclusions"):
            raise SystemExit("Project has exclusions")
        if settings["rules"]["min_silk_clearance"] < 0.10:
            raise SystemExit("Silkscreen clearance below 0.10 mm")
        for key, args, ext in [
            ("erc", ["sch", "erc"], "sch"),
            ("saved", ["pcb", "drc", "--schematic-parity"], "pcb"),
            ("refill", ["pcb", "drc", "--schematic-parity", "--refill-zones"], "pcb"),
        ]:
            report = project / f"{key}.json"
            subprocess.run(["kicad-cli", *args, "--severity-all", "--format", "json",
                            "-o", report, project / f"{NAME}.kicad_{ext}"], check=True)
            out = ROOT / "build/rea/kicad"
            out.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(report, out / report.name)
            data = json.loads(report.read_text())
            findings = list(data["ignored_checks"])
            if key == "erc":
                if len(data["sheets"]) != 6:
                    raise SystemExit("Expected root and five child sheets")
                for sheet in data["sheets"]:
                    findings.extend(sheet["violations"])
            else:
                for category in ("violations", "schematic_parity", "unconnected_items"):
                    findings.extend(data[category])
            if findings:
                raise SystemExit(f"{key} failed\n{json.dumps(findings, indent=2)}")


if __name__ == "__main__":
    main()
