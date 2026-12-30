# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a separated stamp always count toward its original room?
from types import SimpleNamespace as NS
from unittest import TestCase
import json

from CampaignFactory import Factory
from CampaignHands import Hands
from RoomWork import processed
from StampStock import FIRST_WONDER


class WorkCheck(TestCase):
    def setUp(self):
        self.left={0:20,1:20,2:20}
        self.lanes={f'{i}:0':NS(r=dict(n=i,count=20),manual=0,remain=lambda i=i:self.left[i])
                    for i in self.left}
        self.one=self.lanes['1:0']
        self.g=NS(runs={i:[self.lanes[f'{i}:0']] for i in (1,2)},lobby=self.lanes['0:0'],
                  order=None,peeled=False,active=2,press=NS(phase='carry',reset=lambda:None),
                  eye=(0,0,160),night=NS(events=NS(active=0)),hand_visible=lambda visible:None)
        self.floor=NS(pose=lambda k,node:(0,0,0))
        self.hands=Hands(self)
        self.factory=Factory(self)
        self.message=lambda msg:None
        self.value=lambda key:2 if key=='hand' else 1
        self.level=lambda key:0
        self.accept=True
        self.trade=NS(feed=lambda *args,**kwargs:self.accept,flush=lambda k:None)

    def test_manual_pending_cancel_and_desk(self):
        self.left[1]-=3
        self.g.order=(self.one,0)
        self.hands.extra=[[1,0,0,0,0],[1,0,0,0,0]]
        self.assertEqual(processed(self,1),0)
        self.g.press.phase='tray'
        self.hands.after(self,0.)
        self.assertEqual(processed(self,1),0)
        self.g.peeled=True
        self.assertEqual(processed(self,1),1)
        self.g.order=None
        self.hands.desk.clear()
        self.left[1]+=2
        self.assertEqual(processed(self,1),1)

    def test_mixed_manual_robot_and_belt(self):
        f=self.factory
        b=f.data['lines']['2:0']
        self.left[1]-=1
        self.left[2]-=2
        self.g.order=(self.one,0)
        self.g.stamp=FIRST_WONDER
        self.hands.extra=[[2,0,0,0,0]]
        f.unload(self)
        cart=dict(xy=[0,0],mode='drop',wait=0.,power=5000,path=[],load=[1])
        b['cart']=[cart]
        self.assertEqual((processed(self,1),processed(self,2)),(0,0))
        f._cart('2:0',2,b,cart,0,self.lanes['2:0'],1.,(0,0),(0,0),True)
        f._heat('2:0',b,1.,True,3)
        self.assertEqual(b['ready'],[FIRST_WONDER,0,1])
        self.accept=False
        f._peel('2:0',b,self.one,1.,False,True,False,False,1)
        self.assertEqual((processed(self,1),processed(self,2)),(0,0))
        self.accept=True
        f._peel('2:0',b,self.one,1.,False,True,False,False,1)
        self.assertEqual((processed(self,1),processed(self,2)),(1,0))
        f._peel('2:0',b,self.one,1.,False,True,False,False,2)
        self.assertEqual((processed(self,1),processed(self,2)),(1,2))

    def test_recover_warm_tray_then_transfer_to_other_room(self):
        f=self.factory
        self.g.active=1
        self.left[1]-=2
        f.data['lines']['1:0']['warm']=[0,1]
        self.assertTrue(f.take('1:0','warm'))
        self.assertEqual(processed(self,1),0)
        self.assertTrue(f.put_back())
        self.assertEqual(processed(self,1),0)
        self.assertTrue(f.take('1:0','warm'))
        self.g.active=2
        self.assertTrue(f.give('2:0'))
        f.data=json.loads(json.dumps(f.data))
        f.migrate()
        self.assertEqual(processed(self,1),0)
        b=f.data['lines']['2:0']
        f._peel('2:0',b,self.one,1.,False,True,False,False,1)
        self.assertEqual((processed(self,1),processed(self,2)),(1,0))

    def test_legacy_stock_multiple_lanes_and_unfinished_loads(self):
        self.left[1]=5
        self.g.runs[1].append(NS(remain=lambda:4))
        self.factory.data['lines']['1:0'].update(hopper=[2],ready=[1],warm=[3],cart=[dict(load=[0])])
        self.assertEqual(processed(self,1),7)
        self.assertEqual(processed(self,0),0)

