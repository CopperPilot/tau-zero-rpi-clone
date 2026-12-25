"""zoom.py OUT.png x0 y0 x1 y1 [highlight nets,comma] -- PIL view of copper/vias/pads in a window (F red, In2 orange, B blue)."""
import sys
from PIL import Image, ImageDraw
import pcbnew

out = sys.argv[1]; x0, y0, x1, y1 = map(float, sys.argv[2:6]); hl = sys.argv[6].split(",") if len(sys.argv) > 6 else []
S = 80  # px per mm
W, H = int((x1 - x0) * S), int((y1 - y0) * S)
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
P = lambda x, y: ((x - x0) * S, (y - y0) * S)
b = pcbnew.LoadBoard("hardware/tau-zero-rpi-clone.kicad_pcb")
col = {"F.Cu": (200, 52, 52), "In2.Cu": (210, 140, 40), "B.Cu": (52, 96, 200)}
hit = lambda n: any(h == n for h in hl)
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition(); x, y = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
        if not (x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1):
            continue
        s = p.GetSize(); w, h = pcbnew.ToMM(s.x) / 2, pcbnew.ToMM(s.y) / 2
        if f.IsFlipped():
            c = (150, 170, 230)
        else:
            c = (255, 0, 255) if hit(p.GetNetname()) else ((60, 170, 60) if p.GetNetname().startswith("DDR") else (160, 160, 160))
        d.rectangle([P(x - w, y - h), P(x + w, y + h)], fill=c if not f.IsFlipped() else None, outline=c)
        if p.GetNetname().startswith("DDR") and not f.IsFlipped():
            d.text(P(x - 0.25, y - 0.1), p.GetNetname()[4:], fill=(0, 0, 0))
for layer in ("B.Cu", "In2.Cu", "F.Cu"):
    for t in b.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA) or t.GetLayerName() != layer:
            continue
        a, e = t.GetStart(), t.GetEnd()
        c = (255, 0, 255) if hit(t.GetNetname()) else col[layer]
        d.line([P(pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)), P(pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))], fill=c,
               width=max(1, int(pcbnew.ToMM(t.GetWidth()) * S)))
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        q = t.GetPosition(); x, y = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y); r = 0.15
        c = (255, 0, 255) if hit(t.GetNetname()) else (0, 0, 0)
        d.ellipse([P(x - r, y - r), P(x + r, y + r)], outline=c, width=2)
im.save(out); print(out, im.size)
