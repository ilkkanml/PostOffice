# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the archive keep its rare letters through manual and automatic sorting?
"""Run with Python -B StampStockCheck.py, independent of Unreal."""
import unittest
from collections import Counter
from types import SimpleNamespace

from ShiftCourier import Lane, BELT_TIME
from ShiftCross import Cross
from ShiftLayout import BAND, ROOMS, piles
from StampStock import Stock, is_wonder


def runs():
    """Use the real 18 lanes and pile counts without any rendering."""
    return {r['n']: [SimpleNamespace(side=s, data=Lane(piles(r, s), r['base']))
                     for s in range(r['lanes'])] for r in ROOMS}


class StampTests(unittest.TestCase):
    def test_desk_has_four_ordinary_prints_and_repeatable_returns(self):
        for seed in range(12):
            stock = Stock(seed=seed)
            desk = [stock.peek(0, 0, 0, count) for count in range(5, 0, -1)]
            self.assertEqual(set(desk[:4]), set(range(4)))
            self.assertIn(desk[4], range(4))
            self.assertIsNone(stock.peek(0, 0, 0, 0))
            for count, stamp in zip(range(5, 0, -1), desk):
                self.assertEqual(stock.take(0, 0, 0, count), stamp)
                stock.restore(0, 0, 0, count, stamp)
                self.assertEqual(stock.take(0, 0, 0, count), stamp)
                stock.collect(stamp)
            self.assertFalse(stock.unchecked or stock.wonders)

    def test_placements_are_unique_seeded_and_grouped_by_province(self):
        layout = runs()
        for seed in (1, 2, 3, 5702):
            stock = Stock(seed=seed)
            slots = stock.positions
            self.assertEqual(set(slots), set(range(4, 416)))
            self.assertEqual(len(set(slots.values())), 412)
            self.assertEqual(slots, Stock(seed=seed).positions)
            self.assertNotEqual(slots, Stock(seed=seed+1).positions)
            for stamp, address in slots.items():
                room, side, i, depth = address
                self.assertTrue(1 <= depth <= layout[room][side].data.piles[i][2])
                self.assertEqual(stock.peek(*address), stamp)
                self.assertEqual(is_wonder(stamp), stamp >= 409)
            cities = Counter()
            for first in range(4, 409, 5):
                cities[slots[first][0]] += 1
                self.assertEqual({slots[i][0] for i in range(first, first+5)}, {slots[first][0]})
            self.assertEqual([cities[r] for r in range(1, 15)], [5]*3 + [6]*11)
            for index in range(6):
                self.assertIn(slots[409+index][0], (2+2*index, 3+2*index))
            self.assertEqual(slots[415][0], 14)

    def test_manual_sort_keeps_wonder_envelope_and_leaves_province_unchecked(self):
        stock = Stock(seed=5702)
        for stamp in (4, 408, 409, 415):
            origin = stock.positions[stamp]
            self.assertEqual(stock.take(*origin), stamp)
            self.assertNotIn(stamp, stock.positions)
            self.assertNotIn(stamp, stock.wonders)
            stock.collect(stamp)
            if is_wonder(stamp):
                self.assertEqual(stock.wonder_envelopes[stamp], origin)
        self.assertEqual(stock.unchecked, {4, 408})
        self.assertEqual(stock.wonders, {409, 415})

    def test_cancel_while_courier_takes_remaining_stock(self):
        layout = runs()
        stock = Stock(layout, seed=5702)
        origin = stock.positions[409]
        room, side, i, count = origin
        lane = layout[room][side].data
        lane.piles[i][2] = count
        held = stock.take(*origin)
        lane.piles[i][2] -= 1
        lane.step(100000)
        self.assertNotIn(held, stock.wonders)
        self.assertEqual(lane.piles[i][2], 0)
        lane.piles[i][2] += 1
        stock.restore(room, side, i, 1, held)
        self.assertEqual(stock.peek(room, side, i, 1), held)
        lane.step(100)
        self.assertNotIn(held, stock.positions)
        self.assertEqual(stock.wonder_envelopes[held], origin)

    def test_ordinary_return_does_not_resurrect_a_rare_stamp_in_transit(self):
        layout = runs()
        stock = Stock(layout, seed=5702)
        room, side, i, count = stock.positions[409]
        lane = layout[room][side].data
        key = room, side, i
        ordinary = stock.take(*key, count+1)
        self.assertIn(ordinary, range(4))
        lane.piles[i][2] = count
        # One available slot: the ordinary return reuses the Wonder's exact depth.
        lane.capacity = 1
        lane.load_from(lane, i)
        restored = lane.piles[i][2]+1
        self.assertEqual(restored, count)
        lane.piles[i][2] = restored
        stock.restore(*key, restored, ordinary)
        self.assertEqual(stock.peek(*key, restored), ordinary)
        self.assertNotIn(409, stock.wonders)
        self.assertNotIn(409, stock.positions)
        lane.delivered, lane.load = lane.load, 0
        lane._convey(BELT_TIME)
        self.assertIn(409, stock.wonders)
        self.assertEqual(stock.peek(*key, restored), ordinary)

    def test_protection_uses_belt_position_after_previous_loads(self):
        layout = runs()
        stock = Stock(layout, seed=5702)
        room, side, i, count = stock.positions[409]
        lane = layout[room][side].data
        lane.processed = 25
        lane.delivered = 27
        lane.load = 3
        lane.piles[i][2] = count+2
        lane.load_from(lane, i)
        lane.delivered, lane.load = lane.delivered+lane.load, 0
        # Two waiting letters, three already onboard and two above the Wonder.
        lane._convey(7*BELT_TIME)
        self.assertNotIn(409, stock.wonders)
        lane._convey(BELT_TIME)
        self.assertIn(409, stock.wonders)

    def test_million_including_transverse_bank(self):
        layout = runs()
        stock = Stock(layout, seed=2)  # Final Wonder is on the transverse bank here.
        left, right = [run.data for run in layout[14]]
        origins = stock.positions
        bank = {s for s, (room, side, i, _) in origins.items()
                if room == 14 and side == 0 and i >= len(left.piles)-BAND}
        self.assertIn(415, bank)
        transfer = Cross(right, left)
        transfer.step(100000)
        self.assertFalse(transfer.active)
        self.assertEqual(left.processed, 0)
        self.assertLessEqual(bank, stock.unchecked.union(stock.wonders))
        total = 0
        for group in layout.values():
            for run in group:
                run.data.step(100000)
                total += run.data.processed
        self.assertEqual(total, 1000000)
        self.assertFalse(stock.positions)
        self.assertEqual(stock.unchecked, set(range(4, 409)))
        self.assertEqual(stock.wonder_envelopes, {s: origins[s] for s in range(409, 416)})


if __name__ == '__main__':
    unittest.main(verbosity=2)
