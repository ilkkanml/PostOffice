# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a print be hung and its original sold independently exactly once?
import json
import unittest
from collections import Counter
from types import SimpleNamespace as NS

import PrintLedger as P
from CampaignFactory import Factory
from CampaignStore import ITEMS
from CounterTrade import Trade
from StampStock import ORDINARY, FIRST_WONDER


class Prints(unittest.TestCase):
    def setUp(self):
        self.levels={k:v[3] for k,v in ITEMS.items()}
        self.levels.update(checker=0,case=0,sorter=3,separator=4,belt=4)
        self.album=set()
        self.money=0
        self.trade=Trade()
        self.g=NS(active=1,bag=Counter(),till=NS(capacity=3,count=0),
                  stock=NS(unchecked=set()),night=NS(events=NS(active=0)))
        self.lanes={'1:0':NS(remain=lambda:100),'2:0':NS(remain=lambda:100)}
        self.floor=NS(route=lambda k:dict(heat=False,mill=False,check=True,sort=True,case=True,distance=0))
        self.factory=Factory(self)

    def level(self,k):
        return self.levels[k]

    def value(self,k):
        return ITEMS[k][4][self.level(k)] if self.level(k)>=0 else 0

    def message(self,text):
        self.notice=text

    def credit(self,n):
        self.money+=n

    def at_till(self):
        return self.g.active==0

    def reload(self):
        d=json.loads(json.dumps(self.trade.data))
        self.trade=Trade()
        self.trade.data=d

    def test_reload_alarm_then_hang_and_cash_once(self):
        self.assertTrue(self.trade.feed(self,[4],'1:0',True,True))
        self.reload()
        self.assertEqual(P.alarm(self,'1:0'),4)
        self.assertEqual(P.origins(self),['1:0'])
        self.assertEqual(P.pending(self),1)
        self.assertFalse(self.factory.can_move('1:0'))
        self.assertFalse(self.trade.pending('1:0'))
        self.assertFalse(self.trade.feed(self,[1],'1:0',True,True))
        self.assertFalse(P.take(self,'2:0'))
        self.assertEqual(P.take(self,'1:0'),[4])
        self.assertFalse(P.take(self,'1:0'))
        self.reload()
        self.assertEqual(P.held(self),[4])
        self.assertFalse(P.place(self,2))
        self.assertEqual(P.place(self,1),[4])
        self.assertFalse(P.place(self,1))
        self.assertEqual(self.album,{4})
        self.assertEqual(P.pending(self),0)
        self.assertEqual(self.money,0)
        self.trade._collect(self,'1:0')
        self.g.active=0
        saved=self.trade.receipt(self)
        self.assertEqual((saved['n'],saved['unknown'],saved['total']),(1,0,1))
        self.assertFalse(sum(saved['plain']))
        self.assertEqual(self.trade.at_counter(self),1)
        self.trade._drop(self)
        self.reload()
        self.assertEqual(P.pending(self),1)
        self.assertFalse(self.trade.settle(self,saved))
        self.assertFalse(self.trade.data['raw'])
        ticket=self.trade.receipt(self)
        self.assertEqual(self.trade.settle(self,ticket),1)
        self.assertEqual(self.trade.settle(self,ticket),0)
        self.assertEqual((self.money,P.pending(self)),(1,0))
        self.assertFalse(P.lost(self))

    def test_only_completed_unchecked_sales_record_losses(self):
        self.g.active=0
        self.g.bag.update([2,4])
        self.g.stock.unchecked.add(4)
        quote=self.trade.receipt(self)
        self.assertFalse(P.lost(self))
        self.g.active=1
        self.assertFalse(self.trade.settle(self,quote))
        self.assertFalse(P.lost(self))
        self.g.active=0
        self.assertEqual(self.trade.settle(self,quote),2)
        self.reload()
        self.assertEqual(P.lost(self),{4})
        self.trade.sold(self,[6,0])
        self.assertEqual(P.lost(self),{4,6})
        self.assertFalse(self.album or P.discovered(self) or P.complete(self))

    def test_old_save_reconstructs_only_absent_province_stamps(self):
        t=self.trade.data
        t.pop('lostProvince',None)
        self.g.stock.positions={i:() for i in range(21,FIRST_WONDER)}
        self.g.bag.update([4])
        self.hands=NS(desk=[[1,0,2,0,5]])
        self.g.stock.unchecked.add(6)
        t['queue']=[7]
        t['out']={'1:0':[{'raw':[8]}]}
        t['transit']={'1':{'raw':[9]}}
        t['raw']=[10]
        t['prints']=dict(alarms={'desk':[[11,'case']]},outlet={},drawers={'1:0':[12]},held=[13])
        self.album.add(14)
        self.factory.data['carry']['warm']=[15]
        self.factory.data['lines']={'1:0':dict(hopper=[16],warm=[17],ready=[18],cart=[dict(load=[19])])}
        P.restore_losses(self)
        self.assertEqual(P.lost(self),{20})
        self.reload()
        self.g.stock.positions.clear()
        P.restore_losses(self)
        self.assertEqual(P.lost(self),{20})
        self.assertEqual(self.album,{14})

    def test_only_a_complete_display_unlocks_the_purchase(self):
        for s in range(4,9):
            self.trade.feed(self,[s],'1:0',True,True)
            self.assertEqual(P.take(self,'1:0'),[s])
        self.assertFalse(P.complete(self))
        self.assertFalse(P.auto(self))
        self.assertEqual(P.place(self,1),list(range(4,9)))
        self.assertTrue(P.complete(self))
        self.assertFalse(P.auto(self))
        self.trade.feed(self,[9],'1:0',True,True)
        self.trade.feed(self,[10],'2:0',True,True)
        self.assertEqual(set(P.origins(self)),{'1:0','2:0'})
        self.levels['autoPrint']=0
        P.enable(self)
        self.reload()
        self.assertEqual(P.drawer(self,'1:0'),[9])
        self.assertFalse(P.alarm(self,'2:0'))
        self.trade.feed(self,[11,12,13],'2:0',True,True)
        self.assertFalse(P.busy(self,'2:0'))
        self.assertEqual(P.take(self,'2:0'),[10,11,12,13])
        self.assertEqual(P.take(self,'1:0'),[9])
        self.assertEqual(set(P.place(self,2)),set(range(9,14)))
        self.assertEqual(P.discovered(self),set(range(4,14)))
        self.assertFalse(P.origins(self))

    def test_legacy_album_and_duplicate_cannot_be_resold(self):
        self.album.update(range(4,9))
        self.trade.data.pop('prints',None)
        self.assertTrue(P.complete(self))
        self.assertFalse(P.origins(self))
        self.assertTrue(self.trade.feed(self,[4,9,9],'1:0',True,True))
        self.assertEqual(P.take(self,'1:0'),[9])
        self.assertFalse(P.take(self,'1:0'))
        self.assertEqual(self.trade.pending('1:0'),1)

    def test_drawer_and_original_move_independently_at_capacity(self):
        k='1:0'
        self.trade.feed(self,[1]*256,k,True,False)
        self.assertFalse(self.trade.feed(self,[4,2],k,True,True))
        self.assertFalse(P.discovered(self))
        self.assertTrue(self.trade.feed(self,[4],k,True,True))
        self.assertEqual(P.take(self,k),[4])
        self.assertEqual(P.pending(self),1)
        self.assertTrue(P.busy(self,k))
        self.assertFalse(P.alarm(self,k))
        self.assertFalse(self.factory.can_move(k))
        self.reload()
        boxes=self.trade.pickup(k,1)
        self.trade.tick(self,.1)
        self.assertEqual(P.pending(self),0)
        self.assertEqual(self.trade.pending(k),193)
        self.assertFalse(P.busy(self,k))
        self.trade.flush(k)
        boxes+=self.trade.pickup(k,4)
        self.assertEqual(self.trade.deliver(self,boxes,True),257)
        self.assertFalse(self.trade.deliver(self,boxes,True))
        self.assertEqual(self.trade.data['sold'],257)
        self.assertEqual(P.held(self),[4])

    def test_manual_alarm_is_local_even_across_reload(self):
        from PortActions import _input
        first,second='1:0','2:0'
        self.levels['sorter']=0
        self.g.bag.update([4,0])
        _input(self,NS(unit='checker',origin=first),True)
        self.trade.tick(self,1.)
        self.assertEqual(P.alarm(self,first),4)
        self.assertEqual(self.trade.data['queue'],[0])
        self.reload()
        self.g.active=2
        self.g.bag.update([1,5,2])
        _input(self,NS(unit='checker',origin=second),True)
        self.assertFalse(self.g.bag)
        self.trade.tick(self,.5)
        self.reload()
        self.trade.tick(self,1.5)
        self.assertEqual((P.alarm(self,first),P.alarm(self,second)),(4,5))
        self.assertTrue(self.trade.checking(first))
        self.assertTrue(self.trade.checking(second))
        self.trade._sort_one(self,second)
        self.assertEqual(self.trade._pool(second),[0,1,0,0])
        self.assertEqual(P.take(self,second),[5])
        self.trade.tick(self,1.)
        self.trade._sort_one(self,second)
        self.assertFalse(self.trade.checking(second))
        self.assertEqual(self.trade._pool(second),[0,1,1,0])
        self.assertEqual(P.take(self,first),[4])
        self.trade.tick(self,1.)
        self.trade._sort_one(self,first)
        self.assertFalse(self.trade.checking(first))
        self.assertEqual(self.trade._pool(first),[1,0,0,0])
        self.assertEqual(P.held(self),[5,4])
        self.assertEqual([self.trade.pending(k) for k in (first,second)],[1,1])

    def test_legacy_queue_retains_progress_and_uses_only_local_power(self):
        self.levels['sorter']=-1
        self.trade.data.update(counter='1:0',queue=[0],carried=.75)
        self.reload()
        self.g.bag.update([2])
        self.trade._inspect_bag(self,'desk')
        self.g.night.events.active=1
        self.day_paused=True
        self.trade.tick(self,1.)
        self.assertEqual(self.trade._pool('desk'),[0,0,1,0])
        self.assertEqual(self.trade._pool('1:0'),[0,0,0,0])
        self.assertEqual(self.trade.data['carried'],.75)
        self.day_paused=False
        self.g.night.events.active=0
        self.trade.tick(self,.25)
        self.assertEqual(self.trade._pool('1:0'),[1,0,0,0])
        self.assertFalse(self.trade.checking('desk'))

    def test_only_discovery_line_stops_before_the_next_letter(self):
        self.levels['checker']=4
        def work(k,dt):
            self.factory._work(k,int(k[0]),self.factory.data['lines'][k],self.lanes[k],dt)
        one,two=self.factory.data['lines'].values()
        one.update(on=True,ready=[0,4,5,1])
        two.update(on=True,ready=[2])
        work('1:0',1.)
        self.assertEqual(one['ready'],[5,1])
        self.assertEqual(P.alarm(self,'1:0'),4)
        work('1:0',1.)
        work('2:0',1.)
        self.assertEqual((one['done'],two['done']),(2,1))
        P.take(self,'1:0')
        work('1:0',1.)
        self.assertEqual(P.alarm(self,'1:0'),5)
        self.assertEqual(one['ready'],[1])
        P.take(self,'1:0')
        work('1:0',1.)
        self.assertEqual((one['done'],one['paper'],self.trade.pending('1:0')),(4,4,4))

    def test_all_405_checked_prints_are_not_order_motifs(self):
        self.levels.update(case=4,autoPrint=0)
        t=self.trade
        k='1:0'
        job=dict(id=1,need=[1]*4,reserved=[0]*4)
        t.data['jobs']=[job]
        self.assertTrue(t.feed(self,range(ORDINARY,FIRST_WONDER),k,True,True))
        self.assertEqual(len(P.drawer(self,k)),405)
        self.assertFalse(sum(job['reserved']))
        t.flush(k)
        boxes=t.pickup(k,1)
        t.deliver(self,boxes,True)
        t.deliver(self,boxes,True)
        self.assertEqual((t.data['sold'],self.money),(405,486))
        self.assertFalse(P.complete(self))
        P.take(self,k)
        for plate in range(1,82):
            self.assertEqual(len(P.place(self,plate)),5)
        self.assertEqual(len(self.album),405)
        self.assertEqual(P.pending(self),0)
        self.assertFalse(P.held(self))

    def test_desk_does_not_require_a_cassette_and_keeps_checked_stock(self):
        from StationDesk import Stations
        self.at_desk=lambda:True
        self.levels.update(case=-1,sorter=-1)
        self.g.order=None
        self.g.bag[4]=1
        station=Stations(self)
        station.fixed=('desk','checker')
        self.assertIn('kontrol et',station.handle({'E'}))
        self.trade.tick(self,2.)
        self.assertEqual(P.alarm(self,'desk'),4)
        P.take(self,'desk')
        packet=self.trade.data['out']['desk'][0]
        self.assertTrue(packet['bag'])
        self.assertEqual(packet['port'],'checker')
        self.assertIn('Çıkıştan al',station.handle({'E'}))
        self.assertFalse(self.g.bag)
        self.assertEqual(self.trade._carrying()[0]['province'],[4])
        self.g.active=0
        self.g.sale=NS(_near=lambda g:True)
        self.assertIn('gişeye bırak',station.handle({'E'}))
        self.assertEqual(self.trade.at_counter(self),1)
        self.assertEqual(self.trade.receipt(self)['unknown'],0)
        self.assertEqual(self.trade.settle(self,self.trade.receipt(self)),1)
        self.assertEqual(P.place(self,1),[4])

    def test_old_ledger_uses_new_fields_only_on_discovery(self):
        self.trade.data.pop('province',None)
        self.assertFalse(P.origins(self))
        self.assertEqual(P.pending(self),0)
        self.assertFalse(P.take(self,'desk'))
        self.assertFalse(P.place(self,1))
        self.trade._inspect(self,4)
        self.reload()
        self.assertEqual(P.take(self,'desk'),[4])
        self.assertEqual(self.trade.pending('desk'),1)
        self.assertEqual(P.discovered(self),{4})
