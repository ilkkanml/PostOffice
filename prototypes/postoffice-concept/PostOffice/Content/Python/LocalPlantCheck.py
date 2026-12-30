# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does an unlocked machine work only on the line where it was placed?
"""Run with Studio Python -B -m unittest LocalPlantCheck."""
from collections import Counter
from types import SimpleNamespace as NS
import unittest

from CampaignFactory import Factory, LINE
from CampaignRobots import deploy
from CampaignStore import ITEMS
from CounterTrade import Trade
from PlantAccess import fresh, installed
from Pneumatic import Network
from SalesCourier import SalesCourier
from ShiftLayout import ROOMS, world


K='7:0'
OTHER='7:1'


class LocalPlant(unittest.TestCase):
    def setUp(self):
        self.g=NS(active=7,order=None,eye=(0,0,164),bag=Counter(),till=NS(capacity=5),
                  stock=NS(unchecked=set()),night=NS(events=NS(active=0)))
        self.levels={k:0 for k in ITEMS}
        self.levels['sorter']=4
        self.levels['robot']=-1
        self.lanes={k:NS(remain=lambda:0) for k in (K,OTHER)}
        self.unlocked=14
        self.panels=[3]*15
        self.unplaced=fresh(self)
        self.hands=NS(count=lambda c:1)
        self.album=set()
        self.trade=Trade()
        self.seller=SalesCourier(self)
        self.pipes=Network(self)
        self.factory=Factory(self)
        self.b=self.factory.data['lines'][K]
        self.pose={'case':(0.,0.,0.),'dock':(200.,100.,0.)}
        # Simulate stale geometry after a purchase. Gameplay must also verify placement.
        self.links=dict(distance=0.,heat=True,mill=True,check=True,sort=True,case=True,tube=True)
        self.floor=NS(route=lambda k:self.links,pose=lambda k,t:self.pose.get(t,(0.,0.,0.)),
                      _frames={k:NS(n=7) for k in self.lanes},
                      path=lambda k,a,b:[b])
        self.pipes.data['paid'].append(7)

    def message(self,text):
        self.last=text

    def level(self,key):
        return self.levels[key]

    def value(self,key):
        return ITEMS[key][4][self.levels[key]] if self.levels[key]>=0 else 0

    def installed(self,k,key):
        return installed(self,k,key)

    def place(self,*keys,k=K):
        for key in keys:
            self.unplaced[key].remove(k)

    def step(self):
        self.factory._work(K,7,self.b,self.lanes[K],1.)

    def test_blank_line_and_manual_heat(self):
        self.factory.switch(K)
        self.assertFalse(self.b['on'])
        self.assertEqual(self.factory.load(7,K),0)
        self.factory.unload(self)
        self.assertFalse(self.b['hopper'])
        self.assertFalse(self.factory.toggle_raw(K))
        self.place('heater')
        self.factory.switch(K)
        self.assertTrue(self.b['on'])
        self.b['hopper']=[2]
        self.step()
        self.assertEqual(self.b['warm'],[2])
        self.assertFalse(self.b['ready'])
        self.assertFalse(self.b['cart'])
        self.assertTrue(self.factory.take(K,'warm'))
        self.assertFalse(self.factory.give(OTHER))
        self.assertEqual(self.factory.carry(),('warm',1))
        self.place('separator')
        self.assertTrue(self.factory.give(K))
        self.step()
        self.assertEqual(self.b['paper'],1)
        self.assertFalse(self.b['waste'])
        box=self.trade.data['out'][K][0]
        self.assertTrue(box['bag'])
        self.assertEqual(box['raw'],[2])
        self.assertEqual(box['port'],'separator')

    def test_unwired_installed_heater_has_no_belt_load(self):
        self.links={k:False for k in self.links}
        self.place('heater')
        self.assertEqual(self.factory.load(7,K),LINE['heaterPower'])
        self.assertEqual(self.factory.load(7,OTHER),0)

    def test_cassettes_and_sales_robot_use_local_installations(self):
        self.place('case')
        self.assertTrue(self.pipes.connected(K))
        self.assertFalse(self.pipes.connected(OTHER))
        self.assertTrue(self.trade.feed(self,[1]*64,K,False,False))
        self.links['tube']=False
        self.place('dock',k=OTHER)
        self.seller._next(self)
        self.assertEqual(self.seller.data['mode'],'idle')
        self.trade.data['hand']=[dict(id=b['id'],n=b['n']) for b in self.trade.pickup(K,1)]
        self.assertFalse(self.trade.deposit(self,OTHER))
        self.assertTrue(self.trade.deposit(self,K))
        self.assertEqual(self.trade.pending(K),64)

    def test_dispatch_and_charge_require_the_right_dock(self):
        self.levels['robot']=0
        self.place('heater')
        self.place('dock',k=OTHER)
        self.assertFalse(deploy(self,K))
        self.factory.data['charge']['7']={K+'#0':1.}
        self.assertEqual(self.factory.load(7),0)
        self.assertFalse(self.factory.charge(7,K+'#0',3.))
        self.assertFalse(self.factory.charge(7,OTHER+'#0',1.))
        self.assertEqual(self.factory.load(7),1)
        self.assertTrue(self.factory.charge(7,OTHER+'#0',2.))
        self.seller.data.update(mode='charge',origin=K)
        self.assertFalse(self.factory.charge(7,'sales',3.))
        self.assertFalse(self.factory.load(7))

    def test_inspection_and_manual_drawer(self):
        self.g.bag[0]=1
        self.trade._inspect_bag(self,K)
        self.assertEqual(self.g.bag[0],1)
        self.place('checker')
        self.trade._inspect_bag(self,K)
        self.trade.tick(self,1.)
        self.assertEqual(sum(self.trade._pool(K)),1)
        self.assertFalse(self.trade.data['waiting'])
        self.assertFalse(self.trade._case_link(self,K))
        self.levels['sorter']=0
        self.g.bag[1]=1
        self.trade._inspect_bag(self,K)
        self.trade.tick(self,1.)
        self.assertEqual(self.trade.data['waiting'],[1])

    def test_drawer_survives_unplaced_upgrade(self):
        self.levels['sorter']=0
        self.place('checker')
        self.g.bag[2]=1
        self.trade._inspect_bag(self,K)
        self.trade.tick(self,1.)
        self.assertEqual(self.trade.data['waiting'],[2])
        self.levels['sorter']=3
        self.trade.tick(self,1.)
        self.assertEqual(self.trade._pool(K),[0,0,1,0])
        self.assertFalse(self.trade.data['waiting'])
        self.assertFalse(self.trade.data['started'])

    def test_unplaced_sorter_does_not_reserve_orders(self):
        self.place('checker','case')
        job=dict(id=1,reserved=[0]*4,need=[1,0,0,0])
        self.trade.data['jobs'].append(job)
        self.assertTrue(self.trade.feed(self,[0],K,True,True))
        self.assertEqual(job['reserved'],[0]*4)
        self.place('sorter')
        self.assertTrue(self.trade.feed(self,[0],K,True,True))
        self.assertEqual(job['reserved'],[1,0,0,0])

    def test_cart_reaches_moved_dock_before_charging(self):
        self.place('heater','dock')
        self.levels['robot']=0
        cart=dict(xy=[0.,0.],mode='charge',path=[],wait=0.,power=900.,load=[],yaw=0.)
        self.b['cart'].append(cart)
        self.b['drain']=True
        self.factory.data['charge']['7']={K+'#0':2.}
        self.step()
        self.assertEqual(cart['power'],900.)
        self.assertEqual(tuple(cart['path'][-1]),self.pose['dock'][:2])
        self.assertFalse(self.factory.data['charge']['7'])
        for i in range(4):
            self.step()
        self.assertGreater(cart['power'],900.)

    def test_seller_does_not_collect_at_the_old_position(self):
        self.place('case','dock')
        self.links['tube']=False
        self.trade.feed(self,[2]*64,K,False,False)
        d=self.seller.data
        d.update(mode='load',origin=K,pos=world(ROOMS[6],400.,300.)[:2])
        self.pose['case']=world(ROOMS[6],600.,300.)
        self.seller._arrive(self)
        self.assertEqual(self.trade.pending(K),64)
        self.assertFalse(d['slips'])
        self.assertEqual(d['mode'],'case')
        d.update(pos=d['route'][-1],route=[])
        self.seller._arrive(self)
        self.seller._arrive(self)
        self.assertEqual(len(d['slips']),1)
        self.assertEqual(self.trade.pending(K),0)

    def test_empty_shell_follows_moved_cabinet(self):
        self.place('case')
        d=self.seller.data
        d.update(mode='empty',origin=K,pos=world(ROOMS[6],400.,300.)[:2],empty=1)
        self.pose['case']=None
        self.seller._arrive(self)
        self.assertEqual(d['empty'],1)
        self.assertEqual(d['mode'],'wait')
        self.pose['case']=world(ROOMS[6],600.,300.)
        self.seller._arrive(self)
        self.assertEqual(d['mode'],'empty')
        self.assertEqual(d['empty'],1)
        d.update(pos=d['route'][-1],route=[])
        self.seller._arrive(self)
        self.assertEqual(d['empty'],0)
        self.assertEqual(d['mode'],'home')


if __name__=='__main__':
    unittest.main()
