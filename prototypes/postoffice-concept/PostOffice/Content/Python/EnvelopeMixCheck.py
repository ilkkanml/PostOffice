# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the three approved envelopes stay mixed and stable during play?
"""Run with Python -B EnvelopeMixCheck.py, independent of Unreal."""
import unittest

from EnvelopeMix import Mix


class EnvelopeMixTests(unittest.TestCase):
    def test_intro_starts_with_all_three(self):
        for seed in range(60):
            mix = Mix(seed)
            draws = [mix.take(0, 0, 0, n) for n in range(5, 0, -1)]
            self.assertEqual(sorted(draws[:3]), [0, 1, 2])
            self.assertNotEqual(draws[3], draws[4])
            self.assertIsNone(mix.face(0, 0, 0, 0))
            self.assertIsNone(mix.take(0, 0, 0, 0))

    def test_blocks_are_balanced_and_repeatable_in_any_order(self):
        mix = Mix(42)
        replay = Mix(42)
        orders = set()
        for block in range(225):
            top = 675 - 3 * block
            values = tuple(mix.face(14, 1, 3, i) for i in range(top, top - 3, -1))
            orders.add(values)
            self.assertEqual(sorted(values), [0, 1, 2])
            for j in (2, 1, 0):
                self.assertEqual(replay.face(14, 1, 3, top - j), values[j])
        self.assertEqual(len(orders), 6)

    def test_seeds_and_sources_change_the_mix(self):
        def sample(mix, room=1, lane=0, pile=0):
            return [mix.face(room, lane, pile, n) for n in range(1, 50)]
        mix = Mix()
        self.assertEqual(sample(mix), sample(Mix(mix.seed)))
        fixed = sample(Mix(3))
        for variant in [sample(Mix(4)), sample(Mix(3), room=2),
                        sample(Mix(3), lane=1), sample(Mix(3), pile=1)]:
            self.assertNotEqual(fixed, variant)

    def test_cancel_after_courier_keeps_held_face(self):
        mix = Mix(9)
        key = (14, 0, 7)
        face = mix.face(*key, 6)
        self.assertEqual(mix.take(*key, 6), face)
        mix.sync(*key, 4)  # The player holds #6, the courier took #5.
        below = mix.face(*key, 4)
        other = mix.face(14, 1, 7, 5)
        mix.restore(*key, 5, face)
        mix.sync(*key, 5)  # A refresh without a pickup must preserve the return.
        self.assertEqual(mix.face(*key, 5), face)
        self.assertEqual(mix.face(14, 1, 7, 5), other)
        self.assertEqual(mix.take(*key, 5), face)
        self.assertEqual(mix.face(*key, 4), below)

    def test_courier_consumes_return_even_when_several_counts_are_skipped(self):
        mix = Mix(3)
        key = (1, 0, 0)
        original = mix.face(*key, 5)
        mix.restore(*key, 5, (original + 1) % 3)
        mix.sync(*key, 2)
        self.assertEqual(mix.face(*key, 5), original)
        mix.restore(*key, 1, 2)
        mix.sync(*key, 0)
        self.assertIsNone(mix.face(*key, 0))
        self.assertEqual(mix.face(*key, 1), Mix(3).face(*key, 1))


if __name__ == '__main__':
    unittest.main()
