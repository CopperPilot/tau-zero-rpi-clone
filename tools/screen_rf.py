"""Recheck the antenna aperture on refilled copper and the Y2 mounting drawing."""
from collections import defaultdict
from pathlib import Path
import json
from math import dist

from shapely import LineString, Point, box, unary_union
from rea_hardware import routing as rt

path, = (Path(__file__).resolve().parents[1] / "hardware").glob("*.kicad_pcb")
b = rt.load(path)
window = box(145.5, 90, 150.5, 93)
areas = defaultdict(float)
ground = []
for layer, net, polygon, _ in rt.filled_zones(path):
    if layer == 'In1.Cu' and net == 'GND':
        ground.append(polygon)
    areas[layer, net, 'zone'] += polygon.intersection(window).area
for t in b.tracks:
    areas[t.layer, t.net, 'trace'] += LineString([t.a, t.b]).buffer(t.w/2).intersection(window).area
for v in b.vias:
    areas[str(v.layers), v.net, 'via'] += Point(v.x, v.y).buffer(v.size/2).intersection(window).area
for p in b.pads:
    areas[p.ref, p.net, 'pad'] += p.geom().intersection(window).area
rf = [t for t in b.tracks if t.net == 'RF_LINE']
feed = unary_union([LineString([t.a, t.b]).buffer(t.w/2) for t in rf])
y = {p.num: p for p in b.pads if p.ref == 'Y2'}
def matches(pin, net, x, h):
    p = y[pin]
    return p.net == net and (p.w, p.h) == (1.4, 1.2) and dist((p.x,p.y),(x,h)) < 1e-6
print(json.dumps(dict(
    crystal_matches=sorted(y) == list("1234") and all(matches(*v) for v in [
        ('1','RF_XOP',126.65,109.5),('2','GND',128.85,109.5),
        ('3','RF_XTAL',128.85,107.9),('4','GND',126.65,107.9)]),
    antenna={p.num:p.net for p in b.pads if p.ref=='ANT1'},
    aperture_intersections_mm2=[[*k,round(v,7)] for k,v in areas.items() if v>1e-8],
    feed_mm=sum(dist(t.a,t.b) for t in rf),
    widths_mm=sorted({t.w for t in rf}), layers=sorted({t.layer for t in rf}),
    uncovered_by_in1_ground_mm2=feed.difference(unary_union(ground)).area
), indent=2))
