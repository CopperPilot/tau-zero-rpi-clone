"""Reconcile the review-only board, stock observations and JLCDFM matches."""
import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parents[1]
evidence = root / "docs/compact-radio/checks/hdiprofile"
manifest = json.loads((evidence / "match.json").read_text())
board, = (root / "hardware").glob("*.kicad_pcb")
if hashlib.sha256(board.read_bytes()).hexdigest() != manifest["sha256"][board.name]:
    raise SystemExit("Stale board snapshot")

matched = manifest["supplier_match"]
seen = {}
codes = set()
cost = Decimal(0)
with (evidence / "stock.csv").open() as stream:
    for row in csv.DictReader(stream):
        refs = row["references"].split()
        code = row["code"]
        qty = 5 * len(refs)
        if not refs or code in codes or qty != int(row["required_for_five"]):
            raise SystemExit(f"Incorrect aggregation for {code}")
        codes.add(code)
        if min(int(row["JLCPCB"]), int(row["LCSC"])) < qty:
            raise SystemExit(f"Short stock for {code}")
        for ref in refs:
            if ref in seen:
                raise SystemExit(f"Duplicate placement {ref}")
            seen[ref] = code
        price = Decimal(row["first_tier_USD"])
        if not price.is_finite() or price <= 0:
            raise SystemExit(f"Missing price for {code}")
        cost += qty * price
package, = json.loads((evidence / "package.json").read_text())["results"]
if package["status"] != "PASS" or seen != matched or len(seen) != package["metrics"]["placements"]:
    raise SystemExit("Stock, placement and supplier match disagree")
print(f"{len(codes)} codes, {len(seen)} placements per board, five-board parts estimate USD {cost:.2f}")
