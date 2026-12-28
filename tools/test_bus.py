"""Power pours on signal layers next to high-speed lines."""
import json

import pytest
from rea_hardware import routing, sexpr
from rea_hardware.gates import GateResult, reference
from rescope.make_critical import ROOT, STEM

PCB = ROOT / f"hardware/{STEM}.kicad_pcb"


PROFILE = reference.Profile.model_validate(json.loads((ROOT / "rea/critical.json").read_text())["filled_reference"])
NETS = {n for g in json.loads((ROOT / "rea/critical.json").read_text())["groups"] for n in g["nets"]}


def judged(pcb):
    """What the gate says about the pours of PCB: {(net, layer)} it measured, [violations], errors."""
    result = GateResult("ref", "electrical", "Local power pours")
    reference.check(routing.load(pcb), PROFILE, NETS, result)
    rows = result.metrics["filled_reference"]["local_pours"]
    return {(r["net"], r["layer"]) for r in rows}, [(r["net"], r["layer"], v["signal"]) for r in rows for v in r["violations"]], rows


def drawn(pcb):
    """Every pour on a signal layer of PCB, GND too: on either face it stands as close to a line as a power pour does."""
    signal = set(routing.load(pcb).copper) - routing.load(pcb).power_layers
    found = set()
    for zone in sexpr.children(sexpr.load(pcb), "zone"):
        net = sexpr.zone_net(zone)
        if not net or sexpr.child(zone, "keepout"):
            continue
        layers = {sexpr.value(sexpr.child(poly, "layer")) for poly in sexpr.children(zone, "filled_polygon")}
        layers |= {v for tag in ("layer", "layers") for v in (sexpr.child(zone, tag) or [])[1:]}
        found |= {(net, layer) for layer in layers & signal}
    return found


def test_no_local_pour_encroachment():
    """A plane layer has no local pours. Other copper areas stay 3 widths beside and 0.1 mm away from the lines."""
    assert PROFILE.local_pours.coplanar_widths >= 3 and PROFILE.local_pours.adjacent_mm >= .10
    seen, violations, rows = judged(PCB)
    assert seen == drawn(PCB)
    assert all(row["area_mm2"] > 0 for row in rows) and not violations, violations


@pytest.mark.parametrize("net", ["GND", "+5V1"])
@pytest.mark.parametrize("face", ["F.Cu", "B.Cu"])
def test_a_pour_beside_a_line_is_seen_on_both_faces(net, face, tmp_path):
    """0.1 mm beside a line where 3 widths are asked, and the same pour 1 mm away on the free side of the board edge."""
    board = routing.load(PCB)
    line = max((t for t in board.tracks if t.net in NETS and t.layer == face), key=lambda t: t.length)
    (x, y), (u, v), n = line.a, line.b, line.length
    out = [(-(v - y) / n * d, (u - x) / n * d) for d in (line.w / 2 + .1, line.w / 2 + .4)]
    near = [(x + out[0][0], y + out[0][1]), (u + out[0][0], v + out[0][1]), (u + out[1][0], v + out[1][1]), (x + out[1][0], y + out[1][1])]
    far = [(a - 1000, b) for a, b in near]
    for points, wrong in ((near, True), (far, False)):
        text = " ".join(f"(xy {a:.5f} {b:.5f})" for a, b in points)
        pcb = tmp_path / f"{wrong}.kicad_pcb"
        pcb.write_text(PCB.read_text().rstrip().removesuffix(")") + f'''(zone (net "{net}") (layer "{face}") (uuid "00000000-0000-0000-0000-000000000001")
            (hatch edge 0.5) (connect_pads (clearance 0.1)) (min_thickness 0.1) (fill yes (thermal_gap 0.2) (thermal_bridge_width 0.2))
            (polygon (pts {text})) (filled_polygon (layer "{face}") (pts {text}))))\n''')
        seen, violations, _ = judged(pcb)
        assert seen == drawn(pcb) and (net, face) in seen
        assert ((net, face, line.net) in set(violations) - set(judged(PCB)[1])) == wrong
