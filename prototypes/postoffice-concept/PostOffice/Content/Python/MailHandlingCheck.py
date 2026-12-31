# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does physical mail follow real transfers without affecting simulation or saves?
import json
import math
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock

from CampaignFactory import Factory, HOPPER
from FloorPlan import Frame, point

K='7:1'


class MailHandlingChecks(TestCase):
    def setUp(self):
        self.g=NS(active=7,furnished=True,night=NS(events=NS(active=0)),
                  stock=NS(take=lambda *args:args[-1]),mix=NS(take=lambda *args:None))
        self.level=lambda key:0
        self.value=lambda key:6
        self.unit=[150,210,90]
        self.fr=Frame(K)
        self.floor=NS(_frames={K:self.fr},data={K:{'units':{'heater':self.unit}}})
        self.cart=dict(xy=[0,0],mode='pick',path=[],yaw=10.,index=0,wait=0.,power=2000.,load=[9])
        self.lane=lane=NS(side=1,visible=True,staged=False,data=NS(piles=[[0,0,8]]),
                          stock=[([None,NS(get_actor_rotation=lambda:NS(yaw=171.3))],[],8)],
                          restock=lambda i,force:None,locate=lambda i:(100,100),
                          height=lambda i:lane.data.piles[i][2]*.2,
                          position=lambda x,y,z:(x+400,y+300,z))
        self.lanes={K:lane}
        self.f=f=Factory(self)
        self.b=f.data['lines'][K]
        self.b['cart'].append(self.cart)
        self.rig=f.rigs[276]=Mock()

    def draw(self):
        self.f._draw(self,7,K,self.b,self.lane)

    def step(self):
        self.f._cart(K,7,self.b,self.cart,0,self.lane,.01,(0,0),(0,0),True)
        self.draw()

    def test_existing_mail_and_new_stack(self):
        self.step()
        self.assertEqual(self.cart['load'],[9,8,7,6,5,4])
        self.assertEqual(self.lane.data.piles[0][2],3)
        before=json.dumps(self.f.data)
        self.f.clock+=.425
        self.draw()
        xy,yaw,base,amount,station,face,t,inbound=self.rig.transfer.call_args.args
        self.assertEqual((base,amount,inbound),(1,5,True))
        self.assertAlmostEqual(t,.5)
        self.assertAlmostEqual(face,261.3)
        self.assertAlmostEqual(station[2],.75)
        self.assertAlmostEqual(station[0],500.25)
        self.assertAlmostEqual(station[1],399.84)
        self.assertAlmostEqual(yaw,math.degrees(math.atan2(-station[1],-station[0])))
        self.assertEqual(json.dumps(self.f.data),before)
        self.f.clock+=.5
        self.draw()
        self.assertEqual(self.rig.render.call_args.args[3],6)
        self.assertEqual(self.cart['yaw'],10.)

    def test_other_bank_animation_stays_on_own_rig(self):
        other=NS(**vars(self.lane))
        other.side=0
        other.data=NS(piles=[[0,0,6]])
        other.position=lambda x,y,z:(x-400,y-300,z)
        self.lanes['7:0']=other
        self.cart.update(source='7:0',xy=[-300,-190])
        self.draw()
        self.assertGreater(self.rig.render.call_args.args[1],0.)
        self.step()
        self.assertEqual(self.cart['load'],[9,6,5,4,3,2])
        self.assertEqual(self.lane.data.piles[0][2],8)
        self.assertEqual(other.data.piles[0][2],1)
        self.assertEqual(self.rig.transfer.call_args.args[4][:2],(-299.75,-200.16))
        self.assertEqual(list(self.f.handling),[276])

    def test_partial_and_final_hopper_delivery(self):
        self.cart.update(mode='drop',load=[5,6,7,8])
        self.b['hopper']=[1]*(HOPPER[0]-2)
        self.step()
        self.assertEqual(self.cart['load'],[7,8])
        self.assertEqual(self.rig.transfer.call_args.args[2:4],(2,2))
        self.f.clock+=.17
        self.b['hopper'].clear()
        self.step()
        args=self.rig.transfer.call_args.args
        self.assertEqual(args[2:6],(0,4,self.fr.world(*point(self.unit,-36,0),83.2),self.fr.angle(90)))
        self.assertAlmostEqual(args[6],.2)
        self.assertFalse(args[7])
        self.assertEqual(self.cart['wait'],.85)
        self.assertEqual(self.b['hopper'],[7,8])

    def test_no_replay_on_hide_or_replacement(self):
        self.step()
        self.lane.visible=False
        self.f.tick(self,0.)
        self.rig.hide.assert_called_once()
        self.lane.visible=True
        self.rig.reset_mock()
        self.draw()
        self.rig.transfer.assert_not_called()
        self.cart.update(mode='pick',wait=0.,load=[])
        self.step()
        self.rig.transfer.assert_called_once()
        self.b['cart'][0]=self.cart.copy()
        self.draw()
        self.rig.transfer.assert_called_once()

    def test_no_phantom_transfer(self):
        self.cart['load']=[1]*6
        self.step()
        self.rig.transfer.assert_not_called()
        self.g.active=1
        self.cart.update(mode='drop',wait=0.)
        self.step()
        self.g.active=7
        self.draw()
        self.rig.transfer.assert_not_called()

    def test_eased_turn_in_and_out(self):
        self.cart.update(path=[(0,0)],xy=[-100,0],yaw=0.)
        yaws=[]
        for x in range(-100,0,5):
            self.cart['xy']=[x,0]
            self.draw()
            yaws.append(self.rig.render.call_args.args[1])
            self.f.clock+=.03
        self.cart.update(path=[],xy=[0,0])
        self.step()
        yaws.append(self.rig.transfer.call_args.args[1])
        for _ in range(34):
            self.f.clock+=.03
            self.draw()
            if self.f.clock>1.45:
                yaws.append(self.rig.render.call_args.args[1])
        self.assertTrue(all(abs(math.remainder(x-y,360))<30. for x,y in zip(yaws,yaws[1:])))
        self.assertAlmostEqual(self.cart['yaw'],0.)
