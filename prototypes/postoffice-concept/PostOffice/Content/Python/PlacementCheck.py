# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do cancellation, first purchases and moves retain the correct machinery?
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock
import PlantAccess as Access


def navigation(c):
    """Small stand-in for the campaign's pointer page stack."""
    c.page=None
    c.cursor=0
    c.history=[]
    def go(page):
        if page is None:
            c.history=[]
        elif c.page and c.page!=page:
            c.history.append((c.page,c.cursor))
        c.page=page
        c.cursor=0
    def back():
        if c.history:
            c.page,c.cursor=c.history.pop()
        else:
            go(None)
    c.go=go
    c.back=back


class Commission(TestCase):
    def setUp(self):
        self.c=NS(lanes={'0:0':1,'1:0':1,'7:0':1,'7:1':1},floor=Mock(),
                  unplaced={},placing=None,level=lambda k:3,value=lambda k:8)
        c=self.c
        c.installed=lambda origin,key:Access.installed(c,origin,key)

    def test_saved_and_new_copies_are_distinct(self):
        c=self.c
        for unit in Access.FIRST:
            self.assertTrue(c.installed('0:0',unit))
            Access.unlock(c,unit)
            self.assertFalse(c.installed('0:0',unit))
            c.unplaced[unit].remove('7:1')
            self.assertEqual(Access.value(c,'7:0',unit),0)
            self.assertEqual(Access.value(c,'7:1',unit),8)
            self.assertEqual(Access.value(c,'desk',unit),8)
            self.assertEqual(Access.value(c,'till',unit),8)
        self.assertEqual(len(Access.fresh(c)),7)
        self.assertNotIn('central',Access.FIRST)

    def test_early_sorting_remains_at_the_counter(self):
        c=self.c
        c.level=lambda k:2
        self.assertFalse(Access.physical(c,'sorter'))
        self.assertEqual(Access.level(c,'desk','sorter'),2)
        self.assertEqual(Access.level(c,'1:0','sorter'),2)

class FloorControls(TestCase):
    def setUp(self):
        import FloorPlan as F
        from PlantPlacement import Placement
        from math import dist
        self.k='2:0'
        self.c=c=NS(g=NS(active=2,sound=Mock()),lanes=dict.fromkeys(F.origins()),
                    placing=None,level=lambda k:3,can_move_line=lambda k:True,
                    pipes=NS(paid=lambda n:False,busy=lambda k:False),
                    message=Mock(),go=Mock(),page=None)
        c.installed=lambda origin,key:Access.installed(c,origin,key)
        c.unplaced=Access.fresh(c)
        navigation(c)
        c.floor=F.FloorPlan(c)
        fr=c.floor._frames[self.k]
        c.g.eye=fr.world(290,427,167.5)
        target=fr.world(550,400,0)
        c.g.look=tuple((b-a)/dist(c.g.eye,target) for a,b in zip(c.g.eye,target))
        self.m=Placement(c)

    def press(self,key):
        self.m.control({key},set())

    def click(self,at):
        self.m.menu(self.c.page)[1][at][1]()

    def test_counter_tubes_and_other_rooms_cannot_move(self):
        for unit in ('central','hub','inlet','terminal','desk','till'):
            self.assertFalse(self.m.start(self.k,unit))
        self.assertFalse(self.m.start('1:0','heater'))
        self.assertFalse(self.c.floor.data)

    def test_ghost_and_cancel_never_activate_a_unit(self):
        for key in Access.FIRST:
            self.assertTrue(self.m.start(self.k,key))
            self.press('E')
            self.assertEqual(self.c.page,'placing')
            self.click(2)
            self.assertEqual(self.m.pose,[550,400,15])
            self.assertEqual(self.m.reason,'')
            self.assertIsNone(self.c.placing)
            self.assertFalse(self.c.installed(self.k,key))
            self.m.back()
            self.assertIsNone(self.c.page)
            self.press('RightMouseButton')
            self.assertFalse(self.m.active)
            self.assertFalse(self.c.floor.data)
            self.assertFalse(self.c.installed(self.k,key))

    def test_changing_rooms_and_busy_line_cancel_without_changing_layout(self):
        self.m.start(self.k,'case')
        self.c.can_move_line=lambda k:False
        self.press('E')
        self.click(0)
        self.assertTrue(self.m.active)
        self.assertFalse(self.c.installed(self.k,'case'))
        self.c.g.active=1
        self.click(0)
        self.assertFalse(self.m.active)
        self.assertFalse(self.c.floor.data)

    def test_install_then_cancel_relocation(self):
        self.m.start(self.k,'case')
        self.press('LeftMouseButton')
        self.click(2)
        self.assertFalse(self.c.installed(self.k,'case'))
        self.click(0)
        self.assertTrue(self.c.installed(self.k,'case'))
        self.assertFalse(self.c.installed('7:1','case'))
        self.m.start(self.k,'case')
        self.press('E')
        self.click(4)
        self.click(1)
        self.click(6)
        self.assertEqual(self.c.floor.plan(self.k)['units']['case'],[550,400,15])

    def test_locked_pose_and_one_centimetre_adjustment(self):
        self.m.start(self.k,'separator')
        self.press('LeftMouseButton')
        self.c.g.look=(0.,1.,0.)
        self.m.update()
        self.assertEqual(self.m.pose,[550,400,0])
        self.click(3)
        self.click(0)
        self.assertEqual(sum(abs(a-b) for a,b in zip(self.m.pose,[550,400,0])),1)
        self.click(4)
        self.click(1)
        self.assertEqual(sum(abs(a-b) for a,b in zip(self.m.pose,[550,400,0])),4)
        self.m.back()
        self.assertEqual(self.c.page,'placing')
        self.m.cancel()
        self.assertFalse(self.c.floor.data)

    def test_disconnect_requires_second_approval(self):
        from math import dist
        self.c.unplaced={}
        frame=self.c.floor._frames[self.k]
        eye=self.c.g.eye=frame.world(275,416,167.5)
        # Moving across the mill belt would strand the robot in a narrow gap.
        target=frame.world(300,380,0)
        self.c.g.look=tuple((b-a)/dist(eye,target) for a,b in zip(eye,target))
        self.m.start(self.k,'heater')
        self.press('E')
        self.assertIn('heat',self.m.dropped,self.m.reason)
        self.click(0)
        self.assertEqual(self.c.page,'sever')
        self.assertTrue(self.c.floor.route(self.k)['heat'])
        self.m.back()
        self.assertEqual(self.c.page,'placing')
        self.click(0)
        self.click(1)
        self.assertFalse(self.m.active)
        self.assertFalse(self.c.floor.route(self.k)['heat'])
        self.assertTrue(self.c.floor.route(self.k)['mill'])


