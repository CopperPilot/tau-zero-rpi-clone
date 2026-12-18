"""Offline regressions for the exact-code inventory and BOM Tool cross-check."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

from check_supply import assess, group
from reconcile_supply import compare


class SupplyTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.bom, self.stock, self.recommended = [Path(temporary.name) / p for p in ('bom', 'stock', 'rec')]
        self.bom.write_text('Designator,LCSC Part #\n"R1,R2",C10\nR3,C10\n')
        self.stock.write_text('code,mpn,refs,qty,jlc,lcsc,unit_USD,total_USD\n'
                              'C10,MPN,R1 R2 R3,15,40,22,0.0020,0.0300\n')
        self.recommended.write_text('supplier_code,listed_mpn,designators,jlc_available,recommended,line_USD\n'
                                    'C10,MPN,"R1,R2",25,22,0.0440\nC10,MPN,R3,,,\n')

    def reconcile(self):
        return compare(self.bom, self.stock, self.recommended, 5)

    def test_shared_code(self):
        result = self.reconcile()
        self.assertEqual(result['supplier_codes'], 1)
        self.assertEqual((result['placement_count'], result['extra']), (3, 7))
        self.assertEqual(result['shortages'], [])
        self.assertEqual(result['recommended_USD'], '0.0440')
        self.assertTrue(result['estimate_only'])

    def test_allowances_exceed_fitted(self):
        self.stock.write_text(self.stock.read_text().replace('40,22', '40,21'))
        self.assertEqual(self.reconcile()['shortages'], [['C10', 'LCSC', -1]])

    def test_wrong_match_or_cost_split(self):
        source = self.recommended.read_text()
        for wrong in ('R3,50,22,0.04', 'R2,,,', 'R4,,,'):
            self.recommended.write_text(source.replace('R3,,,', wrong))
            with self.assertRaises(ValueError):
                self.reconcile()

    def test_duplicate_or_bad_part(self):
        for line in ('R1,C11', 'R4,C-99', 'R5,MPN'):
            self.bom.write_text('Designator,LCSC Part #\nR1,C10\n' + line + '\n')
            with self.assertRaises(ValueError):
                group(self.bom)

    def test_exact_inventory_and_tier(self):
        part = SimpleNamespace(lcsc='C10', mpn='MPN', library='expand', stock=15, found=True,
                               tiers=[dict(price=p, **{'from': t}) for t, p in [(1, .03), (10, .02), (20, .01)]])
        refs = group(self.bom)['C10']
        cost = assess('C10', refs, 5, lambda code: (part, 15))
        self.assertEqual(cost['available'], 'yes')
        self.assertEqual(Decimal(cost['total_USD']), Decimal('.30'))
        for code, stock in [('C11', 100), ('C10', 14)]:
            self.assertEqual(assess(code, refs, 5, lambda _: (part, stock))['available'], 'hold')
