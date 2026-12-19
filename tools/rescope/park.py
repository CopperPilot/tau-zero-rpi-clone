import json, sys
import pcbnew
B = "hardware/tau-zero-rpi-clone.kicad_pcb"
b = pcbnew.LoadBoard(B)
refs = [p[0] for p in json.load(open(sys.argv[1]))["parts"]]
for f in b.GetFootprints():
    if f.GetReference() in refs:
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(120 + 2 * refs.index(f.GetReference())), pcbnew.FromMM(132)))
pcbnew.SaveBoard(B, b)
print("parked", len(refs))
