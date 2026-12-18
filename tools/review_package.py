"""Build and compare an isolated JLCPCB engineering export. Never write to the published fab directory."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import yaml
from rea_hardware import fab, routing
from rea_hardware.gates import run_gates
from rea_hardware.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
SLUG = "tau-zero-rpi-clone"
FIXED = {
    "TYPEC1": ("Power and USB0", 127.4, 93.68, 180),
    "TYPEC2": ("USB host", 139.59, 93.68, 180),
    "HDMI1": ("Mini HDMI", 163.5, 94.1, 180),
    "TF1": ("microSD", 172.19, 106.15, 90),
    "DP40": ("GPIO", 148.5, 116.49, 180),
    "J1": ("Expansion FPC", 118.96, 105.0, -90),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_spec(board, cfg):
    """Limited to reproducing the PCBA export. No enclosure or operating qualification."""
    if (
        not board.outline
        or board.outline.bounds != (116.0, 90.0, 181.0, 120.0)
        or len(board.copper) != 10
    ):
        raise ValueError("Board bounds or layer count changed")
    if abs(board.outline.area - 1942.193303) > 0.001 or abs(board.outline.length - 184.835983) > 0.001:
        raise ValueError("Recheck the outline shape and corner radii")
    allowed = {
        (("F.Cu", "B.Cu"), 0.25, 0.15),
        (("F.Cu", "B.Cu"), 0.38, 0.15),
        (("F.Cu", "B.Cu"), 0.48, 0.33),
        (("F.Cu", "In1.Cu"), 0.25, 0.10),
    }
    if {(v.layers, v.size, v.drill) for v in board.vias} != allowed:
        raise ValueError("Changed HDI span or via family")
    if not board.tracks or min(t.w for t in board.tracks) < 0.09:
        raise ValueError("Unexpected track width")
    placements = []
    features = []
    for ref, (role, x, y, a) in FIXED.items():
        if board.footprints[ref] != (x, y, a, "F.Cu"):
            raise ValueError("Interface shifted " + ref)
        pos = [round(x - 116, 6), round(y - 90, 6)]
        features.append(
            dict(
                id=ref,
                name=role,
                kind="port",
                implement="pcb",
                view="top",
                source="prompt",
                center_mm=pos,
            )
        )
        placements.append(
            dict(ref=ref, role=role, x_mm=pos[0], y_mm=pos[1], rot_deg=a, tolerance_mm=0.0, feature=ref)
        )
    holes = [
        dict(x_mm=p.x - 116, y_mm=p.y - 90, drill_mm=p.drill)
        for p in board.pads
        if p.ref in {"H1", "H2", "H3", "H4"} and p.kind == "np_thru_hole"
    ]
    if len(holes) != 4 or {(h["x_mm"], h["y_mm"], h["drill_mm"]) for h in holes} != {
        (x, y, 3.0) for x in (3.5, 61.5) for y in (3.5, 26.5)
    }:
        raise ValueError("Changed mounting holes")
    blocks = [
        dict(id=key, purpose=purpose, key_parts=refs)
        for key, purpose, refs in [
            ("compute", "CPU and boot storage", ["U1", "U61", "TF1"]),
            ("memory", "1 GB x32 LPDDR4", ["UD1"]),
            (
                "supply",
                "Input protection, rail supply and port switching",
                ["U6", "U2", "U3", "U4", "U5"],
            ),
            ("radio", "CYW43438 with onboard antenna", ["U60", "ANT1"]),
            ("io", "Fixed connectors and Type-C controller", [*FIXED, "U7"]),
        ]
    ]
    return dict(
        product=dict(
            slug=SLUG,
            name="Tau Zero engineering review",
            summary="65 × 30 mm H616 board with Hynix LPDDR4 and onboard 2.4 GHz radio. Fabrication hold.",
        ),
        envelope=dict(
            width_mm=65,
            height_mm=30,
            depth_mm=1.6,
            corner_radius_mm=3,
            derivation="Nominal bare board only. Component protrusions are excluded.",
        ),
        fidelity=dict(must_match=features),
        fab=dict(
            profile="jlcpcb",
            layers=10,
            thickness_mm=1.6,
            hdi="1+N+1",
            assembly_sides=["top"],
            jlc_lcsc_stock_boards=5,
        ),
        board=dict(
            width_mm=65, height_mm=30, corner_radius_mm=3, mounting_holes=holes, placement=placements
        ),
        electrical=dict(
            mcu="Allwinner H616",
            power="Regulated 5 V 3 A source, nominal 2.5 A input limit",
            blocks=blocks,
            high_speed=cfg["groups"],
            ddr_rules=cfg["ddr_rules"],
        ),
        enclosure=dict(parts=[]),
        assembly=[dict(part="pcba", held_by="base", travel_mm=0)],
    )


def build(out):
    out = out.resolve()
    if out == ROOT or out.is_relative_to(ROOT):
        raise ValueError("Choose a new directory outside the repository")
    out.mkdir(parents=True, exist_ok=False)
    (out / "HOLD.txt").write_text("Engineering comparison only. Do not order or fabricate.\n")
    shutil.copytree(
        ROOT / "hardware", out / "hardware", ignore=shutil.ignore_patterns("*.lck", "*.kicad_prl")
    )
    shutil.copytree(ROOT / "rea", out / "rea")
    cfg = json.loads((out / "rea/critical.json").read_bytes())
    pcb = out / "hardware" / (SLUG + ".kicad_pcb")
    digest = sha(pcb)
    spec = export_spec(routing.load(pcb), cfg)
    (out / "rea/spec.yaml").write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    load_spec(out)
    subprocess.run([sys.executable, str(ROOT / "tools/check_kicad.py")], check=True)
    result = fab.build_package(out)
    if sha(pcb) != digest or sha(ROOT / "hardware" / pcb.name) != digest:
        raise ValueError("Board changed during refill or comparison")
    (out / "export.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    report = run_gates(out, only=["fab.package"], offline=True)
    (out / "package.json").write_text(json.dumps(report, indent=2) + "\n")
    (gate,) = report["results"]
    if report["verdict"] != "PASS" or gate["id"] != "fab.package" or gate["status"] != "PASS":
        raise ValueError("Review package gate failed")
    metrics = gate["metrics"]
    if (
        metrics["gerber_layers_checked"],
        metrics["drill_files_checked"],
        metrics["gerber_copper_layers_checked"],
    ) != (17, 3, 10) or metrics["plot_mismatches"]:
        raise ValueError("Unexpected layer or drill comparison")
    files = out / "fab"
    with zipfile.ZipFile(files / (SLUG + "-gerbers.zip")) as archive:
        names = archive.namelist()
        if (
            len(names) != 21
            or len(set(names)) != len(names)
            or any(
                Path(name).name != name or archive.read(name) != (files / "gerbers" / name).read_bytes()
                for name in names
            )
        ):
            raise ValueError("Unexpected or mismatched files in engineering archive")
    with (out / "pins.csv").open("w") as stream:
        subprocess.run(
            ["/usr/bin/python3", str(ROOT / "tools/audit_candidate.py"), str(files)],
            check=True,
            stdout=stream,
        )
    index = {
        p.relative_to(out).as_posix(): sha(p)
        for p in sorted(out.rglob("*"))
        if p.is_file()
        and (
            p.is_relative_to(files)
            or p.suffix in [".kicad_pcb", ".kicad_pro", ".kicad_sch"]
            or p.name in {"spec.yaml", "critical.json", "pins.csv", "package.json"}
        )
    }
    (out / "manifest.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"HOLD. Engineering export matched board {digest}. See {out / 'package.json'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
