"""Reconcile JLC's recommended (including extra) quantities against both inventories."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from check_supply import group


def read_rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def compare(bom, stock, recommended, boards):
    if boards < 1:
        raise ValueError("Require a positive board count")
    fitted = group(bom)
    supply = read_rows(stock)
    view = read_rows(recommended)
    exact = {r['code']: r for r in supply}
    if len(supply) != len(exact) or fitted.keys() != exact.keys():
        raise ValueError('Stock report must cover each exact BOM code once')
    refs = defaultdict(list)
    groups = {}
    for row in view:
        code = row['supplier_code']
        if code not in exact:
            raise ValueError('Unknown BOM Tool code ' + code)
        refs[code].extend(r.strip() for r in row['designators'].split(','))
        if any(row[k] for k in ['recommended', 'line_USD', 'jlc_available']):
            if code in groups:
                raise ValueError('Multiple cost lines for ' + code)
            groups[code] = row
    if fitted.keys() != groups.keys():
        raise ValueError('Missing recommendation or price row')
    failures, label_changes = [], []
    parts = Decimal('0')
    extended = Decimal('0')
    count = total = 0
    least = {}
    for code, pins in fitted.items():
        old = exact[code]
        rec = groups[code]
        if sorted(refs[code]) != sorted(pins) or sorted(old['refs'].split()) != sorted(pins):
            raise ValueError('Designator mismatch on ' + code)
        need, buy = len(pins)*boards, int(rec['recommended'])
        if int(old['qty']) != need or buy < need:
            raise ValueError('Inconsistent quantity on ' + code)
        if rec['listed_mpn'] != old['mpn']:
            label_changes.append(code)
        for source, qty in [('LCSC', old['lcsc']), ('JLC', rec['jlc_available']), ('JLC lookup', old['jlc'])]:
            spare = int(qty)-buy
            if spare < 0:
                failures.append([code,source,spare])
            if source not in least or spare < least[source]['quantity']:
                least[source] = dict(code=code, quantity=spare)
        base = Decimal(old['total_USD'])
        cost = Decimal(rec['line_USD'])
        if not all(v.is_finite() and v > 0 for v in [cost,base]) or Decimal(old['unit_USD'])*need != base:
            raise ValueError('Invalid price on ' + code)
        parts += base
        extended += cost
        count += need
        total += buy
    return dict(boards=boards, bom_sha256=hashlib.sha256(bom.read_bytes()).hexdigest(),
                supplier_codes=len(exact), matched_rows=len(view), placement_count=count//boards,
                fitted=count, with_allowances=total, extra=total-count, minimum_remaining=least,
                name_differences=label_changes, shortages=failures, fitted_USD=str(parts),
                recommended_USD=str(extended), estimate_only=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bom", type=Path)
    p.add_argument("inventory", type=Path)
    p.add_argument("recommended", type=Path)
    p.add_argument("--boards", type=int, default=5)
    args = p.parse_args()
    data = compare(args.bom, args.inventory, args.recommended, args.boards)
    print(json.dumps(data, indent=2))
    if data['shortages']:
        raise SystemExit(1)
