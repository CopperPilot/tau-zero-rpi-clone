"""Power pours on signal layers next to high-speed lines."""
import json

from rea_hardware import routing, sexpr
from rea_hardware.gates import GateResult, reference
from rescope.make_critical import ROOT, STEM

PCB = ROOT / f"hardware/{STEM}.kicad_pcb"


def test_no_local_pour_encroachment():
    """The In4.Cu power plane is not a local pour. Other power copper stays 3 widths beside and 0.1 mm away from the lines."""
    cfg = json.loads((ROOT / "rea/critical.json").read_text())
    profile = reference.Profile.model_validate(cfg["filled_reference"])
    assert profile.local_pours.coplanar_widths >= 3 and profile.local_pours.adjacent_mm >= .10
    result = GateResult("ref", "electrical", "Local power pours")
    reference.check(routing.load(PCB), profile, {n for g in cfg["groups"] for n in g["nets"]}, result)
    pours = result.metrics["filled_reference"]["local_pours"]
    drawn = set()
    for zone in sexpr.children(sexpr.load(PCB), "zone"):
        layers = {sexpr.value(p, 1) for tag in ("layer", "filled_polygon") for p in sexpr.children(zone, tag) if tag == "layer"}
        for poly in sexpr.children(zone, "filled_polygon"):
            layers.add(sexpr.value(sexpr.child(poly, "layer")))
        net = sexpr.zone_net(zone)
        if net and net != "GND" and not sexpr.child(zone, "keepout"):
            drawn |= {(net, layer) for layer in layers & {"F.Cu", "B.Cu"}}
    assert {(row["net"], row["layer"]) for row in pours if row["layer"] in ("F.Cu", "B.Cu")} == drawn
    assert all(row["area_mm2"] > 0 and not row["violations"] for row in pours), pours
