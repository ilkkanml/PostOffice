# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does one visible bundle per receiving tray account for the real stock?
import sys
from types import SimpleNamespace as S
from unittest import TestCase
from unittest.mock import patch
from FloorPlan import Frame, defaults, point
from CampaignStore import CONFIG
import HopperArt as H
import MailTray as Tray


class Actor:
    def __init__(self):
        self.static_mesh_component=self
        self.updates=0
        self.visible=True
    def set_static_mesh(self,mesh):
        self.mesh=mesh
    def set_material(self,*args):
        pass
    def get_component_by_class(self,cls):
        return S(set_text=lambda *a:None,set_world_size=lambda *a:None)
    def set_actor_scale3d(self,scale):
        self.scale=scale
        self.updates+=1


class HopperCheck(TestCase):
    def setUp(self):
        def set_pose(a,p,yaw=0,*angles):
            a.pose=(p,yaw)
        def asset(name):
            return S(name=name,get_material=lambda i:None)
        routes=S(put=set_pose,show=lambda a,value:setattr(a,'visible',value))
        modules={'unreal':S(Vector=lambda *v:v,load_asset=asset),
                 'ShiftRoute':routes,'ShiftPlay':S(point=lambda p,a,b,x,y,z:(x,y,z))}
        modules['unreal'].TextRenderComponent=object
        H.mesh.cache_clear()
        self.addCleanup(H.mesh.cache_clear)
        Tray.mesh.cache_clear()
        self.addCleanup(Tray.mesh.cache_clear)
        fake=patch.dict('sys.modules',modules)
        fake.start()
        self.addCleanup(fake.stop)
        self.line=dict(hopper=[],ready=[],waste=0)
        self.plant=S(data={'lines':{'0:0':self.line}},handling={})
        self.c=S(factory=self.plant,level=lambda k:0)
        self.actors=[]
        def make():
            actor=Actor()
            self.actors.append(actor)
            return actor
        self.art=S(_actor=make)

    def build(self,origin='0:0',owned=('heater','separator','mill')):
        self.plant.data['lines'][origin]=self.line
        return H.build(self.art,self.c,origin,Frame(origin),defaults(origin),owned)

    def test_volume_tracks_real_stock_and_stays_on_sill(self):
        records=self.build()
        self.assertEqual(len(self.actors),3)
        for record in records:
            H.update(record,self.c)
        self.assertFalse(any(a.visible for a in self.actors))
        for tier,limit in enumerate(CONFIG['line']['hopper']):
            self.c.level=lambda k:tier
            old=0.
            for count in (1,2,8,limit//2,limit):
                self.line.update(hopper=[9]*count,ready=[7]*count,waste=count)
                for record in records:
                    H.update(record,self.c)
                self.assertTrue(all(a.visible for a in self.actors))
                h=self.actors[0].scale[2] if count>1 else .18
                self.assertGreater(h,old)
                old=h
                if count>1:
                    for actor,base in zip(self.actors,(83.2,93.16,82.08)):
                        self.assertAlmostEqual(actor.pose[0][2]-actor.scale[2]/2,base,delta=.06)
                    self.assertTrue(self.actors[-1].mesh.name.endswith('SM_Spent'))
                    self.assertLess(self.actors[-1].scale[2]+82.08,90.)
            changes=[a.updates for a in self.actors]
            for record in records:
                H.update(record,self.c)
            self.assertEqual(changes,[a.updates for a in self.actors])
        self.line.update(hopper=[],ready=[],waste=0)
        for record in records:
            H.update(record,self.c)
        self.assertFalse(any(a.visible for a in self.actors))

    def test_mirrored_rotation_no_ghosts_and_no_actor_when_uninstalled(self):
        self.assertFalse(self.build(owned=()))
        frame=Frame('14:1')
        plan=defaults(frame.origin)
        unit=plan['units']['heater']
        unit[2]=75
        self.plant.data['lines'][frame.origin]=self.line
        self.line['hopper']=[0]*12
        record,=H.build(self.art,self.c,frame.origin,frame,plan,{'heater'})
        self.plant.handling[258]=S(key=frame.origin,event=(0,0,12,None,None,False))
        H.update(record,self.c)
        self.assertFalse(self.actors[0].visible)
        self.plant.handling.clear()
        H.update(record,self.c)
        p,yaw=self.actors[0].pose
        self.assertEqual(p[:2],frame.world(*point(unit,-36,0))[:2])
        self.assertEqual(yaw,frame.angle(75))
        self.assertEqual(len(self.line['hopper']),12)
        self.art._actor=lambda:None
        self.assertFalse(self.build())

    def counter(self):
        from CounterArt import CounterArt
        self.slots={}
        def pool(group,i):
            return self.slots.setdefault((group,i),Actor())
        d=dict(hand=[],waiting=[],queue=[],store={})
        game=S(furnished=True,active=0,pitch=-60,yaw=90,eye=(0,0,0),order=False,
               flying=False,sale=S(busy=False),ui=True,till=S(count=1,capacity=30),
               hand_prints=[object()])
        self.c=S(g=game,level={'bag':6,'sorter':0,'checker':0}.get,
                 value={'tray':4,'bag':30}.get,pool=pool,day_paused=False,
                 page=None,trade=S(data=d),factory=self.plant)
        return CounterArt(self.c)

    def test_bag_fan_rises_after_tenth_and_stays_inside_pool(self):
        view=self.counter()
        positions=[]
        for n in (1,5,10,20,30):
            self.c.g.till.count=n
            view._bag(self.c)
            visible=[a for (k,i),a in self.slots.items() if a.visible and a.mesh.name.endswith('StampSlip')]
            self.assertEqual(len(visible),min(10,n))
            self.assertLessEqual(view.visibility[539],575)
            positions.append(visible[0].pose[0][-1])
        self.assertEqual(sorted(set(positions)),positions)
        self.c.g.sale.busy=True
        view._bag(self.c)
        self.assertFalse(any(a.visible for a in self.slots.values()))

    def test_tray_count_above_eight_and_identity_of_empty_mail(self):
        view=self.counter()
        self.plant.data['carry']={'warm':[]}
        for kind in ('warm','paper'):
            heights=[]
            for n in (1,8,9,20,30,40):
                self.plant.data['carry']['warm']=[300]*n if kind=='warm' else []
                self.plant.carry=lambda:(kind,n)
                view._load(self.c)
                models=[a.mesh.name for a in self.slots.values() if a.visible]
                self.assertEqual(any(m.endswith('StampSlip') for m in models),kind=='warm')
                self.assertTrue(self.slots['extra',575].mesh.name.endswith('Cradle'))
                self.assertEqual(sum(int(m.split('SM_Mail')[1]) for m in models if 'SM_Mail' in m),n-1)
                first=next(a for a in self.slots.values() if a.visible and a.mesh.name.endswith('Cube'))
                heights.append(first.pose[0][-1])
                self.assertLessEqual(view.visibility[575],582)
            self.assertEqual(sorted(set(heights)),heights)

    def test_small_scanner_displays_two_separate_stacks_with_no_stale_face(self):
        view=self.counter()
        d=self.c.trade.data
        d.update(queue=[301]*10,waiting=[1]*3)
        view._stations(self.c)
        self.assertLessEqual(view.visibility[500],539)
        def heights():
            return [a.scale[-1] for (k,i),a in self.slots.items()
                    if k=='extra' and a.visible and a.mesh.name.endswith('SM_Stamps')]
        first=heights()
        self.assertEqual(len(first),2)
        d['queue'].pop()
        view._stations(self.c)
        self.assertLess(heights()[0],first[0])
        d['counter']='2:0'
        view._stations(self.c)
        self.assertFalse(heights())
