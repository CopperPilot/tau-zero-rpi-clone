"""Measure four USB-C CC contacts, receivers and shunt returns on the six-layer design."""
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
    cfg = clamps.Profile.model_validate_json((root / "rea/clamps-6l.json").read_bytes())
    cfg = cfg.model_copy(update={"planes": [layer(name, pcb) for name in cfg.planes]})
    ports = {(f"TYPEC{i}.{pin}5", f"ED{diode}.1", f"ED{diode}.2", load)
             for i, pin, diode, load in ((1, "A", 3, "RP1.1"), (1, "B", 4, "RP2.1"),
                                         (2, "A", 13, "U7.1"), (2, "B", 14, "U7.2"))}
    if len(cfg.branches) != 4 or ports != {
            (b.contact, b.clamp, b.ground, b.load) for b in cfg.branches.values()}:
        raise ValueError("Require both CC orientations, clamps and loads on both USB-C ports")
    result = GateResult("cc", "electrical", "Configuration channel shunt paths")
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
