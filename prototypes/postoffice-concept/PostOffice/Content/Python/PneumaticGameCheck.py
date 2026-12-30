# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk buy a local socket once without rerouting the whole room?
"""Exercise the same local prompts, menus and cabinet buttons as the campaign."""
import math
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from CampaignStore import ITEMS
from CounterTrade import Trade
from FloorPlan import FloorPlan, origins
from MachineStation import Stations
from Pneumatic import Network
from PneumaticDesk import menu
import PneumaticArt as Art
from SalesCourier import SalesCourier


class SocketCheck(TestCase):
    def setUp(self):
        self.levels={k:v[3] for k,v in ITEMS.items()}
        self.levels.update(central=0,case=0,belt=0)
        self.money=10000
        self.unlocked=14
        self.lanes=list(origins())
        self.g=SimpleNamespace(active=7,sound=Mock())
        self.go=Mock()
        self.message=Mock()
        self.factory=SimpleNamespace(data={'lines':{k:dict(warm=[],paper=0) for k in self.lanes}},
                                     powered=lambda n:True,load=lambda n:0,capacity=lambda n:12)
        self.trade=Trade()
        self.seller=SalesCourier(self)
        self.floor=FloorPlan(self)
        self.pipes=Network(self)
        self.stations=Stations()

    def level(self,k):
        return self.levels[k]

    def value(self,k):
        return ITEMS[k][4][self.level(k)] if self.level(k)>=0 else 0

    def can_move_line(self,k):
        return not self.pipes.busy(k) and not self.trade.pending(k)

    def spend(self,fee):
        if self.money<fee:
            return False
        self.money-=fee
        return True

    def test_local_confirmation_independent_belts_and_reconnect(self):
        self.money=9999
        self.assertIsNone(menu(self,'7:0')[1][0][1])
        self.money=10000
        buy=menu(self,'7:0')[1][0][1]
        self.assertFalse(self.pipes.paid(7))
        self.g.active=1
        buy()
        self.assertEqual(self.money,10000)
        self.g.active=7
        buy()
        self.assertEqual(self.money,0)
        self.assertFalse(self.pipes.connected('7:0'))
        connect=menu(self,'7:1')[1][0][1]
        connect()
        self.assertTrue(self.pipes.connected('7:1'))
        self.assertFalse(self.pipes.connected('7:0'))
        menu(self,'7:1')[1][0][1]()
        self.assertFalse(self.pipes.connected('7:1'))
        self.money=10000
        buy()
        connect()
        self.assertTrue(self.pipes.connected('7:1'))
        self.assertEqual(self.money,10000)

    def test_aim_at_each_physical_terminal(self):
        self.at_desk=lambda:False
        for k in self.lanes:
            frame=self.floor._frames[k]
            self.g.active=frame.n
            x,y,yaw=self.floor.terminal(k)
            r=math.radians(yaw)
            self.g.eye=(x+140*math.cos(r),y+140*math.sin(r),168.)
            d=math.hypot(116,39)
            self.g.look=(-116*math.cos(r)/d,-116*math.sin(r)/d,-39/d)
            self.assertEqual(self.stations.focus(self),(k,'inlet'))

    def test_wall_hub_clearance_and_focus(self):
        self.g.active=0
        self.at_desk=lambda:False
        x,y,yaw=Art.HUB
        half=90*Art.HUB_SCALE[1]
        self.assertGreater(x-half,811)
        self.assertLess(x+half,982.5)
        self.assertTrue(349<=y+45<=351)
        self.g.eye=(x,y-145,157)
        self.g.look=(0.,1.,0.)
        self.assertEqual(self.stations.focus(self),('hub','hub'))

    def test_all_wall_runs_reach_the_same_physical_sockets(self):
        art=SimpleNamespace(_kit=lambda *args:None)
        with patch.object(Art,'_run',wraps=Art._run) as runs:
            Art._header(art,self)
            expected=set()
            for k,frame in self.floor._frames.items():
                p=self.floor.terminal(k)
                expected.add((*p[:2],155))
                Art._branch(art,frame,p)
            reached=set()
            for call in runs.call_args_list:
                path=call.args[1:]
                reached.update((path[0],path[-1]))
                for i,(a,b) in enumerate(zip(path,path[1:])):
                    turns=int(i>0)+int(i<len(path)-2)
                    self.assertGreater(math.dist(a,b),turns*Art.TRIM)
                    self.assertEqual(sum(x!=y for x,y in zip(a,b)),1)
            self.assertFalse(expected-reached)

    def test_adjacent_visible_inlets_use_distinct_label_slots(self):
        self.g.active=0
        self.g.furnished=True
        self.pool=Mock()
        self.pipes.paid=lambda n:True
        self.pipes.connected=lambda k:False
        art=SimpleNamespace(visible=set(range(15)),_kit=lambda *a:None,_box=lambda *a,**kw:None)
        with patch.dict('sys.modules',ShiftRoute=SimpleNamespace(show=Mock())), patch.object(Art,'_sign') as sign:
            Art.Gallery(art,self)
            slots=[call.args[1] for call in sign.call_args_list]
            self.assertEqual(sorted(slots),list(range(33)))
            self.assertEqual([call.args[1] for call in self.pool.call_args_list],list(range(33)))

    def test_switch_from_robot_while_loading(self):
        origin='7:0'
        self.pipes.connect(7)
        self.trade.feed(self,[0]*64,origin,True,False)
        self.seller.data.update(mode='load',origin=origin)
        self.assertFalse(self.floor.set_tube(origin))
        self.pipes.tick(.05)
        self.assertFalse(self.pipes.busy(origin))
        self.seller._depart=Mock()
        self.seller._arrive(self)
        self.seller._depart.assert_called_once_with(self,'home')
        self.assertFalse(self.seller.data['slips'])
        self.assertEqual(self.trade.pending(origin),64)
        self.seller.data.update(mode='home')
        self.pipes.tick(.05)
        self.assertTrue(self.pipes.busy(origin))
        self.assertEqual(len(self.trade.data['transit']),1)
        self.assertIsNone(menu(self,origin)[1][0][1])

