# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does only the actionable silhouette under the gaze receive a glow?
from types import SimpleNamespace as NS
from unittest import TestCase

from FocusPickup import FocusPickup, _bounds, _target
import PostalCassette as Cassette


class FocusChecks(TestCase):
    def setUp(self):
        self.actor=NS(get_actor_location=lambda:NS(x=100.,y=0.,z=0.),
                      get_actor_rotation=lambda:NS(yaw=0.))
        self.c=NS(page=None,book=False,hands=NS(desk=[]))
        self.g=NS(ui=True,furnished=True,sale=NS(busy=False),campaign=self.c,
                  flying=False,view_start=None,order=None,actors={'intro2':self.actor},
                  eye=(0.,0.,0.),pitch=0.,yaw=0.,find=lambda:(None,2),
                  has_space=lambda pick:True)
        self.take='E   /   Ustteki zarfi al'

    def test_parked_top_never_moves_onto_cassette_or_hand_actors(self):
        from MailTray import DESK_TOP
        for count in (39,31,30,1):
            self.c.hands.desk=[0]*count
            self.c.pool=lambda group,i:{DESK_TOP:self.actor,33:'stamp'}[i]
            self.assertEqual(_target(self.g,'E  /  Bekleyen tepsi')[4],(self.actor,'stamp'))

    def test_no_target_during_sale_or_menu_or_full_bag(self):
        self.assertEqual(_target(self.g,self.take)[0],(100.,0.,0.))
        self.c.page='home'
        self.assertIsNone(_target(self.g,self.take))
        self.c.page=None
        self.g.sale.busy=True
        self.assertIsNone(_target(self.g,self.take))
        self.g.sale.busy=False
        self.g.has_space=lambda pick:False
        self.assertIsNone(_target(self.g,self.take))

    def test_out_of_view_and_aimed(self):
        for pose in ((-100.,0.,0.),(100.,70.,0.),(100.,0.,70.)):
            self.assertIsNone(_bounds(self.g,(pose,0.,22.,11.),1440.,810.,90.))
        box=_bounds(self.g,((100.,0.,0.),0.,22.,11.),1440.,810.,90.)
        self.assertTrue(box[0]<720<box[2] and box[1]<405<box[3])
        self.g.yaw=90.
        self.assertIsNone(_bounds(self.g,((100.,0.,0.),0.,22.,11.),1440.,810.,90.))

    def test_close_top_stays_highlighted_when_corner_crosses_screen_edge(self):
        for distance in (16.8,16.6,16.4,14.):
            box=_bounds(self.g,((distance,0.,0.),0.,22.,11.2),1440.,810.,90.)
            self.assertIsNotNone(box)
            self.assertTrue(0<=box[0]<720<box[2]<=1440)
            self.assertTrue(0<=box[1]<405<box[3]<=810)

    def test_held_or_blocked_output_cannot_be_picked_up(self):
        key='0:0'
        c=self.c
        c.book=True
        c.factory=NS(carry=lambda:('',0))
        c.stations=NS(focus=lambda c:(key,'case'),lines=())
        c.trade=NS(data={'hand':[],'out':{key:[dict(n=64,bag=False)]}})
        c.near_output=lambda k:True
        c.floor=NS(pose=lambda k,p:(100.,0.,0.),art=NS(pickups={(key,'case'):(self.actor,)}))
        action='E   /   Kaseti al  ·  64 pul'
        target=_target(self.g,action)
        self.assertEqual(target[2:4],(Cassette.DEPTH,Cassette.WIDTH))
        self.assertEqual(target[4],(self.actor,))
        c.trade.data['hand']=[dict(n=1)]
        self.assertIsNone(_target(self.g,action))
        c.trade.data['hand']=[]
        c.near_output=lambda k:False
        self.assertIsNone(_target(self.g,action))

    def test_top_sheet_and_stamp_only(self):
        lane=NS(visible=True,data=NS(piles=[(0,0,6)]),
                stock=[(('whole pile',self.actor,'stamp'),0,6)])
        self.g.find=lambda:(lane,0)
        self.assertEqual(_target(self.g,self.take)[4],(self.actor,'stamp'))

    def test_mask_follows_aim_and_restores_flags(self):
        from unittest.mock import Mock
        camera=Mock()
        self.g.pawn=NS(get_component_by_class=lambda cls:camera)
        first,second,already=Mock(),Mock(),Mock()
        for obj in (first,second,already):
            obj.static_mesh_component.get_editor_property.return_value=obj is already
        focus=FocusPickup.__new__(FocusPickup)
        focus.g,focus.last,focus.changed=self.g,None,[]
        focus.camera_type,focus.material=object,'glow'
        focus._focus((first,already))
        focus._focus((first,already))
        first.static_mesh_component.set_render_custom_depth.assert_called_once_with(True)
        focus._focus((second,))
        first.static_mesh_component.set_render_custom_depth.assert_called_with(False)
        already.static_mesh_component.set_render_custom_depth.assert_not_called()
        camera.add_or_update_blendable.assert_called_once_with('glow',1.)
        focus._focus(None)
        focus._focus(None)
        second.static_mesh_component.set_render_custom_depth.assert_called_with(False)
        camera.remove_blendable.assert_called_once_with('glow')
