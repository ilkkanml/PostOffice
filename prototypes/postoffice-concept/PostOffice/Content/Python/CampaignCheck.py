# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the notebook charge only the listed upgrade price?
from unittest import TestCase
from types import SimpleNamespace as NS
from CampaignStore import CONFIG,ITEMS,CHAPTERS,can_afford
from CampaignFactory import Factory,battery
from ShiftLayout import SCHEDULE
from StampStock import Stock
from CounterTrade import CONFIG as DEALS

class SavedPosition(TestCase):
    def test_legacy_camera_is_rotated_into_saved_heading(self):
        from CampaignStore import _pawn_pose
        from unittest.mock import patch
        pawn=NS(get_actor_location=lambda:NS(x=71,y=40),
                get_actor_rotation=lambda:NS(yaw=30),
                get_component_by_class=lambda cls:NS(get_world_location=lambda:NS(x=61,y=43)))
        state={'coord':[250,390,-16,120]}
        with patch.dict('sys.modules',unreal=NS(CameraComponent=object)):
            x,y,pitch,yaw=_pawn_pose(state,pawn)
        self.assertAlmostEqual(x,253)
        self.assertAlmostEqual(y,400)
        self.assertEqual((pitch,yaw),(-16,120))

    def test_saved_pawn_is_restored_without_a_second_offset(self):
        from CampaignStore import _pawn_pose
        state={'coord':[250,390,-16,120],'pawn_xy':[253,400]}
        self.assertEqual(tuple(_pawn_pose(state,None)),(253,400,-16,120))


class Balance(TestCase):
    def test_eight_stage_budget(self):
        """Sample sales volumes use live tier prices without a time requirement."""
        from EconomyPlan import PLAN, STAGES, ROUTE, budget
        self.assertFalse(any('minutes' in s or 'soldPerMinute' in s for s in STAGES))
        self.assertEqual([s['lines'] for s in STAGES],[1,2,3,3,3,3,4,4])
        self.assertEqual([s['sampleSold'] for s in STAGES[1:]],[1760,8400,34000,48000,74250,118800,24000])
        self.assertEqual([s['combo'] for s in STAGES[1:]],[36]+[38]*6)
        rows=list(budget())
        self.assertEqual(PLAN['opening']['sold'],152)
        self.assertEqual([a for a,b,c,d in rows],[179,2393,12012,48620,71040,109890,181764,36720])
        self.assertEqual([b for a,b,c,d in rows],[116,651,4913,18953,77540,86240,145340,2670])
        self.assertEqual(rows[-1][2:],(126195,60))
        self.assertTrue(all(c>0 for a,b,c,d in rows))
        self.assertEqual(sum(p for k,n,t,p in ROUTE[0][5:-1]),66)
        self.assertEqual([n for stage in ROUTE for k,n,t,p in stage if k=='tube'],[7,9,10,11,12,13])
        self.assertEqual([t for stage in ROUTE for k,n,t,p in stage if k=='central'],[0,1,2])

    def test_progression(self):
        self.assertNotIn('key',CONFIG)
        for name,*_,prices,note in ITEMS.values():
            self.assertEqual(prices,sorted(set(prices)),name)
        # Even an uninspected first full cassette must pay for the sales cart.
        self.assertLessEqual(ITEMS['seller'][5][0],ITEMS['case'][4][0])
        # Adversarial bound: no premiums, 31 protected letters in each room,
        # every panel fully paid and no contribution from lobby or starting desk.
        from Pneumatic import CONFIG as network
        from ShiftLobbyPlan import CELLS
        core=sum(sum(x[5]) for k,x in ITEMS.items() if k!='central')
        core+=len(SCHEDULE)*sum(ITEMS['panel'][5])
        pre_final=sum(x[0]-31 for x in SCHEDULE[:-1])
        self.assertLess(core,pre_final)
        upgrades=ITEMS['central'][5]
        connections=network['fee']*(len(SCHEDULE)-1)
        self.assertLess(core+sum(upgrades[:-1])+connections,pre_final)
        # The fourth stage is optional. Count only physical stock available
        # before the last key, with no premiums and no mail from the last room.
        lobby=sum(x[2] for x in CELLS)
        self.assertLess(core+sum(upgrades)+connections,pre_final+lobby)
        total=core+sum(upgrades)+network['fee']*len(SCHEDULE)
        self.assertLess(total,sum(x[0]-31 for x in SCHEDULE)+lobby)

    def test_local_buy_tracks_the_actual_board_and_trial_price(self):
        from CampaignEconomy import Trial
        c=Trial('normal',prices={'cost':{'panel':[111,222,333]}})
        c.money=900
        c.unlocked=4
        c._buy_action(('panel',3,1,720))
        self.assertEqual((c.g.active,c.level('panel'),c.money),(3,1,789))
        c._buy_action(('panel',3,1,720))
        self.assertEqual(c.money,789)
        c._buy_action(('panel',3,2,1950))
        c._walk(4)
        self.assertEqual((c.level('panel'),c.panels[3],c.money),(0,2,567))

    def test_sorter_purchase_alone_cannot_start_the_telex(self):
        from CampaignEconomy import Trial
        c=Trial('normal',orders=True)
        c.money=sum(ITEMS['sorter'][5])
        for tier,price in enumerate(ITEMS['sorter'][5]):
            c._buy_action(('sorter',None,tier,price))
        c.advance(1200)
        self.assertFalse(c.trade.data['started'])
        self.assertEqual(c.trade.data['seq'],0)
        self.assertFalse(c.trade.data['offers'] or c.trade.data['jobs'])

    def test_first_order_needs_a_real_checked_delivery(self):
        from CampaignEconomy import Trial,ROUTE
        from unittest.mock import patch
        c=Trial('normal',orders=True)
        c._opening()
        for action in ROUTE[1]:
            c._buy_action(action)
        t=c.trade
        d=t.data
        sort=t._sort_one
        def manual(clerk):
            self.assertTrue(clerk.at_till())
            self.assertFalse(d['started'] or d['hand'])
            self.assertGreater(sum(t._pool('till')),0)
            before=(c.reconcile(),c.money,d['sold'])
            sort(clerk)
            self.assertEqual((c.reconcile(),c.money,d['sold']),before)
            self.assertEqual(sum(t._selection('till')),1)
        with patch.object(t,'_sort_one',side_effect=manual) as first:
            c._first_sort()
            c._first_sort()
            first.assert_called_once_with(c)
        self.assertEqual((d['seq'],len(d['jobs'])),(1,1))
        self.assertGreater(c.reconcile(),0)
        self.assertEqual(t.receipt(c)['n'],0)
        self.assertGreater(c.local_metres,0)

    def test_pending_print_trip_visits_each_machine_and_returns(self):
        from CampaignEconomy import Trial
        from PrintLedger import inspect,held,pending,place
        from StampStock import ORDINARY
        from unittest.mock import patch
        import PrintLedger
        import PortFocus
        c=Trial('normal')
        c.unlocked=3
        for k in ('heater','separator','mill','checker','case','belt'):
            c.levels[k]=0
        c._walk(3)
        start=c.g.eye
        first,second=ORDINARY,ORDINARY+25
        inspect(c,'1:0',first,'case')
        self.assertEqual(pending(c),1)
        take=PrintLedger.take
        stops=[]
        def local_take(clerk,k):
            p=PortFocus.focus(clerk)
            self.assertEqual((p.origin,p.unit,p.kind),(k,'checker','panel'))
            self.assertTrue(c.factory._near(k,'checker'))
            stops.append(k)
            if k=='1:0':
                inspect(c,'2:0',second,'case')
            return take(clerk,k)
        with patch.object(PrintLedger,'take',side_effect=local_take):
            c.advance(1.)
        self.assertEqual(stops,['1:0','2:0'])
        self.assertEqual((c.g.active,c.g.eye),(3,start))
        self.assertGreater(c.local_metres,0)
        self.assertEqual((c.money,c.trade.data['sold'],pending(c)),(0,0,0))
        self.assertEqual(held(c),[first,second])
        self.assertEqual(place(c,1),[first])
        self.assertEqual([c.trade.pending(k) for k in stops],[1,1])

    def test_optional_print_buy_needs_one_mounted_series_and_real_payment(self):
        from CampaignEconomy import Trial
        from PrintLedger import inspect,take,place,held,alarm,drawer
        from StampStock import ORDINARY
        c=Trial('normal')
        c.money=540
        c.levels['case']=0
        for stamp in range(ORDINARY,ORDINARY+5):
            inspect(c,'1:0',stamp,'case')
            take(c,'1:0')
        self.assertEqual(len(held(c)),5)
        with self.assertRaisesRegex(RuntimeError,'completed frame'):
            c.buy('autoPrint')
        self.assertEqual((c.money,c.spent),(540,0))
        place(c,1)
        next_stamp=ORDINARY+5
        inspect(c,'1:0',next_stamp,'case')
        self.assertEqual(alarm(c,'1:0'),next_stamp)
        c.buy('autoPrint')
        self.assertEqual((c.money,c.spent),(0,540))
        self.assertIsNone(alarm(c,'1:0'))
        self.assertEqual(drawer(c,'1:0'),[next_stamp])
        self.assertEqual(c.trade.pending('1:0'),6)

    def test_campaign_pacing(self):
        """A regression signal for ordinary automated play, not a wall-clock playtest."""
        from CampaignEconomy import Trial
        for profile in ('normal','three','four'):
            with self.subTest(profile=profile):
                result=Trial(profile).run()
                self.assertEqual(len(result['doors']),13)
                self.assertEqual(result['doors'],sorted(set(result['doors'])))
                self.assertLess(result['tiers'][0],result['robot'])
                self.assertEqual(result['spend'],336423)
                self.assertGreater(result['manual_prints'],0)
                self.assertGreater(result['print_trip_seconds'],0)
                self.assertEqual(result['pipes'],[0,7,9,10,11,12,13])
                self.assertEqual(result['orders'],0)
                self.assertEqual(len(result['stages']),8)
                rows=result['measured']
                self.assertEqual(len(rows),8)
                self.assertEqual(sum(r['income'] for r in rows),result['cash']+result['spend'])
                self.assertEqual(sum(r['sold'] for r in rows),result['sold'])
                self.assertEqual(sum(r['cost'] for r in rows),result['spend'])
                self.assertEqual([r['cost'] for r in rows],[116,651,4913,18953,77540,86240,145340,2670])
                self.assertGreater(result['first_delivery']['minute'],result['robot'])
                self.assertGreater(result['first_delivery']['income'],0)
                self.assertEqual(result['inlets'],result['pipes'])
                self.assertGreater(result['last_ten_sold'],0)
                self.assertTrue(all(r['sold']>0 and r['minutes']>0 for r in rows))
                self.assertTrue(all(s[2]>=0 for s in result['stages']))
                self.assertLessEqual(result['cash']+result['spend'],result['sold']*1.53)
                # Route length now follows the last unique stamp, not a timed quota.
                self.assertEqual(result['mounted'],375)
                self.assertGreater(result['finish'],result['doors'][-1])

    def test_switch_off_keeps_paid_and_pending_stock_separate(self):
        from CampaignEconomy import Trial
        c=Trial('normal')
        c._opening()
        c.advance(30)
        row=c.active[0]
        self.assertTrue(c.factory.line_busy(row[0]))
        c.reconcile()
        before=c.time
        c._stop(row)
        self.assertGreater(c.time,before)
        self.assertFalse(row[2]['on'])
        self.assertFalse(c.factory.line_busy(row[0]))
        pending=c.reconcile()
        sold=c.trade.data['sold']
        self.assertGreater(pending,0)
        c.advance(180)
        self.assertEqual(c.reconcile(),0)
        self.assertEqual(c.trade.data['sold']-sold,pending)

    def test_steps_and_costs(self):
        allitems=list(ITEMS.values())
        self.assertEqual(CHAPTERS,(0,6,10,len(ITEMS)))
        self.assertEqual([sum(len(item[5]) for item in a) for a in [allitems[:6],allitems[6:10]]],[19,14])
        self.assertEqual(sum(len(v[4])-1 for v in allitems[10:22]),32)
        self.assertEqual(ITEMS['mastery'][4:6],[[0,5,10,15],[15,360,900]])
        self.assertEqual(len(ITEMS['sorter'][4])-1,4)
        for k,name,unit,start,values,costs,note in allitems:
            self.assertEqual(len(costs),len(values)-1-start,k)
            self.assertTrue(all(p>0 for p in costs))
            self.assertEqual(sorted(values),values)
        self.assertEqual(ITEMS['bag'][5][0],1)
        self.assertEqual(ITEMS['case'][4],DEALS['case'])
        self.assertEqual(ITEMS['sorter'][4],DEALS['buffer'])
        self.assertEqual(ITEMS['checker'][4],DEALS['speed'])

    def test_each_upgrade_accepts_exact_balance_without_a_key_reserve(self):
        for k,row in ITEMS.items():
            for price in row[5]:
                with self.subTest(item=k,price=price):
                    self.assertFalse(can_afford(price-1,price))
                    self.assertTrue(can_afford(price,price))
                    self.assertTrue(can_afford(price+1,price))
        self.assertFalse(can_afford(5,-1))

    def test_blackout_and_charge(self):
        c=NS(lanes={'7:0':None,'7:1':None},panels=[0]*15,
             g=NS(night=NS(events=NS(active=7))),
             level=lambda k:len(ITEMS[k][4])-1,value=lambda k:ITEMS[k][4][-1])
        f=Factory(c)
        self.assertFalse(f.charge(7,'sales',4))
        c.g.night.events.active=0
        self.assertFalse(f.charge(7,'sales',2))
        self.assertTrue(f.charge(7,'sales',1))
        self.assertGreater(f.load(7,'7:0'),f.capacity(7))
        c.panels[7]=2
        self.assertLessEqual(f.load(7,'7:0'),f.capacity(7))
        f.data['lines']['7:0']['on']=True
        self.assertGreater(f.load(7,'7:1'),f.capacity(7))
        c.panels[7]=3
        self.assertLessEqual(f.load(7,'7:1')+4,f.capacity(7))
        self.assertGreater(battery(0),3343)
        self.assertGreater(battery(7),1215)

