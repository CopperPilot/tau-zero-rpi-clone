"""Report live JLC assembly and LCSC retail stock separately for a five-board BOM.

Report fitted quantities and a separate catalog-based planning allowance, each
at its own price break. No quote, order or reservation. PCB, assembly, setup,
shipping, packaging multiples and taxes are excluded.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import sys

from rea_hardware import lcsc


def price_break(tiers, count, code):
    tiers = [tier for tier in tiers if 0 < tier["from"] <= count]
    if not tiers:
        raise ValueError(f"No applicable quantity price for {code}")
    tier = max(tiers, key=lambda t: t["from"])
    price = Decimal(str(tier["price"]))
    if not price.is_finite() or price <= 0:
        raise ValueError(f"Invalid unit price for {code}")
    return tier["from"], price


def line(row, part, retail, stamp):
    code = row["LCSC Part #"]
    if not part.found or part.lcsc != code or part.error or retail is None:
        raise ValueError(f"Missing independent stock for {code}")
    qty = len(row["Designator"].split(","))
    needed = 5 * qty
    planned = lcsc.assembly_plan(part, needed)
    start, price = price_break(part.tiers, needed, code)
    plan_start, plan_price = price_break(part.tiers, planned, code)
    return dict(checked_utc=stamp, code=code, mpn=part.mpn, refs=row["Designator"], per_pcb=qty, for_five=needed,
                jlc_count=part.stock, lcsc_count=retail, category=part.library, tier_from=start,
                dollars_each=price, dollars_five=needed * price, jlc_enough=part.stock >= needed,
                retail_enough=retail >= needed,
                least_patch=part.least_patch_number, loss=part.loss_number, min_purchase=part.min_purchase_num,
                plan=planned, margin=part.stock - planned, plan_enough=part.stock >= planned,
                plan_tier_from=plan_start, plan_each=plan_price, dollars_plan=planned * plan_price)


def fetch(row):
    part, retail = lcsc.live_assembly_stock(row["LCSC Part #"])
    return line(row, part, retail, datetime.now(timezone.utc).isoformat())


def check(rows):
    codes = [r["LCSC Part #"] for r in rows]
    refs = [r.strip() for row in rows for r in row["Designator"].split(",")]
    if not rows or len(set(codes)) != len(codes) or not all(codes):
        raise ValueError("Use one BOM line per supplier code")
    if not all(refs) or len(refs) != len(set(refs)):
        raise ValueError("Missing or repeated reference")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bom", type=Path)
    args = parser.parse_args()
    with args.bom.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    check(rows)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(fetch, rows))
    writer = csv.DictWriter(sys.stdout, list(results[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    print("Five-board fitted estimate, USD", sum(r["dollars_five"] for r in results), file=sys.stderr)
    print("Parts with catalog allowance, USD", sum(r["dollars_plan"] for r in results), file=sys.stderr)
    return 0 if all(r["plan_enough"] and r["retail_enough"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
