# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a one-lane robot serve all approved stack faces on one charge per trip?
# Date: 2026-12-29
"""Launch with Python -B ShiftCourierCheck.py, independent of Unreal."""
import math
import unittest
from ShiftCourier import Lane
from ShiftLayout import ROOMS, piles


class CourierTests(unittest.TestCase):
    def _run(self, lane, timeout=300, dt=.125):
        count = sum(p[2] for p in lane.piles)+lane.load+lane.delivered
        seen = set()
        for _ in range(int(timeout/dt)):
            lane.step(dt)
            seen.add(lane.state)
            self.assertEqual(count, sum(p[2] for p in lane.piles)+lane.load+lane.delivered)
            self.assertLessEqual(lane.processed, lane.delivered)
            self.assertTrue(0 <= lane.energy <= 1)
            self.assertTrue(100 <= lane.x <= 315)
            if lane.x > 205:
                self.assertIn(lane.y, (lane.dock[1], lane.drop[1]))
            if lane.belt is not None:
                self.assertTrue(0 <= lane.belt <= 1)
                seen.add('belt')
            if lane.state == 'done':
                self.assertEqual(count, lane.processed)
                return seen
        self.fail((lane.state, lane.processed, count))

    def test_partial_and_front(self):
        piles = [[17.5,270,3],[42.5,270,1],[42.5,298,7]]
        lane = Lane(piles, 0)
        lane.step(.01)
        self.assertEqual(lane.source,1)
        while piles[1][2]:
            lane.step(.01)
        self.assertEqual(piles[0][2],3)
        self.assertTrue({'returning','unloading','belt','done'} <= self._run(lane))

    def test_unreachable_has_no_recharge_loop(self):
        lane = Lane([[42.5,2500,2]],0)
        lane.step(10)
        self.assertEqual(lane.state,'blocked')
        self.assertEqual(lane.energy,1)

    def test_pile_empty_during_transit(self):
        lane = Lane([[42.5,270,2]],0)
        lane.step(.4)
        lane.piles[0][2] = 0
        self._run(lane)

    def test_frame_invariance(self):
        a,b = [Lane([[42.5,612,199],[17.5,612,4],[42.5,701,41]],0) for _ in range(2)]
        for _ in range(230):
            a.step(1.)
            for _ in range(64):
                b.step(1/64.)
            for k in ('energy','x','y','yaw','load','processed','delivered'):
                self.assertAlmostEqual(getattr(a,k),getattr(b,k),places=5,msg=k)
            self.assertEqual(a.state,b.state)
        self.assertEqual(a.processed,244)

    def test_all_room_approaches(self):
        maximum = 0.
        for room in ROOMS:
            for j in range(room['cols']):
                y = room['start']+7+14*j
                lane = Lane([[42.5,y,1]], room['base'])
                self._run(lane,timeout=50,dt=.5)
                maximum = max(maximum, 20+560+math.hypot(105,y-lane.drop[1])
                              +math.hypot(105,y-lane.dock[1]))
        self.assertAlmostEqual(maximum/100,15.83,places=2)

    def test_million_at_full_wall_capacity(self):
        # Capacity test with both sides installed and 14's entrance bank
        # counted in the corresponding wall positions, as on the plan.
        processed = lines = 0
        for room in ROOMS:
            total = 0
            for side in range(room['lanes']):
                lane = Lane(piles(room,side),room['base'])
                expected = sum(p[2] for p in lane.piles)
                for _ in range(100000):
                    lane.step(1.)
                    self.assertGreaterEqual(lane.energy,0)
                    self.assertNotEqual(lane.state,'blocked')
                    if lane.state == 'done':
                        break
                self.assertEqual(lane.state,'done')
                self.assertEqual(lane.delivered,expected)
                self.assertEqual(lane.processed,expected)
                self.assertEqual(lane.load,0)
                self.assertTrue(all(p[2] == 0 for p in lane.piles))
                total += lane.processed
                lines += 1
            self.assertEqual(total,room['count'])
            processed += total
        self.assertEqual((lines,processed),(18,1000000))

    def test_multiple_charges(self):
        lane = Lane([[42.5,701,350],[17.5,701,150]],0)
        self.assertIn('charging',self._run(lane,timeout=500))


if __name__ == '__main__':
    unittest.main(verbosity=2)
