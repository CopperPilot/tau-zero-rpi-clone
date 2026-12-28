"""Measure microSD data contacts, receivers and shunt returns on the six-layer design."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from rea_hardware import routing
from rea_hardware.gates import GateResult, clamps, ddr

if __package__:
    from .frame import layer
else:
    from frame import layer

ROOT = Path(__file__).resolve().parents[2]


def measure(pcb, root=ROOT):
    cfg = clamps.Profile.model_validate_json((root / "rea/clamps-sd-6l.json").read_bytes())
    cfg = cfg.model_copy(update={"planes": [layer(name, pcb) for name in cfg.planes]})
    expected = {f"SDC0_D{i}": (f"TF1.{pin}", f"ED9.{diode}", "ED9.3", f"U1.{load}")
                for i, (pin, diode, load) in enumerate(((7, 1, "J3"), (8, 2, "J2"),
                                                        (1, 4, "L3"), (2, 5, "L2")))}
    if expected != {net: (b.contact, b.clamp, b.ground, b.load)
                    for net, b in cfg.branches.items()}:
        raise ValueError("Require all four microSD data lines with the assigned shunts and loads")
    result = GateResult("sd", "electrical", "microSD data shunt paths")
    result.metrics["board_sha256"] = sha256(pcb.read_bytes()).hexdigest()
    result.metrics["profile"] = cfg.model_dump()
    clamps.check(ddr.load(pcb), routing.load(pcb, pcb.with_suffix(".kicad_pro")), cfg, result)
    return result


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    default = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    cli.add_argument("pcb", type=Path, nargs="?", default=default)
    report = measure(cli.parse_args().pcb)
    print(json.dumps(asdict(report), indent=2))
    raise SystemExit(0 if report.status == "PASS" else 1)
