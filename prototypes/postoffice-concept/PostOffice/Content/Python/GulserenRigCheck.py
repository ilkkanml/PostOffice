# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does each Blender hand close without colliding with the envelope?
import gzip
import json
import math
from pathlib import Path
import unittest
import GulserenRig as rig


class HandStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src=Path(__file__).resolve().parents[2]/'SourceArt'/'Gulseren'/'EllerB.json.gz'
        with gzip.open(src,'rt') as src:
            data=json.load(src)
        cls.groups=data['groups']

    def test_pair(self):
        self.assertEqual(set(rig.HANDS),set(self.groups))
        for key,g in self.groups.items():
            self.assertEqual(len(g['vertices']),len(g['morph']))
            self.assertTrue(.6<max(math.hypot(*d) for d in g['morph'])<4.)
            tags={int(u) for u,v in g['uv']}
            self.assertTrue({0,1,2,5}.issubset(tags))
            self.assertEqual(6 in tags,key.endswith('R'))
            self.assertTrue(all(.99<math.hypot(*n)<1.01 for n in g['normals']))

    def test_natural_stance(self):
        for i in range(90):
            for side in (-1,1):
                center,pitch,roll,yaw,curl=rig.idle(side,i*.1,1.,1.,i*.02)
                x,y,z=center
                self.assertGreater(side*y,23.)
                self.assertLess(x,11.)
                self.assertLess(z,-78.)
                self.assertTrue(0<=curl<=1)

    def test_contact(self):
        for side in (-1,1):
            for phase in ('lift','carry'):
                self.assertEqual(rig.opening(phase,1,side),0.)
                self.assertGreater(rig.opening(phase,0,side),.98)
            for phase in ('place','dispatch'):
                self.assertEqual(rig.opening(phase,1,side),1.)
            for t in range(100):
                self.assertEqual(rig.opening('peel',t*.01,side),0.)

