"""Process and saved/refilled DDR projections for the six-layer engineering branch."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import Context, GateResult, ddr, reference, run_gates

from rescope.supply_crossing import BOARD

ROOT = Path(__file__).resolve().parents[1]


def test_jlc_process_and_array_escape():
    names = ["board.jlc_6l", "board.routability", "board.via_structure", "kicad.rules"]
    gates = {g["id"]: g for g in run_gates(ROOT, only=names, offline=True)["results"]}
    assert gates["kicad.rules"]["status"] == "PASS"
    process = gates["board.jlc_6l"]
    assert process["status"] == "PASS", process["findings"]
    m = process["metrics"]
    assert m["stack_id"] == "JLC06101H-1080B" and m["min_ring_mm"] >= .075
    assert m["min_track_mm"] >= .09
    for name in ["board.routability", "board.via_structure"]:
        assert gates[name]["status"] in {"PASS", "WARN"}, gates[name]["findings"]
    spans = gates["board.via_structure"]["metrics"]
    assert spans["hdi"] == "none" and spans["spans"] == {"F.Cu-B.Cu": m["vias"]}
    route = gates["board.routability"]["metrics"]
    assert route["array_through_vias:main"] == []
    bore = route["array_bore_clearance:main"]
    assert bore["gap_mm"] >= bore["required_mm"] >= .10


def test_the_area_arrays_are_the_processor_and_the_memory():
    """U2 has 24 paste openings of its own since h15g. Counted as balls they made a BGA of it, and the gates asked for the wrong capacitors."""
    found = {a.ref: len(a.pads) for a in routing.arrays(routing.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"))}
    assert found == {"U1": 284, "UD1": 96}


def test_ddr_fill_after_refill():
    ctx = Context(ROOT, offline=True)
    full = GateResult("board.ddr", "electrical", "DDR routing")
    ddr.ddr_gate(ctx, full)
    # Isolate this additional engineering check. Existing timing, spacing
    # and edge-guard failures still block the complete DDR gate.
    saved = full.metrics["ddr_fill"]
    assert not [f for f in full.findings if f.message.startswith("[ddr fill]")]
    assert len({row["net"] for row in saved["rows"]}) >= 52
    assert saved["max_gap_mm"] <= .8

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / BOARD.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            copyfile(BOARD.with_suffix(ext), path.with_suffix(ext))
        kicad.refill_zones(kicad.Project(path.parent, path.with_suffix(".kicad_pro"),
                                         path.with_suffix(".kicad_sch"), path))
        board = ddr.load(path)
        signals, _ = ddr.ddr_nets(board, ctx.spec().electrical.high_speed)
        fresh = GateResult("fill", "electrical", "Refilled DDR references")
        reference.check_ddr(sexpr.load(path), board.st, board.segs, signals, ctx.spec().board.ddr_fill, fresh)
        assert fresh.status == "PASS", fresh.findings
        assert saved == fresh.metrics["ddr_fill"]
        # Refill must also preserve assigned through-via nets and nominal land geometry.
        from rea_hardware import routing
        from rea_hardware.gates import jlc_6l

        def spacing(file):
            actual = routing.load(file)
            result = GateResult("via", "electrical", "Nominal via layout")
            jlc_6l.check_via_lands(actual, result)
            assert result.status == "PASS", result.findings
            return sorted((v.uuid, v.net, v.x, v.y, v.size, v.drill) for v in actual.vias)

        assert spacing(BOARD) == spacing(path)


def test_nominal_hole_to_trace_clearance():
    """Check the nominal 0.20 mm hole gap independently of the copper ring."""
    from rea_hardware import route_gaps

    report = route_gaps.inspect(BOARD, width_mm=.09, gap_mm=.09, drill_gap_mm=.20)
    assert report["segments"] > 0
    assert not report["findings"], report["findings"][:10]
