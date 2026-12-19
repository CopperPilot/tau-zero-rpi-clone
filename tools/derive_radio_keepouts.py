"""Rebuild the CYW43438 nominal top-copper screen from the LCSC PDF.

Use the REA environment and Poppler (tested with 22.02). Takes one PDF path.
Prints graphic registration errors and verifies the stored profile. The
manufacturer gives no production tolerances on the exclusion polygons.
"""

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as etree
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from shapely import MultiPoint

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "d3c3a90fe12ac31b6ded813805c2a4be861a283148c97159575604e27d8e14ae"


def derive(pdf, work):
    if sha256(pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected Cypress 002-14796 Rev *M from the source index")
    page = ["-f", "89", "-l", "89"]
    subprocess.run(
        ["pdftoppm", *page, "-png", "-scale-to", "3360", pdf, work / "cyw3"], check=True
    )
    subprocess.run(["pdftocairo", *page, "-svg", pdf, work / "keep.svg"], check=True)
    # Identify the intact dark bump boundaries. The drawing has different
    # display scales on X and Y. Resolve both against the 0.4 mm package grid.
    img = np.asarray(Image.open(work / "cyw3-89.png").convert("RGB"))
    black = img.astype("i2").sum(axis=2) < 480
    pairs = []
    for y, x in nd.find_objects(nd.label(black, np.ones((3, 3)))[0]):
        if (
            750 < x.start < 1800
            and 625 < y.start < 2050
            and 84 <= x.stop - x.start <= 105
            and 60 <= y.stop - y.start <= 86
        ):
            pairs.append(((x.start + x.stop) / 2, (y.start + y.stop) / 2))
    if len(pairs) != 56:
        raise ValueError("Bump contour count changed")
    fits = []
    for axis, first, step in [(0, 843.5, 145.25), (1, 697.5, 116.6)]:
        p = np.asarray(pairs)[:, axis]
        vals = np.rint((p - first) / step)
        pitch, offset = np.polyfit(vals, p, 1)
        print(
            axis,
            pitch,
            offset,
            "max err mm",
            round(max(abs(vals * pitch + offset - p)) * 0.4 / pitch, 5),
        )
        if max(abs(vals * pitch + offset - p)) * 0.4 / pitch > 0.002:
            raise ValueError("Graphic registration changed")
        fits.append((offset, pitch))

    # Take the convex hull of the closed red vector paths, conservatively
    # combining duplicate strokes that differ by less than 3 µm.
    regions = []
    for node in etree.parse(work / "keep.svg").iter("{http://www.w3.org/2000/svg}path"):
        if "stroke:rgb(100%,0%,0%" not in node.get(
            "style", ""
        ) or "fill:none" not in node.get("style", ""):
            continue
        a, b, c, d, e, f = map(float, node.get("transform")[7:-1].split(","))
        if b != 0.0 or c != 0.0:
            raise ValueError("Unexpected transform")
        for path in node.get("d").split("Z")[:-1]:
            vals = path.replace("M", " ").replace("L", " ").split()
            pts = [
                ((float(x) * a + e) * 3360 / 792, (float(y) * d + f) * 3360 / 792)
                for x, y in zip(vals[::2], vals[1::2], strict=True)
            ]
            pts = [
                tuple(
                    round(0.4 * (coord - off) / pitch, 5)
                    for coord, (off, pitch) in zip(p, fits)
                )
                for p in pts
            ]
            g = MultiPoint(pts).convex_hull
            for k, q in enumerate(regions):
                if g.hausdorff_distance(q) < 0.003:
                    regions[k] = g.union(q).convex_hull
                    break
            else:
                regions.append(g)
    print(len(regions))
    if len(regions) != 17:
        raise ValueError("Expected seventeen regions")
    regions.sort(key=lambda q: (round(q.bounds[1], 2), q.bounds[0]))
    root = ROOT
    coords = {
        item[0]: [
            round(float(item[2]) / 1000 + 1.2, 4),
            round(-float(item[3]) / 1000 + 2.2, 4),
        ]
        for item in [
            line.split()
            for line in (root / "tools/cyw43438.map").read_text().splitlines()
        ]
    }
    cfg = {
        "lcsc": "C2951523",
        "source": "Cypress CYW43438 002-14796 Rev *M pp 87–88 Fig 38, Fig 39. Graphic engineering screen, bumps down.",
        "sha256": DIGEST,
        "margin_mm": 0.01,
        "grid": coords,
        "regions": {
            str(i + 1): list(g.exterior.coords)[:-1] for i, g in enumerate(regions)
        },
    }
    cfg["basis"] = "graphic"
    return json.loads(json.dumps(cfg))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        actual = derive(Path(sys.argv[1]), Path(tmp))
    expected = json.loads((ROOT / "rea/critical.json").read_text())["package_keepouts"][
        "U60"
    ]
    if actual != expected:
        raise SystemExit("Keep-out drawing differs from the stored profile")
    print("All named contacts and exclusion polygons agree")
