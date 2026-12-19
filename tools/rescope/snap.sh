#!/bin/bash
# snap.sh OUT.png [layers] [dpi]  -- plot the board region to a PNG for review
OUT=${1:-build/rescope/snap.png}; LAY=${2:-F.Cu,F.Fab,F.CrtYd,Edge.Cuts,F.SilkS}; DPI=${3:-300}
T=$(mktemp -d)
kicad-cli pcb export pdf --layers "$LAY" --mode-single --drill-shape-opt 2 -o $T/b.pdf hardware/tau-zero-rpi-clone.kicad_pcb >/dev/null 2>&1
pdftoppm -r $DPI -png -singlefile $T/b.pdf $T/b
python3 - "$T/b.png" "$OUT" <<'PY'
import sys
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGB'); w,h=im.size
px=im.load()
xs=[];ys=[]
for y in range(0,h,4):
  for x in range(0,w,4):
    if sum(px[x,y])<700: xs.append(x); ys.append(y)
box=(max(min(xs)-20,0),max(min(ys)-20,0),min(max(xs)+20,w),min(max(ys)+20,h))
im.crop(box).save(sys.argv[2]); print(sys.argv[2], im.crop(box).size)
PY
rm -rf $T
