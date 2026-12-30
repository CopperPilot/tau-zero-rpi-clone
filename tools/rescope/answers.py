"""The one place where a finding of a pipeline gate can be answered: by an accepted waiver, or by a measurement that shows the gate to be wrong.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/answers.py [workspace]        list what is in force

The gates run with their own limits, and their result is shown as it is. Answers(root)(gate, where, message) says about one finding:
    (True, why)     it does not stand
    (False, why)    it stands, and why says what is really wrong
    None            not judged here, it stands as the gate says
split_critical.py asks for board.critical, release.py for GATES. A finding that no rule below knows always stands.

1. Accepted waivers. limits.waived() is the only reader of docs/WAIVERS.md. LIMITS says which limit a message is about. The value that was measured
   is compared with the value of the accepted row. Without that row, with another name or number, or as a draft, the finding stands. No waived
   value is written in this file, in rea/spec.yaml or in the pipeline.
   A part near the board edge needs a row with its own name, which is measured by the body at its largest.
   Two bodies at their largest size need the row of that pair. As drawn they keep the pipeline's own allowance, and no row answers that.
   CS19, CS13, CD11 and CC6 have a limit of their own each for the supply via, and no row for one answers another: cap_vias.OWN.
   C12 at VCC_PG has no via. Its row is about the impedance of the ball U1.D7 (vcc_pg.peak_mohm), calculated anew from the board: pdn.py.
2. Wrong results, each with a measurement of its own:
   - a capacitor judged by the wrong load: decap_loads.py
   - a hairpin "outside the ball field" of a net that has no copper outside it
   - "0 % side by side outside the ball field" of a pair of which one half has no copper there
   - inductors judged as chips, and parts without a package class: assembly.py has both, from the maker's bodies
3. Stock at LCSC's shop when JLCPCB's assembly stock is enough: jlc_stock(), for sourcing.bom alone.
"""
import argparse
from functools import cached_property
import json
import math
from pathlib import Path
import re

from shapely import LineString, STRtree, box
from shapely.affinity import rotate, translate
import yaml

from rea_hardware import decap, hispeed, kicad, routing, routing_metrics, sexpr
from rea_hardware.spec import HighSpeedGroup

if __package__:
    from . import assembly, cap_vias, command_space, decap_loads, edge_rails, limits, pdn
else:
    import assembly
    import cap_vias
    import command_space
    import decap_loads
    import edge_rails
    import limits
    import pdn

ROOT = Path(__file__).resolve().parents[2]
GATES = {"board.high_speed", "board.ddr", "board.decoupling", "board.route_quality", "board.edge_clearance", "sourcing.bom"}
SECTION = {"[high_speed] ": "board.high_speed", "[ddr] ": "board.ddr", "[decoupling] ": "board.decoupling", "[spacing] ": "spacing", "[vendor] ": "vendor"}
DATA, CA = "ddr.data_via_diff", "ddr.ca_via_diff"
# (gate, message with the measured value, name of the limit). The last digit of a printed value counts against it: 10.00 mm may be 10.004
LIMITS = [
    ("board.high_speed", r"(?P<group>\w+): lengths spread (?P<value>[\d.]+) mm \(.*\); allowed [\d.]+ mm", "groups.{group}.tolerance_mm"),
    ("board.ddr", r"via counts in byte - byte 1 differ by (?P<value>\d+) \(.*\)", DATA),
    ("board.ddr", r"via counts in the CA group differ by (?P<value>\d+) \(.*\)", CA),
    ("board.route_quality", r"via counts differ by (?P<value>\d+) inside the group: .*", {"DDR_BYTE1": DATA, "DDR_CA": CA}),
    ("board.route_quality", r"DDR_\w+: routed length is (?P<value>[\d.]+)x the shortest octilinear path .*", {"DDR_CA": "route_quality.DDR_CA.detour"}),
    ("board.decoupling", r"\w+ GND pad has no via contacting refilled copper within [\d.]+ mm \(nearest (?P<value>[\d.]+) mm\)", "decoupling.gnd_via_mm"),
    ("board.decoupling", r"(?P<ref>C53|C54|CS6|CP10) \([^)]*\) is (?P<value>[\d.]+) mm from \S+, the nearest ball of its rail \(bulk cap\)", "decoupling.{ref}.ball_mm"),
    # CP15 serves the return current of the memory lines, not a ball (TABLES.md 2g): ddr_gate.sh judges that. The rule of 3 mm stands all the same
    ("board.decoupling", r"(?P<ref>CP15) \(1uF, \+1V35_VCC_DRAM\) is (?P<value>[\d.]+) mm from \S+, the nearest ball of its rail", "decoupling.{ref}.ball_mm"),
]


def rounded_up(text):
    return float(text) + (.5 * 10 ** -len(text.partition(".")[2]) if "." in text else 0)


def body_to_edge(outline, at, rot, size):
    """mm from a body of this size, centred on its footprint, to the board outline. 0 when it reaches over it."""
    w, h = size
    body = translate(rotate(box(-w / 2, -h / 2, w / 2, h / 2), -rot, origin=(0, 0)), *at)
    return body.distance(outline.boundary) if outline.covers(body) else 0.


class Answers:
    def __init__(self, root=ROOT, waived=None, pcb=None):
        self.root = Path(root)
        self.pcb = Path(pcb) if pcb else next((self.root / "hardware").glob("*.kicad_pcb"))
        self.waived = limits.waived(self.root) if waived is None else waived

    @cached_property
    def board(self):
        return routing.load(self.pcb, self.pcb.with_suffix(".kicad_pro"))

    @cached_property
    def loads(self):
        return decap_loads.Loads(self.board, decap.values(self.pcb), decap_loads.netlist(next((self.root / "hardware").glob("tau-zero*.kicad_sch"))))

    @cached_property
    def balls(self):
        """{capacitor: mm to the nearest ball of its rail}, by the function of the gate itself, not rounded."""
        return {c.ref: c.dist for c in decap.audit(self.board).caps}

    def exact(self, ref, printed):
        """The gate prints 4.08 mm as 4.1. The distance on the board, when it is the one that was printed. Else the largest value the text can mean."""
        mm = self.balls.get(ref, math.inf)
        return mm if f"{mm:.1f}" == printed else rounded_up(printed)

    @cached_property
    def fills(self):
        return routing.filled_zones(self.pcb)

    @cached_property
    def values(self):
        return decap.values(self.pcb)

    @cached_property
    def vias(self):
        """({(capacitor, net): mm to its via}, {capacitor: (rail, uF)}), measured as on the reference board: cap_vias.py."""
        rows = cap_vias.measure(self.board, self.fills)
        return rows, {ref: (net, decap.microfarads(self.values.get(ref, ""))) for ref, net in rows if net != "GND"}

    @cached_property
    def vcc_pg(self):
        """(highest |Z| of U1.D7 in mOhm from 1 to 20 MHz, [what is wrong]), calculated from the copper: pdn.py. It takes minutes."""
        root = sexpr.load(self.pcb)
        peak, _, _, wrong = pdn.vcc_pg(self.board, root, pdn.planes(root), pdn.values(root))
        return peak, wrong

    @cached_property
    def pairs(self):
        """{"P/N": (length of P and N outside the ball fields, share of it beside the other half)} with the pipeline's own functions."""
        spec = yaml.safe_load((self.root / "rea/spec.yaml").read_text())["electrical"]["high_speed"]
        zone, out = routing.neck_zone(routing.arrays(self.board)), {}
        for g in map(HighSpeedGroup.model_validate, spec):
            for pair in hispeed.pairs(hispeed.match(sorted(self.board.nets()), g.nets))[0]:
                share = routing_metrics.spacing(self.board, list(pair), zone)
                out["/".join(map(hispeed.bare, pair))] = [(self.outside(n), share.get(n, {}).get("share_mate_3w")) for n in pair]
        return out

    def outside(self, net):
        """mm of track outside the ball fields. The pipeline looks at the middle of a segment only. Here each segment is cut where it can cross
        an edge of a field: the fields are boxes round the arrays, so between two cuts it is inside or outside as a whole."""
        arrays = routing.arrays(self.board)
        zone, m = routing.neck_zone(arrays), routing.NECK_ZONE_MARGIN
        edges = [[e for a in arrays for e in (a.bbox[i] - m, a.bbox[i + 2] + m)] for i in (0, 1)]
        total = 0.
        for t in self.board.tracks:
            if t.net == net:
                way = [q - p for p, q in zip(t.a, t.b)]
                cuts = sorted({0., 1.} | {c for i in (0, 1) if way[i] for e in edges[i] if 0 < (c := (e - t.a[i]) / way[i]) < 1})
                total += t.length * sum(v - u for u, v in zip(cuts, cuts[1:]) if not zone(*(p + (u + v) / 2 * d for p, d in zip(t.a, way))))
        return total

    def nets(self, name):
        return [n for n in self.board.nets() if n and hispeed.bare(n) == name]

    @cached_property
    def assembled(self):
        """(kind of each part, True when assembly.py finds every body and no gap under its limits)"""
        sides, missing = assembly.shapes(self.pcb)
        return {ref: kind for parts in sides.values() for ref, kind, _ in parts}, not missing and not assembly.pairs(sides)

    @cached_property
    def gaps(self):
        """{DDR net: smallest edge gap to a foreign track, in widths of its own track}, for the lines of the H616 screen.
        A line that the screen flags beside DDR_VREF has no gap here, so no row answers it: the guide asks 4 W of VREF (vref_space.py)."""
        lines = [LineString((t.a, t.b)) for t in self.board.tracks]
        tree, out, vref = STRtree(lines), {}, set()
        for i, t in enumerate(self.board.tracks):
            if command_space.required(t.net, "", t.w):
                for j in tree.query(lines[i], predicate="dwithin", distance=5 * t.w + 1):
                    q = self.board.tracks[j]
                    if q.layer == t.layer and (need := command_space.required(t.net, q.net, t.w)):
                        gap = (lines[i].distance(lines[j]) - (q.w + t.w) / 2) / t.w
                        out[t.net] = min(gap, out.get(t.net, math.inf))
                        if hispeed.bare(q.net or "") == "DDR_VREF" and gap * t.w < need:
                            vref.add(t.net)
        return {net: gap for net, gap in out.items() if net not in vref}

    @cached_property
    def main_layer(self):
        """Share of the DDR command tracks on their main layer, in percent and at the low end of the pipeline's rounding to 0.1."""
        spec = yaml.safe_load((self.root / "rea/spec.yaml").read_text())["electrical"]["high_speed"]
        groups = [HighSpeedGroup.model_validate(g) for g in spec if g["name"] == "DDR_CA"]
        return 100 * (routing.quality(self.board, groups)["groups"]["DDR_CA"]["main_layer_share"] - .0005)

    @cached_property
    def returns(self):
        """Largest distance from a via of a DDR net to the nearest GND via."""
        ground = [(v.x, v.y) for v in self.board.vias if v.net == "GND"]
        vias = [(v.x, v.y) for v in self.board.vias if v.net and hispeed.bare(v.net).startswith("DDR_")]
        return max((min((math.dist(v, g) for g in ground), default=math.inf) for v in vias), default=math.inf)

    @cached_property
    def edge(self):
        """{part: mm from its body at the maker's largest size to the board edge}, for parts whose code is the one of the declared body."""
        declared = json.loads((self.root / "rea/critical.json").read_text())["bodies"]
        code = assembly.codes(self.pcb)
        return {f.ref: body_to_edge(self.board.outline, (f.x, f.y), f.rot, b.get("max_size_mm") or b["size_mm"])
                for f in kicad.load_board(self.pcb).footprints if (b := declared.get(f.ref)) and code[f.ref] == b["lcsc"]}

    @cached_property
    def edge_land(self):
        """{part: mm from its nearest land to the board edge}"""
        out = {}
        for p in self.board.pads:
            out[p.ref] = min(out.get(p.ref, math.inf), edge_rails.to_edge(p.geom(), self.board.outline))
        return out

    @cached_property
    def routed(self):
        """True while the texts of the order ask for routed edges, no V-cut and free tabs."""
        return edge_rails.ordered((self.root / "README.md").read_text())

    def near_edge(self, message):
        """The pipeline measures courtyard or lands, on purpose. Every part that it names needs a row with its own name, and only that row is
        measured by the body. A body beyond the limit is no answer: the joint is what cracks. At a routed edge without a V-cut 0.5 mm are enough for
        both, body and land (edge_rails.py). That says nothing about the 2.5 mm of JLCPCB's assembly terms, which edge_rails.py keeps open."""
        m = re.fullmatch(r"(\d+) parts within ([\d.]+) mm of the board edge: (.*)", message)
        refs = re.findall(r"(\w+) [\d.]+ mm(?:, |$)", m[3]) if m else []
        if not refs or len(refs) != int(m[1]) or not set(refs) <= self.edge.keys():
            return None
        said = [f"body of {r} {self.edge[r]:.3f} mm, the gate measures its courtyard" for r in refs]
        for i, ref in enumerate(refs):
            mm, name = self.edge[ref], f"board_edge.{ref}.body_mm"
            if self.routed and min(mm, land := self.edge_land.get(ref, -math.inf)) >= edge_rails.OWN - edge_rails.EPS:
                said[i] = (f"{ref}: body {mm:.3f} and land {land:.3f} mm, {edge_rails.OWN:g} is enough at a routed edge without a V-cut (edge_rails.py). "
                           f"The {edge_rails.TERMS:g} mm of JLCPCB's terms stay open")
                continue
            if mm < self.waived.get(name, math.inf):
                return False, "; ".join(said)
            said[i] = f"docs/WAIVERS.md accepts {name} {self.waived[name]:g}, measured {mm:.4g}"
        return True, "; ".join(said)

    def __call__(self, gate, where, message):
        strict = gate == "board.critical"
        if strict:
            for tag, section in SECTION.items():
                if message.startswith(tag):
                    gate, message = section, message.removeprefix(tag)
        return self.waiver(gate, where, message) or self.wrong(gate, message, strict)

    def waiver(self, gate, where, message):
        def allowed(name, value, ok):
            if name in self.waived and ok(value, self.waived[name]):
                return True, f"docs/WAIVERS.md accepts {name} {self.waived[name]:g}, measured {value:.4g}"

        if gate == "board.decoupling" and (m := re.match(r"(\w+) (\S+) pad has no .* within [\d.]+ mm \(", message)):
            if m[1] == pdn.PG_CAP and m[2] == pdn.RAILS["VCC_PG"]["net"] and "vcc_pg.peak_mohm" in self.waived:
                peak, wrong = self.vcc_pg
                return None if wrong else allowed("vcc_pg.peak_mohm", peak, lambda v, most: v <= most)
            own = cap_vias.OWN.get(m[1])
            if own and hispeed.bare(own.net) == m[2]:
                if own.limit not in self.waived:
                    return None
                mm = cap_vias.own_mm(self.board, self.fills, decap.microfarads(self.values.get(m[1], "")), m[1])
                return None if mm is None else allowed(own.limit, mm, lambda v, most: v <= most)
            rows, parts = self.vias
            net, = [n for n in {n for r, n in rows if r == m[1]} if hispeed.bare(n) == m[2]] or [None]
            mm, name = rows.get((m[1], net)), cap_vias.limit_name(*parts.get(m[1], ("", None)), net)
            if mm is not None and name and (said := allowed(name, mm, lambda v, most: v <= most)):
                return said
        for on, text, name in LIMITS:
            m = re.fullmatch(text, message)
            if on == gate and m:
                name = name.get(where) if isinstance(name, dict) else name.format(**m.groupdict())
                value = self.exact(m["ref"], m["value"]) if "ref" in m.groupdict() else rounded_up(m["value"])
                return name and allowed(name, value, lambda v, most: v <= most)
        if gate == "vendor" and message.startswith("H616 DDR 2W single / 4W pair edge spacing screen flags"):
            kind = command_space.kind(where)        # a name that nobody listed has no row
            return kind and where in self.gaps and allowed(f"h616.{kind}_gap_widths", self.gaps[where], lambda v, least: v >= least)
        if gate == "board.route_quality" and where == "DDR_CA" and re.match(r"only \d+% of the group's copper is on its main layer ", message):
            return allowed("route_quality.DDR_CA.main_layer", self.main_layer, lambda v, least: v >= least)
        if gate == "board.ddr" and (m := re.match(r"(\d+) holes in the DDR reference planes join three or more via antipads: ", message)):
            holes = re.findall(r"['\"]([\d.]+) mm on \S+ at \(", message)       # the gate names four at most: with more, one is not seen
            return len(holes) == int(m[1]) > 0 and allowed("critical.ddr_plane_hole_mm", max(map(rounded_up, holes)), lambda v, most: v <= most)
        if gate == "board.ddr" and re.match(r"\d+ DDR signal vias have no GND via within", message):
            return allowed("ddr.return_via_mm", self.returns, lambda v, most: v <= most)
        # Bodies as drawn have another message, "Body gap ...", which no row answers. The gap has six decimals here
        if gate == "board.critical" and (m := re.fullmatch(r"\[heuristic\] Centered bodies with [\w, ]+ at maximum size give gap ([\d.]+) mm below design allowance [\d.]+ mm", message)):
            return allowed(f"body_gap.{where}.max_size_mm", float(m[1]), lambda v, least: v >= least)
        return None

    def vref(self, place):
        """One place of vref_space.py. Inside the ball fields every pour has the limit vref.plane.gap_mm. For tracks, vias and pads GND and
        +1V35_VCC_DRAM have a limit each, in widths, and the signals one to pads and one to tracks and vias, in mm. Outside every net needs a row
        with its own name."""
        net = place["net"]
        if place["outside"]:
            name, unit = f"vref.outside.{net}.gap_mm", "mm"
        elif place["kind"] == "pour":
            name, unit = "vref.plane.gap_mm", "mm"
        elif place["quiet"]:
            name, unit = f"vref.{net}.gap_widths", "widths"
        else:
            name, unit = f"vref.signal_{'pad' if place['kind'] == 'pad' else 'copper'}.gap_mm", "mm"
        if name in self.waived and place[unit] >= self.waived[name]:
            return True, f"docs/WAIVERS.md accepts {name} {self.waived[name]:g}, measured {place[unit]:.4g}"
        return None

    def wrong(self, gate, message, strict):
        if gate == "board.edge_clearance":
            return self.near_edge(message)
        if gate == "board.decoupling":
            return self.loads.answer(message, decap.LIMIT_MM if strict else math.inf)
        if gate == "board.route_quality":
            if m := re.match(r"(\w+): \d+ hairpins \(the track turns back on itself outside a serpentine\)", message):
                nets = self.nets(m[1])
                if len(nets) == 1 and any(t.net == nets[0] for t in self.board.tracks) and not self.outside(nets[0]):
                    return True, f"{m[1]} has no copper outside the ball fields, and the pipeline counts hairpins only there (routing_metrics.py, NetMetrics)"
            if m := re.match(r"(\w+/\w+): the halves run side by side for only 0% of their length outside the ball field", message):
                halves = self.pairs.get(m[1], ())
                seen = [share for mm, share in halves if share is not None]
                if len(halves) == 2 and len(seen) == 1 and all(share is not None or not mm for mm, share in halves) and seen[0] >= routing.PAIR_MIN_COUPLED:
                    return True, f"only one half has copper outside the ball fields. {seen[0]:.0%} of it runs beside the other, at least {routing.PAIR_MIN_COUPLED:.0%}"
        if gate == "spacing":
            kinds, good = self.assembled
            if m := re.match(r"Spacing unverified for \d+ unclassified SMD footprints", message):
                return (True, "assembly.py has a body for every fitted part, and every gap passes") if good else None
            if re.match(r"\d+ pairs below JLCPCB recommended spacing among \d+ packages", message):
                return (True, "assembly.py passes: every pair of JLCPCB's table and the inductors, for which the table has no row") if good else None
        return None


def jlc_stock(path):
    """answers for sourcing.bom. JLCPCB assembles from its own stock, and checklist R3.04 asks for that stock, so a low count at LCSC's retail shop is
    answered when the gate itself measured enough at JLCPCB, attrition included. path: the gate's build/rea/parts.json. Any other finding stands."""
    parts = json.loads(Path(path).read_text()) if Path(path).is_file() else {}

    def answer(_gate, _where, message):
        found = re.fullmatch(r"(C\d+) LCSC stock (?:\d+|unverified), need \d+", message)
        row = parts.get(found[1], {}) if found else {}
        have, want = row.get("jlc_stock"), row.get("jlc_planned")
        if have is not None and want and have >= max(want, row["required"]):
            return True, f"JLCPCB has {have} for assembly, needs {want}"
    return answer


def left(gate, findings, answers):
    """(errors that stand, reasons of the others) of the findings of one gate."""
    stand, gone = [], []
    for f in findings:
        if f["severity"] == "error":
            said = answers(gate, f.get("where") or "", f["message"]) if gate in GATES else None
            if said and said[0]:
                gone.append(f"{f['message'][:60]}: {said[1]}")
            else:
                stand.append({**f, "message": f"{f['message']} ({said[1]})"} if said else f)
    return stand, gone


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("workspace", nargs="?", type=Path, default=ROOT)
    print(json.dumps(limits.waived(cli.parse_args().workspace), indent=1))
