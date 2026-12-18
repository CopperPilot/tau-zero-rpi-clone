"""Collect exact-code inventory and indicative JLC parts prices for an isolated BOM."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import time

from rea_hardware.lcsc import live_assembly_stock


def assess(code, refs, boards, check=live_assembly_stock):
    count = boards * len(refs)
    for attempt in range(3):
        p, stock = check(code)
        if p.found and stock is not None:
            break
        if attempt < 2:
            time.sleep(1 + attempt)
    good = p.found and p.lcsc == code and stock is not None and min(p.stock, stock) >= count
    price = None
    tier = [t for t in p.tiers if 0 < t['from'] <= count and t['price'] > 0] if p.found else []
    if tier:
        best = max(tier, key=lambda t: t['from'])
        price = Decimal(str(best['price']))
    return dict(code=code, mpn=p.mpn, refs=" ".join(sorted(refs)), qty=count, jlc=p.stock if p.found else None,
                lcsc=stock, library=p.library, available='yes' if good else 'hold',
                tier=best['from'] if tier else None, unit_USD=price,
                total_USD=price * count if price is not None else None,
                observed_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'))


def group(bom):
    codes, refs = defaultdict(list), set()
    with bom.open(encoding='utf-8-sig') as source:
        for entry in csv.DictReader(source):
            code = entry['LCSC Part #'].strip()
            if not code.startswith('C') or not code[1:].isdecimal():
                raise ValueError('Invalid supplier code')
            for key in entry['Designator'].split(','):
                ref = key.strip()
                if not ref or ref in refs:
                    raise ValueError('Empty or duplicate designator ' + ref)
                refs.add(ref)
                codes[code].append(ref)
    if not codes:
        raise ValueError('No BOM entries')
    return codes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bom', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--boards', type=int, default=5)
    args = parser.parse_args()
    if args.boards <= 0:
        raise ValueError('Require a positive number of boards')
    groups = group(args.bom)
    with ThreadPoolExecutor(4) as pool, args.output.open('x') as output:
        rows = pool.map(lambda c: assess(c, groups[c], args.boards), sorted(groups))
        total = Decimal('0')
        missing_prices, holds = [], []
        for index, row in enumerate(rows):
            if not index:
                writer = csv.DictWriter(output, fieldnames=list(row), lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
            output.flush()
            if row['available'] != 'yes':
                holds.append(row['code'])
            if row['total_USD'] is None:
                missing_prices.append(row['code'])
            else:
                total += row['total_USD']
    print(f'{len(groups)} unique parts, {sum(map(len,groups.values()))} placements per board, '
          f'{args.boards} boards. Availability holds {holds}. Missing prices {missing_prices}. '
          f'Priced parts subtotal USD {total}. Excludes allowances, fabrication, assembly, freight and taxes.')
    if holds or missing_prices:
        raise SystemExit(1)
