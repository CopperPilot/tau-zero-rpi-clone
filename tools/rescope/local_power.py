"""Check the six-layer protection and bypass connections. This is a local screen."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from rea_hardware import kicad, routing
from rea_hardware.gates import GateResult, ddr, local_power, protection

if __package__:
    from . import kicad_time
else:
    import kicad_time

kicad_time.use()

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def measure(pcb=BOARD, root=ROOT):
    base = root / "rea"
    profile = protection.Profile.model_validate_json((base / "protection-6l.json").read_bytes())
    links = {k: local_power.Link.model_validate(v)
             for k, v in json.loads((base / "local-routes-6l.json").read_text()).items()}
    required = {"U6.9-RE2.1", "U6.8-RE2.2", "U7.12-CU7.1", "U7.10-CU7.2",
                "U2.7-CP11.1", "U2.7-RP6.1", "U7.3-RP4.2"}
    required.update({"U4.C2-R45.1", "U4.C1-R45.2", "U4.B1-CU4.1", "U4.C1-CU4.2",
                     "U4.B2-CP27.1", "U9.C2-R54.1", "U9.C1-R54.2", "U9.B1-C50.1", "U9.C1-C50.2", "U9.B2-C51.1",
                     "U8.10-C45.1", "U8.10-C48.1", "U8.6-C46.1", "U8.6-C47.1", "U8.6-C49.1",
                     "U5.C2-RH12.1", "U5.C1-RH12.2",
                     "U3.3-L2.1", "U3.4-C40.1", "U3.5-R40.2", "U3.5-R41.1"})
    required.update({"U2.18-LP1.1", "U2.19-LP2.1", "U2.3-LP3.1"})  # the feedback inputs of U2: sense.py
    if not required <= links.keys() or any("-".join(link.pads) != k for k, link in links.items()):
        raise ValueError("Missing or changed power connection target")
    if (set(profile.switches) != {"U4", "U5", "U6", "U9"}
            or {p for s in profile.switches.values() for p in s.local}
            != {"U4.B1", "U4.B2", "U5.B1", "U5.B2", "U9.B1", "U9.B2"}):
        raise ValueError("Check all switches and the six input and output bypasses")
    board_hash = sha256(pcb.read_bytes()).hexdigest()
    copper = routing.load(pcb, pcb.with_suffix(".kicad_pro"))
    parts = kicad.load_board(pcb).footprints
    contact = GateResult("contacts", "electrical", "Power contacts and explicit routes")
    local_power.check(ddr.load(pcb), copper, links, profile, contact)
    switch = GateResult("locations", "electrical", "Protection settings and local placement")
    protection.check_layout(copper, parts, profile, switch)
    if sha256(pcb.read_bytes()).hexdigest() != board_hash:
        raise RuntimeError("Board changed during measurement")
    return dict(board_sha256=board_hash, contacts=asdict(contact), locations=asdict(switch),
                status="PASS" if contact.ok and switch.ok else "FAIL")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    data = measure(cli.parse_args().pcb)
    print(json.dumps(data, indent=2))
    raise SystemExit(0 if data["status"] == "PASS" else 1)
