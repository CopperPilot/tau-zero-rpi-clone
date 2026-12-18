"""Compare the exact factory upload with a fresh isolated engineering export."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from review_package import SLUG

# Date fields only. Never omit other text on a matching line or image commands.
STAMP = re.compile(
    rb'^(%TF\.CreationDate,|; #@! TF\.CreationDate,| +"CreationDate": "|'
    rb"G04 Created by KiCad \(PCBNEW [^)\r\n]+\) date |; DRILL file KiCad [^\r\n]*? date )"
    rb"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2})?",
    flags=re.M,
)


def compare(archive, fresh):
    original = archive.parent
    files = {}
    with ZipFile(archive) as z:
        names = z.namelist()
        if (
            len(names) != 21
            or len(set(names)) != 21
            or any(Path(n).name != n for n in names)
        ):
            raise ValueError("Unexpected or duplicate factory files")
        for k in ("bom", "cpl"):
            rel = "fab/" + SLUG + "-" + k + ".csv"
            a = (original / rel).read_bytes()
            if (fresh / rel).read_bytes() != a:
                raise ValueError("Changed " + rel)
            files[rel] = sha256(a).hexdigest()
        pcb = "hardware/" + SLUG + ".kicad_pcb"
        if (original / pcb).read_bytes() != (fresh / pcb).read_bytes():
            raise ValueError("Changed board")
        files[pcb] = sha256((fresh / pcb).read_bytes()).hexdigest()
        with ZipFile(fresh / "fab" / (SLUG + "-gerbers.zip")) as current:
            if sorted(current.namelist()) != sorted(names):
                raise ValueError("Different factory file names")
            for name in names:
                rel = "fab/gerbers/" + name
                for root, member in ((original, z), (fresh, current)):
                    if member.read(name) != (root / rel).read_bytes():
                        raise ValueError("ZIP mismatch " + name)
                content = STAMP.sub(rb"\g<1><date>", z.read(name))
                if content != STAMP.sub(rb"\g<1><date>", current.read(name)):
                    raise ValueError("Changed factory geometry or metadata " + name)
                files[name] = sha256(content).hexdigest()
    return dict(
        factory_archive_sha256=sha256(archive.read_bytes()).hexdigest(),
        same_sha256_except_export_dates=files,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "factory_zip", type=Path, help="Review ZIP at the root of the isolated export"
    )
    parser.add_argument("fresh_export", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.factory_zip, args.fresh_export), indent=2))
