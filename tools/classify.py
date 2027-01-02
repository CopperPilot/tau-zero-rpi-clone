"""Expand the Tau production and prototype finding sets into one auditable register."""

from pathlib import Path
import csv, json, collections

root = Path(__file__).resolve().parents[1]
directory = root / "docs/compact-radio/checks"


def read(name):
    return json.loads((directory / (name + ".json")).read_text())


a = read("critical")
proto = read("prototype")
assert a["metrics"]["inputs_sha256"] == proto["metrics"]["inputs_sha256"]
rows = []


def add(stage, locator, kind, where, observation, action):
    rows.append([stage, locator, kind, where, observation, action])


for i, f in enumerate(a["findings"]):
    if f["severity"] in ("info", "note"):
        continue
    s = f["message"]
    loc = f"critical.findings[{i}]"
    where = f["where"]
    if s.startswith("[spacing]"):
        m = a["metrics"]["spacing"]["smd_spacing"]
        if "unclassified" in s:
            for r in m["unclassified"]:
                add(
                    "both",
                    loc,
                    "evidence",
                    r,
                    "Spacing class unknown",
                    "Check assembly applicability and body/land class",
                )
        else:
            for p in m["pairs"]:
                add(
                    "both",
                    loc,
                    "requirement",
                    "/".join(p["refs"]),
                    f"{p['gap_mm']} mm vs {p['recommended_mm']} mm supplier recommendation",
                    "Reposition or obtain documented process disposition",
                )
    elif s.startswith("Missing or stale channel"):
        for case in json.loads((root / "rea/critical.json").read_text())["evidence"]:
            add(
                "production",
                loc,
                "evidence",
                case,
                "Missing channel or power margin",
                "Validate model, corner and positive margin",
            )
    elif s.startswith("[defect]"):
        add(
            "both",
            loc,
            "defect",
            where,
            s,
            "Resolve package fit and repeat nominal and tolerance checks",
        )
    elif s.startswith("[vendor]"):
        add(
            "both",
            loc,
            "requirement",
            where,
            s,
            "Review trunk versus branch vias"
            if "USB" in where
            else "Check 2W/4W neighbors in critical.metrics.h616",
        )
    elif s.startswith("[high_speed]"):
        add(
            "both",
            loc,
            "evidence",
            where,
            s,
            "Extract routed impedance and reference transitions",
        )
    elif s.startswith("[ddr]"):
        add(
            "production",
            loc,
            "heuristic",
            where,
            s,
            "TI comparison only. Include in prototype risk review",
        )
    elif s.startswith("[usb]"):
        add(
            "both",
            loc,
            "heuristic",
            where,
            s,
            "Check path, protection branch and termination against channel budget",
        )
    elif s.startswith("[decoupling]"):
        add(
            "both",
            loc,
            "heuristic",
            where,
            s,
            "Resolve load ownership, loop and bias before placement changes",
        )
    else:
        raise ValueError(s)
for i, f in enumerate(proto["findings"]):
    if f["severity"] in ("info", "note"):
        continue
    if f["where"] == "rea/prototype.json":
        for case in proto["metrics"]["prototype_cases"]:
            add(
                "prototype",
                f"prototype.findings[{i}]",
                "evidence",
                case,
                "Missing review record",
                "Require board-bound review before release",
            )
    elif f not in a["findings"]:
        raise ValueError(f)
for i, (_, s, where, _) in enumerate(read("routing")["findings"]):
    add(
        "geometry",
        f"routing.findings[{i}]",
        "heuristic",
        where,
        s.split(" (picture:")[0],
        "Compare actual fanout and trunk before replacing copper",
    )
for pin, net in [
    ("A8", "ZQ1"),
    ("H3", "CS1"),
    ("R3", "CS1"),
    ("J5", "CKE1"),
    ("P5", "CKE1"),
]:
    add(
        "both",
        "SK hynix rev 1.1 p6",
        "evidence",
        "UD1." + pin,
        "Board route for " + net + " to NC",
        "Review optional copper or remove it. NC is not a second rank.",
    )
with (directory / "register.csv").open("w", newline="") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["scope", "source", "class", "where", "observation", "next"])
    writer.writerows(rows)
print(collections.Counter(r[2] for r in rows))
