"""Measure a six-layer checkpoint. A consistent checkpoint can still fail release."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from rea_hardware import kicad, rail_islands

ROOT = Path(__file__).resolve().parents[2]
STEM = "tau-zero-rpi-clone"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def summarize(report):
    diagnostics = Counter((item["severity"], item["type"]) for item in report["violations"])
    return dict(errors=sum(n for (s, _), n in diagnostics.items() if s == "error"),
                warnings=sum(n for (s, _), n in diagnostics.items() if s == "warning"),
                types={f"{s}/{t}": count for (s, t), count in sorted(diagnostics.items())},
                opens=len(report["unconnected_items"]), parity=len(report["schematic_parity"]))


def evaluate(erc, saved, fresh, stable, splits):
    consistent = saved == fresh and stable and not splits
    return dict(consistent=consistent, kicad_clean=bool(consistent and not erc and
                not any(saved[k] for k in ("errors", "warnings", "opens", "parity"))))


def measure(root: Path, old: Path | None = None, *, permutation: dict | None = None,
            additions: dict | None = None):
    if additions is not None and (old is None or permutation is not None or not additions):
        raise ValueError("New pads require a baseline and cannot accompany pin reassignment")
    if permutation is not None and old is None:
        raise ValueError("Pin reassignment requires a baseline")
    hw = root / "hardware"
    pcb = hw / (STEM + ".kicad_pcb")
    project = kicad.Project(root, pcb.with_suffix(".kicad_pro"), pcb.with_suffix(".kicad_sch"), pcb)
    stamp = digest(pcb)
    with tempfile.TemporaryDirectory() as tmp:
        erc = kicad.erc(project, Path(tmp) / "erc.json")
        errors = sum(len(s["violations"]) for s in erc["sheets"])
        modes = {key: summarize(kicad.drc(project, Path(tmp) / (key + ".json"),
                                           parity=True, refill=key == "refill"))
                 for key in ("saved", "refill")}
    stable = rail_islands.check_refill(pcb)
    changes = {}
    if old is not None:
        for key in modes:
            if additions is not None:
                delta = rail_islands.compare_added_boards(old, pcb, additions, refill=key == "refill")
            elif permutation is None:
                delta = rail_islands.compare_boards(old, pcb, refill=key == "refill")
            else:
                delta = rail_islands.compare_permuted_boards(old, pcb, permutation, refill=key == "refill")
            changes[key] = {k: delta[k] for k in ("groups_before", "groups_after", "net_changes", "splits")}
            if additions is not None:
                changes[key]["additions"] = delta["additions"]
            if permutation is not None:
                changes[key]["permutation"] = delta["permutation"]
    if digest(pcb) != stamp:
        raise RuntimeError("Board changed during verification")
    status = evaluate(errors, modes["saved"], modes["refill"], stable["stable"],
                      any(d["splits"] for d in changes.values()))
    return dict(sha256=stamp, previous=digest(old) if old else None, kicad=kicad.kicad_version(),
                erc=errors, **modes, assigned_pads=stable["pads"], pad_groups=stable["groups_before"],
                refill_stable=stable["stable"], changes=changes, **status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--baseline", type=Path, help="Earlier .kicad_pcb next to its project and custom rules")
    mutation = parser.add_mutually_exclusive_group()
    mutation.add_argument("--additions", type=Path, help="Exact added pad nets and previous anchor pins")
    mutation.add_argument("--permutation", type=Path,
                          help="Explicit within-device signal exchange for this baseline only")
    args = parser.parse_args()
    mapping = None
    if args.permutation:
        mapping = json.loads(args.permutation.read_text())
        if not isinstance(mapping, dict) or not mapping or args.baseline is None:
            parser.error("Expected a nonempty pin exchange and --baseline")
    added = None
    if args.additions:
        added = json.loads(args.additions.read_text())
        if not isinstance(added, dict) or not added or args.baseline is None:
            parser.error("Expected nonempty pad additions and --baseline")
    result = measure(args.root.resolve(), args.baseline, permutation=mapping, additions=added)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["kicad_clean"] else 1)
