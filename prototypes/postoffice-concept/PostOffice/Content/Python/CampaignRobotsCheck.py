# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can every cart pick an accessible pile and still reach the charger?
import json
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import Mock,patch

from CampaignFactory import Factory, battery, move
from CampaignRobots import deploy, remaining, source, _length, _return
from FloorPlan import FloorPlan, Lobby, Network, origins


class Dispatch:
    def __init__(self):
        self.g=Obj(active=0,yaw=42)
        self.locked=set()
        self.lanes={}
        self.floor=FloorPlan(self)
        for k,fr in self.floor._frames.items():
            cells=self.floor._piles[k] if fr.n else Lobby.CELLS
            self.lanes[k]=Obj(r=fr.r or {'n':0},data=Obj(piles=[list(p) for p in cells]),
                              available=lambda i:True)
        self.factory=Factory(self)

    def level(self,k):
        return -1 if k in self.locked else 4

    def value(self,k):
        return 12 if k=='robot' else 1

    def can_move_line(self,k):
        return self.factory.can_move(k)

    def message(self,txt):
        self.last=txt

    def stand(self,k,point):
        self.g.active=int(k.split(':')[0])
        self.g.eye=(*point[:2],165)


class DispatchChecks(unittest.TestCase):
    def setUp(self):
        self.c=Dispatch()

    def test_deploy_and_operate(self):
        c=self.c
        for k in origins():
            with self.subTest(k=k):
                dock=c.floor.pose(k,'dock')[:2]
                drop=c.floor.pose(k,'drop')[:2]
                c.stand(k,dock)
                self.assertTrue(deploy(c,k))
                line=c.factory.data['lines'][k]
                a=line['cart'][0]
                self.assertEqual(a['xy'],dock)
                self.assertEqual(a['power'],battery(c.g.active))
                self.assertTrue(source(c.factory,k,c.lanes[k],a))
                self.assertTrue(a['path'])
                self.assertEqual(a['mode'],'pick')
                self.assertIn(tuple(a['path'][-1]),c.floor.sources(a.get('source',k))[a['index']])
                self.assertFalse(deploy(c,k))
                line['cart']=json.loads(json.dumps(line['cart']))
                a=line['cart'][0]
                self.assertTrue(move(a,100))
                self.assertGreaterEqual(a['power'],_return(c.floor._network(k),tuple(a['xy']),drop,dock))
                for target,state in ((drop,'drop'),(dock,'charge')):
                    self.assertTrue(c.factory._route(k,a,target,state))
                    self.assertTrue(move(a,100))
                self.assertGreater(a['power'],0)

    def test_obstacles(self):
        k='1:0'
        c=self.c
        fr=c.floor._frames[k]
        c.stand(k,fr.world(-5,200))
        self.assertFalse(deploy(c,k))
        c.stand(k,c.floor.pose(k,'mill'))
        self.assertFalse(deploy(c,k))
        c.stand(k,c.floor.pose(k,'drop'))
        c.locked.add('robot')
        self.assertFalse(deploy(c,k))
        c.locked.clear()
        c.locked.add('heater')
        self.assertFalse(deploy(c,k))
        c.locked.clear()
        self.assertTrue(deploy(c,k))
        line=c.factory.data['lines'][k]
        a=line['cart'][0]
        a.update(power=2100)
        c.stand(k,c.floor.pose(k,'dock'))
        self.assertTrue(deploy(c,k))
        self.assertEqual(a['power'],2100)
        line['on']=True
        self.assertFalse(deploy(c,k))
        line['on']=False
        a['load']=[1]
        self.assertFalse(deploy(c,k))
        a.update(load=[],power=1)
        c.stand(k,c.floor.pose(k,'drop'))
        self.assertFalse(deploy(c,k))

    def test_move_preserves_player_and_cart_clearance(self):
        c=self.c
        k='11:0'
        p=c.floor.plan(k)
        p['units']['mill']=[435,640,0]
        c.stand(k,c.floor._frames[k].world(435,640))
        self.assertTrue(c.floor.commit(k,p))
        self.assertTrue(deploy(c,k))
        c.stand(k,c.floor.pose(k,'drop'))
        self.assertTrue(c.floor.commit(k,p))
        self.assertTrue(deploy(c,k))
        self.assertEqual(c.floor.commit(k,p),'')

    def test_nearest_reachable(self):
        # A tall obstruction makes the geometrically closer bank a much longer trip.
        c=self.c
        k='0:0'
        net=Network(c.floor._frames[k],[(50,0,10,350)])
        near,clear=(100,0),(0,125)
        lane=Obj(r={'n':0},data=Obj(piles=[[100,0,25],[0,125,25]]))
        a=dict(xy=[0,0],mode='idle',path=[],power=2000,load=[])
        c.factory.data['lines'][k]['cart']=[a]
        self.assertGreater(_length((0,0),net.path((0,0),near)),125)
        with patch.object(c.floor,'_network',return_value=net), \
             patch.object(c.floor,'sources',return_value=[(near,),(clear,)]), \
             patch.object(c.floor,'pose',return_value=(0,0,0)):
            self.assertTrue(source(c.factory,k,lane,a))
            self.assertEqual(a['index'],1)
            self.assertEqual(a['path'],[clear])
            lane.data.piles[1][2]=0
            self.assertTrue(source(c.factory,k,lane,a))
            self.assertEqual(a['index'],0)
            self.assertGreater(len(a['path']),1)

    def test_reserve_charge_or_drop(self):
        c=self.c
        k='1:0'
        drop,dock=(c.floor.pose(k,t)[:2] for t in ('drop','dock'))
        c.stand(k,drop)
        self.assertTrue(deploy(c,k))
        a=c.factory.data['lines'][k]['cart'][0]
        for cargo,mode,goal in (([],'charge',dock),([1],'drop',drop)):
            a.update(load=cargo,power=130,mode='idle',xy=drop)
            self.assertTrue(source(c.factory,k,c.lanes[k],a))
            self.assertEqual(a['mode'],mode)
            self.assertEqual(tuple(a['path'][-1]),goal)
            self.assertTrue(move(a,50))
            self.assertGreater(a['power'],0)

    def test_two_robots(self):
        c=self.c
        k='1:0'
        c.stand(k,c.floor.pose(k,'dock'))
        self.assertTrue(deploy(c,k))
        a=c.factory.data['lines'][k]['cart'][0]
        lane=c.lanes[k]
        for p in lane.data.piles:
            p[2]=1
        b=dict(a)
        c.factory.data['lines'][k]['cart'].append(b)
        self.assertTrue(source(c.factory,k,lane,a))
        self.assertTrue(source(c.factory,k,lane,b))
        self.assertNotEqual(a['index'],b['index'])

    def test_both_sides_reach_nearest_pile_but_keep_their_own_heater(self):
        for n in (7,12,13,14):
            for side in range(2):
                with self.subTest(room=n,side=side):
                    c=Dispatch()
                    k,peer=f'{n}:{side}',f'{n}:{1-side}'
                    lane,other=c.lanes[k],c.lanes[peer]
                    lane.side,other.side=side,1-side
                    lane.restock,other.restock=Mock(),Mock()
                    c.g.stock=Obj(take=Mock(side_effect=lambda *key:key))
                    c.g.mix=Mock()
                    c.g.night=Obj(events=Obj(active=0))
                    # Leave the collector next to the opposite, idle line.
                    goal=c.floor.sources(peer)[0][0]
                    c.stand(k,goal)
                    self.assertTrue(deploy(c,k))
                    f=c.factory
                    line=f.data['lines'][k]
                    line['on']=True
                    a=line['cart'][0]
                    self.assertTrue(source(f,k,lane,a))
                    self.assertEqual((a.get('source'),a['index']),(peer,0))
                    self.assertEqual(tuple(a['path'][-1]),goal)
                    # Reload en route, then pick, wait, travel back and deliver.
                    f.data=json.loads(json.dumps(f.data))
                    f.migrate()
                    line=f.data['lines'][k]
                    a=line['cart'][0]
                    drop,dock=(c.floor.pose(k,t)[:2] for t in ('drop','dock'))
                    before=other.data.piles[0][2]
                    def step():
                        f._cart(k,n,line,a,0,lane,60.,drop,dock,True)
                    step()
                    expected=[(n,1-side,0,before-j) for j in range(c.value('robot'))]
                    self.assertEqual(a['load'],expected)
                    self.assertEqual(c.g.stock.take.call_args_list,c.g.mix.take.call_args_list)
                    other.restock.assert_called_once_with(0,True)
                    lane.restock.assert_not_called()
                    self.assertGreaterEqual(a['power'],_return(c.floor._network(k),goal,drop,dock))
                    step()
                    step()
                    self.assertEqual((a['mode'],tuple(a['path'][-1])),('drop',drop))
                    step()
                    self.assertEqual(line['hopper'],expected)
                    self.assertFalse(a['load'])
                    self.assertFalse(f.data['lines'][peer]['on'])
                    self.assertFalse(f.data['lines'][peer]['hopper'])

    def test_last_short_batch_waits_for_enough_power(self):
        c=self.c
        k,peer='12:1','12:0'
        lane,other=c.lanes[k],c.lanes[peer]
        for bank in (lane,other):
            for p in bank.data.piles:
                p[2]=0
            bank.remain=lambda bank=bank:sum(p[2] for p in bank.data.piles)
        other.data.piles[0][2]=3
        other.side=0
        other.restock=Mock()
        c.g.stock=Obj(take=lambda n,s,i,h:h)
        c.g.mix=Mock()
        c.g.night=Obj(events=Obj(active=0))
        f=c.factory
        line=f.data['lines'][k]
        drop,dock=(c.floor.pose(k,t)[:2] for t in ('drop','dock'))
        c.stand(k,drop)
        self.assertTrue(deploy(c,k))
        line['on']=True
        a=line['cart'][0]
        self.assertTrue(remaining(c,k,lane))
        a['power']=_length(drop,c.floor.path(k,drop,dock))+1.
        self.assertTrue(source(f,k,lane,a))
        self.assertEqual((a['mode'],tuple(a['path'][-1])),('charge',dock))
        def step():
            f._cart(k,12,line,a,0,lane,60.,drop,dock,True)
        step()
        self.assertEqual(a['mode'],'pick')
        self.assertEqual(a['power'],battery(12))
        step()
        self.assertFalse(remaining(c,k,lane))
        self.assertEqual(a['load'],[3,2,1])
        step()
        step()
        self.assertEqual(a['mode'],'drop')
        step()
        self.assertEqual(line['hopper'],[3,2,1])
        self.assertFalse(a['load'])

    def test_room_reservations_and_old_cart_without_source(self):
        c=self.c
        f=c.factory
        for k in ('7:0','7:1'):
            for p in c.lanes[k].data.piles:
                p[2]=0
            c.lanes[k].data.piles[0][2]=1
            f.data['lines'][k]['on']=True
        k,peer='7:0','7:1'
        goal=c.floor.sources(peer)[0][0]
        a=dict(xy=goal,mode='idle',path=[],power=battery(7),load=[])
        old=dict(a,mode='pick',index=0)
        f.data['lines'][k]['cart']=[a]
        f.data['lines'][peer]['cart']=[old]
        self.assertTrue(source(f,k,c.lanes[k],a))
        self.assertEqual(tuple(a['path'][-1]),c.floor.sources(k)[0][0])
        old['mode']='idle'
        c.lanes[k].data.piles[0][2]=0
        self.assertTrue(source(f,k,c.lanes[k],a))
        self.assertEqual(tuple(a['path'][-1]),goal)
        self.assertFalse(source(f,peer,c.lanes[peer],old))

    def test_mail_rigs_reuse_slots_without_leaking_across_rooms(self):
        c=self.c
        c.g.night=Obj(events=Obj(active=0))
        c.g.furnished=True
        c.pool=Mock()
        c.g.runs={7:[c.lanes['7:0'],c.lanes['7:1']]}
        for key,lane in c.lanes.items():
            lane.side=int(key.split(':')[1])
            lane.visible,lane.staged=True,False
        for lane in c.g.runs[7]:
            lane.robot=[(Mock(),0,0,0,0,0,0)]
            lane.cargo=Mock()
            lane.queue=[Mock()]
            lane.spare=False
        f=Factory(c)
        for lane in c.g.runs[7]:
            for actor in (lane.robot[0][0],lane.cargo):
                actor.static_mesh_component.set_visibility.assert_called_once_with(False,False)
        lines=f.data['lines']
        rigs={}
        def create(campaign,start,role):
            self.assertIs(campaign,c)
            self.assertEqual(role,'Mail')
            self.assertNotIn(start,rigs)
            rigs[start]=Mock()
            return rigs[start]
        with patch('CampaignFactory.Rig',side_effect=create):
            f.tick(c,0.)
            self.assertFalse(rigs)
            for k in ('7:0','7:1','0:0'):
                lines[k]['cart']=[dict(xy=(j,3),yaw=20.,load=[0,1,2],mode='drop',
                                       wait=.5,power=500.) for j in range(2)]
            snapshot=json.dumps(f.data,sort_keys=True)
            f.tick(c,0.)
            self.assertEqual(set(rigs),{258,267})
            rigs[267].render.assert_called_once_with((1,3),20.,'drop',3,True,.5)
            c.g.active=7
            f.tick(c,0.)
            self.assertEqual(set(rigs),{258,267,276,285})
            self.assertEqual(rigs[258].render.call_count,2)
            rigs[258].hide.assert_not_called()
            self.assertEqual(json.dumps(f.data,sort_keys=True),snapshot)
            lines['7:0']['cart'].pop()
            f.tick(c,0.)
            rigs[267].hide.assert_called_once_with()
            c.g.active=1
            f.tick(c,0.)
            f.tick(c,0.)
            for rig in rigs.values():
                rig.hide.assert_called_once_with()
            c.g.active=0
            f.tick(c,0.)
            c.g.furnished=False
            f.tick(c,0.)
            self.assertEqual(rigs[258].hide.call_count,2)
            self.assertEqual(rigs[267].hide.call_count,2)


if __name__=='__main__':
    unittest.main()
