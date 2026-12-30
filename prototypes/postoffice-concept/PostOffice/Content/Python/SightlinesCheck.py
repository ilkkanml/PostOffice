# PROTOTYPE - NOT FOR PRODUCTION
"""Spatial regressions at the 14 thresholds, independent of Unreal."""
from types import SimpleNamespace
import unittest
import ShiftLayout as layout
import Sightlines
from PortFocus import _active


class SightlineChecks(unittest.TestCase):
    def setUp(self):
        actors={'cp_'+k+str(n-1):object() for k,(_,n) in Sightlines.POOLS.items()}
        self.g=SimpleNamespace(actors=actors,active=0,eye=(0,0,168))
        self.unlocked=14

    def test_same_geometry_across_every_threshold(self):
        for r in layout.ROOMS:
            with self.subTest(room=r['n']):
                for dx in (-45,0,45):
                    ids=[]
                    for t in (-110,-7,7,110):
                        self.g.active=r['n'] if t>0 else 0
                        self.g.eye=(r['centre']+dx,r['edge']+t*r['side'],168)
                        zones=Sightlines.zones(self)
                        self.assertTrue({0,r['n']}<=zones)
                        ids.append(zones)
                    self.assertEqual(len(set(ids)),1)

    def test_locked_rooms_and_corridor_partition(self):
        for r in layout.ROOMS:
            self.g.eye=layout.entry(r)[:2]+(168,)
            self.unlocked=r['n']-1
            self.assertTrue(all(n<=self.unlocked for n in Sightlines.zones(self)))
        self.unlocked=14
        for x in range(0,layout.END,20):
            for y in layout.AXES:
                self.g.eye=x,y,168
                visible=Sightlines.zones(self)
                lanes=1+sum(r['lanes'] for r in layout.ROOMS if r['n'] in visible)
                self.assertLessEqual(lanes,6)
                if x>=2800:
                    for room in visible-{0}:
                        self.assertEqual(room<=7,y==layout.AXES[0])

    def test_other_room_is_visible_but_not_actionable(self):
        self.lanes={k:SimpleNamespace(staged=False) for k in ('0:0','7:0','7:1')}
        self.floor=SimpleNamespace(_frames={k:SimpleNamespace(n=int(k[0])) for k in self.lanes})
        self.g.eye=layout.entry(layout.ROOMS[6])[:2]+(168,)
        self.assertEqual([k for k,_ in _active(self)],['0:0'])
        self.assertEqual(len(list(_active(self,Sightlines.zones(self)))),3)
        self.lanes['7:1'].staged=True
        self.assertEqual(len(list(_active(self,Sightlines.zones(self)))),2)

    def test_standalone_preview_uses_its_own_budget(self):
        self.g.actors={}
        self.g.active=12
        self.assertEqual(Sightlines.zones(self),{12})
        self.assertEqual(Sightlines.capacity(self,'floor'),450)
        self.assertEqual(Sightlines.capacity(self,'port'),0)
