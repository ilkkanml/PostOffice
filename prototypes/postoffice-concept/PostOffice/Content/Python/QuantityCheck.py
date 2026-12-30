# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do previews account for the actual queue without moving any stock?
import copy
from unittest import TestCase
import PostalCassette as case


class Preview(TestCase):
    def test_paper_bed_and_headroom(self):
        for cap in (64,128,256,512,1024):
            sizes=[case.depth(n,cap) for n in range(cap+1)]
            slots=[case.wells(n,cap) for n in range(cap+1)]
            self.assertEqual((slots[0],slots[1],slots[cap//2],slots[cap]),(0,1,3,6))
            self.assertEqual(slots,sorted(slots))
            self.assertEqual(sizes[0],0)
            self.assertTrue(all(a<b for a,b in zip(sizes,sizes[1:])))
            self.assertAlmostEqual(sizes[cap//2],case.depth(32,64))
            self.assertLess(case.BED+sizes[-1]*1.002,2.64)

    def test_cases_stay_at_their_own_capacity(self):
        boxes=[dict(n=64,cap=64,sealed=True),dict(n=6,cap=128,sealed=True),
               dict(n=32,cap=256,sealed=False)]
        before=copy.deepcopy(boxes)
        self.assertEqual(case.rack_view(boxes),(3,32,256))
        self.assertEqual(case.rack_view(boxes,1),(2,32,256))
        self.assertEqual(case.rack_view(boxes,3),(0,0,1))
        self.assertEqual(case.rack_view([]),(1,0,1))
        self.assertEqual(case.rack_view([dict(n=4,cap=5,bag=True)]),(1,0,1))
        self.assertEqual(boxes,before)

    def test_hand_uses_transit_not_first_visible_station(self):
        data=dict(transit={'28':dict(n=3,cap=64,raw=[42,42,42])},hand=[dict(id=28)])
        self.assertEqual(case.held(data),(3,64))
        data['hand']=[dict(id=37)]
        self.assertIsNone(case.held(data))

    def test_transfer_releases_only_the_claimed_stack(self):
        from types import SimpleNamespace as S
        from unittest.mock import patch
        import sys
        k='0:0'
        art=S(_actor=lambda:S(visible=True),pickups={})
        queue=[dict(n=64,cap=64),dict(n=64,cap=64),dict(n=9,cap=64)]
        c=S(trade=S(data={'out':{k:queue}}),seller=S(art=S(lifting={})))
        route=S(show=lambda a,b:setattr(a,'visible',b),put=lambda a,p,yaw:setattr(a,'p',p))
        with patch.dict(sys.modules,ShiftRoute=route),patch.object(case,'fit'),patch.object(case,'insert',return_value=-1):
            rack=case.Rack(art,k,(0,0,85),0)
            rack.update(c)
            self.assertEqual([a.p[2] for a in rack.shells if a.visible],[85,91,97])
            c.seller.art.lifting[k]=2
            rack.update(c)
            self.assertEqual(sum(a.visible for a in rack.shells),1)
            self.assertEqual(rack.last,(1,9,64))
            self.assertEqual(rack.paper.p[2],84)
            self.assertEqual(len(queue),3)
            c.seller.art.lifting.clear()
            queue.clear()
            rack.sliding=True
            rack.update(c)
            self.assertFalse(any(a.visible for a in [*rack.shells,rack.paper]))
            rack.sliding=False
            rack.update(c)
            self.assertTrue(rack.shells[0].visible)
            self.assertFalse(rack.paper.visible)
