# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can physical handoffs, off-line spill and cassette delivery recover?
from collections import Counter
from types import SimpleNamespace as NS
import json
import math
import unittest
from FloorPlan import FloorPlan
from CampaignFactory import Factory
from CampaignStore import ITEMS
from MachineStation import Stations,HEIGHT,DESK
from CounterTrade import Trade, inspection
import PrintLedger as Prints

K='0:0'


class StationsCheck(unittest.TestCase):
    def setUp(self):
        self.g=NS(eye=(0,0,167),active=0,order=None,bag=Counter(),night=NS(events=NS(active=0)),
                  till=NS(capacity=1),stock=NS(unchecked=set(),collect=lambda i:None),
                  sale=NS(_near=lambda g:True))
        self.lanes={K:None}
        self.at_desk=lambda:math.dist(self.g.eye[:2],(458,160))<138
        self.at_till=lambda:math.dist(self.g.eye[:2],(680,155))<118
        self.near_output=lambda k:self.factory._near(k,self.d['out'][k][0].get('port','case'))
        self.album=set()
        self.page=None
        self.levels={k:row[3] for k,row in ITEMS.items()}
        self.levels.update(heater=0,separator=0,checker=0,sorter=0,mill=0)
        self.factory=Factory(self)
        self.floor=FloorPlan(self)
        self.t=self.trade=Trade()
        self.s=Stations()
        self.d=self.t.data
        self.b=self.factory.data['lines'][K]

    def level(self,k):
        return self.levels[k]

    def value(self,k):
        return ITEMS[k][4][self.level(k)] if self.level(k)>=0 else 0

    def message(self,t):
        self.last=t

    def look(self,part,desk=False,offset=(85,15)):
        x,y,z=DESK[part] if desk else self.floor.pose(K,part)
        if not desk:
            z+=HEIGHT.get(part,0)
        dx,dy=offset
        self.g.eye=(x-dx,y-dy,167)
        d=math.dist(self.g.eye,(x,y,z))
        self.g.look=(dx/d,dy/d,(z-167)/d)
        self.assertEqual(self.s.focus(self,self.factory.carry()[0]),('desk' if desk else K,part))

    def act(self,key='E'):
        self.s.lines=()
        return self.s.control(self,{key})

    def test_local_selection_without_a_separator(self):
        self.levels.update(separator=-1,case=0)
        self.g.bag.update([1])
        self.look('checker')
        self.act()
        self.t.tick(self,2)
        self.act()
        self.act('Y')
        self.act('X')
        self.assertFalse(self.t.origins())
        self.assertEqual(self.t._carrying()[0]['plain'],[0,1,0,0])
        self.look('case')
        self.act()
        self.assertEqual(self.t.origins(),[K])
        self.assertFalse(self.d['hand'])
        self.act()
        self.assertEqual(len(self.d['hand']),1)
        self.assertEqual(self.t.pickup(K,1),[])

    def test_physical_till_has_priority(self):
        self.g.eye=(675,153,166)
        self.d['store']['till']=[2,1,0,0]
        self.assertIsNone(self.act())
        self.assertTrue(self.act('X'))
        self.act('RightMouseButton')
        self.assertIsNone(self.act())

    def test_partial_inspection_and_saved_inflight_ids(self):
        self.levels.update(case=0)
        self.t.feed(self,[4]+[2]*40,K,False,False)
        self.look('case')
        self.act()
        self.look('checker')
        self.act()
        self.assertEqual(self.d['hand'][0]['n'],9)
        self.assertEqual(len(self.d['queue']),32)
        self.assertEqual(self.t._carrying()[0]['raw'],[2]*9)
        self.t.data=self.d=json.loads(json.dumps(self.d))
        self.t.tick(self,45)
        self.assertEqual(len(self.d['queue']),31)
        self.assertEqual(Prints.take(self,K),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.t.tick(self,45)
        self.assertEqual(self.album,{4})
        self.assertEqual(len(self.d['waiting']),31)
        # The desk can take one more stamp while the floor drawer waits.
        self.t._pool('desk')[0]=31
        self.look('checker',True,offset=(25,95))
        self.act()
        self.assertFalse(self.d['queue'])
        self.assertEqual(inspection(self.d,'desk')['queue'],[2])
        self.assertEqual(self.d['hand'][0]['n'],8)
        self.assertEqual(len(inspection(self.d,K)['waiting']),31)
        self.look('checker')
        for _ in range(31):
            self.act()
        self.act()
        self.assertEqual(self.d['hand'][0]['n'],7)
        self.assertEqual(self.t._carrying()[0]['n'],7)
        self.assertEqual(inspection(self.d,K)['queue'],[2])
        self.assertEqual(inspection(self.d,'desk')['queue'],[2])
        self.assertEqual(self.t._pool(K)[2],31)

    def test_port_waits_for_previous_output_and_recovers(self):
        self.levels.update(sorter=3)
        self.g.till.capacity=3
        self.assertTrue(self.t.feed(self,[0],K,True,True))
        self.assertFalse(self.t.feed(self,[4],K,False,False))
        self.look('sorter')
        self.act('O')
        self.assertTrue(self.t.feed(self,[4],K,False,False))
        self.act()
        self.assertEqual(self.t._pool(K)[0],1)
        self.assertFalse(self.d['transit'])
        self.look('separator')
        self.act()
        self.assertEqual(self.g.bag,Counter([4]))

    def test_no_loose_pickups_during_work(self):
        self.b['warm']=[1,2,3]
        self.look('warm')
        self.act()
        self.assertTrue(self.t.feed(self,[2],K,False,False))
        self.t._collect(self,K)
        self.assertEqual(self.t.pending(K),1)
        self.assertFalse(self.g.bag)
        self.factory.data=json.loads(json.dumps(self.factory.data))
        self.factory.migrate()
        self.act('RightMouseButton')
        self.assertEqual(self.factory.data['lines'][K]['warm'],[1,2,3])

    def test_oversize_raw_load_can_be_parked_until_drawer_is_available(self):
        self.levels.update(case=0)
        self.t.feed(self,[1]*64,K,False,False)
        self.look('case')
        self.act()
        self.look('checker')
        self.act()
        self.t.tick(self,33)
        self.act('R')
        self.assertEqual(self.d['parked'][K]['n'],32)
        for _ in range(32):
            self.act()
        self.act('Y')
        self.act('X')
        self.assertEqual(self.t._carrying()[0]['n'],1)
        self.t._drop(self)
        self.assertTrue(self.d['hand'])
        self.g.eye=(675,155,165)
        self.act('C')
        self.d=self.t.data=json.loads(json.dumps(self.t.data))
        self.look('checker')
        self.act('R')
        self.act()
        self.assertEqual(self.d['queue'],[1])
        self.assertEqual(self.t._carrying()[0]['n'],31)
        self.assertEqual(sum(self.t._pool(K)),31)
        self.assertEqual(sum(self.t._pool('till')),1)
        self.assertFalse(self.d['parked'])

    def test_unconfirmed_delivery_is_recoverable(self):
        self.levels.update(case=0)
        self.t.feed(self,[4,2],K,False,False)
        self.look('case')
        self.act()
        self.g.eye=(675,155,165)
        self.act('C')
        self.act('O')
        self.act('O')
        self.assertEqual(self.g.bag,Counter([4]))
        self.assertEqual(self.d['raw'],[2])
        self.look('checker',True,offset=(0,100))
        self.act()
        self.t.tick(self,2.)
        self.assertEqual(Prints.take(self,'desk'),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.assertEqual(self.album,{4})
        self.assertFalse(self.g.stock.unchecked)

    def test_orders_from_local_drawer_to_physical_till(self):
        self.levels.update(case=0,sorter=4)
        self.t._start(self)
        self.g.eye=(675,155,165)
        self.t._accept(self,self.d['offers'][0])
        job=self.d['jobs'][0]
        self.d['store'][K]=job['need'].copy()
        self.look('sorter')
        self.act('Enter')
        self.assertEqual(sum(job['reserved']),1)
        self.assertEqual(sum(job['ready']),0)
        self.assertEqual(sum(self.t._pool("till")),0)
        self.look('case')
        self.act()
        self.assertEqual(sum(job['ready']),0)
        self.act()
        self.g.eye=(675,155,165)
        self.act('C')
        self.assertEqual(sum(job['ready']),1)
        self.assertEqual(sum(self.t._pool("till")),0)

    def test_collect_only_seals_selected_case(self):
        self.levels.update(case=0)
        self.look('case')
        cap=self.value('case')
        for count,partial in ((1,1),(1,cap-1),(2,1),(3,1)):
            with self.subTest(full=count,partial=partial):
                self.t=self.trade=Trade()
                self.d=self.t.data
                payments=[]
                self.credit=payments.append
                self.assertTrue(self.t.feed(self,[0]*(count*cap+partial),K,True,False))
                queue=self.d['out'][K]
                first,tail=queue[0],queue[-1]
                self.act('E')
                self.assertEqual(self.t._carrying(),[first])
                self.assertEqual(first['n'],cap)
                self.assertFalse(tail['sealed'])
                full=self.t.pickup(K,count+1)
                self.assertEqual([b['n'] for b in full],[cap]*(count-1))
                self.assertEqual(queue,[tail])
                self.assertNotIn(K,self.t.origins())
                self.assertEqual(self.t.pickup(K,1),[])
                self.assertTrue(self.t.feed(self,[0]*(cap-partial),K,True,False))
                self.assertEqual(queue,[tail])
                self.assertEqual((tail['n'],tail['sealed']),(cap,True))
                batch=self.t.pickup(K,1)
                self.assertEqual(batch,[tail])
                self.assertEqual(self.t.deliver(self,batch,True),cap)
                self.assertEqual(self.t.deliver(self,batch,True),0)
                self.assertEqual(len(payments),1)

    def test_manual_partial_case_and_explicit_seal(self):
        self.levels.update(case=0)
        self.look('case')
        self.assertTrue(self.t.feed(self,[0],K,True,False))
        self.act('E')
        self.assertTrue(self.t._carrying()[0]['sealed'])
        self.assertEqual(self.t._carrying()[0]['n'],1)
        self.t.deliver(self,self.d['hand'],False)
        self.d['hand']=[]
        self.assertTrue(self.t.feed(self,[0],K,True,False))
        self.act('C')
        self.assertEqual(self.t.origins(),[K])
        self.assertFalse(self.d['hand'])

    def test_refused_collection_leaves_loose_output_open(self):
        self.g.till.capacity=3
        self.assertTrue(self.t.feed(self,[0],K,True,False))
        self.g.bag.update([0])
        self.look('checker')
        self.t._collect(self,K)
        self.assertFalse(self.d['out'][K][0]['sealed'])
        self.assertFalse(self.d['hand'])

    def test_shred_at_table(self):
        self.b['paper']=1
        self.look('waste')
        self.act()
        self.look('mill',True,offset=(0,110))
        self.act()
        self.assertEqual(self.factory.data['deskShredded'],1)
        self.assertEqual(self.factory.carry(),('',0))

    def test_disconnected_cassette_does_not_shorten_deadline(self):
        self.levels.update(sorter=4)
        job=dict(source='9:0',need=[8]*4)
        no_case=self.t._deadline(self,job)
        self.levels['case']=0
        self.assertEqual(self.t._deadline(self,job),no_case)
        self.levels['belt']=0
        self.assertLess(self.t._deadline(self,job),no_case)

    def test_idle_cant_claim_from_another_room(self):
        self.b['warm']=[2]
        self.look('warm')
        self.g.active=1
        self.assertIsNone(self.act())
        self.assertEqual(self.b['warm'],[2])

    def test_checker_does_not_need_a_sorter(self):
        self.levels.update(sorter=-1)
        self.g.bag.update([0])
        self.look('checker',True,offset=(0,100))
        self.act()
        self.t.tick(self,2.)
        self.act('X')
        self.act('O')
        self.assertEqual(self.t._carrying()[0]['plain'],[1,0,0,0])
        self.assertFalse(self.d['started'])


