# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a free key depend only on the previous room’s collection?
"""Door and notebook invariants, independent of input and rendering."""
from types import SimpleNamespace
from unittest import TestCase
from StampStock import ORDINARY, FIRST_WONDER
from CampaignStore import ITEMS
import Progression as P


class ProgressionCheck(TestCase):
    def setUp(self):
        self.levels={key:item[3] for key,item in ITEMS.items()}
        self.c=SimpleNamespace(unlocked=1,money=0,level=self.levels.get,buy_key=lambda:None,
            g=SimpleNamespace(active=0),album=set(),trade=SimpleNamespace(data={}),
            pipes=SimpleNamespace(paid=lambda n:False))

    def test_only_previous_collection_can_supply_free_key(self):
        c=self.c
        first=ORDINARY
        for room in range(1,14):
            with self.subTest(room=room):
                c.unlocked=room
                c.money=10**9
                size=25 if room<=3 else 30
                stamps=set(range(first,first+size))
                self.assertEqual(set(P.room_stamps(room)),stamps)
                c.album=set(range(FIRST_WONDER+7))-stamps
                self.assertFalse(P.can_buy_key(c))
                self.assertIsNone(P.key_rows(c)[1][0][1])
                c.album=stamps
                c.money=0
                self.assertTrue(P.can_buy_key(c))
                self.assertEqual(P.key_rows(c)[1][0][1],c.buy_key)
                self.assertIn('Ücretsiz',P.key_label(c))
                self.assertNotIn(' P',P.key_rows(c)[1][0][0])
                first+=size
        c.unlocked=14
        self.assertFalse(P.can_buy_key(c))
        self.assertIsNone(P.key_rows(c)[1][0][1])

    def test_alarm_drawer_and_held_print_are_not_on_display(self):
        c=self.c
        c.album=set(range(9,29))
        c.trade.data.update(lostProvince=[4,4,5,29,FIRST_WONDER],
                            prints=dict(held=[6],drawers={'1:0':[7]},alarms={'desk':[[8,'case']]}))
        self.assertFalse(P.can_buy_key(c))
        c.trade.data['prints']={}
        c.trade.data['lostProvince']=list(range(4,9))
        self.assertTrue(P.can_buy_key(c))
        self.assertEqual(c.album,set(range(9,29)))
        c.album.clear()
        self.assertFalse(P.can_buy_key(c))
        c.trade.data['lostProvince']=list(range(4,29))
        self.assertTrue(P.can_buy_key(c))
        self.assertFalse(c.album)

    def test_final_slot_and_loss_are_separate(self):
        c=self.c
        c.album=set(range(4,28))
        c.trade.data['lostProvince']=[4,29,FIRST_WONDER]
        self.assertEqual(P.collection(c,1),(24,0,25))
        self.assertFalse(P.can_buy_key(c))
        self.assertIn('24/25',P.key_label(c))
        c.trade.data['lostProvince'].extend([28,28])
        self.assertEqual(P.collection(c,1),(24,1,25))
        self.assertTrue(P.can_buy_key(c))
        self.assertIn('Kayıp 1',P.key_rows(c)[1][3][0])
        self.assertNotIn(28,c.album)

    def test_advice_is_not_a_prerequisite(self):
        from EconomyPlan import ROUTE,STAGES,advice
        for k in ('bag','hand','bag','grab','peel'):
            self.assertEqual(P.suggested(self.c),k)
            self.levels[k]+=1
        self.assertEqual(P.suggested(self.c),'heater')
        self.assertNotIn('gates',P.DATA)
        for i,stage in enumerate(ROUTE):
            self.c.unlocked=STAGES[i]['rooms'][-1]
            for k,n,tier,price in stage:
                if n not in (0,None) or self.levels[k]>=tier:
                    continue
                self.assertEqual(advice(self.c),(i,k))
                self.levels[k]=tier
        self.c.g.active=7
        self.c.unlocked=7
        self.assertEqual(P.suggested(self.c),'tube')
        self.c.g.active=0
        self.assertEqual(P.suggested(self.c),'key')
        self.c.unlocked=14
        self.assertIsNone(P.suggested(self.c))

    def test_early_shopping_cannot_display_an_unreached_final(self):
        from EconomyPlan import advice
        for k in self.levels:
            self.levels[k]=len(ITEMS[k][4])-1
        for n,expected in [(2,2),(4,3),(5,4),(8,5),(11,6),(13,7),(14,8)]:
            self.c.unlocked=n
            self.assertEqual(advice(self.c),(expected-1,None))

    def test_power_warning_for_global_tiers_is_read_only(self):
        from CampaignEconomy import Trial
        from EconomyPlan import ROUTE,warning
        c=Trial('normal')
        c.g.active=c.unlocked=2
        for stage in ROUTE[:2]:
            for k,_,tier,_ in stage:
                c.levels[k]=tier
        for origin in ('0:0','2:0'):
            c.factory.switch(origin)
        for k,n,tier,_ in ROUTE[2]:
            if k=='checker':
                break
            if n is None:
                c.levels[k]=tier
        self.assertEqual(P.suggested(c),'checker')
        before=c.levels.copy()
        self.assertEqual(c.factory.overloads('checker'),((0,13,12),(2,13,12)))
        self.assertIn('Salon 13/12',warning(c,'checker'))
        self.assertIn('02 13/12',warning(c,'checker'))
        self.assertEqual(c.levels,before)
        self.assertFalse(c.factory.data['fuses'])
        c.panels[0]=1
        self.assertEqual(c.factory.overloads('checker'),((2,13,12),))
        c.factory.switch('2:0')
        self.assertFalse(warning(c,'checker'))
        c.levels['checker']+=1
        self.assertEqual(c.factory.load(0),13)

    def test_notebook_notes(self):
        for k in ITEMS:
            self.assertTrue(0<len(P.memo(self.c,k))<=75)
        self.assertEqual(len(P.DATA['highlights']),14)

