"""Replay one board on alternative HDI dimensions without touching its KiCad records.

Inductance, capacitance and impedance are for ideal uniform sections over
continuous planes. They do not include surface roughness, etch trapezoids,
loss, adjacent unrelated copper, gaps, launches, vias or the antenna.
"""

import argparse
import hashlib
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from rea_hardware import quasitem as qs
from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, critical, dc_drop, hdi, line_sections

STACKS = ("JLCH10161HN1-1078", "JLCH101611N1-1078", "JLCH101611N1-1078D")


def alternate(st, name):
    if len(st.copper) != 10 or len(st.gaps) != 9:
        raise ValueError("Expected the ten layer Tau stack")
    gaps, cu = hdi.dimensions(name)
    # JLC gives core Dk 4.6. Use 1080 Dk 3.91 as a proxy for
    # 1078, and 3313 Dk 4.1 for 2313. Neither is a lot guarantee.
    if name == STACKS[0]:
        pp, center = 3.91, 3.91
    elif name == STACKS[1]:
        pp, center = 4.10, 4.10
    else:
        pp = center = (2 * 0.071 * 3.91 + 0.104 * 4.1) / 0.246
    values = [3.91, 4.6, pp, 4.6, center, 4.6, pp, 4.6, 3.91]
    return replace(
        st,
        cu_t=dict(zip(st.copper, cu, strict=True)),
        gaps=list(zip(gaps, values, strict=True)),
    )


def summary(board, cfg, dc):
    r = GateResult("lines", "electrical", "Field solve")
    line_sections.check(board, cfg.groups, cfg.line_sections, r)
    paths = r.metrics["line_sections"]["paths"]
    if any(f.where == "cross section" for f in r.findings) or not paths:
        raise ValueError(r.findings)
    groups = {}
    for key, row in paths.items():
        label = key.split("_")[0]
        if label == "DDR":
            label = "DDR pairs" if "/" in key else "DDR singles"
        v = groups.setdefault(
            label, {"modeled_mm": 0.0, "other_mm": 0.0, "outside_mm": 0.0, "paths": 0}
        )
        v["paths"] += 1
        v["modeled_mm"] += row["modeled_mm"]
        v["other_mm"] += row["unmodeled_mm"][0]
        v["outside_mm"] += row["outside_mm"]
    for key, group in groups.items():
        groups[key] = {k: round(u, 5) for k, u in group.items()}
    examples = {}
    for name, s in [
        (
            "RF",
            line_sections.section(board.stack, "F.Cu", 0.108, None, cfg.line_sections),
        ),
        (
            "DQ",
            line_sections.section(board.stack, "In2.Cu", 0.09, None, cfg.line_sections),
        ),
        (
            "DQS",
            line_sections.section(
                board.stack, "In2.Cu", 0.09, 0.105, cfg.line_sections
            ),
        ),
        (
            "HDMI",
            line_sections.section(
                board.stack, "In2.Cu", 0.09, 0.135, cfg.line_sections
            ),
        ),
        (
            "USB tight",
            line_sections.section(
                board.stack, "In2.Cu", 0.105, 0.095, cfg.line_sections
            ),
        ),
        (
            "USB wide",
            line_sections.section(
                board.stack, "In2.Cu", 0.105, 0.170, cfg.line_sections
            ),
        ),
    ]:
        mode = "odd" if s.pair_gap else "single"

        def z(t, n=64, extent=20, mode=mode):
            return qs.solve(t, mode, resolution=n, extent=extent)["modal_ohm"] * (
                2 if t.pair_gap else 1
            )

        cases = {
            "nominal": z(s),
            "resolution_128": z(s, 128),
            "extent_40": z(s, 64, 40),
            "dk_low": z(
                replace(s, dk=s.dk - 0.2, upper_dk=s.upper_dk - 0.2 if s.lid else None)
            ),
            "dk_high": z(
                replace(s, dk=s.dk + 0.2, upper_dk=s.upper_dk + 0.2 if s.lid else None)
            ),
        }
        # Etch changes both edges and the gap at fixed pitch.
        for ratio in (0.9, 1.1):
            cases[f"width_factor_{ratio}"] = z(
                replace(
                    s,
                    width=s.width * ratio,
                    pair_gap=s.pair_gap + s.width * (1 - ratio) if s.pair_gap else None,
                )
            )
            cases[f"height_factor_{ratio}"] = z(
                replace(
                    s, height=s.height * ratio, lid=s.lid * ratio if s.lid else None
                )
            )
        if name == "RF":
            cases.update(
                bare=z(replace(s, mask=0, mask_base=None)),
                mask_10um=z(replace(s, mask=0.01, mask_base=0.01, mask_dk=3.6)),
                continuous_guard_100um=z(replace(s, guard_gap=0.1)),
            )
        examples[name] = {k: round(x, 4) for k, x in cases.items()}
    result = {
        "gaps": board.stack.gaps,
        "copper_mm": board.stack.cu_t,
        "uniform_examples_ohm": examples,
        "errors": len(r.findings),
        "by_group": groups,
        "by_path": {
            k: {
                a: v[a]
                for a in (
                    "target_ohm",
                    "length_mm",
                    "modeled_mm",
                    "unmodeled_mm",
                    "outside_mm",
                )
            }
            for k, v in paths.items()
        },
    }
    if dc:
        d = GateResult("dc", "electrical", "Same currents")
        dc_drop.check(board, cfg.dc_drop, d)
        case = d.metrics["dc_drop"]["Simultaneous load"]
        if not case["budgets"] or len(case["rails"]) != len(cfg.dc_drop.rails):
            raise ValueError(d.findings)
        result["dc"] = {
            "loss_mW": sum(a["loss_mW"] for a in case["rails"].values()),
            "peak_residual_A": max(r["residual_A"] for r in case["rails"].values()),
            "refinements": {n: r["refinements"] for n, r in case["rails"].items()},
            "margin_mV": {k: a["margin_mV"] for k, a in case["budgets"].items()},
        }
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--dc", action="store_true")
    opts = p.parse_args()
    (pcb,) = (opts.root / "hardware").glob("*.kicad_pcb")
    cfg = critical.Design.model_validate_json(
        (opts.root / "rea/critical.json").read_bytes()
    )
    original = rt.load(pcb)
    data = {}
    for name in ("saved", *STACKS):
        board = replace(
            original,
            stack=deepcopy(original.stack)
            if name == "saved"
            else alternate(original.stack, name),
        )
        data[name] = summary(board, cfg, opts.dc)
    print(
        json.dumps(
            {
                "board_sha256": hashlib.sha256(pcb.read_bytes()).hexdigest(),
                "assumptions": cfg.line_sections.model_dump(),
                "cases": data,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
