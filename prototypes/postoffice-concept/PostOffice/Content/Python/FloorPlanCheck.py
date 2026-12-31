# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can each individual station be re-routed without corrupting inventory?
import json
import math
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import ShiftLayout
import FloorPlan as F
import PostalCassette as Cassette
from CampaignStore import CONFIG


class Design:
    def __init__(self):
        self.g = SimpleNamespace(active=1)
        self.lane = 0
        self.cursor = 0
        self.history = []
        self.page = 'floor'
        self.levels = dict.fromkeys(F.UNITS, 4)
        self.levels['belt'] = 4
        self.busy = False
        self.store = F.FloorPlan(self)

    def level(self, key):
        return self.levels.get(key, -1)

    def can_move_line(self, origin):
        return not self.busy

    def go(self, page):
        if page != self.page:
            self.history.append((self.page,self.cursor))
        self.page = page
        self.cursor = 0

    def back(self):
        self.page,self.cursor=self.history.pop()

    def message(self, text):
        self.last = text


class TerminalChecks(unittest.TestCase):
    def setUp(self):
        self.c=Design()
        self.f=self.c.store
        self.c.levels['central']=0
        self.paid=set(range(15))
        self.busy=set()
        self.c.pipes=SimpleNamespace(paid=self.paid.__contains__,busy=self.busy.__contains__)

    def test_19_lanes(self):
        for k,fr in self.f._frames.items():
            with self.subTest(k=k):
                old=self.f.route(k)
                self.assertFalse(old['tube'])
                self.assertEqual(self.f.set_tube(k),'')
                new=self.f.route(k)
                self.assertTrue(new['tube'])
                self.assertEqual(new['distance'],old['distance'])
                src,dst,nodes=self.f._paths[k]['tube']
                self.assertEqual((src,dst),('case','terminal'))
                end=F.point(self.f.terminal(k),27,0)
                self.assertLess(math.dist(fr.world(*nodes[-1]),(*end,83)),.01)
                self.assertGreater(new['tube_distance'],0)
                cabinet=F.polygon(self.f.terminal(k),54,76)
                for x,y,w,h in fr.architecture():
                    self.assertFalse(F.overlaps(cabinet,F.polygon((x,y,0),w,h)))
                net=self.f._network(k)
                for node in ('pickup','drop'):
                    xy=self.f.pose(k,node)[:2]
                    self.assertFalse(net.blocked(xy,xy))
                    self.assertTrue(net.path(xy,self.f.pose(k,'dock')[:2]))
                if not fr.n:
                    for y in (-366,91):
                        self.assertFalse(net.blocked((0,y),(2208,y)))
                    self.assertTrue(all(self.f.sources(k)))
                else:
                    r=fr.r
                    mid=r['w']/2
                    aisle=mid if r['lanes']==2 else (90.5 if r['mode']<0 else 585.5)
                    y=min(r['back']/2,120)
                    point=lambda x,y:ShiftLayout.world(r,x,y)[:2]
                    self.assertFalse(net.blocked(point(aisle,y),point(mid,y)))
                    self.assertFalse(net.blocked(point(aisle,y),point(aisle,r['d']-100)))

    def test_requirements_and_editor(self):
        k='7:1'
        self.c.g.active=7
        self.c.lane=1
        for key in ('central','belt','case'):
            self.c.levels[key]=-1
            self.assertTrue(self.f.set_tube(k))
            self.c.levels[key]=4
        self.paid.remove(7)
        self.assertTrue(self.f.set_tube(k))
        self.assertNotIn(k,self.f.data)
        self.paid.add(7)
        self.f.menu(self.c,'floor_links')[1][-1][1]()
        self.assertEqual(self.f._link,'tube')
        self.f._toggle()
        self.f._bend(self.c,0)
        self.assertEqual(self.f.commit(k,self.f._draft),'')
        self.assertTrue(self.f.route(k)['tube'])
        self.assertFalse(self.f.route('7:0')['tube'])
        self.paid.remove(7)
        self.assertFalse(self.f.route(k)['tube'])
        self.paid.add(7)
        self.busy.add(k)
        self.assertTrue(self.f.set_tube(k,False))
        self.assertTrue(self.f.commit(k,F.defaults(k)))
        self.assertTrue(self.f.route(k)['tube'])
        self.busy.clear()
        self.assertFalse(self.f.set_tube(k,False))
        self.assertFalse(self.f.route(k)['tube'])

    def test_restore_old_and_new(self):
        k='11:0'
        p=self.f.plan(k)
        p['units']['mill'][1]+=25
        self.f.data[k]=json.loads(json.dumps(p))
        for section in ('links','bends'):
            del self.f.data[k][section]['tube']
        self.f.restore(self.c)
        self.assertEqual(self.f.plan(k),p)
        self.assertFalse(self.f.route(k)['tube'])
        self.assertEqual(self.f.set_tube(k),'')
        self.f.data=json.loads(json.dumps(self.f.data))
        self.f.restore(self.c)
        self.assertTrue(self.f.route(k)['tube'])
        self.assertEqual(self.f.plan(k)['units'],p['units'])

    def test_old_lobby_cabinet_keeps_priority_over_new_socket(self):
        k='0:0'
        pipes=self.c.pipes
        self.c.pipes=None
        self.c.levels['central']=-1
        p=self.f.plan(k)
        p['units']['case'][1]+=30
        self.assertFalse(self.f.commit(k,p))
        old=self.f.route(k)
        self.c.pipes=pipes
        self.c.levels['central']=0
        self.assertFalse(self.f.terminal_clear(k))
        self.assertIn('terminal',self.f.set_tube(k))
        self.assertEqual(self.f.plan(k),p)
        self.assertEqual(self.f.route(k),old)
        self.assertFalse(self.f.commit(k,F.defaults(k)))
        self.assertTrue(self.f.terminal_clear(k))
        self.assertFalse(self.f.set_tube(k))
        self.assertTrue(self.f.route(k)['tube'])

    def test_unpaid_terminals_and_hub_are_physical(self):
        from PneumaticDesk import HUB
        self.c.levels['central']=-1
        self.paid.clear()
        k='0:0'
        net=self.f._network(k)
        self.assertTrue(net.blocked(HUB[:2],HUB[:2]))
        terminal=self.f.terminal(k)[:2]
        self.assertTrue(net.blocked(terminal,terminal))
        for y in (-366,91):
            self.assertFalse(net.blocked((0,y),(2208,y)))
        self.assertTrue(all(self.f.sources(k)))

    def test_obstructed_tube_never_replaces_live_layout(self):
        k='11:0'
        self.assertFalse(self.f.set_tube(k))
        before=self.f.plan(k)
        p=self.f.plan(k)
        p['bends']['tube']=[[288,200,83]]
        self.assertTrue(self.f.commit(k,p))
        self.assertEqual(self.f.plan(k),before)
        p['bends']['tube']=[[100,-50,83]]
        self.assertTrue(self.f.commit(k,p))
        self.assertEqual(self.f.plan(k),before)
        self.assertTrue(self.f.route(k)['tube'])


class PlacementChecks(unittest.TestCase):
    def setUp(self):
        self.c=Design()
        self.f=self.c.store
        self.c.unplaced={}
        self.c.placing=None
        self.c.installed=lambda k,part: k not in self.c.unplaced.get(part,[]) or self.c.placing==(k,part)

    def test_world_bounds_and_fixed_terminals(self):
        for k,frame in self.f._frames.items():
            with self.subTest(k=k):
                a,b,x,y=frame.bounds
                if frame.n:
                    self.assertGreater(x-a,frame.r['w']-40)
                    self.assertGreater(y-b,frame.r['d']-70)
                    self.assertEqual(frame.terminal()[1]+frame.r['base'],279 if frame.n==3 else frame.r['back']-27)
                else:
                    self.assertGreater(x-a,2200)
                    self.assertEqual(self.f.terminal(k),(194,-219,270))
                self.assertFalse(self.f.validate(k,self.f.plan(k)))

    def test_lobby_and_mirrored_lane(self):
        for k,pose in [('0:0',(1410,176,0)),('7:0',(825,360,0)),('7:1',(825,360,0))]:
            with self.subTest(k=k):
                p,off,error=self.f.preview_move(k,'dock',pose)
                self.assertFalse(error,error)
                self.assertFalse(off)
                self.assertNotEqual(self.f.plan(k),p)
                self.assertFalse(self.f.commit(k,p))
                self.assertEqual(self.f.pose(k,'dock'),self.f._frames[k].world(*pose[:2]))

    def test_occupied_or_protected(self):
        for k,pose in [('0:0',(1000,552,0)),('0:0',(560,570,0)),('0:0',(1520,416,0)),
                       ('7:0',(860,50,0)),('7:1',(848,150,0)),('1:0',(338,625,0)),
                       ('6:0',(704,210,0)),('1:0',(294,-27,0))]:
            with self.subTest(k=k,pose=pose):
                self.assertTrue(self.f.preview_move(k,'dock',pose)[2])
        self.assertFalse(self.f.data)

    def test_new_purchase_and_per_lane(self):
        k='7:1'
        self.assertTrue(self.f.route(k)['heat'])
        self.c.unplaced={'heater':[k]}
        self.assertFalse(self.f.route(k)['heat'])
        self.assertIsNone(self.f.pose(k,'drop'))
        self.assertTrue(self.f.route('7:0')['heat'])
        self.c.placing=(k,'heater')
        p,off,error=self.f.preview_move(k,'heater',(300,150,0))
        self.assertFalse(error,error)
        self.assertFalse(off)
        self.assertFalse(self.f.commit(k,p))
        self.c.placing=None
        self.c.unplaced['heater'].clear()
        self.assertTrue(self.f.route(k)['heat'])

    def test_draft_can_detach_just_the_invalid_belt(self):
        k='11:0'
        p=self.f.plan(k)
        p['units']['dock'][1]+=25
        nextp,off,error=self.f.preview_move(k,'mill',(435,440,180),p)
        self.assertFalse(error,error)
        self.assertEqual(off,('paper',))
        self.assertTrue(p['links']['paper'])
        self.assertEqual(nextp['units']['dock'],p['units']['dock'])
        self.assertFalse(nextp['links']['paper'])
        self.assertTrue(all(nextp['links'][key] for key in ('case','sort','check','heat')))
        self.assertNotIn(k,self.f.data)

    def test_placement_menu_installed_or_new(self):
        c=self.c
        called=[]
        c.placement=SimpleNamespace(start=lambda *args:called.append(args))
        self.f.menu(c,'floor_units')[1][0][1]()
        self.f.menu(c,'floor_move')[1][0][1]()
        self.assertEqual(called,[('1:0','separator')])
        c.unplaced={'mill':['1:0']}
        self.f.menu(c,'floor_units')[1][1][1]()
        self.assertEqual(called[-1],('1:0','mill'))

    def test_cleared_floor_and_purchase_draft(self):
        c,f=self.c,self.f
        c.lanes={'0:0':SimpleNamespace(data=SimpleNamespace(piles=[list(p) for p in F.Lobby.CELLS])),
                 '11:0':SimpleNamespace(data=SimpleNamespace(piles=F.L.piles(F.L.ROOMS[10],0)))}
        for k,pos in [('0:0',(1040,175,0)),('11:0',(68,245,0))]:
            with self.subTest(k=k):
                self.assertTrue(f.preview_move(k,'dock',pos)[2])
                for pile in c.lanes[k].data.piles:
                    pile[2]=0
                self.assertEqual(f.preview_move(k,'dock',pos)[2],'')
        k='1:0'
        c.unplaced={'mill':[k]}
        self.assertFalse(f.route(k)['mill'])
        before=f._paths
        c.placing=(k,'mill')
        self.assertFalse(f.preview_move(k,'mill',(435,440,0))[2])
        c.placing=None
        self.assertIs(f._paths,before)
        self.assertFalse(f.route(k)['mill'])

    def test_uninstalled_ghost_does_not_reserve_an_empty_spot(self):
        k='1:0'
        self.c.unplaced={key:[k] for key in F.UNITS if key!='dock'}
        spot=self.f.plan(k)['units']['separator']
        p,off,error=self.f.preview_move(k,'dock',spot)
        self.assertFalse(error,error)
        self.assertFalse(self.f.commit(k,p))
        self.c.placing=(k,'separator')
        self.assertTrue(self.f.preview_move(k,'separator',spot)[2])
        self.assertTrue(self.f.preview_move(k,'separator',(205,150,0))[2])
        self.assertFalse(self.f.preview_move(k,'separator',(315,150,0))[2])

    def test_two_lines_cannot_share_physical_space(self):
        k='7:1'
        self.c.unplaced={key:[k] for key in F.UNITS}
        p,_,error=self.f.preview_move('7:0','dock',(820,50,0))
        self.assertFalse(error,error)
        self.assertFalse(self.f.commit('7:0',p))
        self.c.placing=(k,'case')
        self.assertTrue(self.f.preview_move(k,'case',(288,50,0))[2])

    def test_access_around_an_obstruction_and_closed_lane(self):
        bounds=(0,0,800,900)
        points=[(100,200),(720,800)]
        box=(400,10,0,20,500,'machine',0)
        self.assertTrue(F.accessible(bounds,[box],points))
        self.assertFalse(F.accessible(bounds,[box,(400,650,0,20,760,'machine',0)],points))
        self.assertFalse(F.accessible(bounds,[box,(400,600,0,20,640,'belt',83)],points))
        self.assertTrue(F.accessible(bounds,[box,(400,600,0,20,640,'belt',260)],points))

    def test_service_widths_and_headroom(self):
        bounds=(0,0,800,900)
        points=[(200,400),(600,400)]
        def corridor(width,span,kind='machine',height=0):
            boxes=[(400,y,0,100,900-span,kind,height) for y in (0,900)]
            return F.accessible(bounds,boxes,points,width/2)
        for width in (140,200):
            self.assertFalse(corridor(width,width-1))
            self.assertTrue(corridor(width,width))
            self.assertFalse(corridor(width,width-1,'belt',219))
            self.assertTrue(corridor(width,width-1,'belt',220))

    def test_entrance_board_and_robot_lane_stay_open(self):
        for k,fr in self.f._frames.items():
            with self.subTest(k=k):
                self.c.unplaced={u:list(F.origins()) for u in F.UNITS if u!='dock'}
                if not fr.n:
                    self.assertTrue(self.f.preview_move(k,'dock',(699,510,0))[2])
                    continue
                mid=fr.r['w']/2
                edge=fr.r['d']-fr.r['base']
                board=mid+(145 if fr.reflect else -145)
                y=fr.r['start']-fr.r['base']+fr.r['cols']*7
                for x,v in ((mid,edge-226),(board,edge-90),(210,y)):
                    self.assertTrue(self.f.preview_move(k,'dock',(x,v,0))[2],(k,x,v))

    def test_legacy_narrow_lane_preserves_existing_position(self):
        k='7:0'
        p=self.f.plan(k)
        p['units']['dock']=[950,300,0]
        self.f.data={k:json.loads(json.dumps(p))}
        self.f.restore(self.c)
        self.assertEqual(self.f.plan(k),p)
        self.assertTrue(self.f.validate(k,p))
        self.assertFalse(self.f.commit(k,F.defaults(k)))

    def test_belt_purchase_cannot_route_through_a_column(self):
        k='6:0'
        self.c.levels['belt']=-1
        self.c.unplaced={u:[k] for u in F.UNITS if u not in ('separator','mill')}
        p=self.f.plan(k)
        p['units'].update(separator=[705,55,0],mill=[705,380,0])
        self.assertFalse(self.f.commit(k,p))
        self.c.levels['belt']=0
        self.assertFalse(self.f.route(k)['mill'])
        self.assertEqual(self.f.plan(k),p)
        p['units'].update(separator=[565,55,0],mill=[565,380,0])
        self.assertFalse(self.f.commit(k,p))
        self.assertTrue(self.f.route(k)['mill'])

    def test_first_installation_in_every_lane_and_restore(self):
        import PlantAccess as Access
        c,f=self.c,self.f
        c.lanes={k:SimpleNamespace(data=SimpleNamespace(piles=F.L.piles(fr.r,fr.i)
                       if fr.n else list(F.Lobby.CELLS))) for k,fr in f._frames.items()}
        c.installed=lambda k,u:Access.installed(c,k,u)
        c.unplaced=Access.fresh(c)
        c.pipes=SimpleNamespace(paid=lambda n:True,busy=lambda k:False)
        c.levels['central']=0
        for k in F.origins():
            for key in Access.FIRST:
                self.assertIsNone(f.pose(k,key))
                c.placing=(k,key)
                p,off,error=f.preview_move(k,key,F.defaults(k)['units'][key])
                self.assertFalse(error,(k,key,error))
                self.assertFalse(off,(k,key,off))
                self.assertEqual(f.commit(k,p),'')
                c.placing=None
                c.unplaced[key].remove(k)
                self.assertIsNotNone(f.pose(k,key))
            self.assertEqual(f.set_tube(k),'')
        f.data=json.loads(json.dumps(f.data))
        f.restore(c)
        for k in F.origins():
            self.assertTrue(f.route(k)['tube'])
            self.assertTrue(f.path(k,f.pose(k,'drop'),f.pose(k,'dock')))

    def test_player_and_second_cart_have_priority(self):
        c,f=self.c,self.f
        k='7:0'
        c.g.active=7
        pos=(825,360,0)
        c.g.eye=f._frames[k].world(*pos[:2],157)
        self.assertIn('geri çekil',f.preview_move(k,'dock',pos)[2])
        parked=dict(xy=c.g.eye[:2])
        c.g.eye=f._frames[k].world(574,450,157)
        c.factory=SimpleNamespace(data={'lines':{'7:1':dict(cart=[parked])}})
        self.assertIn('robotu taşı',f.preview_move(k,'dock',pos)[2])


class LayoutChecks(unittest.TestCase):
    def setUp(self):
        self.c = Design()
        self.f = self.c.store

    def test_all_lines(self):
        for k in F.origins():
            with self.subTest(k=k):
                frame = F.Frame(k)
                self.assertEqual(self.f.validate(k, self.f.plan(k)), '')
                self.assertTrue(self.f.route(k)['connected'])
                self.assertTrue(self.f.route(k)['heat'])
                self.assertEqual(self.f._paths[k]['heat'][:2],('heater','separator'))
                self.assertTrue(self.f.route(k)['sort'])
                for key in F.UNITS:
                    pos = self.f.pose(k, key)
                    self.assertLess(math.dist(frame.local(pos), self.f.plan(k)['units'][key][:2]), .01)
                path = self.f.path(k, self.f.pose(k,'drop'), self.f.pose(k,'dock'))
                self.assertTrue(path)
                self.assertEqual(tuple(path[-1]), tuple(self.f.pose(k,'dock')[:2]))
        self.assertEqual(len(list(F.origins())), 19)

    def test_access_before_and_after_belts(self):
        """A clear approach to every output, even with stock left under a new belt."""
        for belt in (-1,0):
            self.c.levels.update(belt=belt,basket=belt)
            for k,frame in self.f._frames.items():
                net=self.f._network(k)
                start=self.f.pose(k,'drop')[:2]
                self.assertFalse(net.blocked(start,start))
                self.assertEqual(self.f.route(k)['heat'],belt>=0)
                self.assertAlmostEqual(math.dist(start,self.f.pose(k,'heater')[:2]),
                                       math.hypot(70,36) if frame.n else 85)
                for node in ('warm','waste','heater','separator','mill','checker','sorter','case'):
                    x,y,z=self.f.pose(k,node)
                    if node in ('warm','waste'):
                        self.assertEqual(z,22 if belt>=0 else 2)
                    def reachable():
                        for r in range(48,CONFIG['line']['reach']+1,24):
                            for a in range(0,360,45):
                                dx,dy=F.rotate(r,0,a)
                                pos=x+dx,y+dy
                                u,v=frame.local(pos)
                                if frame.n and (u<80 or v<frame.bounds[1]+30):
                                    continue
                                if not net.blocked(pos,pos) and net.path(start,pos):
                                    return True
                        return False
                    self.assertTrue(reachable(),(k,belt,node))

    def test_reserve_outputs_and_robot_pocket_before_purchase(self):
        for owned in (set(),{'heater','separator'},{'heater','separator','basket','dock'}):
            self.c.levels=dict.fromkeys(owned,0)
            for k in F.origins():
                self.assertFalse(self.f.validate(k,self.f.plan(k)),(k,owned))
            p=self.f.plan('1:0')
            p['units']['dock']=[315,375,0]
            p['units']['heater']=[385,225,0]
            self.assertIn('çıkışları çakışıyor',self.f.commit('1:0',p))
            p['units']['heater']=[365,276,180]
            self.assertIn('teslim cebinde',self.f.commit('1:0',p))
            self.assertEqual(self.f.plan('1:0'),F.defaults('1:0'))
            p['units']['heater']=[365,306,180]
            self.assertFalse(self.f.validate('1:0',p))

    def test_legacy_layout(self):
        for k in F.origins():
            p=self.f.plan(k)
            del p['units']['heater'],p['links']['heat'],p['bends']['heat']
            if k=='0:0':
                p['units']['mill']=[435,295,0]
            else:
                p['units']['mill'][1]-=25
            p['links']['sort']=False
            self.f.data[k]=p
        self.f.restore(self.c)
        for k in F.origins():
            p=self.f.plan(k)
            self.assertFalse(self.f.validate(k,p))
            self.assertTrue(self.f.route(k)['heat'])
            self.assertFalse(self.f.route(k)['sort'])
            self.assertEqual(p['units']['mill'][1],282 if k=='0:0' else 415)
            pos=self.f.pose(k,'drop')[:2]
            self.assertFalse(self.f._network(k).blocked(pos,pos))
            self.assertTrue(self.f.path(k,pos,self.f.pose(k,'dock')))

    def test_existing_lobby_line_keeps_both_positions_and_belts(self):
        k='0:0'
        p=self.f.plan(k)
        p['units'].update(separator=[435,150,0],mill=[460,295,0])
        self.f.data[k]=json.loads(json.dumps(p))
        self.f.restore(self.c)
        self.assertEqual(self.f.plan(k),p)
        self.assertTrue(self.f.route(k)['mill'])
        self.assertTrue(self.f.route(k)['heat'])
        self.assertTrue(self.f.validate(k,p))
        # A saved line may be brought up to the wider aisle one move at a
        # time. Neither the save loader nor a partial edit may shift its peer.
        for part,pose in [('mill',(500,282,0)),('separator',(435,142,0)),('mill',(460,282,0))]:
            draft,off,error=self.f.preview_move(k,part,pose)
            self.assertFalse(error)
            self.assertFalse(off)
            self.assertFalse(self.f.commit(k,draft))
        self.assertEqual(self.f.plan(k),F.defaults(k))

    def test_heater_move_and_disconnect(self):
        k='1:0'
        p=self.f.plan(k)
        start=self.f.pose(k,'drop')
        p['units']['heater'][1]+=25
        self.assertEqual(self.f.commit(k,p),'')
        self.assertAlmostEqual(math.dist(start,self.f.pose(k,'drop')),25.)
        p['units']['heater'][2]=180
        self.assertTrue(self.f.commit(k,p))
        p['units']['heater'][2]=0
        p['links']['heat']=False
        self.assertEqual(self.f.commit(k,p),'')
        self.assertFalse(self.f.route(k)['heat'])
        self.assertTrue(self.f.route(k)['mill'])
        self.assertTrue(self.f.pose(k,'warm'))
        self.c.levels['heater']=-1
        self.assertIsNone(self.f.pose(k,'warm'))
        self.assertIsNone(self.f.pose(k,'drop'))

    def test_belt_purchase_after_custom_placement(self):
        k='11:0'
        p=self.f.plan(k)
        p['units']['heater']=[310,500,90]
        self.c.levels['belt']=-1
        self.assertFalse(self.f.commit(k,p))
        self.c.levels['belt']=0
        self.assertFalse(self.f.route(k)['heat'])
        self.assertTrue(self.f.pose(k,'warm'))
        for link in ('mill','check','sort','case'):
            self.assertTrue(self.f.route(k)[link])
        self.assertEqual(self.f.plan(k),p)
        self.c.g.active=11
        self.assertIn('engelli',self.f.menu(self.c,'floor_links')[1][-1][0])
        p['units']['heater']=[300,150,0]
        self.assertFalse(self.f.commit(k,p))
        self.assertTrue(self.f.route(k)['heat'])

    def test_curves(self):
        ninety = F.smooth([(0,0,0),(0,185,0),(250,185,0)])
        self.assertIn((0,110,0), ninety)
        self.assertAlmostEqual(ninety[-2][0],75)
        with self.assertRaises(ValueError):
            F.smooth([(0,0,0),(0,60,0),(250,60,0)])
        with self.assertRaises(ValueError):
            F.smooth([(0,0,0),(150,0,50)])
        self.assertTrue(F.smooth([(0,0,0),(200,0,50)]))
        with self.assertRaises(ValueError):
            F.smooth([(0,0,0),(180,0,0),(0,0,0)])

    def test_lobby_aisles(self):
        k='0:0'
        self.f.path(k,self.f.pose(k,'dock'),self.f.pose(k,'drop'))
        network=self.f._net[0]
        for pt in ('dock','drop'):
            pos=self.f.pose(k,pt)[:2]
            self.assertFalse(network.blocked(pos,pos))
        for path in [
                [(-125,-19),(-125,91),(460,91)],[(0,91),(2208,91)],
                [(0,-366),(2208,-366)],[(460,-366),(460,91),(458,139),(680,139)],
                [(1420,91),(1420,-366),(1420,-620)]]:
            for a,b in zip(path,path[1:]):
                self.assertFalse(network.blocked(a,b))
        frame=F.Frame(k)
        for key,unit in self.f.plan(k)['units'].items():
            poly=[frame.world(x,y)[:2] for x,y in F.polygon(unit,*F.UNITS[key][3:])]
            for x,y,w,h in frame.architecture():
                self.assertFalse(F.overlaps(poly,F.polygon((x,y,0),w,h)),key)

    def test_all_sources(self):
        """Validate every pile from either bank side and both cart starting positions."""
        for k,fr in self.f._frames.items():
            net=self.f._network(k)
            dock,drop=(self.f.pose(k,s)[:2] for s in ('dock','drop'))
            targets=set()
            cells=self.f._piles[k] if fr.n else F.Lobby.CELLS
            for i in range(len(cells)):
                for source in (dock,drop,(0,-300),(0,150)):
                    targets.add(self.f.source(k,i,source))
            if not fr.n:
                self.assertEqual(len(targets),182)
            prior=dock
            for target in sorted(targets):
                for start in (dock,drop,prior):
                    path=self.f.path(k,start,target)
                    self.assertTrue(path,(k,start,target))
                    self.assertEqual(path[-1],target)
                    for a,b in zip([start]+path,path):
                        self.assertFalse(net.blocked(a,b),(k,a,b))
                prior=target

    def test_automatic_corners(self):
        k='11:0'
        p=self.f.plan(k)
        for turn in range(0,105,15):
            p['units']['mill']=[*F.point([435,400,-turn],0,205),-turn]
            self.assertEqual(self.f.commit(k,p),'')
            nodes=self.f._paths.get(k) or F.geometry(F.Frame(k),p,self.f._owned())
            if turn:
                self.assertGreater(len(nodes['paper'][2]),2)
        p['bends']['paper']=[[435,400,83]]
        p['units']['mill'][2]=90
        self.assertTrue(self.f.commit(k,p))

    def test_unlocked_and_disconnection(self):
        self.c.levels.clear()
        self.assertFalse(self.f.route('1:0')['connected'])
        self.assertIsNone(self.f.pose('1:0','mill'))
        self.c.levels.update(separator=0, belt=0, mill=0)
        self.assertTrue(self.f.route('1:0')['connected'])
        self.assertFalse(self.f.route('1:0')['check'])
        p = self.f.plan('1:0')
        p['links']['paper'] = False
        self.assertEqual(self.f.commit('1:0', p), '')
        self.assertFalse(self.f.route('1:0')['connected'])

    def test_edit(self):
        original = json.dumps(self.f.data)
        bad = self.f.plan('1:0')
        bad['units']['mill'] = list(bad['units']['checker'])
        self.assertTrue(self.f.commit('1:0',bad))
        self.assertEqual(json.dumps(self.f.data), original)
        bad['units']['mill'][0] = 150
        self.assertTrue(self.f.commit('1:0',bad))
        p = self.f.plan('7:1')
        p['units']['mill'][1] -= 25
        self.c.busy = True
        self.assertTrue(self.f.commit('7:1',p))
        self.c.busy = False
        old = self.f.pose('7:1','mill')
        self.assertEqual(self.f.commit('7:1',p), '')
        self.assertAlmostEqual(math.dist(old,self.f.pose('7:1','mill')),25)
        self.f.data = json.loads(json.dumps(self.f.data))
        self.f.restore(self.c)
        self.assertEqual(self.f.plan('7:1'), p)

    def test_flow(self):
        self.c.levels['sorter'] = 2
        self.assertFalse(self.f.route('1:0')['sort'])
        self.c.levels['sorter'] = 3
        self.assertTrue(self.f.route('1:0')['sort'])
        self.c.levels['checker'] = -1
        self.assertFalse(self.f.route('1:0')['sort'])
        self.assertTrue(self.f.route('1:0')['case'])

    def test_split_merge(self):
        for k in ('1:0','7:0','14:1'):
            p=self.f.plan(k)
            p['twins']=['paper']
            self.assertEqual(self.f.commit(k,p),'')
            self.assertEqual(self.f.route(k)['paper_lanes'],2)
            pair=F.bifurcate('paper',self.f._paths[k]['paper'][2])
            self.assertEqual(pair[0][0],pair[1][0])
            self.assertEqual(pair[0][-1],pair[1][-1])
            self.assertGreater(math.dist(pair[0][2],pair[1][2]),60)
            p['twins']=['check']
            self.assertNotEqual(self.f.commit(k,p),'')

    def test_both_products(self):
        k='11:0'
        p=self.f.plan(k)
        p['units'].update(separator=[560,150,0],mill=[560,440,0],
                          checker=[550,-130,0],sorter=[405,-130,0],case=[288,-130,0])
        p['twins']=list(F.LINKS)
        self.assertEqual(self.f.commit(k,p),'')
        route=self.f.route(k)
        self.assertEqual((route['paper_lanes'],route['stamp_lanes']),(2,2))

    def test_turn_and_climb(self):
        p=self.f.plan('11:0')
        p['units']['mill']=[630,460,-90]
        p['bends']['paper']=[[435,460,83]]
        self.assertEqual(self.f.commit('11:0',p),'')
        p['units']['mill']=[435,642,0]
        p['bends']['paper']=[[435,373,120]]
        self.assertEqual(self.f.commit('11:0',p),'')
        p['bends']['paper'][0][2]=152
        self.assertNotEqual(self.f.commit('11:0',p),'')

    def test_robot_path(self):
        k='11:0'
        fr=F.Frame(k)
        a=fr.world(605,270)
        b=fr.world(100,270)
        path=self.f.path(k,a,b)
        self.assertTrue(path)
        prev=a[:2]
        for pt in path:
            self.assertFalse(self.f._net[11].blocked(prev,pt))
            prev=pt
        self.assertEqual(path[-1],b[:2])

    def test_menu(self):
        p=self.c
        p.page='floor'
        for i in (0,1,2):
            self.f.menu(p,p.page)[1][i][1]()
        # One step toward the back wall.
        self.assertEqual(self.f._draft['units']['mill'],[435,415,0])
        self.assertEqual(self.f.plan('1:0')['units']['mill'],[435,440,0])
        self.f._apply(p)
        self.assertEqual(self.f.plan('1:0')['units']['mill'],[435,415,0])
        self.assertEqual((p.page,p.history),('floor',[]))

    def test_controls(self):
        c,f=self.c,self.f
        c.g.active=11
        f.menu(c,c.page)
        f._unit(c,'mill')
        f._shift(a=1)
        self.assertEqual(f._draft['units']['mill'][2],15)
        self.assertEqual(f.validate('11:0',f._draft),'')
        f._shift(a=-1)
        f._grid()
        f._shift(y=-1)
        self.assertEqual(f._draft['units']['mill'][1],435)
        f._discard(c)
        f.menu(c,c.page)
        self.assertEqual(f._draft['units']['mill'][1],440)
        f._select(c,'paper')
        f._bend(c,0)
        f._shift(x=1)
        f._align()
        self.assertAlmostEqual(f._draft['bends']['paper'][0][0],435.)
        f._remove(c)
        self.assertEqual(f._draft['bends']['paper'],[])
        self.assertEqual(c.page,'floor_route')
        f._toggle()
        f._bend(c,0)
        self.assertEqual(c.page,'floor_route')


class Shape:
    def __init__(self,pos=(0,0,0)):
        self.static_mesh_component=self
        self.location=pos
        self.orientation=(0,0,0)
        self.hidden=True
        self.solid=False
        self.mesh='kit'
        self.mat='black'
    def get_actor_location(self):
        x,y,z=self.location
        return SimpleNamespace(x=x,y=y,z=z)
    def get_actor_rotation(self):
        return SimpleNamespace(yaw=0,pitch=0,roll=0)
    def set_actor_enable_collision(self,value):
        self.solid=value
    def set_actor_scale3d(self,xyz):
        self.scale=xyz
    def set_static_mesh(self,mesh):
        self.mesh=mesh
    def create_dynamic_material_instance(self,index,sheet):
        self.params={}
        return self
    def set_vector_parameter_value(self,key,value):
        self.params[key]=value
    def set_scalar_parameter_value(self,key,value):
        self.params[key]=value
    def set_material(self,_,mat):
        self.mat=mat
    def get_editor_property(self,_):
        return self.mesh
    def get_material(self,_):
        return self.mat


def place(a,pos,*angles):
    a.location=pos
    a.orientation=angles


def show(a,value,collide=False):
    a.hidden=not value
    if collide:
        a.solid=value


class SceneChecks(unittest.TestCase):
    def test_kit_and_map(self):
        c=Design()
        pool=[Shape() for _ in range(450)]
        c.hud=SimpleNamespace(sheet='Ledger')
        c.pool=lambda name,i:pool[i]
        c.g=SimpleNamespace(active=1,eye=(0,0,10),pitch=0.,yaw=0.,ui=True,
                            actors={},furnished=True,runs={})
        f=c.store
        for key,frame in f._frames.items():
            if frame.n:
                line=SimpleNamespace(data=SimpleNamespace(belt=None),belt=Shape(),staged=False,queue=[Shape()])
                c.g.runs.setdefault(frame.n,[]).append(line)
                name='l%d_%d_e_'%(frame.n,frame.i)
                pos=frame.world(255,0)
                for part in ('mill','belt','dock','checker','sorter'):
                    c.g.actors[name+'kit_'+part+'_iron']=Shape(pos)
                for i in (2,25,38,57,86,100):
                    c.g.actors[name+str(i)]=Shape(pos)
        def asset(x):
            if '/PostalRobots/' in x or '/Quantities/' in x:
                obj=Shape()
                obj.asset=x.rsplit('/',1)[1]
                return obj
            return x
        ue=SimpleNamespace(load_asset=asset,Vector=lambda *v:v,LinearColor=lambda *v:v,
                           log=lambda s:None,log_warning=self.fail)
        modules={'unreal':ue,'ShiftRoute':SimpleNamespace(put=place,show=show),
                 'CampaignHUD':SimpleNamespace(TABLE={}),
                 'ShiftPlay':SimpleNamespace(point=lambda e,p,y,x,u,v:(x,u,v))}
        with patch.dict(sys.modules,modules),patch.object(Cassette,'fit',lambda a:setattr(a,'mesh','case')):
            sys.modules.pop('FloorArt',None)
            stock=c.levels
            c.levels={}
            f.tick(c,.01)
            self.assertTrue(all(a.hidden and not a.solid for a in c.g.actors.values()))
            c.levels=stock
            mill=c.g.actors['l7_1_e_kit_mill_iron']
            hull=c.g.actors['l7_1_e_86']
            start=mill.location
            p=f.plan('7:1')
            p['units']['mill'][1]-=25
            self.assertFalse(f.commit('7:1',p))
            for n in range(15):
                c.g.active=n
                f.menu(c,c.page)
                f.tick(c,.01)
                self.assertLess(f.art.count,len(pool))
                self.assertTrue(f.art.card)
                self.assertEqual(sum(row[-1] is None for row in f.art.card),10)
                self.assertTrue(all(not a.solid for a,*_ in f.art.card))
                self.assertEqual(len(f.art.order),len(c.g.runs[n]) if n else 1)
                for origin,frame,_,_ in f.art.order:
                    case,=f.art.pickups[origin,'case']
                    self.assertEqual(case.mesh,'case')
                    self.assertFalse(case.solid)
                    x,y,angle=f.plan(origin)['units']['case']
                    self.assertEqual(case.location,frame.world(x,y,82.+Cassette.HEIGHT*.5))
                    self.assertEqual(case.orientation[0],frame.angle(angle))
            self.assertAlmostEqual(math.dist(start,mill.location),25)
            self.assertTrue(hull.solid and not hull.hidden)
            self.assertFalse(mill.solid or mill.hidden)
            c.page=None
            c.g.active=7
            c.g.runs[7][1].data.belt=.5
            f.tick(c,.01)
            self.assertFalse(f.art.card)
            self.assertTrue(any(not a.hidden for a,*_ in f.art.visuals))
            lines={k:dict(warm=[],paper=0,cart=[],hopper=[],ready=[],waste=0) for k in F.origins()}
            c.factory=SimpleNamespace(data=dict(lines=lines))
            c.levels['belt']=-1
            f.tick(c,.01)
            self.assertEqual(len(f.art.drops),4)
            for out in f.art.drops:
                self.assertFalse(out['basket'])
                self.assertTrue(all(a.hidden and not a.solid for a in out['stack']))
            for line in lines.values():
                line.update(warm=[1]*12,paper=12)
            f.tick(c,.01)
            for out in f.art.drops:
                self.assertGreater(out['stack'][-1].location[2],70.)
            f.tick(c,.5)
            for out in f.art.drops:
                self.assertLess(out['stack'][-1].location[2],6.)
            c.levels['basket']=0
            for line in lines.values():
                line.update(warm=[1]*48,paper=48)
            c.page='floor'
            for room in range(15):
                c.g.active=room
                f.menu(c,c.page)
                f.tick(c,.01)
                for out in f.art.drops:
                    self.assertTrue(out['basket'])
                    self.assertEqual(out['stack'][0].mesh.asset,'SM_Spent')
                    self.assertEqual(out['stack'][1].mesh.asset,'SM_WarmLetter' if out['kind']=='warm' else 'SM_SpentLetter')
                    self.assertGreater(out['stack'][-1].location[2],23.)
                    self.assertLess(out['stack'][-1].location[2],27.)
                    self.assertTrue(all(not a.hidden and not a.solid for a in out['basket']+out['stack']))
            c.levels['belt']=4
            f.tick(c,.01)
            for out in f.art.drops:
                self.assertTrue(out['linked'])
                self.assertTrue(all(not a.hidden and not a.solid for a in out['basket']+out['stack']))
            for line in lines.values():
                line.update(warm=[],paper=0)
            f.tick(c,.01)
            for out in f.art.drops:
                self.assertTrue(all(a.hidden and not a.solid for a in out['basket']+out['stack']))
            c.page=None
            c.levels={}
            F.FloorPlan(c).tick(c,.01)
            self.assertTrue(all(a.hidden and not a.solid for a in pool))
            c.levels=stock
            F.FloorPlan(c).tick(c,.01)
            self.assertEqual(mill.location,start)


class PhysicalPorts(unittest.TestCase):
    def setUp(self):
        from PortLink import Ports
        from unittest.mock import Mock
        from PlacementCheck import navigation
        self.c=c=Design()
        self.f=c.floor=c.store
        navigation(c)
        c.g.active=1
        c.g.sound=Mock()
        c.ports=SimpleNamespace(focus=None)
        c.installed=lambda k,t:t in F.UNITS
        c.levels['central']=0
        self.paid=True
        c.pipes=SimpleNamespace(paid=lambda n:self.paid,busy=lambda k:False)
        self.link=c.link=Ports(c)
        self.k='1:0'
        c.floor.data[self.k]=F.defaults(self.k)

    def port(self,unit,kind,item,origin=None):
        return SimpleNamespace(origin=origin or self.k,unit=unit,kind=kind,item=item)

    def choose(self,unit,kind,item,origin=None):
        self.c.ports.focus=self.port(unit,kind,item,origin)
        self.link.control({'LeftMouseButton'},set())

    def click(self,index):
        self.link.menu(self.c.page)[1][index][1]()

    def test_all_physical_pairs(self):
        from PortLink import OUTLETS
        for (unit,item),destinations in OUTLETS.items():
            for target,belt in destinations.items():
                with self.subTest(src=unit,dst=target):
                    plan=F.defaults(self.k)
                    plan['links'][belt]=False
                    if belt=='check':
                        plan['links']['sort']=False
                    if belt in ('sort','check'):
                        plan['links']['case']=False
                    if belt=='case':
                        plan['links']['sort']=unit=='sorter'
                        plan['links']['check']=unit!='separator'
                    self.f.data[self.k]=plan
                    self.f._dirty()
                    self.assertTrue(self.link.start())
                    self.choose(unit,'output',item)
                    self.choose(target,'input',item)
                    self.assertEqual(self.c.page,'port_review')
                    self.assertFalse(self.f.plan(self.k)['links'][belt])
                    self.click(0)
                    self.assertFalse(self.link.active,getattr(self.c,'last',''))
                    self.f.route(self.k)
                    self.assertEqual(self.f._paths[self.k][belt][:2],(unit,target))

    def test_incompatible_and_cross_lane_then_cancel(self):
        self.c.g.active=7
        self.assertTrue(self.link.start(self.port('separator','socket','paper','7:0')))
        self.choose('case','input','stamp','7:0')
        self.assertIn('uygun',self.link.reason)
        self.choose('mill','input','paper','7:1')
        self.assertIn('hattın',self.link.reason)
        self.link.back()
        self.assertIsNone(self.link.source)
        self.link.back()
        self.assertFalse(self.link.active)
        self.assertNotIn('7:0',self.f.data)

    def test_link_removal_does_not_redirect_to_raw_sales(self):
        self.assertTrue(self.link.start(self.port('separator','socket','stamp')))
        self.choose('checker','input','stamp')
        self.click(1)
        self.assertEqual(self.c.page,'port_confirm')
        self.assertEqual(set(self.link.dropped),{'check','sort','case'})
        self.assertTrue(self.f.route(self.k)['case'])
        self.link.back()
        self.assertEqual(self.c.page,'port_review')
        self.click(1)
        self.click(1)
        route=self.f.route(self.k)
        self.assertFalse(route['case'] or route['check'] or route['sort'])
        self.assertTrue(route['mill'] and route['heat'])

    def test_unpurchased_machines_keep_their_default_switches(self):
        self.c.levels['checker']=self.c.levels['sorter']=-1
        self.link.start(self.port('separator','socket','stamp'))
        self.choose('case','input','stamp')
        self.assertEqual(self.f._draft,self.f.plan(self.k))
        self.assertTrue(self.link.linked)
        self.link.cancel()

    def test_redirect_requires_confirmation_and_can_be_cancelled(self):
        self.link.start(self.port('separator','socket','stamp'))
        self.choose('case','input','stamp')
        self.click(0)
        self.assertEqual(self.c.page,'port_confirm')
        self.assertEqual(set(self.link.dropped),{'check','sort','case'})
        self.link.cancel()
        self.assertEqual(self.f._paths[self.k]['case'][:2],('sorter','case'))
        self.assertEqual(self.f.plan(self.k),F.defaults(self.k))

    def test_terminal_purchase_required_and_busy_line_rejected(self):
        self.paid=False
        self.link.start(self.port('case','socket','case'))
        self.choose('terminal','input','case')
        self.assertIn('oda',self.link.reason)
        self.paid=True
        self.choose('terminal','input','case')
        self.assertEqual(self.c.page,'port_review')
        self.c.busy=True
        self.click(0)
        self.assertFalse(self.f.route(self.k)['tube'])
        self.link.cancel()
        self.assertIsNone(self.f._draft)

    def test_route_edit_remains_a_draft(self):
        self.link.start(self.port('separator','socket','paper'))
        self.choose('mill','input','paper')
        self.click(0)
        self.assertEqual(self.c.page,'floor_route')
        self.f._bend(self.c,0)
        self.assertTrue(self.f._draft['bends']['paper'])
        self.link.back()
        self.link.back()
        self.assertEqual(self.c.page,'port_review')
        self.assertFalse(self.f.plan(self.k)['bends']['paper'])
        self.link.cancel()
        self.assertFalse(self.f.plan(self.k)['bends']['paper'])


if __name__ == '__main__':
    unittest.main()
