# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does an explicit sale consume only the offered print once?
"""Engine-free tests for the single-stamp bag and Gişe 1 transaction."""
import unittest
from collections import Counter

from StampStock import FIRST_WONDER, LAST_WONDER, ORDINARY, Stock
from ShiftTill import CAPACITY, UNIT_PRICE, Till


class TillTests(unittest.TestCase):
    def setUp(self):
        self.bag = Counter()
        self.stock = Stock(seed=5702)
        self.till = Till(self.bag, self.stock)

    def test_empty(self):
        self.assertEqual((CAPACITY, UNIT_PRICE), (1, 1))
        self.assertFalse(self.till.full)
        self.assertFalse(self.till.begin())
        self.assertEqual(self.till.confirm(), 0)
        self.assertEqual((self.till.count, self.till.offer, self.till.money), (0, 0, 0))

    def test_one_slot_cancel_and_confirm_once(self):
        self.bag[0] = 1
        self.assertTrue(self.till.full)
        self.assertEqual(self.till.confirm(), 0)
        self.assertTrue(self.till.begin())
        self.assertEqual(self.till.offer, UNIT_PRICE)
        self.assertFalse(self.till.begin())
        self.assertEqual(self.bag, {0: 1})
        self.till.cancel()
        self.assertEqual(self.till.confirm(), 0)
        self.assertEqual((self.till.count, self.till.offer, self.till.money), (1, 0, 0))
        self.assertTrue(self.till.begin())
        self.assertEqual(self.till.confirm(), UNIT_PRICE)
        self.assertEqual(self.till.confirm(), 0)
        self.assertFalse(self.bag)
        self.assertFalse(self.till.full)
        self.assertEqual((self.till.count, self.till.offer, self.till.money), (0, 0, UNIT_PRICE))

    def test_five_independent_desk_sales_including_repeated_print(self):
        for n in range(5, 0, -1):
            self.bag[self.stock.take(0, 0, 0, n)] += 1
            self.assertTrue(self.till.begin())
            self.assertEqual(self.till.confirm(), UNIT_PRICE)
        self.assertEqual(self.till.money, 5 * UNIT_PRICE)

    def test_unchecked_province_paid_normally_and_other_stock_untouched(self):
        province = ORDINARY
        other = province + 1
        for stamp in (province, other):
            self.stock.collect(self.stock.take(*self.stock.positions[stamp]))
        self.bag[province] = 1
        self.assertTrue(self.till.begin())
        self.till.cancel()
        self.assertEqual(self.stock.unchecked, {province, other})
        self.assertTrue(self.till.begin())
        self.assertEqual(self.till.offer, UNIT_PRICE)
        self.assertEqual(self.till.confirm(), UNIT_PRICE)
        self.assertNotIn(province, self.stock.positions)
        self.assertEqual(self.stock.unchecked, {other})

    def test_wonders_never_quoted_or_sold(self):
        for stamp in range(FIRST_WONDER, LAST_WONDER + 1):
            self.stock.collect(self.stock.take(*self.stock.positions[stamp]))
            self.bag[stamp] = 1  # Even if handed a malformed bag by a caller.
        archived = self.stock.wonder_envelopes.copy()
        protected = self.bag.copy()
        self.assertFalse(self.till.begin())
        self.assertEqual(self.till.count, 0)
        self.assertFalse(self.till.full)
        self.bag[0] = 1
        self.assertTrue(self.till.begin())
        self.assertEqual(self.till.confirm(), UNIT_PRICE)
        self.assertEqual(self.bag, protected)
        self.assertEqual(self.stock.wonder_envelopes, archived)

    def test_same_price_swap_invalidates_quote(self):
        self.bag[0] = 1
        self.assertTrue(self.till.begin())
        self.bag.clear()
        self.bag[ORDINARY] = 1
        self.assertEqual(self.till.confirm(), 0)
        self.assertEqual((self.till.offer, self.till.money), (0, 0))
        self.assertEqual(self.bag, {ORDINARY: 1})


if __name__ == '__main__':
    unittest.main()
