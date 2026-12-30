# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do visible bundles follow only the inventory at the till?
from copy import deepcopy
from types import SimpleNamespace as S
from unittest import TestCase
from unittest.mock import patch
import TillBundles as B
from ShiftTillArt import TRAY


class Bundles(TestCase):
    def test_fan_and_bounded_stacks(self):
        self.assertFalse(B.layout(0,()))
        for n in range(1,6):
            fan=B.layout(n,(0,0,0,0))
            self.assertEqual(len(fan),n)
            self.assertEqual(len({r[0] for r in fan}),n)
            self.assertFalse(any(r[4] for r in fan))
        for n,size in ((6,1),(250,1),(251,2),(499,2),(501,3),(750,3),(1000,4),(40000,4)):
            piles=B.layout(n,(0,0,0,0))
            self.assertEqual(len(piles),size)
            self.assertTrue(all(abs(x)+3.4<14 and abs(y)+3.4<7 and h<4.8
                                for x,y,z,yaw,h,motif in piles))
        self.assertGreater(B.layout(250,())[0][4],B.layout(90,())[0][4])
        self.assertEqual(B.layout(1000,()),B.layout(50000,()))
        self.assertEqual([r[5] for r in B.layout(1000,(250,)*4)],[0,1,2,3])

    def test_only_delivered_and_unreserved_at_rest(self):
        data=dict(raw=[100,103],store={'till':[0,3,0,0],'desk':[80]*4},
                  hand=[dict(id=5,n=90)],jobs=[dict(ready=[40,50,10,10])])
        before=deepcopy(data)
        self.assertEqual(B.delivered(data),(5,(0,3,0,0)))
        self.assertEqual(data,before)
        self.assertTrue(all(0<=r[5]<4 for r in B.layout(*B.delivered(data))))

    def test_waiting_quote_cancel_and_sale(self):
        def actor():
            a=S(visible=False)
            a.static_mesh_component=S(set_static_mesh=lambda m:None,set_material=lambda *args:None)
            a.set_actor_enable_collision=lambda v:self.assertFalse(v)
            a.set_actor_scale3d=lambda xyz:setattr(a,'scale',xyz)
            return a
        actors={i:actor() for i in range(233,242)}
        paper=actor()
        art=B.Tray(paper,lambda a,xyz,*angles:setattr(a,'pos',xyz),
                   lambda a,on:setattr(a,'visible',on))
        data=dict(raw=[105],store={'till':[0]*4})
        c=S(pool=lambda group,i:actors[i],trade=S(data=data))
        g=S(prints=S(stack=lambda a,i:setattr(a,'motif',i)))
        def visible():
            return sum(a.visible for a in (*actors.values(),paper))
        mesh=S(get_material=lambda i:'paper')
        with patch.dict('sys.modules',unreal=S(load_asset=lambda path:mesh,Vector=lambda *v:v)):
            art.rest(g,c)
            self.assertEqual((visible(),paper.pos,paper.motif),(1,TRAY,0))
            art.start(g,c,dict(n=1000,plain=[250]*4,total=1530),0)
            art.present(1.)
            self.assertEqual(visible(),8)
            art.present(0.)
            art.clear()
            art.rest(g,c)
            self.assertEqual(visible(),1)
            data['raw'].clear()
            art.rest(g,c)
            self.assertFalse(visible())
            art.start(g,c,dict(n=5,plain=[0]*4,total=6),0)
            art.present(1.)
            self.assertEqual(visible(),5)
            art.pay(.5)
            art.pay(1.)
            self.assertFalse(visible())
            art.start(g,c,dict(n=1,plain=[0,1,0,0],total=1),1)
            art.present(1.)
            self.assertEqual((visible(),paper.pos,paper.motif),(1,TRAY,1))
            art.clear()
            self.assertFalse(visible())
