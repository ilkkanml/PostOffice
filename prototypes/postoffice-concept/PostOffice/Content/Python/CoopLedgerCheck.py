# PROTOTYPE - NOT FOR PRODUCTION
"""Logic | BLOCKING | Content/Python/CoopLedgerCheck.py

Run with python -B CoopLedgerCheck.py. No Unreal runtime, sockets or saves.
Competing actions arrive in the order in which the host processes them.
"""
import json
import unittest
from copy import deepcopy

from CoopLedger import Ledger
from ShiftTill import UNIT_PRICE


DESK = 5
TO_PEEL = ('tray', 'press', 'lever')
COMPLETE = TO_PEEL + ('peel', 'done')


class LedgerTests(unittest.TestCase):
    """Check stock, ownership and payment across the two players' actions."""

    def setUp(self):
        self.book = Ledger()

    @property
    def state(self):
        return self.book.data

    @property
    def left(self):
        return self.state['piles'].get('D', DESK)

    def accept(self, who, action, token):
        self.assertTrue(self.book.act(who, action, token), (who, action, token, self.state))

    def reject(self, who, action, token):
        before = deepcopy(self.state)
        self.assertFalse(self.book.act(who, action, token), (who, action, token))
        self.assertEqual(self.state, before, (who, action, token))

    def pick(self, who):
        count = self.left
        self.accept(who, 'pick', count)
        self.assertEqual(self.left, count - 1)
        return deepcopy(self.state['hands'][who])

    def process(self, who, letter, steps=COMPLETE):
        for action in steps:
            self.accept(who, action, letter['id'])

    def sell(self, who):
        sold = self.state['sold']
        self.accept(who, 'quote', sold)
        self.accept(who, 'sell', sold)
        self.assertEqual(self.state['sold'], sold + 1)
        self.assertEqual(self.state['money'], (sold + 1) * UNIT_PRICE)
        self.assertEqual(self.state['bag'], [])

    def reload(self):
        self.book = Ledger(json.loads(json.dumps(self.book.snapshot())))

    def test_same_top_cannot_be_taken_twice(self):
        self.assertEqual(self.state['rev'], 0)
        first = self.pick('host')
        self.reject('guest', 'pick', DESK)
        self.reject('host', 'pick', DESK - 1)
        second = self.pick('guest')
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(self.left, DESK - 2)

    def test_last_letter_and_empty_pile(self):
        for _ in range(DESK - 1):
            self.process('guest', self.pick('guest'))
            self.sell('host')
        self.assertEqual(self.left, 1)
        self.pick('host')
        self.reject('guest', 'pick', 1)
        self.reject('guest', 'pick', 0)
        self.assertEqual(self.left, 0)

    def test_return_after_another_pick_preserves_letter_and_invalidates_old_token(self):
        first = self.pick('host')
        second = self.pick('guest')
        self.accept('host', 'return', first['id'])
        self.assertEqual(self.state['hands']['guest'], second)
        again = self.pick('host')
        for field in ('pile', 'face', 'stamp'):
            self.assertEqual(again[field], first[field])
        self.reject('host', 'tray', first['id'])
        self.accept('host', 'tray', again['id'])

    def test_wrong_order_or_wrong_player_cannot_skip_press(self):
        self.reject('host', 'quote', 0)
        token = self.pick('guest')['id']
        for action in ('press', 'lever', 'peel', 'done'):
            self.reject('guest', action, token)
        self.reject('host', 'tray', token)
        self.accept('guest', 'tray', token)
        self.reject('host', 'press', token)
        self.reject('guest', 'peel', token)
        self.accept('guest', 'press', token)
        self.reject('guest', 'peel', token)
        self.accept('guest', 'lever', token)
        self.reject('guest', 'done', token)
        self.accept('guest', 'peel', token)
        self.reject('guest', 'peel', token)

    def test_tray_lock_and_full_bag_keep_waiting_letter_available(self):
        a = self.pick('host')
        b = self.pick('guest')
        for step in TO_PEEL + ('peel',):
            self.accept('host', step, a['id'])
            self.assertEqual(self.state['press'], 'host')
            self.reject('guest', 'tray', b['id'])
        self.accept('host', 'done', a['id'])
        self.assertIsNone(self.state['press'])
        self.assertEqual(self.state['bag'], [a['stamp']])
        self.reject('guest', 'tray', b['id'])
        self.sell('host')
        self.process('guest', b)
        self.assertEqual(self.state['bag'], [b['stamp']])
        self.assertEqual(self.left, DESK - 2)

    def test_only_quote_owner_can_sell_and_replays_never_pay(self):
        self.process('host', self.pick('host'))
        self.accept('guest', 'quote', 0)
        for action in ('quote', 'cancel', 'sell'):
            self.reject('host', action, 0)
        self.accept('guest', 'cancel', 0)
        self.reject('guest', 'sell', 0)
        self.sell('host')
        self.reject('host', 'sell', 0)
        self.process('guest', self.pick('guest'))
        self.reject('host', 'quote', 0)
        self.accept('host', 'quote', 1)
        self.reject('host', 'sell', 0)
        self.accept('host', 'sell', 1)
        self.assertEqual(self.state['money'], 2 * UNIT_PRICE)

    def test_disconnect_before_peel_restores_only_departing_players_letter(self):
        for stop in range(len(TO_PEEL) + 1):
            with self.subTest(stop=stop):
                self.book = Ledger()
                a = self.pick('guest')
                b = self.pick('host')
                self.process('guest', a, TO_PEEL[:stop])
                self.book.disconnect('guest')
                self.book.disconnect('guest')
                self.assertEqual(self.left, DESK - 1)
                self.assertEqual(self.state['hands'], {'host': b})
                self.assertIsNone(self.state['press'])
                self.assertEqual(self.state['bag'], [])
                self.process('host', b)

    def test_disconnect_after_peel_does_not_refund_processed_letter(self):
        a = self.pick('guest')
        self.process('guest', a, COMPLETE[:-1])
        self.book.disconnect('guest')
        self.assertIsNone(self.state['press'])
        self.assertEqual(self.left, DESK - 1)
        self.assertEqual(self.state['bag'], [a['stamp']])
        self.sell('host')

    def test_lost_connection_releases_quote_and_sale_survives_reload(self):
        a = self.pick('host')
        self.process('host', a)
        self.accept('guest', 'quote', 0)
        self.book.disconnect('guest')
        self.assertIsNone(self.state['till'])
        self.assertEqual(self.state['bag'], [a['stamp']])
        self.assertEqual(self.state['money'], 0)
        self.sell('guest')
        self.book.disconnect('guest')
        self.reload()
        self.reject('guest', 'sell', 0)
        self.assertEqual(self.state['money'], UNIT_PRICE)
        self.assertEqual(self.state['sold'], 1)
        self.assertEqual(self.state['bag'], [])
        self.assertEqual(self.left, DESK - 1)

    def test_reload_recovers_both_hands_and_clears_busy_press(self):
        a = self.pick('host')
        self.pick('guest')
        self.process('host', a, TO_PEEL)
        self.reload()
        self.assertEqual(self.state['hands'], {})
        self.assertEqual(self.state['phase'], 'idle')
        self.assertIsNone(self.state['press'])
        self.assertEqual(self.left, DESK)
        self.assertEqual(self.state['bag'], [])
        self.process('guest', self.pick('guest'))

    def test_reload_during_shredding_or_quote_keeps_exactly_one_stamp(self):
        a = self.pick('guest')
        self.process('guest', a, COMPLETE[:-1])
        self.reload()
        self.assertIsNone(self.state['press'])
        self.assertEqual(self.left, DESK - 1)
        self.assertEqual(self.state['bag'], [a['stamp']])
        self.accept('host', 'quote', 0)
        self.reload()
        self.assertIsNone(self.state['till'])
        self.reject('host', 'sell', 0)
        self.sell('guest')


if __name__ == '__main__':
    unittest.main()
