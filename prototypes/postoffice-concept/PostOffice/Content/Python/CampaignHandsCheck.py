# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are all reserved letters accounted for through the split hand / tray cycle?
"""Logic checks using Studio's real stamps, press and envelope stock."""
from types import SimpleNamespace as S
import json
import unittest
from unittest.mock import patch

from ShiftPress import Cycle, TRAY
from EnvelopeMix import Mix
from StampStock import Stock
from CampaignHands import Hands
import MailTray as Tray
from CampaignStore import ITEMS


class Lane:
    def __init__(self):
        self.r={'n':1}
        self.side=0
        self.data=S(piles=[[0,0,45],[0,0,7]])
        self.manual=0

    def restock(self,i,force=False):
        self.mix.sync(1,0,i,self.data.piles[i][2])


class HandsTests(unittest.TestCase):
    def setUp(self):
        self.g=self
        self.order=None
        self.lane=Lane()
        self.runs={1:[self.lane]}
        self.sale=S(busy=False,_near=lambda g:False)
        self.near_desk=False
        self.guide=S(done=True)
        self.stock=Stock(seed=188)
        self.mix=self.lane.mix=Mix(662)
        self.till=S(full=False)
        self.press=Cycle()
        self.values={'grab':5,'tray':3,'hand':10}
        self.furnished=True
        self.peeled=False
        self.active=1
        self.eye=(0.,0.,0.)
        self.target=(self.lane,0)
        self.h=Hands(self)

    def at_desk(self):
        return self.near_desk

    def near(self,*args):
        return self.near_desk

    def value(self,key):
        return self.values[key]

    def sound(self,*args):
        pass

    def hand_visible(self,visible):
        pass

    def message(self,text):
        self.notice=text

    def take(self,target):
        if self.order or self.till.full:
            return
        self.order=target
        lane,i=target
        pos=lane.data.piles[i]
        key=(1,0,i,pos[2])
        self.face=self.mix.take(*key)
        self.stamp=self.stock.take(*key)
        pos[2]-=1
        lane.restock(i)
        self.press.take()

    def find(self):
        return self.target if self.target[0] is None or self.lane.data.piles[self.target[1]][2] else None

    def press_e(self):
        out=self.h.before(self,.03,{'E'},{'E'})
        self.press.step(.29,False,False,False,False)
        return out

    def test_original_cycle(self):
        self.values.update(grab=1,hand=1,tray=0)
        self.assertIsNone(self.press_e())
        self.guide.done=False
        self.values.update(grab=5,hand=5)
        self.assertIsNone(self.press_e())
        self.guide.done=True
        self.target=(None,4)
        self.assertIsNone(self.h.before(self,.03,{'E'},{'E'}))

    def test_each_tray_adds_a_bundle_without_changing_grab(self):
        self.assertEqual(ITEMS['tray'][4:6],[[2,3,4],[4,24,80]])
        for hand in ITEMS['hand'][4]:
            for bundles in (0,*ITEMS['tray'][4]):
                self.values.update(hand=hand,tray=bundles)
                self.assertEqual(self.h._capacity(self),hand*max(1,bundles))
        self.values.update(hand=1,grab=1,tray=2)
        self.press_e()
        self.assertEqual(self.h.count(self),1)
        self.press_e()
        self.press_e()
        self.assertEqual(self.h.count(self),2)

    def test_desk_and_carried_stacks_share_no_actors(self):
        desk={Tray.DESK_TOP,30,33}|{i for i,_,_ in Tray.packets(38)}
        hand={65,*Tray.DIVIDERS}|{35+i for i,_,_ in Tray.packets(39)}
        self.assertEqual(len(desk|hand),15)
        self.assertTrue(all(i<34 for i in desk))
        self.assertTrue(all(34<i<70 or 582<=i<600 for i in hand))

    def test_full_and_factory(self):
        self.values.update(tray=4)
        for _ in range(9):
            self.press_e()
        self.assertEqual(self.h.count(self),40)
        self.assertEqual(self.lane.data.piles[0][2],5)
        sent=self.h.unload(self)
        self.assertEqual(len(sent),40)
        self.assertEqual(self.lane.manual,40)
        self.assertEqual(self.h.unload(self),[])
        self.assertIsNone(self.order)
        self.assertEqual(self.press.phase,'idle')

    def test_shallow_and_cancellation(self):
        self.target=(self.lane,1)
        self.stock._marks[(1,0,1)]={7:4,4:124,2:2}
        original=[self.stock.peek(1,0,1,d) for d in range(7,0,-1)]
        self.press_e()
        self.press_e()
        self.assertEqual(self.h.count(self),7)
        result=self.h.before(self,.02,{'RightMouseButton'},{'RightMouseButton'})
        self.assertIsNone(result)
        self.assertEqual(self.lane.data.piles[1][2],6)
        restored=[self.stamp]+[self.stock.peek(1,0,1,d) for d in range(6,0,-1)]
        self.assertEqual(original,restored)

    def test_park_and_reload(self):
        self.values.update(tray=0,hand=8)
        self.press_e()
        self.press_e()
        self.assertEqual(self.h.count(self),8)
        self.near_desk=True
        self.assertIsNone(self.h.before(self,.02,{'E'},{'E'}))
        self.press.step(.02,True,True,False,True)
        self.assertEqual(self.press.phase,'place')
        self.h.after(self,.02)
        self.assertEqual(len(self.h.desk),7)
        saved=json.loads(json.dumps(self.h.desk))
        self.order=None
        self.press.reset()
        self.h=Hands(self)
        self.first=tuple(saved[0][3:])
        self.h.desk=saved
        self.till.full=True
        self.press_e()
        self.assertIsNone(self.order)
        self.assertEqual(len(self.h.desk),7)
        self.till.full=False
        self.press_e()
        self.assertEqual(self.press.phase,'tray')
        self.assertEqual((self.face,self.stamp),self.first)
        self.assertEqual(len(self.h.desk),6)
        self.assertEqual(self.lane.data.piles[0][2],37)

    def test_batch_replacement_over_courier_draw(self):
        key=(1,0,0)
        changed=[(self.mix.face(*key,n)+1)%3 for n in range(1,11)]
        for i,face in enumerate(changed):
            self.mix.restore(*key,i+1,face)
        self.mix.sync(*key,6)
        encoded=json.dumps([[list(k),v] for k,v in self.mix._returned.items()])
        self.mix._returned={tuple(k):tuple(v) for k,v in json.loads(encoded)}
        self.assertEqual([self.mix.take(*key,n) for n in range(6,0,-1)],changed[:6][::-1])
        self.assertFalse(self.mix._returned)

    def test_mixed_piles(self):
        self.values.update(hand=3,tray=2)
        self.press_e()
        self.target=(self.lane,1)
        self.press_e()
        self.assertEqual(self.h.count(self),6)
        self.assertEqual([row[2] for row in self.lane.data.piles],[40,6])
        self.h.before(self,.02,{'RightMouseButton'},{'RightMouseButton'})
        self.assertEqual([row[2] for row in self.lane.data.piles],[44,7])

    def test_physical_drawer_and_case_visibility(self):
        self.trade=S(data={'store':{'desk':[3,0,0,1]},'hand':[]})
        self.level=lambda k:0
        self.hud=S(materials={k:k for k in ('brass','iron','walnut','teal','ebony','chalk')})
        self.day_paused=self.flying=self.page=False
        self.pitch=self.yaw=0.
        icons={}
        self.prints=S(stack=lambda actor,idx:icons.update({actor.i:idx}))
        actors={i:S(i=i,set_actor_scale3d=lambda v:None,visible=False,
                    static_mesh_component=S(set_static_mesh=lambda asset:None,set_material=lambda *args:None)) for i in range(600)}
        self.pool=lambda group,i:actors[i]
        routes=S(put=lambda a,xyz,*args:setattr(a,'xyz',xyz),
                 show=lambda a,state:setattr(a,'visible',state))
        modules={'unreal':S(Vector=lambda *v:v),'ShiftRoute':routes,
                 'ShiftPlay':S(point=lambda p,a,b,x,y,z:(p[0]+x,p[1]+y,p[2]+z))}
        with patch.dict('sys.modules',modules),patch('PostalCassette.fit') as fit,patch('MailTray.mesh'):
            self.h.after(self,.03)
            self.assertEqual(icons,{218:0,222:1,226:2,230:3})
            self.assertLess(actors[216].xyz[1],actors[220].xyz[1])
            self.assertFalse(actors[232].visible)
            self.trade.data['hand']=[{'id':1,'n':12}]
            self.h.after(self,.03)
            self.assertEqual({i for i,a in actors.items() if a.visible},set(range(214,233)))
            self.eye=(130.,31.,165.)
            self.h.after(self,.03)
            self.assertEqual(actors[232].xyz,(171.,50.,152.))
            fit.assert_called_once_with(actors[232])
            self.page='depot'
            self.h.after(self,.03)
            self.assertFalse(actors[232].visible)
            self.assertTrue(actors[214].visible)
            self.page=None
            self.trade.data['hand']=[]
            self.level=lambda k:-1
            self.h.after(self,.03)
            self.assertFalse(any(a.visible for a in actors.values()))
            self.values.update(tray=4)
            self.paper_pose=lambda:(self.eye,0.,0.)
            self.stack_prints=self.hand_prints=['a','b','c']
            self.h.desk=[[1,0,0,0,0] for _ in range(39)]
            for i in range(8):
                self.press_e()
                self.h.after(self,.03)
                self.assertEqual([actors[j].visible for j in Tray.DIVIDERS],
                                 [(i+1)*5>n for n in (10,20,30)])
            self.assertEqual(len(self.h._visible),15)
            self.assertTrue(actors[Tray.DESK_TOP].visible and actors[38].visible)
            self.h._undo(self)
            self.order=None
            self.h.after(self,.03)
            self.assertTrue(actors[Tray.DESK_TOP].visible)
            self.assertFalse(actors[38].visible)


if __name__=='__main__':
    unittest.main()
