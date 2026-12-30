# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the tutorial follow actual play even after returns and delayed payment?
"""Run with the editor Python interpreter. No renderer or input driver is required."""
from types import SimpleNamespace as Obj
import unittest

import ShiftGuide as G
from StampStock import FIRST_WONDER


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.g=Obj(ui=True,furnished=True,eye=(-125,-19,165),yaw=0.,pitch=5.,clock=0.,
            was=set(),press=Obj(phase='idle',released=True),drag=0.,stamp=None,
            till=Obj(count=0,money=0),sale=Obj(state='idle',paid=0,armed=False,_near=lambda g:False),
            intro=5,active=0,ready=True,find=lambda:None,order=None,peeled=False)
        self.t=G.Guide()

    def check(self,expected):
        self.t.update(self.g)
        self.assertEqual(self.t.cue,expected)
        self.assertEqual(self.t.visible,expected is not None)
        if expected:
            self.assertEqual(self.t.step,G.CARDS[expected][1])

    def test_live_targets(self):
        self.check('desk')
        self.g.eye=(458.,139.,166.)
        self.g.find=lambda:(None,4)
        self.check('take')
        self.g.press.phase='carry'
        self.g.order=(None,4)
        self.check('place')
        self.g.eye=(-140,-10,166)
        self.check('carry')
        self.g.press.phase='tray'
        self.check('returnPress')
        self.g.press.phase='idle'
        self.g.order=None
        self.g.find=lambda:None
        self.check('desk')

    def test_hidden_and_held(self):
        self.g.ui=False
        self.check(None)
        self.g.ui=True
        self.g.furnished=False
        self.check(None)
        self.g.furnished=True
        self.g.order=(None,4)
        self.g.press.phase='peel'
        self.g.ready=False
        self.check('releasePeel')
        self.g.ready=True
        self.check('peel')
        self.g.drag=.38
        self.check('resume')

    def test_archive_cannot_finish(self):
        self.g.order=(object(),7)
        self.g.stamp=FIRST_WONDER
        self.g.peeled=True
        self.g.press.phase='archive'
        self.check('archived')
        self.g.order=None
        self.g.press.phase='idle'
        self.g.peeled=False
        self.check('desk')
        self.assertFalse(self.t.done)

    def test_sale_is_only_completion(self):
        self.g.till.count=1
        self.check('cashier')
        self.g.sale._near=lambda g:True
        self.check('offer')
        self.g.sale.state='quote'
        self.check('releaseSale')
        self.g.sale.armed=True
        self.check('confirm')
        self.g.sale.state='cancel'
        self.check('cancel')
        self.assertFalse(self.t.done)
        self.g.till.count=0
        self.g.till.money=self.g.sale.paid=1
        self.g.sale.state='paid'
        self.check('complete')
        self.g.sale.state='idle'
        self.g.clock+=3.4
        self.check(None)
        self.g.till.money=self.g.sale.paid=2
        self.g.sale.state='paid'
        self.check(None)
        self.assertTrue(self.t.done)

    def test_marker(self):
        self.assertIsNone(G.marker(self.g,None))
        self.assertEqual(G.marker(self.g,((0,0,110),'pinDesk'))[0],'pinDesk')
        self.assertEqual(G.marker(self.g,((-400,-290,110),'pinDesk'))[0],'left')
        self.assertEqual(G.marker(self.g,((-400,290,110),'pinDesk'))[0],'right')


if __name__=='__main__':
    unittest.main()
