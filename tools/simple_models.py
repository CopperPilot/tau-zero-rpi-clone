"""Write the plain 3D models (a body and its terminals) of parts whose library entry has none, and enter them in the footprints.

    python tools/simple_models.py [--check]

Bodies have the largest height and the nominal outline of the data sheet, so a height taken from them is on the safe side. --check writes
nothing and fails when a file differs from what this script makes. Model axes as in KiCad: x right, y up, z = 0 on the board.
"""
import argparse
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "hardware/libs/tau_zero.pretty"
SHAPES = ROOT / "hardware/libs/tau_zero.3dshapes"
URI = "${KIPRJMOD}/libs/tau_zero.3dshapes"
LIFT = .02           # body above the board, the terminals reach down to it
BLACK, GREY, TIN = (.12, .12, .13), (.33, .33, .35), (.8, .8, .82)


def ends(length, width, lap):
    """Terminals over both ends of a chip part, x along the part."""
    return [(s * (length - lap) / 2, 0, lap, width) for s in (-1, 1)]


# footprint: (x, y, height), colour, [(x, y, size x, size y) of each terminal], height of the terminals, parts, source
PARTS = {
    "VSON-HR-10_2x3_P0.5_TI_DLA0010A": (
        (2.0, 3.0, 1.0), BLACK,
        [(-.8, 1 - .5 * i, .4, .25) for i in range(5)] + [(.65, 1 - .5 * i, .7, .25) for i in (0, 1, 3, 4)] + [(.45, 0, 1.1, .25)], .1,
        "U8 TPS63802DLAR", "TI drawing DLA0010A 4223750/D: 1.9 to 2.1 x 2.9 to 3.1 mm, 1.0 mm max height"),
    "WSON-6-1EP_2x2_P0.65_TI_DRV0006A": (
        (2.0, 2.0, .8), BLACK, [(x, y, .3, .3) for x in (-.85, .85) for y in (.65, 0, -.65)] + [(0, 0, 1.0, 1.6)], .1,
        "U10 TLV76718DRVR", "TI drawing DRV0006A 4222173/D: 1.9 to 2.1 mm square, 0.8 mm max height"),
    "L_Murata_DFE201612E_2016": (
        (2.0, 1.6, 1.2), GREY, ends(2.0, 1.6, .5), .3, "L3 DFE201612E-R47M=P2", "Murata J(E)TE243A-0006B-01 p1: 2.0 +/-0.2 x 1.6 +/-0.2 mm, 1.2 mm max, terminals 0.5 mm"),
    "L_Cybermax_CMLO252010T": (
        (2.5, 2.0, 1.0), GREY, ends(2.5, 2.0, .9), .1, "LP1, LP2, LP3 CMLO252010T1R0MTT", "Cybermax CMLO252010T p1: 2.5 +/-0.2 x 2.0 +/-0.2 mm, 1.0 mm max, terminals 0.9 mm"),
    "L_Abracon_AOTA-B252010S": (
        (2.5, 2.0, 1.0), GREY, ends(2.5, 2.0, .85), .1, "L2 AOTA-B252010S1R5MT", "Abracon AOTA-B252010S 6/30/2023: 2.5 x 2.0 x 1.0 mm. Terminal length from its land pattern"),
    "D_DFN0603-2_TPESD0P2RF": (
        (.3, .6, .33), BLACK, [(0, s * .205, .245, .19) for s in (1, -1)], .05,
        "ED20 to ED27 TPESD0P2RF-02LS", "TPESD0P2RF data sheet, table DFN0603-2: D 0.60, E 0.30, A 0.33 max, b 0.245, L 0.19 mm"),
}


class Step:
    """A STEP file of coloured boxes, written directly: OpenCASCADE numbers its records differently in every run."""

    def __init__(self, name):
        self.name, self.lines = name, []

    def __call__(self, text):
        self.lines.append(text)
        return f"#{len(self.lines)}"

    def point(self, p):
        return self("CARTESIAN_POINT('',({},{},{}))".format(*(f"{v:.6g}" + ("" if "." in f"{v:.6g}" else ".") for v in p)))

    def direction(self, d):
        return self("DIRECTION('',({}.,{}.,{}.))".format(*d))

    def box(self, low, high):
        """A solid from eight corners. Corner i has its x, y and z from bits 0, 1 and 2."""
        at = [tuple((high if i >> k & 1 else low)[k] for k in range(3)) for i in range(8)]
        corner = [self.point(p) for p in at]
        vertex = [self(f"VERTEX_POINT('',{c})") for c in corner]
        edges = {}
        for i in range(8):
            for k in range(3):
                if not i >> k & 1:
                    axis = self.direction([int(k == n) for n in range(3)])
                    line = self(f"LINE('',{corner[i]},{self(f"VECTOR('',{axis},1.)")})")
                    edges[i, i | 1 << k] = self(f"EDGE_CURVE('',{vertex[i]},{vertex[i | 1 << k]},{line},.T.)")
        faces = []
        for k in range(3):
            u, v = (k + 1) % 3, (k + 2) % 3
            for side in (0, 1):
                base = side << k
                ring = [base, base | 1 << u, base | 1 << u | 1 << v, base | 1 << v]  # counter-clockwise seen from +k
                if not side:
                    ring.reverse()
                loop = []
                for p, q in zip(ring, ring[1:] + ring[:1]):
                    ahead = (p, q) in edges
                    loop.append(self(f"ORIENTED_EDGE('',*,*,{edges[(p, q) if ahead else (q, p)]},.{'T' if ahead else 'F'}.)"))
                bound = self(f"FACE_OUTER_BOUND('',{self(f"EDGE_LOOP('',({','.join(loop)}))")},.T.)")
                normal = [0, 0, 0]
                normal[k] = 1 if side else -1
                place = self(f"AXIS2_PLACEMENT_3D('',{corner[ring[0]]},{self.direction(normal)},{self.direction([int(n == u) for n in range(3)])})")
                plane = self(f"PLANE('',{place})")
                faces.append(self(f"ADVANCED_FACE('',({bound}),{plane},.T.)"))
        return self(f"MANIFOLD_SOLID_BREP('',{self(f"CLOSED_SHELL('',({','.join(faces)}))")})")

    def style(self, solid, rgb):
        fill = self(f"FILL_AREA_STYLE('',({self('FILL_AREA_STYLE_COLOUR({},{})'.format("''", self("COLOUR_RGB('',{},{},{})".format(*rgb))))}))")
        side = self(f"SURFACE_SIDE_STYLE('',({self(f'SURFACE_STYLE_FILL_AREA({fill})')}))")
        return self(f"STYLED_ITEM('',({self(f'PRESENTATION_STYLE_ASSIGNMENT(({self(f"SURFACE_STYLE_USAGE(.BOTH.,{side})")}))')}),{solid})")

    def text(self, solids):
        """solids: [(solid, colour)]"""
        units = [self(u) for u in ("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )", "( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )",
                                   "( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")]
        close = self(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-06),{units[0]},'distance_accuracy_value','')")
        context = self(f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({close})) "
                       f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({','.join(units)})) REPRESENTATION_CONTEXT('','') )")
        origin = self(f"AXIS2_PLACEMENT_3D('',{self.point((0, 0, 0))},{self.direction((0, 0, 1))},{self.direction((1, 0, 0))})")
        shape = self(f"ADVANCED_BREP_SHAPE_REPRESENTATION('{self.name}',({','.join([origin, *(s for s, _ in solids)])}),{context})")
        app = self("APPLICATION_CONTEXT('automotive design')")
        self(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
        product = self(f"PRODUCT('{self.name}','{self.name}','',({self(f"PRODUCT_CONTEXT('',{app},'mechanical')")}))")
        self(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({product}))")
        version = self(f"PRODUCT_DEFINITION_FORMATION('','',{product})")
        design = self(f"PRODUCT_DEFINITION('design','',{version},{self(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")})")
        self(f"SHAPE_DEFINITION_REPRESENTATION({self(f"PRODUCT_DEFINITION_SHAPE('','',{design})")},{shape})")
        styles = [self.style(solid, rgb) for solid, rgb in solids]
        self(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(styles)}),{context})")
        return "\n".join(["ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('Body and terminals'),'2;1');",
                          f"FILE_NAME('{self.name}.step','2026-01-01T00:00:00',(''),(''),'','tools/simple_models.py','');",
                          "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));", "ENDSEC;", "DATA;",
                          *(f"#{i} = {line};" for i, line in enumerate(self.lines, 1)), "ENDSEC;", "END-ISO-10303-21;", ""])


def write_step(path, name, body, colour, terminals, thick):
    step = Step(name)
    w, h, top = body
    solids = [(step.box((-w / 2, -h / 2, LIFT), (w / 2, h / 2, top)), colour)]
    solids += [(step.box((x - sx / 2, y - sy / 2, 0), (x + sx / 2, y + sy / 2, thick)), TIN) for x, y, sx, sy in terminals]
    path.write_text(step.text(solids))


def with_model(text, name):
    entry = f'\t(model "{URI}/{name}.step"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n'
    if entry in text:
        return text
    if "(model " in text:
        raise ValueError(f"{name} already has another model")
    return text.rstrip()[:-1].rstrip() + "\n" + entry + ")\n"


def make(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (body, colour, terminals, thick, _, _) in PARTS.items():
        write_step(folder / f"{name}.step", name, body, colour, terminals, thick)


def stale():
    with tempfile.TemporaryDirectory() as folder:
        make(Path(folder))
        for name in PARTS:
            mine = SHAPES / f"{name}.step"
            if not mine.is_file() or mine.read_bytes() != (Path(folder) / mine.name).read_bytes():
                yield mine.name
            text = (LIB / f"{name}.kicad_mod").read_text()
            if with_model(text, name) != text:
                yield f"{name}.kicad_mod"


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("--check", action="store_true")
    if not cli.parse_args().check:
        make(SHAPES)
        for name in PARTS:
            path = LIB / f"{name}.kicad_mod"
            path.write_text(with_model(path.read_text(), name))
    old = list(stale())
    print("stale: " + ", ".join(old) if old else f"{len(PARTS)} models are current")
    return bool(old)


if __name__ == "__main__":
    sys.exit(main())
