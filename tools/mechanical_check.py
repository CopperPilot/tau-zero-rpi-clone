"""3D check of the fitted board (R6.12): heights on both faces, connector overhang, plugs, card path, ribbon latch, fit in a Pi Zero case.

    PYTHONPATH=<rea-hardware>/src:tools python tools/mechanical_check.py [[NAME=]BOARD.kicad_pcb ...] [--write REPORT.md]

Every part is measured in its own STEP model, placed as KiCad places it, and taken as the box around it. A part without a model on the board
is a failure. Its height is still taken from the model of its library footprint, when there is one. Coordinates as in tools/hard_constraints.py:
mm from the top left corner, connector edge at the top. Heights count from the face the part sits on.

Pass or fail: a model for every part, the height limits of rea/spec.yaml (to 0.1 mm, as they are written there), mouths of HDMI and USB not
behind the board edge, their shell legs whole on the board and 0.2 mm from its routed edge, room for neighbouring plugs and for the screw heads, nothing in the way of plugs, card or latch. The case is for
information: a fit is not required (owner decision 2 of 28 Dec, docs/BRIEF.md).
"""
import argparse
from dataclasses import dataclass
from functools import lru_cache
import math
import os
from pathlib import Path
import re
import sys

import yaml

import hard_constraints as hc
from hard_constraints import ROOT, PCB, Row, table
from rea_hardware import routing, sexpr as sx

# Plug body 12.35 x 6.5 mm at most, shell 6.65 mm deep: USB Type-C Cable and Connector Specification R2.0, Figure 3-11, p58.
# Distance of two receptacles side by side at least 12.85 mm: Figure 3-79, p136, informative.
USB_PLUG, USB_PITCH = (12.35, 6.5), 12.85
PLUG_SHELL = 6.65
# Shell length of the receptacle 6.20 +/-0.20 mm: Release 2.5, section 3.2.1, note 7, p46. The overmould of a seated plug stops before its mouth.
SOCKET, SOCKET_TOL = 6.20, .20
# Copper to a routed edge and to a V-cut: https://jlcpcb.com/capabilities/pcb-capabilities, read on 30 Dec 2026. It has no figure for a whole
# plated slot to the edge. Its 1 mm from hole to edge is for castellated half-holes, which this board does not have.
ROUTED, VCUT = .2, .4
LEGS = 4                 # plated shell slots of each of the three sockets
USB_OVERHANG = "1.39 mm by HRO's drawing is meant so (coordinator, 30 Dec 2026)"
# For the PCB remark field of the order, which takes 200 characters. README.md has the same text.
ORDER_REMARK = ("Route all four board edges, no V-cut: copper is 0.3 mm from edge. USB-C, HDMI and FPC J1 overhang 1.4 mm: slot rails there. "
                "Mouse-bite tabs 1.5 mm from any part, none at antenna. Keep mask 1:1.")
# The HDMI specification with the plug drawing is not public. 14.0 x 8.4 mm is the cable plug of JAE's DC2 series, the only published size found:
# https://www.electronicspecifier.com/products/cables-and-connecting/mini-hdmi-connectors-from-jae (2008)
HDMI_PLUG = (14.0, 8.4)
# Head of an M2.5 pan head screw, the size for the holes of a Raspberry Pi: 5.0 mm at most, ISO 7045:2011 Table 1
SCREW_HEAD = 5.0
COURTYARD = 2.95       # MountingHole_2.7mm_M2.5 of KiCad 10
HOLES = ("H1", "H2", "H3", "H4")
# Hirose DM3 series 2017.1 p3, from the contact end of the body: card locked, pushed to the stop, ejected. Card 11 mm wide
CARD = dict(lock=17.55, push=16.75, eject=21.55)
CARD_W = 11.0
LATCH = 3.52             # HanElectricity 05A20LXX rev A, section A-A: height with the latch open. It turns by 90 degrees over the housing
PLUG_REACH = 35.0        # length of the plug body, reference dimension in Figure 3-11
# Official Raspberry Pi Zero case, https://datasheets.raspberrypi.com/case/raspberry-pi-zero-case-mechanical-drawing.pdf (RAS01080_1001_4).
# Openings 12.13 and 8.80 mm wide are its dimensions. It gives no inner heights. Read off the front view at its own scale (79.00 mm wide):
# the USB openings are 3.8 mm high, and the shells of the connectors, which stand on the board, end 3.3 mm above the outer face of the base.
CASE = dict(hdmi_w=12.13, usb_w=8.80, usb_h=3.8, board_top=3.3)
CASE_SOURCE = "Raspberry Pi Zero case, https://datasheets.raspberrypi.com/case/raspberry-pi-zero-case-mechanical-drawing.pdf"
BARE = ("MountingHole", "TestPoint")


@dataclass
class Part:
    ref: str
    name: str
    top: bool            # sits on F.Cu
    box: tuple           # x0, y0, x1, y1
    height: float        # above its own face
    below: float         # reaches this far through the board, from its own face
    own_model: bool


@lru_cache(maxsize=None)
def solid_box(path):
    """(x0, y0, z0, x1, y1, z1) of a STEP file, y up."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.STEPControl import STEPControl_Reader

    reader, box = STEPControl_Reader(), Bnd_Box()
    if "RetDone" not in str(reader.ReadFile(str(path))):
        raise ValueError(f"{Path(path).name} cannot be read")
    reader.TransferRoots()
    BRepBndLib.AddOptimal_s(reader.OneShape(), box, False, False)
    if box.IsVoid():
        raise ValueError(f"{Path(path).name} is empty")
    low, high = box.CornerMin(), box.CornerMax()
    return low.X(), low.Y(), low.Z(), high.X(), high.Y(), high.Z()


def located(uri, project):
    """The file of a model. KiCad's own library moves with its version, so any ${KICADn_3DMODEL_DIR} is the installed one."""
    own = os.environ.get("KICAD10_3DMODEL_DIR", "/usr/share/kicad/3dmodels")
    return Path(re.sub(r"\$\{KICAD\d*_3DMODEL_DIR\}", own, uri.replace("${KIPRJMOD}", str(project))))


def turned(points, angles):
    """KiCad turns a model by the negative angles about x, then y, then z."""
    for axis, angle in enumerate(angles):
        c, s = math.cos(math.radians(-angle)), math.sin(math.radians(-angle))
        i, j = (axis + 1) % 3, (axis + 2) % 3
        points = [[p[k] if k == axis else p[i] * c - p[j] * s if k == i else p[i] * s + p[j] * c for k in range(3)] for p in points]
    return points


def model_box(models, project):
    """Box around all models of a footprint, in its own frame, y up."""
    every = []
    for uri, offset, scale, rotate in models:
        path = located(uri, project)
        if not path.is_file():
            raise ValueError(f"model {Path(uri).name} is not on disk")
        b = solid_box(path)
        corners = [[b[3 * (i >> k & 1) + k] * scale[k] for k in range(3)] for i in range(8)]
        every += [[c + o for c, o in zip(p, offset)] for p in turned(corners, rotate)]
    return [f(p[k] for p in every) for f in (min, max) for k in range(3)]


def models_of(node):
    def xyz(m, key, default):
        v = sx.child(sx.child(m, key), "xyz") if sx.child(m, key) else None
        return tuple(sx.num(v, i) for i in (1, 2, 3)) if v else default
    return [(str(m[1]), xyz(m, "offset", (0, 0, 0)), xyz(m, "scale", (1, 1, 1)), xyz(m, "rotate", (0, 0, 0)))
            for m in sx.children(node, "model") if sx.value(sx.child(m, "hide"), 1, "no") != "yes"]


def library_models(name, project):
    for folder in ("libs/tau_zero.pretty", "lcsc.pretty"):
        path = project / folder / f"{name}.kicad_mod"
        if path.is_file():
            return models_of(sx.load(path))
    return []


def parts_of(seen, project):
    """(parts, [refs without any usable model])"""
    parts, lost = [], []
    for fp in sx.children(seen.root, "footprint"):
        ref, name = sx.prop(fp, "Reference"), str(sx.value(fp, 1, "")).split(":")[-1]
        flags = {str(v) for v in (sx.child(fp, "attr") or [])[1:]}
        if name.startswith(BARE) or "dnp" in flags:
            continue
        x, y, angle, face = seen.board.footprints[ref]
        own = models_of(fp)
        try:
            models = own or library_models(name, project)
            if not models:
                raise ValueError("no model")
            x0, y0, z0, x1, y1, z1 = model_box(models, project)
        except ValueError as exc:
            lost.append(f"{ref} ({exc})")
            continue
        up = face == "F.Cu"
        # Footprints have y down. One on the back is stored mirrored, so there the model's y has the sign of the file
        corners = [(px, -py if up else py) for px in (x0, x1) for py in (y0, y1)]
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        at = [(x - seen.x0 + px * c + py * s, y - seen.y0 - px * s + py * c) for px, py in corners]
        box = tuple(f(p[k] for p in at) for f in (min, max) for k in (0, 1))
        parts.append(Part(ref, name, up, box, z1, max(0, -z0), bool(own)))
    return parts, lost


def meet(a, b, slack=.01):
    return a[0] < b[2] - slack and b[0] < a[2] - slack and a[1] < b[3] - slack and b[1] < a[3] - slack


def board_mm(root):
    """Thickness of the board file. 1.6 was typed in here until 29 Dec."""
    return sx.num(sx.child(sx.child(root, "general"), "thickness"))


def tallest(parts, n=5):
    return ", ".join(f"{p.ref} {p.height:.2f}" for p in sorted(parts, key=lambda p: -p.height)[:n])


def check(pcb, project=None, limits=None):
    project = Path(project or ROOT / "hardware")
    limits = limits or yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["board"]["max_component_height_mm"]
    seen = hc.Seen(pcb)
    parts, lost = parts_of(seen, project)
    by = {p.ref: p for p in parts}
    thick = board_mm(seen.root)
    rows = []

    def add(*args):
        rows.append(Row(*args))

    old = [p.ref for p in parts if not p.own_model]
    add("3D models", "one for every fitted part", (f"{len(parts)} parts measured" + (f". No model at all: {', '.join(lost)}" if lost else "") +
        (f". Not on the board, taken from the library: {', '.join(old)}. Update these footprints from the library" if old else "")), bool(parts) and not lost and not old)
    faces = {True: [p for p in parts if p.top], False: [p for p in parts if not p.top]}
    for up, name, key in ((True, "Heights on the front", "top"), (False, "Heights on the back", "bottom")):
        high = max((p.height for p in faces[up]), default=0)
        add(name, f"at most {limits[key]} mm", f"{len(faces[up])} parts, tallest: {tallest(faces[up]) or 'none'} mm", round(high, 1) <= limits[key] and bool(parts))
    legs = [(p.below - thick, p) for p in parts if p.below > thick]
    add("Legs through the board", "listed", ", ".join(f"{p.ref} {mm:.2f} mm out of the {'back' if p.top else 'front'}" for mm, p in legs) or "none", None)

    missing = [r for r in ("HDMI1", "TYPEC1", "TYPEC2", "TF1", "J1", "DP40") if r not in by]
    if missing:
        add("Connectors", "all measured", f"not measured: {', '.join(missing)}", False)
        return rows, parts
    width = seen.x1 - seen.x0
    for ref in ("HDMI1", "TYPEC1", "TYPEC2"):
        out = -by[ref].box[1]
        usb = ref != "HDMI1"
        add(f"{ref}: mouth beyond the board edge", "at least 0 mm, or the plug meets the board" + (f". {USB_OVERHANG}" if usb else ""), f"{out:.2f} mm", out >= 0)
        if usb:
            gap = out + PLUG_SHELL - SOCKET
            add(f"{ref}: overmould of a seated plug to the board edge", f"more than 0 mm: plug shell {PLUG_SHELL}, socket {SOCKET:.2f} +/-{SOCKET_TOL:.2f} mm deep",
                f"{gap:.2f} mm, {gap - SOCKET_TOL:.2f} at the deepest socket", gap > SOCKET_TOL)
        rows += leg_rows(seen, ref)
    rows += edge_rows(seen, pcb)
    add("J1: beyond the board edge", "listed", f"{-by['J1'].box[0]:.2f} mm", None)

    plugs = {}
    for ref in ("TYPEC1", "TYPEC2"):
        b = by[ref].box
        x = (b[0] + b[2]) / 2
        plugs[ref] = (x - USB_PLUG[0] / 2, b[1] - PLUG_REACH, x + USB_PLUG[0] / 2, b[1])
        hit = [p.ref for p in parts if p.ref != ref and meet(plugs[ref], p.box)]
        add(f"{ref}: room for a plug of {USB_PLUG[0]} x {USB_PLUG[1]} mm", "no part in it", ", ".join(hit) or "free", not hit)
    middle = {r: (by[r].box[0] + by[r].box[2]) / 2 for r in ("HDMI1", "TYPEC1", "TYPEC2")}
    pitch = abs(middle["TYPEC2"] - middle["TYPEC1"])
    add("TYPEC1 to TYPEC2: two plugs side by side", f"more than {USB_PLUG[0]} mm, the widest plug USB allows (Figure 3-11)",
        f"{pitch:.2f} mm, {pitch - USB_PLUG[0]:+.2f} mm", pitch > USB_PLUG[0])
    add("TYPEC1 to TYPEC2: distance USB recommends", f"{USB_PITCH} mm (Figure 3-79, informative)",
        f"{pitch:.2f} mm, " + ("met" if pitch >= USB_PITCH else f"not met, {USB_PITCH - pitch:.2f} mm short"), None)
    gap = abs(middle["HDMI1"] - middle["TYPEC2"])
    need = (USB_PLUG[0] + HDMI_PLUG[0]) / 2
    add("TYPEC2 to HDMI1: two plugs side by side", f"more than {need:.2f} mm: USB plug {USB_PLUG[0]} mm, mini HDMI plug {HDMI_PLUG[0]} mm (JAE)",
        f"{gap:.2f} mm, {gap - need:+.2f} mm", gap > need)
    rows += screw_rows(seen, parts)

    slot = seen.port(next(p for p in hc.PORTS if p.ref == "TF1"))[0]
    tf = by["TF1"]
    end = {k: tf.box[0] + v - width for k, v in CARD.items()}
    path = (tf.box[2], slot - CARD_W / 2, width + CARD["eject"], slot + CARD_W / 2)
    hit = [p.ref for p in parts if p.ref != "TF1" and p.top == tf.top and meet(path, p.box)]
    add("TF1: path of the card", "no part in it", ", ".join(hit) or f"free, {CARD_W} mm wide from the slot to the edge", not hit)
    add("TF1: card at its stop", "still beyond the board edge, to be pushed by a finger",
        f"{end['push']:.2f} mm beyond the edge, locked {end['lock']:.2f}, ejected {end['eject']:.2f}", end["push"] >= 0)

    j1 = by["J1"]
    hit = [p.ref for p in parts if p.ref != "J1" and p.top == j1.top and meet(j1.box, p.box)]
    near = [f"{p.ref} {p.height:.1f} mm high" for p in parts if p.ref not in ("J1", *hit) and p.top == j1.top and p.height > j1.height and
            meet((j1.box[0] - 1, j1.box[1] - 1, j1.box[2] + 1, j1.box[3] + 1), p.box)]
    add(f"J1: latch, {LATCH} mm high when open", "no part over the housing", (", ".join(hit) or "free") + (f". Taller parts within 1 mm: {', '.join(near)}" if near else ""), not hit)
    rows += case_rows(seen, parts, legs, thick)
    return rows, parts


def edge_rows(seen, pcb):
    """Nearest copper of any layer to each of the four edges: lands, tracks, vias and saved pours."""
    from shapely.geometry import LineString, Point

    board = seen.board
    copper = [(p.geom(), f"land {p.ref}.{p.num}") for p in board.pads if p.kind != "np_thru_hole"]
    copper += [(LineString([t.a, t.b]).buffer(t.w / 2), f"track {t.net}") for t in board.tracks]
    copper += [(Point(v.x, v.y).buffer(v.size / 2), f"via {v.net}") for v in board.vias]
    copper += [(shape, f"pour {net} on {layer}") for layer, net, shape, *_ in routing.filled_zones(pcb)]
    bounds = [(g.bounds, text) for g, text in copper]
    for name, far in {"USB and HDMI": lambda b: b[1] - seen.y0, "J1": lambda b: b[0] - seen.x0, "TF1": lambda b: seen.x1 - b[2], "header": lambda b: seen.y1 - b[3]}.items():
        mm, text = min((far(b), text) for b, text in bounds)
        yield Row(f"Copper to the {name} edge", f"at least {ROUTED} mm, routed edge (JLCPCB)", f"{mm:.2f} mm, {text}" + (f". Too near for a V-cut, {VCUT} mm" if mm < VCUT else ""), mm >= ROUTED - 1e-6)


def leg_rows(seen, ref):
    """The plated shell slots of a socket: whole on the board, with a ring all round, and how far from the edge."""
    from shapely.geometry import LineString, Point

    board = seen.board.outline
    legs = [(p.geom(), (LineString(p.slot_centerline()) if p.slot_length else Point(p.x, p.y)).buffer(p.drill / 2))
            for p in seen.board.pads if p.ref == ref and p.kind == "thru_hole"]
    whole = sum(board.contains(land) and land.contains(hole) for land, hole in legs)
    ring = min((land.exterior.distance(hole) if land.contains(hole) else 0 for land, hole in legs), default=0)
    yield Row(f"{ref}: shell legs on the board", f"{LEGS}, land and slot whole inside the outline, closed ring", f"{whole} of {len(legs)}, narrowest ring {ring:.2f} mm", whole == len(legs) == LEGS)
    land, hole = (min((g.distance(board.exterior) if board.contains(g) else 0 for g in shapes), default=0) for shapes in ([g for g, _ in legs], [h for _, h in legs]))
    yield Row(f"{ref}: shell lands to the board edge", f"at least {ROUTED} mm, routed edge (JLCPCB)", f"{land:.2f} mm" + (f". Too near for a V-cut, {VCUT} mm" if land < VCUT else ""),
              land >= ROUTED - 1e-6)
    yield Row(f"{ref}: shell slots to the board edge", "listed. JLCPCB publishes no minimum for a whole plated slot", f"{hole:.2f} mm", None)


def outer_copper(seen):
    """(text, net, face, shape) of all copper on the outer layers: lands, tracks, vias and the saved zone fills."""
    from shapely.geometry import LineString, Point, Polygon

    board, outer = seen.board, ("F.Cu", "B.Cu")
    for p in board.pads:
        if p.ref not in HOLES:
            yield from ((f"land {p.ref}.{p.num}", p.net, f, p.geom()) for f in outer if p.on(f))
    for t in board.tracks:
        if t.layer in outer:
            yield "track", t.net, t.layer, LineString([t.a, t.b]).buffer(t.w / 2)
    for v in board.vias:
        yield from (("via", v.net, f, Point(v.x, v.y).buffer(v.size / 2)) for f in outer if f in board.span(v))
    for zone in sx.children(seen.root, "zone"):
        net = str(sx.value(sx.child(zone, "net_name") or sx.child(zone, "net"), 1, ""))
        for fill in sx.children(zone, "filled_polygon"):
            layer = str(sx.value(sx.child(fill, "layer"), 1, ""))
            if layer in outer:
                yield "zone", net, layer, Polygon([(sx.num(q, 1), sx.num(q, 2)) for q in sx.child(fill, "pts")[1:]]).buffer(0)


def screw_rows(seen, parts):
    """Room for a screw head on both faces, because the screw may come from either side. Bodies, connector shells and lands count."""
    from shapely.geometry import Point

    holes = {p.ref: (p.x, p.y) for p in seen.board.pads if p.ref in HOLES and p.drill}
    copper = list(outer_copper(seen))
    side = {"F.Cu": "front", "B.Cu": "back"}
    for ref in HOLES:
        item, want = f"{ref}: M2.5 screw head, both faces", f"no body or land within {SCREW_HEAD / 2} mm of the centre, head {SCREW_HEAD} mm (ISO 7045)"
        if ref not in holes:
            yield Row(item, want, f"{ref} not found", False)
            continue
        x, y = holes[ref]
        u, v, centre = x - seen.x0, y - seen.y0, Point(x, y)
        near = [(math.hypot(max(p.box[0] - u, 0, u - p.box[2]), max(p.box[1] - v, 0, v - p.box[3])), f"{p.ref} on the {'front' if p.top else 'back'}") for p in parts]
        shapes = [(g.distance(centre), text, net, side[f]) for text, net, f, g in copper]
        near += [(d, f"{text} on the {f}") for d, text, _, f in shapes if text.startswith("land ")]
        near.sort()
        under = [f"{text} {d:.2f}" for d, text in near if d < SCREW_HEAD / 2 - 1e-6]
        yield Row(item, want, f"{', '.join(under)} mm" if under else f"free, nearest {near[0][1]} {near[0][0]:.2f} mm" if near else "nothing measured", bool(near) and not under)
        ring = [f"{text} {d:.2f}" for d, text in near if SCREW_HEAD / 2 - 1e-6 <= d < COURTYARD]
        yield Row(f"{ref}: between head and courtyard", f"{SCREW_HEAD / 2} to {COURTYARD} mm, the courtyard of MountingHole_2.7mm_M2.5", f"{', '.join(ring)} mm" if ring else "none", None)
        live = {}
        for d, text, net, f in shapes:
            if net != "GND" and d < SCREW_HEAD / 2 - 1e-6:
                key = f"{net or 'no net'} {text} on the {f}"
                live[key] = min(d, live.get(key, d))
        yield Row(f"{ref}: other copper than GND under the head", "listed, only solder mask is between it and the screw",
                  ", ".join(f"{k} {d:.2f} mm" for k, d in sorted(live.items(), key=lambda i: i[1])) or "none", None)


def case_rows(seen, parts, legs, thick):
    """What a case for the Pi Zero collides with. The Pi Zero has all its parts on the front."""
    ports = {p.ref: p for p in hc.PORTS}
    off = {r: seen.port(ports[r])[0] - ports[r].pi for r in ports}
    hdmi = next(p for p in parts if p.ref == "HDMI1")
    usb = next(p for p in parts if p.ref == "TYPEC1")
    half = (CASE["hdmi_w"] - (hdmi.box[2] - hdmi.box[0])) / 2
    yield Row("Case: HDMI opening", f"at most {half:.2f} mm off, opening {CASE['hdmi_w']} mm wide", f"{abs(off['HDMI1']):.2f} mm off. " +
              ("**Collides**" if abs(off["HDMI1"]) > half else "fits"), None)
    yield Row("Case: USB openings", f"made for micro USB, {CASE['usb_w']} x {CASE['usb_h']} mm", f"USB-C shell {usb.box[2] - usb.box[0]:.2f} x {usb.height:.2f} mm, "
              f"plug body up to {USB_PLUG[0]} x {USB_PLUG[1]} mm. **Collides**", None)
    room = CASE["board_top"] - thick
    back = [p for p in parts if not p.top]
    sure = [p for p in back if p.height > room]
    yield Row("Case: space under the board", f"at most {room:.1f} mm with the floor of the base, so less than that inside. The Pi Zero has no parts there",
              f"{len(back)} parts on the back, up to {max((p.height for p in back), default=0):.2f} mm: {tallest(back, 8) or 'none'}. " +
              (f"{', '.join(p.ref for p in sure)} **collide** whatever the floor is" if sure else
               f"**Collide** with a floor thicker than {room - max(p.height for p in back):.1f} mm at the tallest" if back else "fits"), None)
    yield Row("Case: header", "a lid with the header opening", f"{next(p for p in parts if p.ref == 'DP40').height:.2f} mm high, legs {max((mm for mm, p in legs if p.ref == 'DP40'), default=0):.2f} mm out of the back. The closed lid is for a Pi without header", None)
    yield Row("Case: card and ribbon", "Pi Zero positions", f"card {off['TF1']:+.2f} mm, ribbon {off['J1']:+.2f} mm off. J1 reaches {-next(p for p in parts if p.ref == 'J1').box[0]:.2f} mm over the edge, that of the Pi does not", None)
    yield Row("Case: posts", f"Pi Zero holes {hc.PI_HOLE} mm", f"ours are {', '.join(f'{d:.2f}' for d in sorted({p.drill for p in seen.board.pads if p.ref in HOLES and p.drill}))} mm at the same centres", None)


SCREW_NOTE = ('**Screws: put an insulating washer (nylon) under every head and nut at all four holes, on both faces, or use plastic screws.** Tracks or vias can lie under a head with only solder mask between. Which holes and nets changes with every layout: see the rows "other copper than GND under the head".')


def document(boards):
    lines = ["# 3D check", "", "Written by `tools/mechanical_check.py`, do not edit. Checklist item R6.12.", "",
             "Measured in the STEP models of the parts, not on hardware. Coordinates and names as in [hard-constraints.md](hard-constraints.md).", "",
             "For information: a standard Raspberry Pi Zero case does not fit, on either layout. " + hc.NO_CASE, "The HDMI opening is 5.10 mm off, the USB openings are made for micro USB, and",
             "both layouts have parts on the back, where the Pi Zero has none. The rows named Case give the numbers.", "",
             f"**For the PCB remark field of the order:** {ORDER_REMARK}", "", SCREW_NOTE, ""]
    for name, rows in boards.items():
        lines += [f"## {name}", "", *table(rows), ""]
    lines += ["## Sources", "", "- USB Type-C Cable and Connector Specification R2.0, August 2019, Figure 3-11 (p57-58) and Figure 3-79 (p136, informative)",
              "- The same specification, Release 2.5, March 2026, section 3.2.1 note 7 (p46): length of the receptacle shell",
              "- JLCPCB, https://jlcpcb.com/capabilities/pcb-capabilities, read on 30 Dec 2026: copper to a routed edge 0.2 mm, to a V-cut 0.4 mm. No figure for a whole plated slot to the edge",
              "- ISO 7045:2011 Table 1: head of an M2.5 pan head screw, 5.0 mm at most",
              "- Mini HDMI plug 14.0 x 8.4 mm: JAE DC2 cable plug as reported in 2008, https://www.electronicspecifier.com/products/cables-and-connecting/mini-hdmi-connectors-from-jae. One maker's plug, not a limit of a standard",
              f"- {CASE_SOURCE}. Its drawing gives the widths of the openings. Heights were read off its front view, about +/-0.2 mm. It gives no inner heights and no wall thickness",
              "- Hirose DM3 series 2017.1 p3 (card positions); HanElectricity 05A20LXX rev A (latch); height limits: rea/spec.yaml, board.max_component_height_mm",
              "- Models of U8, U10, L2, L3, LP1-LP3 and ED20-ED27: tools/simple_models.py, with the data sheet of each", ""]
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("boards", nargs="*", default=[str(ROOT / PCB)], metavar="[NAME=]BOARD")
    cli.add_argument("--write", type=Path, help="write the table as Markdown")
    args = cli.parse_args()
    done = {}
    for text in args.boards:
        name, _, path = text.rpartition("=")
        name = name or Path(path).stem
        if name in done:
            raise ValueError(f"Two boards named {name}")
        done[name], _ = check(path)
        print("\n".join([name, *table(done[name])]))
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(document(done))
    failed = [f"{n}: {r.item}" for n, rows in done.items() for r in rows if r.ok is False]
    print("FAIL " + "; ".join(failed) if failed else "PASS")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
