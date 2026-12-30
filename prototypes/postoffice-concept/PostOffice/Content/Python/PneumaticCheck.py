# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the hub sell sealed cassettes once and preserve in-flight orders?
"""Use Studio's Python with -B -m unittest PneumaticCheck from Content/Python."""
import json
from types import SimpleNamespace
import unittest

from CounterTrade import Trade, CONFIG as TRADE
from Pneumatic import Network, CONFIG
from ShiftLayout import ROOMS


class TestNetwork(unittest.TestCase):
    def setUp(self):
        self.money=200000
        self.unlocked=14
        self.levels=dict(case=0,sorter=4,belt=0,central=0)
        self.g=SimpleNamespace(stock=SimpleNamespace(unchecked=set(),collect=lambda s:None),
                               till=SimpleNamespace(capacity=10))
        self.album=set()
        self.lanes=['0:0']+[f"{r['n']}:{i}" for r in ROOMS for i in range(r['lanes'])]
        self.wired=set(self.lanes)
        self.off=set()
        self.full=set()
        self.floor=SimpleNamespace(route=lambda k:dict(tube=k in self.wired))
        self.factory=SimpleNamespace(powered=lambda n:n not in self.off,
                                     load=lambda n:self.pipes.power(n)+(20 if n in self.full else 0),
                                     capacity=lambda n:20)
        self.trade=Trade()
        self.seller=SimpleNamespace(data=dict(mode='idle',origin='',slips=[]))
        self.pipes=Network(self)

    def value(self,key):
        if self.level(key)<0:
            return 0
        return {'central':[16,32,64,320],'case':TRADE['case'],'belt':[1]}[key][self.level(key)]

    def level(self,key):
        return self.levels[key]

    def credit(self,amount):
        self.money+=amount

    def spend(self,amount):
        if self.money<amount:
            return False
        self.credit(-amount)
        return True

    def message(self,text):
        self.last=text

    def stock(self,k='1:0',size=64):
        self.assertTrue(self.trade.feed(self,[0]*size,k,True,False))
        self.trade.flush(k)

    def reload(self):
        data,trade=json.loads(json.dumps([self.pipes.data,self.trade.data]))
        self.trade.data=trade
        self.pipes=Network(self)
        self.pipes.restore(data)

    def test_one_fee_per_unlocked_room(self):
        p=self.pipes
        self.levels['central']=-1
        self.assertFalse(p.connect(1))
        self.levels['central']=0
        self.money=9999
        self.assertFalse(p.connect(1))
        self.money=10000
        self.unlocked=6
        self.assertFalse(p.connect(7))
        self.unlocked=7
        self.assertTrue(p.connect(7))
        self.assertEqual(self.money,0)
        self.assertTrue(p.connected('7:1'))
        for machine in ('belt','case'):
            self.levels[machine]=-1
            self.assertFalse(p.connected('7:0'))
            self.levels[machine]=0
        self.wired.discard('7:0')
        self.assertFalse(p.connected('7:0'))
        self.money=10000
        p.connect(7)
        self.assertEqual(self.money,10000)
        self.reload()
        self.assertTrue(self.pipes.paid(7))

    def test_real_receipt_once_after_travel_count_and_reload(self):
        p=self.pipes
        p.connect(1)
        self.stock()
        old=self.money
        p.tick(.1)
        load=p.data['queue'][0]
        self.assertTrue(1.5<=load['travel']-load['loading']<=3.)
        self.assertEqual(p.power(0),2)
        self.assertEqual(p.power(1),1)
        self.assertFalse(self.trade.pickup('1:0',1))
        self.assertTrue(p.busy('1:0'))
        p.tick(load['left']+2.)
        self.assertLess(load['remaining'],64)
        self.assertEqual(self.money,old)
        self.assertFalse(p.power(1))
        p.data['queue'].append(dict(load))
        self.reload()
        p=self.pipes
        self.assertEqual(len(p.data['queue']),1)
        p.tick(2.3)
        self.assertTrue(p.data['returns'])
        self.assertFalse(self.trade.data['transit'])
        self.assertGreater(self.money,old)
        paid=self.money
        self.reload()
        self.pipes.tick(5.)
        self.assertEqual(self.money,paid)
        self.assertFalse(self.pipes.busy('1:0'))
        self.assertEqual(self.pipes.data['cycles'],1)
        self.assertEqual(self.pipes.data['sold'],64)

    def test_power_interruptions_and_room_headroom(self):
        p=self.pipes
        p.connect(1)
        self.stock(size=3)
        self.full.add(1)
        p.tick(2.)
        self.assertEqual(self.trade.pending('1:0'),3)
        self.full.clear()
        p.tick(.1)
        left=p.data['queue'][0]['left']
        for room in (1,0):
            self.off.add(room)
            p.tick(15.)
            self.assertEqual(p.data['queue'][0]['left'],left)
            self.off.clear()
        p.tick(8.)
        self.assertEqual(self.trade.data['sold'],3)
        self.assertFalse(p.busy('1:0'))

    def test_robot_claim_bag_and_unsealed_do_not_move(self):
        p=self.pipes
        p.connect(1)
        self.trade.feed(self,[0],'1:0',True,False)
        p.tick(8.)
        self.assertEqual(self.trade.pending('1:0'),1)
        self.seller.data.update(mode='load',origin='1:0')
        self.trade.flush('1:0')
        p.tick(8.)
        self.assertEqual(self.trade.pending('1:0'),1)
        self.seller.data.update(mode='idle')
        p.tick(8.)
        self.assertEqual(self.trade.data['sold'],1)
        self.trade.feed(self,[0],'1:0',True,False,loose=True)
        self.trade.flush('1:0')
        p.tick(8.)
        self.assertEqual(self.trade.pending('1:0'),1)

    def test_shared_rate_slots_and_turns(self):
        p=self.pipes
        self.levels['case']=4
        for k in self.lanes:
            p.connect(int(k.split(':')[0]))
            self.stock(k,1024)
        p.tick(9.)
        self.assertEqual(len(p.data['queue']),CONFIG['slots'][0])
        self.assertEqual(len({q['origin'] for q in p.data['queue']}),4)
        self.assertLessEqual(sum(1024-q['remaining'] for q in p.data['queue']),16*8)
        self.levels['central']=3
        p.tick(100.)
        self.assertEqual(p.data['cycles'],len(self.lanes))
        self.assertEqual(self.trade.data['sold'],1024*len(self.lanes))
        self.assertFalse(self.trade.data['transit'])

    def test_shared_room_interval_and_lane_rotation(self):
        p=self.pipes
        p.connect(7)
        self.stock('7:0',128)
        self.stock('7:1',64)
        p.tick(7.9)
        self.assertEqual(self.trade.pending('7:0'),64)
        self.assertEqual(self.trade.pending('7:1'),64)
        self.reload()
        self.pipes.tick(.3)
        self.assertEqual(self.trade.pending('7:1'),0)
        self.assertEqual(self.trade.pending('7:0'),64)

    def test_order_and_cancelled_reservation(self):
        self.pipes.connect(1)
        for cancel in (False,True):
            job=dict(id=1,window=None,left=None,need=[3,0,0,0],ready=[0]*4,reserved=[0]*4)
            self.trade.data['jobs'].append(job)
            self.trade.feed(self,[0]*3,'1:0',True,True)
            self.pipes.tick(.5)
            self.assertTrue(self.trade.data['transit'])
            if cancel:
                self.trade._release(self,job)
            self.pipes.tick(8.)
        self.assertEqual(self.trade.data['done'],1)
        self.assertEqual(self.trade.data['sold'],3)
        self.assertEqual(sum(self.trade.data['store']['till']),3)

    def test_old_save(self):
        self.pipes.restore(None)
        self.assertFalse(self.pipes.paid(1))
        self.assertFalse(self.pipes.data['queue'])

    def test_hall_included_and_local_belt_timing(self):
        self.floor.route=lambda k:dict(tube=True,tube_distance=2.825)
        self.assertTrue(self.pipes.connected('0:0'))
        self.assertEqual(self.money,200000)
        self.stock('0:0',1)
        self.pipes.tick(1.)
        q=self.pipes.data['queue'][0]
        self.assertAlmostEqual(q['loading'],2.825)
        self.assertAlmostEqual(q['travel'],4.325)
        self.assertAlmostEqual(q['left'],3.325)
        self.assertEqual(self.pipes.power(0),3)
        self.reload()
        self.pipes.tick(3.325)
        self.assertEqual(self.trade.data['sold'],0)
        self.pipes.tick(.1)
        self.assertEqual(self.trade.data['sold'],1)
        self.assertAlmostEqual(self.pipes.data['returns'][0]['travel'],1.5)
        self.assertEqual(self.pipes.power(0),2)

    def test_shared_compressor_when_cassettes_overlap(self):
        self.levels['central']=3
        self.factory.capacity=lambda n:1 if n else 6
        self.pipes.connect(7)
        self.stock('7:0')
        self.stock('7:1')
        self.pipes.tick(1.6)
        self.assertEqual(len(self.pipes.data['queue']),2)
        self.assertEqual(self.pipes.power(7),1)
        self.assertEqual(self.pipes.power(0),6)

    def test_campaign_floor_factory_and_courier(self):
        from CampaignFactory import Factory
        from CampaignStore import ITEMS
        from FloorPlan import FloorPlan
        from SalesCourier import SalesCourier
        self.levels={k:len(v[4])-1 for k,v in ITEMS.items()}
        self.value=lambda k:ITEMS[k][4][self.levels[k]]
        self.panels=[self.levels['panel']]*15
        self.g.night=SimpleNamespace(events=SimpleNamespace(active=0))
        self.factory=Factory(self)
        self.seller=SalesCourier(self)
        self.floor=FloorPlan(self)
        self.can_move_line=self.factory.can_move
        self.assertEqual(ITEMS['central'][4],[16,32,64,320])
        for k in self.lanes:
            self.assertTrue(self.pipes.connect(int(k.split(':')[0])))
            self.assertEqual(self.floor.set_tube(k),'',k)
            self.assertTrue(self.pipes.connected(k))
            self.stock(k,64)
        self.assertEqual(self.money,200000-14*10000)
        self.seller._next(self)
        self.assertFalse(self.seller.data['origin'])
        self.pipes.tick(.1)
        self.assertEqual(self.factory.load(0),7)
        self.assertTrue(self.floor.set_tube('0:0',False))
        self.g.night.events.active=14
        self.pipes.tick(20.)
        self.assertEqual(self.trade.pending('14:0'),64)
        self.assertEqual(self.trade.pending('14:1'),64)
        self.g.night.events.active=0
        self.reload()
        self.pipes.tick(20.)
        self.assertEqual(self.pipes.data['cycles'],19)
        self.assertEqual(self.trade.data['sold'],19*64)
        self.assertEqual(self.factory.load(0),6)
        self.assertFalse(self.pipes.data['returns'])
        self.assertEqual(self.floor.set_tube('0:0',False),'')

    def test_checked_and_unchecked_specials_remain_distinct(self):
        from StampStock import ORDINARY, FIRST_WONDER
        import PrintLedger as Prints
        wonders=[]
        self.g.stock.collect=wonders.append
        self.pipes.connect(1)
        self.trade.feed(self,[0,ORDINARY,FIRST_WONDER],'1:0',False,False)
        self.trade.feed(self,[0,ORDINARY+1],'1:0',True,False)
        self.assertEqual(Prints.take(self,'1:0'),[ORDINARY+1])
        self.assertEqual(Prints.place(self,1),[ORDINARY+1])
        self.trade.flush('1:0')
        self.pipes.tick(.5)
        self.assertEqual(self.g.stock.unchecked,{ORDINARY})
        self.assertEqual(self.album,{ORDINARY+1})
        self.assertEqual(wonders,[FIRST_WONDER])
        self.pipes.tick(8.)
        self.assertFalse(self.g.stock.unchecked)
        self.assertEqual(self.trade.data['sold'],4)
        self.assertEqual(self.album,{ORDINARY+1})
        self.assertEqual(wonders,[FIRST_WONDER])


if __name__=='__main__':
    unittest.main()
