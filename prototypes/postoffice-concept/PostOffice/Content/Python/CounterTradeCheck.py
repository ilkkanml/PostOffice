# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does every stamp keep a single owner until the actual sale?
"""Run this from Content/Python with the Studio Python interpreter."""
import json
from collections import Counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from CounterTrade import Trade, CONFIG
import PrintLedger as Prints


class CounterTests(unittest.TestCase):
    def setUp(self):
        self.t=self.trade=Trade()
        self.levels={'sorter':4, 'checker':4,'case':0}
        self.g=SimpleNamespace(bag=Counter(),active=0,till=SimpleNamespace(capacity=30),
                               stock=SimpleNamespace(unchecked=set(),collect=lambda s:None))
        self.album=set()
        self.money=0
        self.here='desk'
        self.notices=[]
        self.page=None

    def message(self,text):
        self.notices.append(text)

    def go(self,page):
        self.page=page

    def at_till(self):
        return self.here=='till'

    def at_desk(self):
        return self.here=='desk'

    def level(self,key):
        return self.levels.get(key,-1)

    def credit(self,value):
        self.money+=value

    def click(self,page,key):
        title,rows=self.t.menu(self,page)
        for label,callback in rows:
            if callback and key in label:
                callback()
                return
        self.fail((title,key,[r[0] for r in rows]))

    def test_bag_does_not_leak_motif_or_collectible(self):
        self.assertEqual(self.t.quote(self,[0,0,0]),self.t.quote(self,[0,1,408]))
        self.assertEqual(self.t.quote(self,[409,413,415]),0)
        self.assertEqual(self.t.quote(self,[1]),1)
        self.t.sold(self,[1])
        self.assertEqual(self.money,0)  # Original Till owns the payment
        self.assertEqual(self.t.data['sold'],1)

    def test_mastery_tiers_add_to_combo_once_and_reject_stale_quotes(self):
        self.here='till'
        self.t.data['store']['till']=[250]*4
        previous=None
        for tier,rate in enumerate((0,5,10,15)):
            self.levels['mastery']=tier
            ticket=self.t.receipt(self)
            self.assertEqual(ticket['rates'],(20,8,10))
            self.assertEqual(ticket['mastery'],rate)
            self.assertEqual(ticket['total'],1380+10*rate)
            if previous:
                self.assertEqual(self.t.settle(self,previous),0)
            previous=ticket
        self.assertEqual(self.money,0)
        self.assertEqual(self.t.settle(self,ticket),1530)
        self.assertEqual(self.t.settle(self,ticket),0)
        self.assertEqual((self.money,self.t.data['sold']),(1530,1000))

    def test_mastery_cancel_carry_save_and_original_bag_payment(self):
        from ShiftTill import Till
        self.levels['mastery']=1
        self.trade=self.t
        till=Till(self.g.bag,self.g.stock)
        till.campaign=self
        self.g.bag.update([0])
        self.assertTrue(till.begin())
        self.assertEqual(till.offer,1)
        till.cancel()
        self.assertEqual(self.t.data['fraction'],0)
        for i in range(20):
            self.g.bag[0]=1
            self.assertTrue(till.begin())
            self.assertEqual(till.confirm(),2 if i==19 else 1)
            if i==9:
                saved=json.loads(json.dumps(self.trade.data))
                self.trade=Trade()
                self.trade.data=saved
        self.assertEqual((till.money,self.trade.data['fraction']),(21,0))

    def test_mastery_automatic_case_and_depot_offer_share_carry(self):
        self.here='till'
        self.levels['mastery']=3
        for auto in (True,False):
            self.assertTrue(self.t.feed(self,[0,1,2,3]*16,'1:0',True,False))
            boxes=self.t.pickup('1:0',1)
            self.assertEqual(self.t.deliver(self,boxes,auto),64)
            self.assertEqual(self.t.deliver(self,boxes,auto),0)
        self.assertEqual((self.money,self.t.data['fraction']),(96,64))
        self.click('depot','Teklifi gör')
        rows=self.t.menu(self,self.page)[1]
        self.assertIn('+97 para',rows[0][0])
        self.assertTrue(any('Ustalık %15' in label for label,_ in rows))
        self.click(self.page,'Onayla')
        self.assertEqual((self.money,self.t.data['fraction']),(193,28))

    def test_mastery_keeps_orders_at_fixed_rates_and_preserves_carry(self):
        self.levels['mastery']=3
        self.t.data['fraction']=93
        for window,multiplier in ((None,3),(120,5)):
            job=dict(id=1,need=[25]*4,ready=[25]*4,window=window,left=window)
            self.t.data['jobs'].append(job)
            before=self.money
            self.t._complete(self,job)
            self.assertEqual(self.money-before,100*multiplier)
            self.assertEqual(self.t.data['fraction'],93)

    def test_mechanical_till_preview_cancel_and_confirm(self):
        import ShiftTillArt
        S=SimpleNamespace
        g=self.g
        g.actors={'desktillaction_'+str(i+1):S() for i,_ in enumerate(ShiftTillArt._moving(0.))}
        g.actors['tillstamp']=S(set_actor_enable_collision=lambda state:None)
        digits={}
        for i in range(5):
            g.actors['desktilldial'+str(i)]=S(get_component_by_class=lambda klass,j=i:
                                               S(set_text=lambda digit:digits.update({j:digit})))
        g.eye=(688.,154.,166.)
        g.look=(0,1,0)
        g.pitch=g.yaw=0.
        g.ui=g.furnished=True
        g.flying=False
        g.pc=S(set_ignore_move_input=lambda value:None,set_ignore_look_input=lambda value:None)
        g.pawn=S(get_actor_location=lambda:S(x=688.,y=154.,z=100.))
        g.prints=S(stack=lambda *args:None)
        g.frame_press=g.release_camera=g.sound=lambda *args:None
        cards={}
        g.card=lambda key,label,*args:cards.update({key:label})
        self.trade=self.t
        self.here='till'
        self.t.feed(self,[0,1,2,3]*16,'1:0',True,False)
        self.g.active=1
        self.t._collect(self,'1:0')
        self.g.active=0
        controls={'unreal':S(TextRenderComponent=object),
                  'ShiftRoute':S(put=lambda *args:None,show=lambda *args:None)}
        with patch.dict('sys.modules',controls):
            from ShiftSales import Sales
            sale=Sales(g)
            g.till=sale.till
            g.till.campaign=self
            self.credit=lambda value:setattr(g.till,'_money',g.till.money+value)
            def step(key='',duration=.05,held=False):
                buttons={key} if key else set()
                return sale.step(g,duration,buttons,{'E'} if held else buttons)
            self.assertIn('64 pul',step())
            step('E',.34)
            self.assertEqual(sale.state,'quote')
            self.assertEqual([digits[i] for i in [0,1,2,4]],list('0087'))
            self.assertIn('Set %10',step(held=True))
            sale.hud(g)
            self.assertIn('BONUS +23',cards['quote'])
            self.assertIn('Devir 4/100',cards['quote'])
            self.assertIn('kontrollü',cards['risk'])
            step('E',held=True)
            self.assertEqual(g.till.money,0)
            step('RightMouseButton',.1)
            step(duration=.4)
            self.assertTrue(self.t.data['hand'])
            self.assertEqual(g.till.money,0)
            g.bag.update([4])
            g.stock.unchecked.add(4)
            step('E',.34)
            step()
            sale.hud(g)
            self.assertIn('1 kontrolsüz',cards['risk'])
            self.assertIn('65 PUL',cards['quote'])
            self.assertIn('Devir 40/100',cards['quote'])
            step('E')
            self.assertEqual(g.till.money,88)
            self.assertFalse(g.bag)
            self.assertFalse(g.stock.unchecked)
            self.assertFalse(self.t.data['hand'])
            self.assertFalse(self.t.data['transit'])
            self.assertFalse(g.till.offer)
            step('E',1.)
            step(duration=.5)
            self.assertEqual(sale.state,'idle')
            self.assertEqual(g.till.money,88)
            self.assertEqual([digits[i] for i in [0,1,2,3]],list('0000'))

    def test_automatic_sale_may_change_rounding_but_not_the_quoted_amount(self):
        self.here='till'
        for fraction,expected in [(0,1),(80,0)]:
            with self.subTest(fraction=fraction):
                self.g.bag=Counter([0])
                self.t.data['fraction']=fraction
                ticket=self.t.receipt(self)
                self.assertTrue(self.t.feed(self,[1,2],'1:0',False,False))
                self.t.flush('1:0')
                self.t.deliver(self,self.t.pickup('1:0',1),True)
                if expected:
                    self.assertEqual(self.t.settle(self,ticket),1)
                    self.assertEqual(self.t.data['fraction'],10)
                    self.assertFalse(self.g.bag)
                else:
                    # The next automatic sale pushes the two-stamp quote over a whole P.
                    self.g.bag.update([0])
                    self.t.data['fraction']=80
                    ticket=self.t.receipt(self)
                    self.t.data['fraction']=90
                    self.assertEqual(self.t.settle(self,ticket),0)
                    self.assertEqual(self.g.bag,Counter([0,0]))

    def test_last_hand_case_locks_its_source_until_delivered(self):
        self.g.active=1
        k='1:0'
        self.assertTrue(self.t.feed(self,[1,2],k,False,False))
        self.t._collect(self,k)
        self.assertTrue(self.t.data['hand'])
        self.assertEqual(self.t.pending(k),0)
        self.assertTrue(self.t.delivery_open(k))
        self.assertFalse(self.t.delivery_open('1:1'))
        self.t.rack(self,'desk')
        self.t.data=json.loads(json.dumps(self.t.data))
        self.assertTrue(self.t.delivery_open(k))
        self.t.rack(self,'desk')
        self.t.deliver(self,self.t.data['hand'],False)
        self.assertFalse(self.t.delivery_open(k))

    def test_manual_payment_preserves_orders_and_rejects_stale_ticket(self):
        from ShiftTill import Till
        self.g.till=Till(self.g.bag,self.g.stock)
        self.here='till'
        self.t._start(self)
        self.click('orders','Kabul')
        job=self.t.data['jobs'][0]
        self.g.active=1
        self.t.feed(self,[0,1,2,3]*3,'1:0',True,True)
        self.t._collect(self,'1:0')
        self.g.active=0
        ticket=self.t.receipt(self)
        self.assertEqual(ticket['n'],12-sum(job['need']))
        self.g.bag.update([0])
        self.assertEqual(self.t.settle(self,ticket),0)
        self.assertTrue(self.t.data['hand'])
        self.g.bag.clear()
        self.assertEqual(self.t.settle(self,ticket),ticket['total'])
        self.assertEqual(self.t.settle(self,ticket),0)
        self.assertEqual(job['ready'],job['need'])
        self.assertEqual(self.t.at_counter(self),0)
        self.assertEqual(self.money,ticket['total'])

    def test_inspect_and_orders(self):
        self.g.bag.update([0,1,2,3]*4+[408,4])
        self.g.stock.unchecked.update([4,408])
        self.t._inspect_bag(self)
        self.t.tick(self,6)
        self.assertFalse(self.album)
        self.assertEqual(Prints.take(self,'desk'),[408])
        self.t.tick(self,1)
        self.assertEqual(Prints.take(self,'desk'),[4])
        self.assertEqual(Prints.place(self,81),[408])
        self.assertEqual(Prints.place(self,1),[4])
        self.assertEqual(self.album,{4,408})
        self.assertEqual(self.g.stock.unchecked,set())
        self.assertFalse(self.g.bag)
        self.assertFalse(self.t.data['started'])
        self.t._sort_one(self)
        self.assertEqual(self.t.data['store']['desk'],[4,4,4,4])
        self.assertEqual(len(self.t.data['offers']),1)
        self.here='till'
        self.click('orders','Kabul')
        self.assertEqual(len(self.t.data['jobs']),1)
        self.here='desk'
        self.t._transfer(self,self.t.data["jobs"][0])
        self.assertTrue(self.t.origins())
        self.click('depot','teslim al')
        self.here='till'
        self.click('depot','Gişeye bırak')
        self.click('orders','Teslim et')
        self.assertEqual(self.money,0)
        self.assertTrue(self.page.startswith('orders'))
        self.click(self.page,'Onayla')
        self.assertGreater(self.money,0)
        self.assertFalse(self.t.data['jobs'])

    def test_box_integrity(self):
        self.g.stock.unchecked.add(4)
        self.assertTrue(self.t.feed(self,[1]*62+[4,408],'1:0',False,False))
        boxes=self.t.pickup('1:0',1)
        self.assertEqual(len(boxes),1)
        self.assertFalse(self.t.pickup('1:0',4))
        self.assertFalse(self.album)
        t=Trade()
        t.data=json.loads(json.dumps(self.t.data))
        t.deliver(self,boxes,True)
        first=self.money
        self.assertGreaterEqual(first,64)
        self.assertNotIn(4,self.g.stock.unchecked)
        t.deliver(self,boxes,True)
        self.assertEqual(self.money,first)
        self.assertEqual(t.data['sold'],64)

    def test_sparse_partial_and_artifact(self):
        wonders=[]
        self.g.stock.collect=wonders.append
        self.assertTrue(self.t.feed(self,[409,4,1],'2:0',True,True))
        self.assertEqual(Prints.alarm(self,'2:0'),4)
        self.assertEqual(Prints.take(self,'2:0'),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.assertEqual(self.album,{4})
        self.assertEqual(wonders,[409])
        self.t.flush('2:0')
        self.t.deliver(self,self.t.pickup('2:0',1),False)
        self.assertEqual(self.money,0)
        self.here='till'
        self.click('depot','Teklifi')
        self.assertEqual(self.money,0)
        self.click(self.page,'Onayla')
        self.assertEqual(self.money,2)

    def test_offer_capacity_and_pause(self):
        self.t.feed(self,[0,1,2,3],'2:0',True,True)
        self.assertFalse(self.t.data['started'])
        self.t.flush('2:0')
        self.here='till'
        self.t.deliver(self,self.t.pickup('2:0',1),False)
        self.t._sort_one(self)
        self.assertTrue(self.t.data['started'])
        for _ in range(50):
            self.t.tick(self,1800)
        self.assertEqual(len(self.t.data['offers']),4)
        self.here='till'
        for _ in range(3):
            self.click('orders','Kabul')
        self.assertEqual(len(self.t.data['jobs']),3)
        self.day_paused=True
        snap=json.dumps(self.t.data)
        self.t.tick(self,3600)
        self.assertEqual(json.dumps(self.t.data),snap)

    def _prime_offers(self,normal,urgent):
        self.t._start(self)
        d=self.t.data
        d['store']['till']=[2,1,1,2]
        d.update(done=CONFIG['urgentAfter'],delay=normal,urgent=urgent)
        return d

    def test_express_leaves_one_second_on_normal_clock(self):
        d=self._prime_offers(2.,1.)
        self.day_paused=True
        self.t.tick(self,60.)
        self.assertEqual((d['delay'],d['urgent']),(2.,1.))
        self.day_paused=False
        self.t.tick(self,1.)
        self.assertEqual(d['offers'][-1]['window'],CONFIG['urgentWindow'])
        self.assertEqual(d['delay'],1.)
        next_express=d['urgent']
        self.t.tick(self,1.)
        self.assertEqual(len(d['offers']),3)
        self.assertIsNone(d['offers'][-1]['window'])
        self.assertEqual(d['urgent'],next_express)

    def test_simultaneous_offers_with_space_publish_both(self):
        d=self._prime_offers(1.,1.)
        self.t.tick(self,1.)
        self.assertEqual(len(d['offers']),3)
        self.assertCountEqual([o['window'] for o in d['offers'][1:]],[None,CONFIG['urgentWindow']])
        self.assertGreater(d['delay'],0)
        self.assertGreater(d['urgent'],0)

    def test_last_slot_prioritizes_express_and_preserves_due_normal_on_load(self):
        self.levels['sorter']=0
        d=self._prime_offers(1.,1.)
        self.t.tick(self,1.)
        self.assertEqual(len(d['offers']),CONFIG['maxWaiting'][0])
        self.assertEqual(d['offers'][-1]['window'],CONFIG['urgentWindow'])
        self.assertEqual(d['delay'],0.)
        saved=json.dumps(d)
        self.t=self.trade=Trade()
        self.t.data=d=json.loads(saved)
        self.t.tick(self,1.)
        self.assertEqual(len(d['offers']),CONFIG['maxWaiting'][0])
        self.assertEqual(d['offers'][-1]['window'],CONFIG['urgentWindow']-1)
        self.t._decline(d['offers'][0])
        self.t.tick(self,.1)
        self.assertEqual([o['id'] for o in d['offers']],[2,3])
        self.assertIsNone(d['offers'][-1]['window'])
        self.assertGreater(d['delay'],0)

    def test_normal_offer_keeps_express_clock_across_full_list_and_load(self):
        self.levels['sorter']=0
        d=self._prime_offers(1.,2.)
        self.t.tick(self,1.)
        self.assertEqual(d['urgent'],1.)
        self.t.data=d=json.loads(json.dumps(d))
        self.t.tick(self,30.)
        self.assertEqual(d['urgent'],1.)
        self.t._decline(d['offers'][0])
        self.t.tick(self,1.)
        self.assertEqual(d['offers'][-1]['window'],CONFIG['urgentWindow'])

    def test_no_express_stock_does_not_block_due_normal(self):
        d=self._prime_offers(1.,1.)
        d['store'].clear()
        self.t.tick(self,1.)
        self.assertEqual(len(d['offers']),2)
        self.assertIsNone(d['offers'][-1]['window'])
        self.assertGreater(d['urgent'],0)

    def test_no_case_inventory_limit(self):
        self.levels['case']=-1
        self.g.till.capacity=2
        self.assertTrue(self.t.feed(self,[0,1],'1:0',False,False))
        self.assertFalse(self.t.feed(self,[2,2],'1:0',False,False))
        self.g.active=1
        self.click('depot','teslim al')
        self.assertEqual(self.g.bag,Counter([0,1]))
        self.assertFalse(self.t.origins())

    def test_standalone_separator_to_single_slot_bag(self):
        from CampaignFactory import Factory
        from ShiftTill import Till
        self.levels={'separator':0}
        self.value=lambda k:int(k=='separator')
        self.trade=self.t
        self.g.till=Till(self.g.bag,self.g.stock)
        self.lanes={'0:0':object()}
        self.floor=SimpleNamespace(route=lambda k:dict(mill=False,case=False,check=False,
                                                        sort=False,distance=0.))
        self.factory=Factory(self)
        line=self.factory.data['lines']['0:0']
        line.update(on=True,ready=[4,2])
        for _ in range(3):
            self.factory._work('0:0',0,line,self.lanes['0:0'],1.)
        self.assertEqual(line['ready'],[2])
        self.assertEqual(self.t.pending('0:0'),1)
        self.assertEqual(line['paper'],1)
        self.assertEqual(self.g.stock.unchecked,{4})
        self.assertFalse(self.album)
        self.click('depot','teslim al')
        self.assertTrue(self.g.till.full)
        self.assertEqual(self.g.bag,Counter([4]))
        self.assertTrue(self.g.till.begin())
        self.assertEqual(self.g.till.confirm(),1)
        self.assertFalse(self.g.stock.unchecked)
        self.factory._work('0:0',0,line,self.lanes['0:0'],1.)
        self.assertEqual(self.t.pending('0:0'),1)
        self.assertEqual(line['paper'],2)
        self.assertFalse(line['ready'])

    def test_reserving_the_same_order_on_two_lines(self):
        self.t._start(self)
        self.t.feed(self,[3],'1:0',True,True)
        self.here='till'
        self.click('orders','Kabul')
        job=self.t.data['jobs'][0]
        self.t.feed(self,[0,1,2,3]*7,'1:0',True,True)
        self.t.feed(self,[0,1,2,3]*7,'2:0',True,True)
        self.assertEqual(job['reserved'],job['need'])
        boxes=[]
        for origin in ['1:0','2:0']:
            self.t.flush(origin)
            boxes.extend(self.t.pickup(origin,4))
        self.t.deliver(self,boxes,False)
        self.assertEqual(job['ready'],job['need'])
        self.click('orders','Siparişi bırak')
        self.click(self.page,'Onayla')
        self.assertEqual(self.t.data['store']['till'],[14,14,14,15])
        self.assertEqual(self.money,0)

    def test_manual_first_sort_and_growing_inventory(self):
        self.levels.update(sorter=0,checker=0)
        self.g.bag.update([0,1,4])
        self.t._inspect_bag(self)
        self.t.tick(self,.9)
        self.assertEqual(self.t.data['queue'],[0,1,4])
        self.t.tick(self,2.1)
        self.assertEqual(Prints.take(self,'desk'),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.assertEqual(self.album,{4})
        self.assertEqual(self.t.data['waiting'],[0,1])
        self.assertFalse(self.t.data['offers'])
        self.t._sort_one(self)
        self.assertEqual(self.t.data['store']['desk'],[1,0,0,0])
        self.assertEqual(len(self.t.data['offers']),1)
        self.levels['sorter']=1
        self.t.tick(self,1)
        self.assertEqual(self.t.data['store']['desk'],[1,1,0,0])

    def test_full_output_never_loses_rare_mail(self):
        self.assertTrue(self.t.feed(self,[2]*256,'2:0',True,True))
        self.assertFalse(self.t.feed(self,[4,0,1],'2:0',True,True))
        self.assertEqual(self.t.pending('2:0'),256)
        self.assertFalse(self.album)
        boxes=self.t.pickup('2:0',1)
        self.assertTrue(self.t.feed(self,[4,0,1],'2:0',True,True))
        self.assertEqual(Prints.take(self,'2:0'),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.assertEqual(self.album,{4})
        self.t.deliver(self,boxes,True)
        self.assertEqual(self.t.pending('2:0'),195)

    def test_exact_gross_and_fraction_commit_once(self):
        # Five two-stamp sales at +5% carry 50/100, no rounding arbitrage.
        for _ in range(5):
            self.assertEqual(self.t.quote(self,[0,0]),2)
            self.assertEqual(self.t.quote(self,[0,0]),2)
            self.t.sold(self,[0,0])
        self.assertEqual(self.t.data['fraction'],50)
        self.assertEqual(self.t.quote(self,[1]*5),6)
        self.t.sold(self,[1]*5)
        self.assertEqual(self.t.data['fraction'],0)
        self.t.feed(self,[0,1,2,3]*16,'1:0',True,False)
        self.t.deliver(self,self.t.pickup('1:0',1),True)
        self.assertEqual(self.money,87)  # 20% volume + 6% series + 10% set
        self.assertEqual(self.t.data['fraction'],4)

    def test_split_confirmed_only_and_idempotent(self):
        self.here='till'
        self.t.feed(self,[0]*3+[1]*3,'2:0',True,False)
        self.t.flush('2:0')
        self.t.deliver(self,self.t.pickup('2:0',1),False)
        self.t._adjust(self.here,1)
        self.t._transfer(self)
        _,rows=self.t.menu(self,self.page)
        self.assertEqual(self.money,0)
        rows[0][1]()
        rows[0][1]()
        self.assertEqual(self.money,1)
        self.assertEqual(self.t.data['store']['till'],[3,2,0,0])

    def test_express_timers_and_failure(self):
        self.here='till'
        self.t.feed(self,[0,1,2,3]*8,'2:0',True,True)
        self.t.flush('2:0')
        self.t.deliver(self,self.t.pickup('2:0',1),False)
        self.t._sort_one(self)
        self.t._select.clear()
        self.t.data.update(done=2,urgent=.2)
        self.t.tick(self,.3)
        job=self.t.data['offers'][-1]
        self.assertEqual(job['window'],120)
        self.assertEqual(sum(job['need']),32)
        self.assertEqual(self.t._reward(job),32*CONFIG['express'])
        self.assertIsNone(job['left'])
        self.t.tick(self,118)
        self.t._accept(self,job)
        self.assertEqual(job['left'],720)
        self.assertEqual(self.t._reward(job),32*CONFIG['express'])
        self.t._transfer(self,self.t.data["jobs"][0])
        self.click('orders','Teslim et')
        _,rows=self.t.menu(self,self.page)
        self.t.tick(self,721)
        rows[0][1]()
        self.assertEqual(self.money,0)
        self.assertFalse(self.t.data['jobs'])
        self.assertEqual(self.t.data['store']['till'],[8]*4)

    def test_express_reachable_and_duration_before_accepting(self):
        self.levels['case']=-1
        self.g.till.capacity=1
        self.here='till'
        self.floor=SimpleNamespace(pose=lambda key,kind:(7100.,200.,1.))
        self.factory=SimpleNamespace(powered=lambda n:self.power)
        self.t.data['store']['9:0']=[22,11,14,0]
        self.power=False
        self.assertFalse(self.t._offer(self,True))
        self.power=True
        self.assertTrue(self.t._offer(self,True))
        job=self.t.data['offers'][0]
        self.assertGreater(self.t._deadline(self,job),12*60)
        self.power=False
        self.t._accept(self,job)
        self.assertFalse(self.t.data['jobs'])
        self.assertIsNone(job['left'])

    def test_shared_output_never_overfills_or_overwrites_reservation(self):
        self.t._start(self)
        self.here='till'
        self.t.feed(self,[3],'1:0',True,True)
        self.click('orders','Kabul')
        job=self.t.data['jobs'][0]
        self.t.feed(self,[0]+[3]*62,'0:0',True,True)
        self.here=None
        self.g.eye=(200.,300.,100.)
        self.lanes={'0:0':None}
        self.floor=SimpleNamespace(pose=lambda origin,unit:(200.,300.,75.))
        self.factory=SimpleNamespace(powered=lambda n:True)
        self.t.data['store']['0:0']=[4,2,2,1]
        self.t._transfer(self,self.t.data["jobs"][0])
        box=self.t.pickup('0:0',1)[0]
        self.assertEqual(box['n'],64)
        self.assertEqual(box['sets'][str(job['id'])],[2,0,0,0])
        self.assertEqual(self.t.data['store']['0:0'],[3,2,2,1])

    def test_sealed_selection_without_case_requires_empty_bag(self):
        self.levels['case']=-1
        self.g.till.capacity=1
        self.t.data['store']['desk']=[4,0,0,0]
        self.t._select.update({self.t._station(self):self.t._pool(self.t._station(self)).copy()})
        self.t._transfer(self)
        self.assertFalse(self.t.pickup('desk',1))
        self.assertEqual(self.t.pending('desk'),1)
        self.g.bag[2]=1
        self.click('depot','teslim al')
        self.assertFalse(self.t.data['hand'])
        self.g.bag.clear()
        self.click('depot','teslim al')
        self.assertTrue(self.t.data['hand'])
        self.assertEqual(self.t.data['store']['desk'],[3,0,0,0])

    def test_cancellation_releases_only_reserved_motifs(self):
        self.t._start(self)
        self.here='till'
        self.t.feed(self,[1,2,3],'1:0',True,True)
        self.click('orders','Kabul')
        self.t.feed(self,[0]*8,'1:0',True,True)
        box=self.t.data['out']['1:0'][0]
        self.assertNotEqual(box['sets'],{})
        self.click('orders','Siparişi bırak')
        self.click(self.page,'Onayla')
        self.assertEqual(box['sets'],{})
        self.assertEqual(box['released'],[3,0,0,0])
        self.assertEqual(self.t.pending('1:0'),11)

    def test_inspection_is_local_to_the_powered_room(self):
        self.here=None
        self.g.active=3
        self.g.eye=(200.,300.,100.)
        self.lanes={'3:0':None}
        self.floor=SimpleNamespace(pose=lambda origin,unit:(200.,300.,75.),
                                   route=lambda k:dict(case=True,check=True,sort=True))
        self.factory=SimpleNamespace(powered=lambda n:self.lights)
        self.lights=True
        self.g.bag.update([3,4,2])
        self.t._inspect_bag(self)
        self.here='desk'
        self.lights=False
        self.t.tick(self,4.)
        self.assertEqual(self.t.data['queue'],[3,4,2])
        self.lights=True
        self.t.tick(self,4.)
        self.here=None
        self.assertEqual(Prints.take(self,'3:0'),[4])
        self.assertEqual(Prints.place(self,1),[4])
        self.t.tick(self,1.)
        self.t._sort_one(self)
        self.assertEqual(self.t.data['store']['3:0'],[0,0,1,1])
        self.assertEqual(self.album,{4})
        self.here=None
        self.t._select.update({self.t._station(self):self.t._pool(self.t._station(self)).copy()})
        self.t._transfer(self)
        self.assertEqual(self.t.pending('3:0'),3)

    def test_expiration_in_transit(self):
        self.t._start(self)
        self.here='till'
        self.t.feed(self,[2],'1:0',True,True)
        self.click('orders','Kabul')
        job=self.t.data['jobs'][0]
        job['left']=2
        self.t.feed(self,[0,1,2,3]*6,'1:0',True,True)
        self.t.flush('1:0')
        boxes=self.t.pickup('1:0',4)
        self.t.tick(self,5)
        self.assertFalse(self.t.data['jobs'])
        self.t.deliver(self,boxes,True)
        self.assertEqual(sum(self.t.data['store']['till']),sum(job['need']))
        self.assertEqual(self.t.data['sold'],25-sum(job['need']))


if __name__=='__main__':
    unittest.main()
