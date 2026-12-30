# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a robot leave all 19 bays, cross the real lobby and redeem exactly once?
"""Run -B SalesCourierCheck.py. Uses the real trade ledger and placement graph."""
from types import SimpleNamespace as Obj
import json
import math
import unittest
from unittest.mock import Mock,patch

from CounterTrade import Trade
from FloorPlan import FloorPlan,origins
from SalesCourier import SalesCourier,SalesCart,TILL,gateways
from SalesHandling import Handling
from ShiftTillArt import TRAY
import PostalCassette as Cassette


class Case:
    """In-memory game with the actual stamp ledger and explicit charge latches."""
    def __init__(self):
        self.power=True
        self.elapsed=0
        self.money=0
        self.slots=1
        self.unlocked=14
        self.factory=self
        self.g=Obj(eye=(9999,9999,164),stock=Obj(unchecked=set()))
        self.floor=FloorPlan(self)
        self.trade=Trade()
        self.cart=SalesCourier(self)

    def credit(self,amount):
        """Assert payment is coupled to physical arrival."""
        assert math.dist(self.cart.data['pos'],TILL)<.1
        self.money+=amount

    def level(self,key):
        """Use a connected line and the first cassette size."""
        return 0 if key=='case' else 4

    def value(self,key):
        return self.slots if key=='seller' else 1

    def message(self,text):
        self.hint=text

    def powered(self,n):
        return self.power

    def charge(self,n,key,dt):
        """The charging station owns elapsed time."""
        self.elapsed+=dt
        if self.elapsed>=3.:
            self.elapsed=0
            return True
        return False

    def run_until(self,phase,limit=1400):
        """Bound a delivery and prove the cart never jumps through the map."""
        for _ in range(limit):
            before=self.cart.data['pos'][:]
            self.cart.tick(self,.2)
            assert math.dist(before,self.cart.data['pos'])<51.01
            if self.cart.data['mode']==phase:
                return
        raise AssertionError(self.cart.data)


class Dispatch(unittest.TestCase):
    def test_real_suction_pads_stay_on_the_lid_of_four_cases(self):
        c=Case()
        key='0:0'
        c.slots=4
        c.trade.feed(c,[1]*256,key,True,False)
        c.run_until('load')
        actors={}
        def pool(name,index):
            self.assertNotIn(index,actors)
            actors[index]=Mock()
            return actors[index]
        c.pool=pool
        def put(actor,point,yaw=0.,pitch=0.,roll=0.):
            actor.xyz=point
        route=Obj(put=put,show=lambda a,visible:setattr(a,'visible',visible))
        modules={'unreal':Obj(load_asset=lambda path:Mock(),Vector=lambda *xyz:xyz),
                 'ShiftRoute':route}
        with patch.dict('sys.modules',modules),patch('PostalCassette.fit'),patch('PostalRobots._mesh'):
            cart=SalesCart(c)
            d=c.cart.data
            for t in (.16,.25,.5,.75,.84):
                d['pause']=(1-t)*.65
                cart.render(d,True)
                top=actors[87].xyz
                for shoe in (actors[92],actors[95]):
                    self.assertAlmostEqual(shoe.xyz[2],top[2]+.5*Cassette.HEIGHT)
                    self.assertAlmostEqual(math.dist(top[:2],shoe.xyz[:2]),5.9)
                self.assertTrue(all(actors[i].visible for i in range(78,96)))
            self.assertEqual(top[2],49.)
            cart.render(d,False)
            self.assertFalse(any(a.visible for a in actors.values()))

    def test_real_route_motion_never_issues_a_slip_or_double_payment(self):
        c=Case()
        c.slots=4
        motion=Handling()
        key='0:0'
        c.trade.feed(c,[1]*128,key,True,False)
        deck=(*c.floor.pose(key,'case')[:2],82.)
        observed={}
        for _ in range(3000):
            c.cart.tick(c,.025)
            d=c.cart.data
            saved=json.dumps((d,c.trade.data))
            _,grip=motion.pose(c,d,.65,TILL)
            self.assertEqual(saved,json.dumps((d,c.trade.data)))
            if grip:
                port,angle,t,inbound,total=grip
                self.assertEqual(total,2)
                self.assertEqual(angle,90. if port==TRAY else 0.)
                samples=observed.setdefault((port,inbound),[])
                if samples:
                    self.assertLessEqual(samples[-1],t)
                samples.append(t)
                if d['mode'] in ('unload','load'):
                    self.assertEqual(c.money,0)
                else:
                    self.assertGreater(c.money,0)
            if d['mode']=='idle' and d['cycle']:
                break
        returned=(deck[0]-16.5,deck[1],82.17)
        self.assertEqual(set(observed),{(TRAY,True),(TRAY,False),(deck,True),(returned,False)})
        for samples in observed.values():
            self.assertLess(samples[0],.16)
            self.assertGreater(samples[-1],.84)
        self.assertEqual(c.trade.data['sold'],128)
        self.assertEqual(d['cycle'],1)
        self.assertEqual(d['empty'],0)

    def test_cabinet_shell_transfer_and_cancelled_pause(self):
        c=Case()
        key='2:0'
        c.slots=4
        c.trade.feed(c,[2]*145,key,True,False)
        c.run_until('load')
        cabinet=Mock()
        c.floor.art=Obj(pickups={(key,'case'):(cabinet,)})
        c.pool=lambda name,i:Mock()
        route=Obj(put=lambda a,p,*angles:setattr(a,'position',p),
                  show=lambda a,visible:setattr(a,'visible',visible))
        modules={'unreal':Obj(load_asset=lambda path:path,Vector=lambda *xyz:xyz),
                 'ShiftRoute':route}
        with patch.dict('sys.modules',modules),patch('PostalCassette.fit'),patch('SalesCourier.Rig'):
            cart=SalesCart(c)
            d=c.cart.data
            d['pause']=.6
            cart.rig.transfer.return_value=((7.,13.,82.),90.)
            cart.render(d,True)
            self.assertFalse(cabinet.visible)
            self.assertEqual(cart.covered,key)
            d['pause']=.325
            cart.rig.transfer.return_value=((7.,13.,53.),90.)
            cart.render(d,True)
            self.assertTrue(cabinet.visible)
            self.assertIsNone(cart.covered)
            self.assertEqual(cart.rig.transfer.call_args.args[2:5],(0,2,(*c.floor.pose(key,'case')[:2],82.)))
            self.assertEqual(cart.rig.transfer.call_args.args[6:],(.5,True))
            shells=[a for a,_,n in cart.parts if n>0]
            bands=[a for a,_,n in cart.parts if n<0]
            self.assertEqual([a.visible for a in shells],[True,True,False,False])
            self.assertEqual(shells[0].position,(7.,13.,56.))
            self.assertEqual(shells[1].position,(7.,13.,62.))
            self.assertEqual(bands[0].position,(13.,6.88,55.45))
            c.power=False
            d['pause']=.17
            cart.render(d,True)
            self.assertEqual(cart.rig.transfer.call_args.args[6],.5)
            c.trade.pickup(key,4)
            cart.render(d,True)
            self.assertTrue(cabinet.visible)
            self.assertFalse(any(a.visible for a in shells+bands))
            self.assertIsNone(cart.covered)

    def test_empty_returns_clear_the_next_case_on_rotated_and_mirrored_decks(self):
        c=Case()
        for key in origins():
            frame=c.floor._frames[key]
            c.floor.data[key]=c.floor.plan(key)
            unit=c.floor.data[key]['units']['case']
            c.trade.feed(c,[1]*13,key,True,False)
            for rotation in (0,90,180,270):
                unit[2]=rotation
                x,y=c.floor.pose(key,'case')[:2]
                d=dict(mode='empty',pos=(x-63.,y),route=[],origin=key,empty=1,yaw=0.)
                _,(port,angle,t,inbound,count)=Handling().pose(c,d,.65,TILL)
                self.assertEqual((t,inbound,count),(1.,False,1))
                self.assertAlmostEqual(port[0],x-16.5*math.cos(math.radians(angle)))
                self.assertAlmostEqual(port[1],y-16.5*math.sin(math.radians(angle)))
                self.assertEqual(port[2],82.17)
                self.assertEqual(angle,frame.angle(rotation))
                self.assertEqual(c.trade.pending(key),13)

    def test_cart_has_four_reusable_shells_and_full_only_bands(self):
        pool=[Mock() for _ in range(130)]
        c=Obj(pool=lambda name,i:pool[i])
        route=Obj(put=lambda a,p,*angles:setattr(a,'position',p),
                  show=lambda a,visible:setattr(a,'visible',visible))
        modules={'unreal':Obj(load_asset=lambda path:path,Vector=lambda *xyz:xyz),
                 'ShiftRoute':route}
        with patch.dict('sys.modules',modules),patch('PostalCassette.fit') as fit,patch('SalesCourier.Rig') as rig:
            cart=SalesCart(c)
            rig.assert_called_once_with(c,70,'Sale')
            self.assertEqual([a for a,_,_ in cart.parts],pool[78:90])
            shells=[a for a,_,slot in cart.parts if slot>0]
            bands=[a for a,_,slot in cart.parts if slot<0]
            self.assertEqual([call.args[0] for call in fit.call_args_list],shells)
            self.assertEqual(len(shells),4)
            self.assertEqual(len(bands),8)
            state=dict(pos=(12.,15.),yaw=90.,mode='sell',slips=[1,2,3,4],empty=0)
            cart.render(state,True)
            for i,shell in enumerate(shells):
                self.assertEqual(shell.position,(12.,15.,28.+(i+.5)*Cassette.HEIGHT))
            self.assertTrue(all(a.visible for a in shells+bands))
            # Pauses and docking still animate while all cassettes stay put.
            state.update(mode='unload',pause=.32)
            cart.render(state,True)
            self.assertEqual(rig.return_value.render.call_count,2)
            rig.return_value.render.assert_called_with(state['pos'],90.,'unload',4,True,.32)
            state.update(slips=[],empty=2,mode='empty',pause=0.)
            cart.render(state,True)
            rig.return_value.render.assert_called_with(state['pos'],90.,'empty',0,True,0.)
            self.assertEqual([a.visible for a in shells],[True,True,False,False])
            self.assertFalse(any(a.visible for a in bands))
            cart.render(state,False)
            rig.return_value.render.assert_called_with(state['pos'],90.,'empty',0,False,0.)
            self.assertFalse(any(a.visible for a in shells+bands))
            self.assertEqual(fit.call_count,4)

    def test_all_rooms_and_lobby(self):
        c=Case()
        for key in origins():
            with self.subTest(key):
                before=c.money
                self.assertTrue(c.trade.feed(c,[0]*64,key,True,False))
                c.run_until('sell')
                self.assertEqual(c.money,before)
                c.run_until('empty')
                self.assertGreater(c.money,before)
                self.assertFalse(c.trade.data['transit'])
                self.assertEqual(c.cart.data['empty'],1)
                c.run_until('idle')
                self.assertEqual(c.cart.data['empty'],0)
        self.assertEqual(c.trade.data['sold'],19*64)

    def test_lock_power_and_saved_travel(self):
        c=Case()
        c.slots=4
        c.unlocked=2
        c.trade.feed(c,[1]*245,'13:1',False,False)
        c.trade.flush('13:1')
        c.cart.tick(c,3.)
        self.assertEqual(c.cart.data['mode'],'idle')
        c.unlocked=14
        c.run_until('charge')
        c.power=False
        c.cart.tick(c,20.)
        self.assertEqual(c.cart.data['mode'],'charge')
        c.power=True
        c.run_until('sell')
        self.assertEqual(len(c.cart.data['slips']),4)
        saved=json.dumps((c.cart.data,c.trade.data))
        c=Case()
        c.cart.data,c.trade.data=json.loads(saved)
        slips=c.cart.data['slips']
        c.run_until('idle')
        self.assertEqual(c.cart.data['count'],245)
        self.assertEqual(c.trade.data['sold'],245)
        self.assertEqual(c.trade.deliver(c,slips,True),0)
        self.assertEqual(c.trade.data['sold'],245)

    def test_order_and_takeover(self):
        c=Case()
        c.trade.feed(c,[3]*64,'2:0',True,False)
        c.trade.feed(c,[1]*64,'3:0',True,False)
        c.run_until('load')
        hand=c.trade.pickup('2:0',1)
        self.assertTrue(hand)
        c.run_until('idle')
        self.assertEqual(c.money,0)
        c.run_until('empty')
        self.assertEqual(c.trade.data['sold'],64)
        self.assertEqual(len(c.trade.data['transit']),1)


if __name__=='__main__':
    unittest.main()
