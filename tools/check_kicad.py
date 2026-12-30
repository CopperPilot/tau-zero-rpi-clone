"""Run all KiCad checks on an isolated copy. Return failure for any ignored or excluded check."""

import json
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "tau-zero-rpi-clone"


# JLCPCB six-layer minimums, mm, as in rea/spec.yaml fab. A custom rule may ask for more, never for less.
CUSTOM_MIN = {"annular_width": .075, "track_width": .09, "clearance": .09, "diff_pair_gap": .09, "hole_clearance": .28}      # hole_clearance: only for the plated holes of parts, vias have 0.20 in the .kicad_pro


def custom_rules(text):
    """Every custom rule must be a prohibition or a minimum at or above the process minimum. Returns the rule names."""
    text = re.sub(r"(?m)^\s*#.*$", "", text)
    names = re.findall(r'\(rule "([^"]+)"', text)
    if re.search(r"\(severity\b", text) or len(re.findall(r"\(rule\b", text)) != len(names):
        raise SystemExit("Custom rule with its own severity or without a name")
    rows = re.findall(r"\(constraint\s+(\w+)((?:\s+\([^()]*\))*)\s*(\w*)\)", text)
    if len(rows) != len(re.findall(r"\(constraint\b", text)):
        raise SystemExit("Unread custom constraint")
    for kind, limits, word in rows:
        least = re.search(r"\(min\s+([\d.]+)mm\)", limits)
        if kind == "disallow" and word and not limits:
            continue
        if kind not in CUSTOM_MIN or not least or float(least[1]) < CUSTOM_MIN[kind]:
            raise SystemExit(f"Custom {kind} rule below the process minimum: {limits.strip()}")
    return names


def review_rules(config):
    settings = config["board"]["design_settings"]
    for name, rules in [("ERC", config["erc"]), ("DRC", settings)]:
        disabled = [
            key for key, value in rules["rule_severities"].items() if value not in ("warning", "error")
        ]
        if disabled:
            raise SystemExit(f"Disabled {name} checks {disabled}")
    if settings.get("drc_exclusions") or config["erc"].get("erc_exclusions"):
        raise SystemExit("Project has exclusions")
    if settings["rules"]["min_silk_clearance"] < 0.10:
        raise SystemExit("Silkscreen clearance below 0.10 mm")
    encoded = json.dumps([config["erc"], settings, config["net_settings"]], sort_keys=True).encode()
    return {
        "rules_sha256": hashlib.sha256(encoded).hexdigest(),
        "erc_severities": config["erc"]["rule_severities"],
        "drc_severities": settings["rule_severities"],
        "disabled": [],
        "exclusions": [],
        "custom_rules": [],
        "constraints": settings["rules"],
    }


def main():
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory) / "hardware"
        shutil.copytree(
            ROOT / "hardware", project, ignore=shutil.ignore_patterns("*.kicad_prl", "*.lck")
        )
        config = json.loads((project / f"{NAME}.kicad_pro").read_text())
        out = ROOT / "build/rea/kicad"
        out.mkdir(parents=True, exist_ok=True)
        rules = review_rules(config)
        rules["custom_rules"] = [name for path in sorted(project.glob("*.kicad_dru")) for name in custom_rules(path.read_text())]
        (out / "settings.json").write_text(json.dumps(rules, indent=2) + "\n")
        for key, args, ext in [
            ("erc", ["sch", "erc"], "sch"),
            ("saved", ["pcb", "drc", "--schematic-parity"], "pcb"),
            ("refill", ["pcb", "drc", "--schematic-parity", "--refill-zones"], "pcb"),
        ]:
            report = project / f"{key}.json"
            subprocess.run(
                [
                    "kicad-cli",
                    *args,
                    "--severity-all",
                    "--format",
                    "json",
                    "-o",
                    report,
                    project / f"{NAME}.kicad_{ext}",
                ],
                check=True,
            )
            shutil.copyfile(report, out / report.name)
            data = json.loads(report.read_text())
            findings = list(data["ignored_checks"])
            if key == "erc":
                if len(data["sheets"]) != 7:
                    raise SystemExit("Expected root and six child sheets")
                for sheet in data["sheets"]:
                    findings.extend(sheet["violations"])
            else:
                for category in ("violations", "schematic_parity", "unconnected_items"):
                    findings.extend(data[category])
            if findings:
                raise SystemExit(f"{key} failed\n{json.dumps(findings, indent=2)}")

        with (out / "copper.json").open("w") as stream:
            subprocess.run(
                [
                    "/usr/bin/python3",
                    str(ROOT / "tools/check_copper.py"),
                    str(project / f"{NAME}.kicad_pcb"),
                ],
                check=True,
                stdout=stream,
                timeout=120,
            )


if __name__ == "__main__":
    main()
