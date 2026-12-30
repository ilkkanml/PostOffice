# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the campaign resume its exact next action after a sale?
"""Exercise the campaign continuation without loading Unreal."""
import unittest
from types import SimpleNamespace as Obj

import FollowGuide as F
from CampaignStore import ITEMS


class FirstUpgrade(unittest.TestCase):
    def setUp(self):
        self.g=Obj(guide=Obj(done=True),order=None,flying=False,sale=Obj(busy=False),bag={})
        self.c=Obj(g=self.g,run=1,book=False,at_till=lambda:True,page=None,cursor=0,
                   money=1,levels={k:v[3] for k,v in ITEMS.items()},panels=[0]*15)

    def test_payment_and_drawer(self):
        self.g.guide.done=False
        self.assertIsNone(F.cue(self.c))
        self.g.guide.done=True
        self.g.sale.busy=True
        self.assertIsNone(F.cue(self.c))
        self.g.sale.busy=False
        self.assertEqual(F.cue(self.c).target,'drawer')
        self.g.bag={'1':1}
        self.assertIn('Tab',F.cue(self.c).detail)
        self.c.page='home'
        self.assertEqual(F.cue(self.c).target,'book')
        self.c.at_till=lambda:False
        self.assertEqual(F.cue(self.c).target,'till')

    def test_resume_and_cancel(self):
        c=self.c
        c.book=True
        for page,target in [(None,''),('home','book'),('book','contents'),('skill','gear'),
                            ('item/hand','gear'),('gear','inspect'),('item/bag','buy'),
                            ('gear','inspect'),('item/lens','bag'),(None,'')]:
            c.page=page
            self.assertEqual((F.cue(c).step,F.cue(c).target),(8,target))
        c.cursor=1
        c.page='gear'
        self.assertEqual(F.cue(c).target,'bag')
        self.assertEqual((c.money,c.levels['bag']),(1,0))

    def test_other_actions_take_priority(self):
        self.c.book=True
        for page in ('pause','orders','album','story','placing'):
            self.c.page=page
            self.assertIsNone(F.cue(self.c))
        self.c.page=None
        for attr in ('order','flying'):
            setattr(self.g,attr,True)
            self.assertIsNone(F.cue(self.c))
            setattr(self.g,attr,False)

    def test_no_money_is_not_completion(self):
        self.c.book=True
        self.c.money=0
        self.c.page='item/bag'
        self.assertIn('1 P',F.cue(self.c).detail)
        self.assertNotEqual(F.cue(self.c).target,'buy')
        self.c.money=1
        self.assertEqual(F.cue(self.c).target,'buy')

    def test_earned_upgrade_remains_complete(self):
        c=self.c
        c.book=True
        for key in ('bag','hand','tray','heater'):
            c.levels[key]+=1
            self.assertIsNone(F.cue(c))
            c.levels[key]-=1
        c.panels[1]=1
        self.assertIsNone(F.cue(c))
        c.panels[1]=0
        c.run=2
        self.assertIsNone(F.cue(c))


if __name__=='__main__':
    unittest.main()
