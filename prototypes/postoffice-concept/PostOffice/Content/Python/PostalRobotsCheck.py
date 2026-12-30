# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the visible parts follow the simulated vehicle without changing its state?
import math
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock, patch

from PostalRobots import Rig, _mesh


class RigChecks(TestCase):
    def setUp(self):
        self.pool={}
        self.moves=[]
        self.shows=[]
        def pool(name,i):
            self.assertEqual(name,'extra')
            self.assertNotIn(i,self.pool)
            self.pool[i]=Mock()
            return self.pool[i]
        def put(a,xyz,yaw=0,pitch=0,roll=0):
            self.moves.append(a)
            a.xyz,a.yaw,a.pitch,a.roll=xyz,yaw,pitch,roll
        def show(a,visible):
            self.shows.append(a)
            a.visible=visible
        self.c=NS(pool=pool,hud=NS(materials={'chalk':'paper'}))
        self.assets=Mock(side_effect=lambda path:NS(path=path,get_material=lambda slot:path+' finish'))
        modules={'unreal':NS(load_asset=self.assets,Vector=lambda *v:v),'ShiftRoute':NS(put=put,show=show)}
        context=patch.dict('sys.modules',modules)
        context.start()
        self.addCleanup(context.stop)
        _mesh.cache_clear()
        self.addCleanup(_mesh.cache_clear)

    def test_mounts_scale_mesh_cache_and_payload(self):
        rig=Rig(self.c,258,'Mail')
        Rig(self.c,267,'Mail')
        self.assertEqual(set(self.pool),set(range(258,276)))
        for i,name in enumerate(('MailBody','MailHead','MailArmL','MailArmR','TyreL','TyreR','TyreL','TyreR')):
            actor=self.pool[258+i]
            mesh=actor.static_mesh_component.set_static_mesh.call_args.args[0]
            self.assertEqual(mesh.path,'/Game/Night/PostalRobots/SM_'+name)
            twin=self.pool[267+i].static_mesh_component.set_static_mesh.call_args.args[0]
            self.assertIs(mesh,twin)
            actor.static_mesh_component.set_material.assert_called_once_with(0,mesh.path+' finish')
            actor.set_actor_enable_collision.assert_called_once_with(False)
            actor.set_actor_scale3d.assert_called_once_with((1.,1.,1.))
        rig.render((60,90),90,'drop',256,True)
        self.assertEqual(self.pool[258].xyz,(60,90,0))
        self.assertEqual(self.pool[259].xyz,(60,103,61))
        self.assertEqual(self.pool[259].pitch,22.)
        self.assertEqual(self.pool[260].xyz,(72.5,102.5,43))
        self.assertEqual(self.pool[261].xyz,(47.5,102.5,43))
        self.assertEqual(self.pool[262].xyz,(76.75,102,8.5))
        self.assertEqual(self.pool[265].xyz,(43.25,78,8.5))
        stack=self.pool[266]
        self.assertTrue(stack.visible)
        self.assertEqual(stack.xyz,(60,83,71.6))
        self.assertEqual(stack.static_mesh_component.set_static_mesh.call_args.args[0].path,
                         '/Game/Night/PostalRobots/SM_MailLoad')
        for actual,expected in zip(stack.set_actor_scale3d.call_args.args[0],(1.,1.,5.12)):
            self.assertAlmostEqual(actual,expected)
        rig.render((60,90),90,'idle',0,True,.85)
        self.assertFalse(stack.visible)

    def test_travel_rotation_hide_teleport_and_no_idle_put(self):
        rig=Rig(self.c,70,'Sale')
        self.assertEqual(set(self.pool),set(range(70,78)))
        xy=[0.,0.]
        rig.render(xy,179.,'idle',0,True)
        self.assertEqual(self.pool[71].xyz[2],59.)
        self.moves.clear()
        self.shows.clear()
        rig.render(xy,179.,'idle',0,True,.1)
        self.assertEqual((self.moves,self.shows),([],[]))
        rig.render(xy,-179.,'idle',0,True)
        delta=16.75*2./8.5
        self.assertAlmostEqual(self.pool[74].pitch,-delta)
        self.assertAlmostEqual(self.pool[75].pitch,delta)
        xy[0]=300.
        rig.render(xy,0,'sell',1,True)
        self.assertAlmostEqual(self.pool[74].pitch,-delta)
        xy[0]+=8.5
        rig.render(xy,0,'sell',1,True)
        self.assertAlmostEqual(self.pool[74].pitch,-delta-math.degrees(1))
        self.assertAlmostEqual(self.pool[75].pitch,delta-math.degrees(1))
        rig.render(xy,0,'sell',1,False)
        self.assertFalse(any(a.visible for a in self.pool.values()))
        self.moves.clear()
        self.shows.clear()
        rig.hide()
        rig.render((0,30),25,'sell',1,False)
        self.assertEqual((self.moves,self.shows),([],[]))
        rig.render((0,30),25,'sell',1,True)
        self.assertAlmostEqual(self.pool[74].pitch,-delta-math.degrees(1))
        self.assertTrue(all(a.visible for a in self.pool.values()))

    def test_mail_and_sale_gestures_are_local_to_transfer(self):
        for role,start,mode,delay,limit in (('Mail',258,'idle',.85,4.),('Sale',70,'load',.65,1.)):
            rig=Rig(self.c,start,role)
            rig.render((0,0),0,'pick',0,True)
            rig.render((0,0),0,mode,1,True,delay)
            self.moves.clear()
            rig.render((0,0),0,mode,1,True,delay*.5)
            self.assertEqual(self.moves,[self.pool[start+i] for i in (1,2,3)])
            arm=self.pool[start+2]
            self.assertTrue(0<abs(arm.pitch)<=limit)
            self.assertEqual(arm.pitch,self.pool[start+3].pitch)
            rig.render((0,0),0,mode,1,True,0.)
            self.assertEqual(arm.pitch,0.)
            rig.render((0,0),0,'idle',1,True,.42)
            self.assertEqual(arm.pitch,0.)
