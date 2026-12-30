# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does one continuous key press ever skip a manual step?
# Date: 2026-12-29
"""Deterministic, engine-free checks of the hand-operated heat press."""
import unittest
from ShiftPress import Cycle, TIMES


class PressTests(unittest.TestCase):
    def setUp(self):
        self.c = Cycle()
        self.c.take()

    def wait(self, seconds, held=False):
        for _ in range(round(seconds*100)):
            self.c.step(.01, True, False, False, held)

    def hit(self, button='E', near=True):
        self.c.step(.01, near, button=='E', button=='left', True)

    def load(self):
        self.wait(.25, True)
        self.hit('left')
        self.assertEqual(self.c.phase, 'carry')
        self.wait(.05)
        self.hit(near=False)
        self.assertEqual(self.c.phase, 'carry')
        self.wait(.05)
        self.hit('left')
        self.wait(.4, True)
        self.assertEqual(self.c.phase, 'tray')
        self.wait(.05)
        self.hit('left')
        self.assertEqual(self.c.phase, 'tray')
        self.wait(.05)
        self.hit(near=False)
        self.assertEqual(self.c.phase, 'tray')
        self.wait(.05)
        self.hit()
        self.wait(1., True)
        self.assertEqual(self.c.phase, 'lever')
        self.assertEqual(self.c.pose(), (0.,0.))

    def peel(self):
        self.load()
        self.wait(.05)
        self.hit('left')
        self.wait(TIMES['closing']+TIMES['heating']/2)
        self.assertEqual(self.c.phase, 'heating')
        closed, hot = self.c.pose()
        self.assertEqual(closed, 1.)
        self.assertAlmostEqual(hot,.5,delta=.03)
        self.wait(2., True)
        self.assertEqual(self.c.phase, 'peel')
        self.assertEqual(self.c.pose(), (0.,0.))

    def test_ordinary(self):
        self.peel()
        self.c.finish(False)
        self.assertEqual(self.c.phase, 'dispatch')
        self.wait(TIMES['dispatch']+.1)
        self.assertEqual(self.c.phase,'shred')
        self.wait(1.)
        self.assertEqual(self.c.phase,'idle')

    def test_protected(self):
        self.peel()
        self.c.finish(True)
        for _ in range(150):
            self.c.step(.01,True,True,False,True)
            self.assertNotIn(self.c.phase, ('dispatch','shred'))
        self.assertEqual(self.c.phase,'idle')

    def test_abort(self):
        self.load()
        self.wait(.1)
        self.hit()
        self.wait(.5)
        self.c.reset()
        self.assertEqual(self.c.pose(),(0.,0.))
        self.assertEqual(self.c.phase,'idle')


if __name__ == '__main__':
    unittest.main()
