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
                   money=1,levels={k:v[3] for k,v in ITEMS.items()},panels=[0]*15,
                   lesson='ready',unlocked=1,hands=Obj(extra=[],desk=[]),
                   message=lambda msg:setattr(self,'notice',msg),at_desk=lambda:True)
        self.g.intro=4
        self.g.eye=(680,143,163)
        self.g.look=(.08,.96,-.26)
        self.g.lobby=object()
        self.g.peeled=False
        self.g.press=Obj(phase='carry')

    def test_drawer_and_first_pile_require_facing_the_target(self):
        self.g.look=(0,-1,0)
        self.assertFalse(F.facing(self.g,F.DRAWER))
        self.assertNotEqual(F.cue(self.c).target,'drawer')
        self.g.eye=(458,139,163)
        self.assertFalse(F.facing(self.g,(396,233,108)))
        self.g.look=(0,.91,-.41)
        self.assertTrue(F.facing(self.g,(396,233,108),.80))
        self.g.look=(.17,.86,-.48)
        self.assertFalse(F.facing(self.g,(396,233,108),.80))

    def test_two_letter_prompt_requires_two_at_the_aimed_pile(self):
        g=self.g
        g.lobby=Obj(data=Obj(piles=[[1,1,1],[2,2,4]]))
        self.assertFalse(F.pair_available((g.lobby,0)))
        self.assertTrue(F.pair_available((g.lobby,1)))
        self.assertFalse(F.pair_available(None))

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
        self.assertIn('1 P',F.cue(self.c).title)
        self.assertNotEqual(F.cue(self.c).target,'buy')
        self.c.money=1
        self.assertEqual(F.cue(self.c).target,'buy')

    def test_order_independent_and_no_unrelated_purchase(self):
        c=self.c
        c.book=True
        c.levels['tray']+=1
        c.panels[1]=1
        self.assertEqual(F.recommended(c),'bag')
        c.levels['grab']+=1
        self.assertEqual(F.stage(c),8)
        c.levels['bag']+=1
        c.money=2
        self.assertEqual(F.stage(c),9)
        self.assertEqual(F.recommended(c),'hand')
        c.page='item/grab'
        self.assertEqual(F.cue(c).target,'hand')
        c.levels['hand']+=1
        self.assertEqual(F.stage(c),11)
        self.assertIsNone(F.recommended(c))
        c.run=2
        self.assertIsNone(F.cue(c))

    def test_funding_and_notebook_targets(self):
        c=self.c
        c.book=True
        c.levels['bag']=1
        c.money=0
        self.assertEqual(F.cue(c).target,'desk')
        self.g.bag={4:2}
        self.assertEqual(F.cue(c).target,'till')
        self.g.bag.clear()
        c.money=2
        for key in ('hand','grab'):
            for page,target in [('book','skills'),('gear','skill'),('item/mastery','prev'),
                                ('skill','inspect'),('item/'+key,'buy')]:
                c.page=page
                self.assertEqual(F.cue(c).target,target)
            c.levels[key]=1
            c.cursor=1
            c.page=None
            c.money=0
            if key=='hand':
                self.assertEqual(F.cue(c).target,'lobby')
                c.money=3
        self.assertEqual(F.cue(c).target,'lobby')
        self.assertIn('tek tek',F.cue(c).detail)

    def test_second_hand_pick_requires_aim_and_room(self):
        c,g=self.c,self.g
        c.book=True
        c.levels.update(bag=1,hand=1)
        c.money=0
        g.eye,g.look=None,None
        g.lobby=Obj(find=lambda *_:True)
        g.order=(g.lobby,3)
        self.assertEqual(F.cue(c).target,'second')
        g.lobby.find=lambda *_:False
        self.assertIsNone(F.cue(c))
        c.hands.extra=[[0,1,3,0,1]]
        self.assertEqual(F.cue(c).target,'tray')

    def pair(self):
        c=self.c
        c.book=True
        c.levels.update(bag=1,hand=1,grab=1)
        self.g.order=(self.g.lobby,8)
        c.hands.extra=[[0,1,8,0,4]]
        F.picked(c)
        self.assertEqual(c.lesson,'first')
        self.assertEqual(F.cue(c).target,'tray')
        c.hands.desk,c.hands.extra=c.hands.extra,[]

    def peeled(self,n):
        self.g.bag[4]=n
        self.g.peeled=True
        F.update(self.c)
        self.g.order=None
        self.g.peeled=False
        F.update(self.c)

    def test_pair_persists_through_tray_and_requires_two_bag_stamps(self):
        self.pair()
        c=self.c
        self.peeled(1)
        self.assertIn('1/2',F.cue(c).title)
        self.assertEqual(F.restored(c,{'lesson':c.lesson}),'parked')
        self.g.order=(self.g.lobby,8)
        c.hands.desk.clear()
        F.presented(c)
        self.peeled(2)
        self.assertEqual(F.restored(c,{'lesson':c.lesson}),'sell')
        self.assertEqual(F.cue(c).target,'till')
        self.g.sale.busy=True
        self.assertIsNone(F.cue(c))
        self.g.sale.busy=False
        self.assertEqual(F.stage(c),11)
        F.paid(c,{'bag':{4:1},'n':2})
        self.assertEqual(F.stage(c),11)
        F.paid(c,{'bag':{4:2},'n':2})
        self.assertEqual(F.stage(c),0)
        self.assertEqual(F.restored(c,{'lesson':c.lesson}),'done')
        self.assertIn('tamamlandı',self.notice)

    def test_two_clicks_wrong_source_return_and_split_sale(self):
        self.pair()
        c=self.c
        self.g.order=None
        c.hands.desk.clear()
        F.update(c)
        self.assertEqual(c.lesson,'ready')
        self.g.order=(self.g.lobby,8)
        F.picked(c)
        c.hands.extra=[[0,1,8,0,4]]
        F.update(c)
        self.assertEqual(c.lesson,'ready')
        self.g.order=(object(),8)
        F.picked(c)
        self.assertEqual(c.lesson,'ready')
        self.pair()
        self.peeled(1)
        self.g.bag.clear()
        F.update(c)
        self.assertEqual(c.lesson,'ready')
        self.assertEqual(F.cue(c).target,'tray')

    def test_legacy_save_and_unfinished_save(self):
        c=self.c
        c.book=True
        c.levels['bag']=1
        self.assertEqual(F.restored(c,{}),'ready')
        c.levels.update(hand=1,grab=1)
        self.assertEqual(F.restored(c,{}),'done')
        self.assertEqual(F.restored(c,{'lesson':'ready'}),'ready')
        self.assertEqual(F.restored(c,{'lesson':'parked'}),'ready')


if __name__=='__main__':
    unittest.main()
