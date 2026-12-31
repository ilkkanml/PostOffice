# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk follow the visible mouths without losing a real letter?
"""Engine-free campaign tests for pickup, deposits and target ownership."""
from collections import Counter
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock
import copy
import math
import FloorPlan as Plan
from CampaignFactory import Factory, HOPPER
from CampaignStore import ITEMS
from CounterTrade import Trade
from PlantAccess import installed
from PortFocus import ports, focus
from PortActions import action


K='7:0'
PEER='7:1'


class PortChecks(TestCase):
    def setUp(self):
        self.g=NS(active=7,eye=(0,0,168),look=(1,0,0),order=None,bag=Counter(),
                  till=NS(capacity=5),stock=NS(unchecked=set()),furnished=True,
                  night=NS(events=NS(active=0)))
        self.lanes={k:NS(staged=False) for k in Plan.origins()}
        self.levels={k:0 for k in ITEMS}
        self.levels.update(sorter=3,belt=-1,basket=-1)
        self.unplaced={}
        self.panels=[3]*15
        self.message=Mock()
        self.go=Mock()
        self.ports=NS(sort=Mock(),panel=Mock())
        self.hands=NS(count=lambda c:int(bool(self.g.order)),unload=lambda c:[2],extra=[])
        self.pipes=NS(connected=lambda k:False,paid=lambda n:False,power=lambda n:0)
        self.factory=Factory(self)
        self.trade=Trade()
        self.floor=Plan.FloorPlan(self)
        self.d=self.trade.data
        self.b=self.factory.data['lines'][K]

    def level(self,key):
        return self.levels[key]

    def value(self,key):
        return ITEMS[key][4][self.levels[key]] if self.levels[key]>=0 else 0

    def installed(self,k,key):
        return installed(self,k,key)

    def target(self,unit,kind,item=None,k=K):
        return next(p for p in ports(self) if p.origin==k and p.unit==unit and p.kind==kind
                    and (item is None or p.item==item))

    def aim(self,p,dist=90):
        dx,dy=Plan.rotate(dist,0,p.yaw)
        self.g.eye=(p.xyz[0]+dx,p.xyz[1]+dy,168)
        length=math.dist(p.xyz,self.g.eye)
        self.g.look=tuple((a-b)/length for a,b in zip(p.xyz,self.g.eye))

    def press(self,unit,kind,item=None,k=K):
        p=self.target(unit,kind,item,k)
        self.aim(p,50)
        return action(self,p,True)

    def test_only_here_and_installed(self):
        self.unplaced={'heater':[K]}
        targets=list(ports(self))
        self.assertEqual({p.origin for p in targets},{K,PEER})
        self.assertFalse(any(p.unit=='heater' and p.origin==K for p in targets))
        self.assertTrue(any(p.unit=='heater' and p.origin==PEER for p in targets))
        self.lanes[PEER].staged=True
        self.assertFalse(any(p.origin==PEER for p in ports(self)))

    def test_rotated_ports_and_mirrored_lanes(self):
        for k in (K,PEER,'0:0','14:0','14:1'):
            self.g.active=int(k.split(':')[0])
            plan=self.floor.data[k]=Plan.defaults(k)
            plan['units']['heater']=[880 if k=='0:0' else 500,330,45]
            self.floor._dirty()
            p=self.target('heater','input','mail',k)
            frame=self.floor._frames[k]
            expected=frame.world(*Plan.point(plan['units']['heater'],-29,0),Plan.Z)
            self.assertLess(math.dist(expected,p.xyz),.01)
            self.aim(p)
            self.assertEqual(focus(self),p)
            self.aim(p,250)
            self.assertIsNone(focus(self))

    def test_front_cabinet_blocks_the_target(self):
        self.g.active=0
        plan=self.floor.data['0:0']=Plan.defaults('0:0')
        plan['units']['heater']=[860,330,0]
        plan['units']['mill']=[770,330,0]
        p=self.target('heater','input','mail','0:0')
        self.aim(p,147)
        self.assertNotEqual(focus(self),p)
        self.unplaced['mill']=['0:0']
        self.assertEqual(focus(self),p)

    def test_distinct_mouths_and_button(self):
        self.unplaced={u:[K,PEER] for u in Plan.UNITS if u!='heater'}
        for kind in ('input','output','button','panel','socket'):
            p=self.target('heater',kind)
            self.aim(p)
            self.assertEqual(focus(self),p)
        self.assertFalse(self.b['on'])
        self.press('heater','input')
        self.assertFalse(self.b['on'])
        self.press('heater','button')
        self.assertTrue(self.b['on'])

    def test_hover_has_no_side_effect(self):
        a=copy.deepcopy((self.factory.data,self.trade.data))
        for p in ports(self):
            if p.kind in ('button','input','output'):
                self.assertTrue(action(self,p,False))
        self.assertEqual(a,(self.factory.data,self.trade.data))
        self.ports.sort.assert_not_called()

    def test_manual_chain_and_source_return(self):
        self.levels['tray']=-1  # Fresh clerk carrying one letter without a tray.
        self.b['warm']=[0,1]
        self.press('heater','output','warm')
        self.assertEqual(self.factory.carry(),('warm',1))
        self.press('mill','input')
        self.assertFalse(self.b['waste'])
        self.assertFalse(self.factory.put_back())  # the pickup is across the room
        self.aim(self.target('heater','output','warm'),50)
        self.assertTrue(self.factory.put_back())
        self.assertEqual(self.b['warm'],[0,1])
        self.press('heater','output','warm')
        self.press('separator','input')
        self.assertEqual(self.b['ready'],[0])
        self.b['paper']=1
        self.press('separator','output','paper')
        self.press('mill','input')
        self.assertEqual((self.b['waste'],self.b['paper']),(1,0))
        self.assertEqual(self.factory.carry(),('',0))

    def test_first_tray_returns_both_letters_in_order(self):
        self.b['warm']=[0,1,2]
        self.press('heater','output','warm')
        self.assertEqual(self.factory.carry(),('warm',2))
        self.assertEqual(self.b['warm'],[2])
        self.assertTrue(self.factory.put_back())
        self.assertEqual(self.b['warm'],[0,1,2])
        self.press('heater','output','warm')
        self.press('separator','input')
        self.assertEqual(self.b['ready'],[0,1])

    def test_blocked_input_retains_load(self):
        self.b['paper']=1
        self.press('separator','output','paper')
        self.b['waste']=HOPPER[0]
        self.press('mill','input')
        self.assertEqual(self.factory.carry(),('paper',1))
        self.assertEqual(self.b['waste'],HOPPER[0])

    def test_heater_specific_line(self):
        self.g.order=(NS(r={'n':7}),)
        self.floor.data[PEER]=Plan.defaults(PEER)
        fr=self.floor._frames[PEER]
        other=fr.local(self.floor.pose(K,'heater'))
        self.floor.data[PEER]['units']['heater']=[*other,0]
        self.press('heater','input',k=PEER)
        self.assertFalse(self.b['hopper'])
        self.assertEqual(self.factory.data['lines'][PEER]['hopper'],[2])

    def test_paper_and_postage_are_independent(self):
        self.b['paper']=1
        self.assertTrue(self.trade.feed(self,[0,1],K,False,False,loose=True))
        self.press('checker','output')
        self.assertFalse(self.g.bag)
        self.press('separator','output','stamp')
        self.assertEqual(self.g.bag,Counter([0,1]))
        self.assertEqual(self.b['paper'],1)
        self.press('checker','input')
        self.assertEqual(self.d['queue'],[0,1])
        self.assertFalse(self.g.bag)

    def test_loaded_belt_cannot_take_items_in_transit(self):
        self.levels['belt']=0
        self.assertTrue(self.floor.route(K)['heat'])
        self.press('heater','output')
        self.assertEqual(self.factory.carry(),('',0))
        self.b['warm']=[2]
        ground=next(p for p in ports(self) if p.origin==K and p.item=='warm' and p.xyz[2]<30)
        self.aim(ground,65)
        self.assertEqual(action(self,ground,True).split()[0],'E')
        self.assertEqual(self.factory.carry(),('warm',1))
        self.assertFalse(self.b['warm'])
        self.assertFalse(any(p.item=='warm' and p.xyz[2]<30 for p in ports(self)))

    def test_only_seal_a_partial_tube_case(self):
        self.pipes.connected=lambda k:True
        self.assertTrue(self.trade.feed(self,[0],K,False,False))
        case=self.d['out'][K][0]
        self.assertFalse(case['sealed'])
        self.press('case','output')
        self.assertTrue(case['sealed'])
        self.assertFalse(self.d['hand'])
        self.assertEqual(self.trade.pending(K),1)

    def test_queue_and_checked_drawer(self):
        self.trade.feed(self,[1,1],K,True,False,loose=True)
        self.press('checker','output')
        self.assertEqual(self.d['hand'][0]['n'],2)
        self.press('sorter','input')
        self.assertFalse(self.d['hand'])
        self.assertEqual(self.trade._pool(K)[1],2)
        self.press('sorter','output')
        self.ports.sort.assert_called_once_with(K)
        self.ports.sort.reset_mock()
        self.levels['sorter']=1
        self.press('checker','output')
        self.ports.sort.assert_called_once_with(K)

    def test_blackout_takes_no_stock(self):
        self.factory.data['fuses']=[7]
        self.g.bag.update([0,1])
        self.press('case','input')
        self.press('checker','input')
        self.assertEqual(self.g.bag,Counter([0,1]))
        self.assertFalse(self.d['queue'])
        self.assertFalse(self.trade.pending(K))

    def test_both_lobby_service_points_clear_the_fixed_inlet(self):
        self.g.active=0
        for unit,kind in (('case','socket'),('sorter','panel'),('separator','panel')):
            p=self.target(unit,kind,k='0:0')
            self.aim(p)
            self.assertEqual(focus(self),p)

    def test_case_cannot_be_taken_twice(self):
        self.g.bag.update([1,2])
        self.press('case','input')
        self.assertEqual(self.trade.pending(K),2)
        self.press('case','output')
        self.press('case','output')
        self.assertEqual(len(self.d['hand']),1)
        self.assertEqual(self.trade.pending(K),0)
        self.press('case','input')
        self.assertFalse(self.d['hand'])
        self.assertEqual(self.trade.pending(K),2)
        self.pipes.connected=lambda k:True
        self.press('case','output')
        self.assertFalse(self.d['hand'])
        self.assertEqual(self.trade.pending(K),2)
