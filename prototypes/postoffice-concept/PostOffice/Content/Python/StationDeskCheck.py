# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a direct click transfer only material owned by this station?
from unittest import TestCase
from unittest.mock import Mock
import PortCheck
import StationDesk
import PortMenu
import math

K=PortCheck.K


class DirectUse(TestCase):
    def setUp(self):
        c=self.c=PortCheck.PortChecks()
        c.setUp()
        c.go=lambda page:setattr(c,'page',page)
        c.back=Mock()
        c.go(None)
        c.ports=self.s=StationDesk.Stations(c)
        c.at_till=lambda:False
        c.near_output=lambda k:True
        c.link=Mock()
        c.g.pc=Mock()
        c.g.cam=Mock()
        c.g.cam.get_fov_angle.return_value=90
        self.c.g.pc.get_viewport_size.return_value=(1440,810)

    def click(self,index):
        x,z,*_=list(PortMenu.pads(self.c))[index]
        w,h=self.c.g.pc.get_viewport_size()
        scale=w/(42*math.tan(math.pi/4))
        return PortMenu.pointer(self.c,(w/2+x*scale,h/2-z*scale),True)

    def test_motif_buttons_are_local_and_dpi_independent(self):
        c=self.c
        c.trade.data['store'][K]=[2,5,1,1]
        c.trade.data['started']=True
        self.s.sort(K)
        self.assertEqual(c.page,'selection')
        self.assertIsNone(PortMenu.pointer(c,(0,0),True))
        self.click(0)
        self.assertEqual(c.trade._selection(K),[1,0,0,0])
        self.click(12)
        self.click(5)
        self.assertEqual(c.trade._selection(K),[1,5,0,0])
        c.g.pc.get_viewport_size.return_value=(2560,1440)
        self.click(1)
        self.click(13)
        self.assertEqual(c.trade._selection(K),[2,5,1,1])
        self.click(14)
        self.assertEqual(c.trade._selection(K),[0]*4)
        self.assertEqual(c.trade._pool(K),[2,5,1,1])

    def test_handling_raw_stamps_requires_a_fresh_confirmation(self):
        c=self.c
        c.pipes.connected=lambda k:True
        self.s.focus=c.target('case','input')
        c.g.bag[2]=1
        self.s.handle({'LeftMouseButton'})
        self.assertEqual(c.page,'send_raw')
        self.assertEqual(c.g.bag[2],1)
        confirm=self.s.menu(c.page)[1][2][1]
        c.g.bag[0]=1
        confirm()
        self.assertEqual(c.g.bag.total(),2)
        self.s.handle({'E'})
        self.s.menu(c.page)[1][2][1]()
        self.assertFalse(c.g.bag)
        self.assertEqual(c.trade.data['out'][K][0]['n'],2)

    def test_switch_panel_and_outlet_have_distinct_actions(self):
        c=self.c
        self.s.focus=c.target('heater','panel')
        self.s.handle({'E'})
        self.assertEqual(c.page,'station')
        self.assertFalse(c.b['on'])
        c.go(None)
        self.s.focus=c.target('heater','socket')
        self.s.handle({'LeftMouseButton'})
        c.link.start.assert_called_once_with(self.s.focus)
        self.assertFalse(c.b['on'])
        self.s.focus=c.target('heater','button')
        self.s.handle(set())
        self.assertFalse(c.b['on'])
        self.s.handle({'E'})
        self.assertTrue(c.b['on'])

    def test_checker_does_not_skip_inspection_on_first_press(self):
        c=self.c
        self.s.focus=c.target('checker','panel')
        c.factory._near=lambda *a:True
        self.s.handle({'E'})
        self.s.menu(c.page)[1][1][1]()
        self.assertEqual(c.page,'skip_check')
        self.assertFalse(c.b['raw'])
        self.s.menu(c.page)[1][2][1]()
        self.assertTrue(c.b['raw'])

