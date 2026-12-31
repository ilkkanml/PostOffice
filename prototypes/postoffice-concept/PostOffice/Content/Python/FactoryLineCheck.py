# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can every stop between the heater and the shredder recover safely?
"""Run with python -B -m unittest FactoryLineCheck."""
import json
from types import SimpleNamespace as NS
from unittest import TestCase
from CampaignFactory import Factory
from StampStock import FIRST_WONDER

K='1:0'


class Output:
    def __init__(self):
        self.ids=[]
        self.full=False
        self.sealed=False

    def feed(self,c,stamps,k,check,sort,loose=False):
        if self.full:
            return False
        self.ids.extend(stamps)
        self.loose=loose
        return True

    def flush(self,k):
        self.sealed=True


class Flow(TestCase):
    def setUp(self):
        self.rates=dict(heater=1,separator=1,hand=2,tray=2,mill=1)
        self.g=NS(eye=(0,0,0),active=1,night=NS(events=NS(active=0)),order=None)
        self.links=dict(heat=False,mill=False,case=False,sort=False,check=False,distance=0)
        self.floor=NS(route=lambda k:self.links,pose=lambda k,node:(0,0,0))
        self.lanes={K:NS(remain=lambda:0)}
        self.trade=Output()
        self.f=self.factory=Factory(self)
        self.b=self.f.data['lines'][K]
        self.b.update(on=True)
        self.at_desk=lambda:True

    def value(self,k):
        return self.rates.get(k,0)

    def level(self,k):
        return 0 if self.value(k) else -1

    def message(self,t):
        self.last=t

    def advance(self,ticks=1):
        for i in range(ticks):
            self.f._work(K,1,self.b,self.lanes[K],1.)

    def test_hand_chain(self):
        self.b['hopper']=[0,5,FIRST_WONDER,3,1]
        self.advance(6)
        self.assertEqual(self.b['warm'],[0,5,FIRST_WONDER,3,1])
        self.assertFalse(self.trade.ids)
        self.assertTrue(self.f.take(K,'warm'))
        self.assertEqual(self.f.carry(),('warm',4))
        self.assertFalse(self.f.give('desk'))
        self.assertFalse(self.f.take(K,'warm'))
        self.f.data=json.loads(json.dumps(self.f.data))
        self.f.migrate()
        self.b=self.f.data['lines'][K]
        self.assertTrue(self.f.give(K))
        self.assertFalse(self.f.give(K))
        self.advance(5)
        self.assertEqual(self.trade.ids,[0,5,FIRST_WONDER,3])
        self.assertEqual(self.b['paper'],3)
        self.assertTrue(self.f.take(K,'paper'))
        self.assertTrue(self.f.give(K))
        self.assertEqual(self.b['waste'],3)
        self.advance(4)
        self.assertFalse(self.b['waste'])
        self.assertTrue(self.f.take(K,'warm'))
        self.assertTrue(self.f.give(K))
        self.advance(2)
        self.assertTrue(self.f.take(K,'paper'))
        self.rates['mill']=0
        self.assertFalse(self.f.give(K))
        self.assertTrue(self.f.give('desk'))
        self.assertFalse(self.f.line_busy(K))

    def test_four_bundles_in_and_out_of_a_machine(self):
        self.rates.update(hand=10,tray=4)
        self.b.update(warm=[0]*39+[FIRST_WONDER,3],paper=42)
        self.assertTrue(self.f.take(K,'warm'))
        self.assertEqual(self.f.carry(),('warm',40))
        self.assertEqual(self.b['warm'],[3])
        self.assertTrue(self.f.give(K))
        self.assertEqual(self.b['ready'],[0]*39+[FIRST_WONDER])
        self.assertTrue(self.f.take(K,'paper'))
        self.assertEqual(self.f.carry(),('paper',40))
        self.assertEqual(self.b['paper'],2)
        self.assertTrue(self.f.give(K))
        self.assertEqual(self.b['waste'],40)

    def test_floor_reservation(self):
        self.b['hopper']=[1]*30
        self.advance(40)
        self.assertEqual(len(self.b['warm']),12)
        self.g.eye=(400,500,0)
        self.assertFalse(self.f.take(K,'warm'))
        self.g.eye=(0,0,0)
        self.assertTrue(self.f.take(K,'warm'))
        self.advance(10)
        self.assertTrue(self.f.put_back())
        self.assertEqual(len(self.b['warm']),12)
        self.assertEqual(len(self.b['hopper']),18)

    def test_drain(self):
        self.rates.update(belt=2,case=64)
        self.links.update(heat=True,mill=True)
        self.b.update(hopper=[0,4,FIRST_WONDER,1],drain=True)
        self.trade.full=True
        self.advance(8)
        self.assertFalse(self.trade.ids)
        self.assertTrue(self.b['on'])
        self.g.night.events.active=1
        self.trade.full=False
        self.advance(6)
        self.assertFalse(self.trade.ids)
        self.g.night.events.active=0
        self.advance(8)
        self.assertFalse(self.b['on'])
        self.assertTrue(self.trade.loose)
        self.assertEqual(self.trade.ids,[0,4,FIRST_WONDER,1])
        self.assertTrue(self.trade.sealed)
        self.assertFalse(self.f.line_busy(K))

    def test_baskets_and_partial_hand_delivery(self):
        self.rates.update(basket=48)
        self.b['hopper']=[2]*49
        self.advance(52)
        self.assertEqual(len(self.b['warm']),48)
        self.assertTrue(self.f.take(K,'warm'))
        self.b['ready']=[0]*127
        self.assertTrue(self.f.give(K))
        self.assertFalse(self.f.give(K))
        self.assertEqual(self.f.carry(),('warm',3))
        self.assertTrue(self.f.put_back())
        self.assertEqual(self.b['ready'][-1],2)
        self.advance(55)
        self.assertEqual(len(self.b['warm']),48)
        self.assertEqual(self.b['paper'],48)
        self.assertEqual(self.b['ready'],[0]*79+[2])
        self.assertTrue(self.f.take(K,'paper'))
        self.assertTrue(self.f.give('desk'))
        self.advance(4)
        self.assertEqual(self.b['paper'],48)
        self.assertEqual(self.b['done'],52)

    def test_disconnected_case_without_belt(self):
        self.rates.update(case=64)
        self.b['ready']=[1]
        self.advance()
        self.assertTrue(self.trade.loose)

    def test_legacy_cart_and_manual_batch(self):
        self.f.data=dict(lines={K:dict(on=True,hopper=[3,2],paper=7,batch=True,
            cart=[dict(mode='drop',path=[[4,8]],load=[4])])},charge={'1':{'1:0#0':2.,'sales':1.}},fuses=[])
        self.f.migrate()
        self.f.migrate()
        self.b=self.f.data['lines'][K]
        self.assertFalse(self.b['on'])
        self.assertTrue(self.f.line_busy(K))
        self.assertEqual(self.b['waste'],7)
        self.assertEqual(self.b['paper'],0)
        self.assertTrue(self.b['cart'][0]['redock'])
        self.assertFalse(self.b['cart'][0]['path'])
        self.assertEqual(self.b['cart'][0]['load'],[4])
        self.assertEqual(self.f.data['charge']['1'],{'sales':1.})
        self.rates.update(heater=0)
        self.b['on']=True
        self.advance(8)
        self.assertEqual(self.b['hopper'],[3,2])
        self.assertFalse(self.b['waste'])
        self.rates.update(heater=1)
        self.advance(4)
        self.assertEqual(self.b['warm'],[3,2])

    def test_mismatched_tiers_drain_even_behind_a_slow_mill(self):
        self.rates.update(heater=16,separator=8,belt=32,case=64)
        self.links.update(heat=True,mill=True,case=True)
        self.level=lambda k:{'heater':4,'separator':3,'belt':4}.get(k,0)
        stamps=([0,1,2,3]*72)+[FIRST_WONDER]
        self.b.update(hopper=stamps[:],drain=True)
        self.advance(24)
        self.assertEqual(self.b['waste'],128)
        self.assertTrue(self.b['on'])
        self.assertLess(self.b['done'],len(stamps))
        self.advance(300)
        self.assertFalse(self.f.line_busy(K))
        self.assertFalse(self.trade.loose)
        self.assertEqual(self.trade.ids,stamps)
        self.assertEqual(self.g.stamps,len(stamps))
        self.assertFalse(self.b['on'])

    def test_drain_cancels_fresh_pickup(self):
        cart=dict(xy=[0,0],mode='pick',index=0,wait=0.,power=5000,path=[],load=[5])
        self.f._cart(K,1,self.b,cart,0,self.lanes[K],1.,(0,0),(0,0),False)
        self.assertEqual(cart['load'],[5])
        self.assertEqual(cart['mode'],'idle')

    def test_manual_heater_at_machine_and_robot_inlet(self):
        self.floor.pose=lambda k,node:(0,0,0) if node=='heater' else (290,0,0)
        self.hands=NS(count=lambda c:2,unload=lambda c:[1,FIRST_WONDER])
        self.f.unload(self)
        self.g.eye=(290,0,0)
        self.f.unload(self)
        self.assertEqual(self.b['hopper'],[1,FIRST_WONDER]*2)
        self.b['drain']=True
        self.f.unload(self)
        self.assertEqual(len(self.b['hopper']),4)

    def test_only_toggle_beside_checker(self):
        self.assertFalse(self.f.toggle_raw(K))
        self.rates.update(checker=1)
        self.g.eye=(300,0,0)
        self.assertFalse(self.f.toggle_raw(K))
        self.assertFalse(self.b['raw'])
        self.g.eye=(0,0,0)
        self.assertTrue(self.f.toggle_raw(K))
        self.assertTrue(self.b['raw'])
        self.assertTrue(self.f.toggle_raw(K))
        self.assertFalse(self.b['raw'])

    def test_physical_paths_across_purchase_orders(self):
        from CampaignEconomy import Trial
        from itertools import product
        c=Trial('normal')
        c.g.order=None
        for k,lane in c.lanes.items():
            n=c.g.active=int(k.split(':')[0])
            for mill,checker,case,belt in product((0,-1),repeat=4):
                c.levels.update(heater=0,separator=0,mill=mill,checker=checker,case=case,belt=belt)
                b=c.factory.data['lines'][k]
                b.update(hopper=[1],on=True)
                for _ in range(50):
                    c.factory._work(k,n,b,lane,1.)
                if b['warm']:
                    c.g.eye=c.floor.pose(k,'warm')
                    self.assertTrue(c.factory.take(k,'warm'))
                    c.g.eye=c.floor.pose(k,'separator')
                    self.assertTrue(c.factory.give(k))
                    for _ in range(50):
                        c.factory._work(k,n,b,lane,1.)
                if b['paper']:
                    c.g.eye=c.floor.pose(k,'waste')
                    self.assertTrue(c.factory.take(k,'paper'))
                    if c.value('mill'):
                        c.g.eye=c.floor.pose(k,'mill')
                        self.assertTrue(c.factory.give(k))
                        c.factory._work(k,n,b,lane,1.)
                    else:
                        c.at_desk=lambda:True
                        self.assertTrue(c.factory.give('desk'))
                self.assertFalse(c.factory.line_busy(k))
                self.assertEqual(c.trade.pending(k),1)
                if case<0 or belt<0:
                    self.assertNotIn(k,c.trade.origins())
                    self.assertFalse(c.trade.pickup(k,1))
                    self.assertTrue(c.trade.data['out'][k][0]['bag'])
                else:
                    self.assertIn(k,c.trade.origins())
                del c.trade.data['out'][k]

    def test_partial_robot(self):
        cart=dict(xy=[0,0],mode='drop',wait=0.,power=5000,path=[],load=[1]*256)
        drop=(0,0)
        self.f._cart(K,1,self.b,cart,0,self.lanes[K],1.,drop,drop,True)
        self.assertEqual(len(self.b['hopper']),128)
        self.assertEqual(len(cart['load']),128)
        self.assertEqual(cart['mode'],'drop')
        self.b['hopper'].clear()
        self.f._cart(K,1,self.b,cart,0,self.lanes[K],1.,drop,drop,True)
        self.assertEqual(len(self.b['hopper']),128)
        self.assertFalse(cart['load'])
