"""Measure supplier-flagged pairs in the assembled STEP. Dimensions in mm."""
import csv
import json
import re
import sys
from pathlib import Path

from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool

doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
reader = STEPCAFControl_Reader()
reader.SetNameMode(True)
if reader.ReadFile(sys.argv[1]) != IFSelect_RetDone or not reader.Transfer(doc):
    raise ValueError("STEP transfer failed")
tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
roots = TDF_LabelSequence()
tool.GetFreeShapes(roots)
parts = TDF_LabelSequence()
tool.GetComponents_s(roots.Value(1), parts, False)
shapes = {}
for i in range(1, parts.Length()+1):
    label = parts.Value(i)
    name = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), name):
        ref = name.Get().ToExtString()
        shapes.setdefault(ref, []).append(tool.GetShape_s(label))
report = json.loads(Path(sys.argv[2]).read_text())["details"]["Component collision"]
pairs = re.findall(r"^\d+\tDanger\t[^\t]+\t(\w+)\t(\w+)", report, re.M)
if not pairs:
    raise ValueError("No collision pairs parsed")
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["a","b","min_step_mm","status"])
for a,b in pairs:
    distances = []
    for left in shapes.get(a, []):
        for right in shapes.get(b, []):
            dist = BRepExtrema_DistShapeShape(left, right)
            if not dist.IsDone():
                raise ValueError((a,b))
            distances.append(dist.Value())
    gap = min(distances, default=None)
    writer.writerow([a,b,round(gap,6) if gap is not None else "",
                     "missing" if gap is None else "contact" if gap < 1e-6 else "nominal gap"])
