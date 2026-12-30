# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are the generated clerk uniform sections valid, oriented and within budget?
from math import hypot, isfinite
import unittest
import ClerkUniform as U


PARTS=('body','left','right','leftShin','rightShin','leftShoe','rightShoe')
MATERIALS={'sleeve','cuff','brass','lapel','id','ink','sole','shoe','seam','pants'}


class UniformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sections={k:U.build(k) for k in PARTS}

    def test_terrain_and_pivots(self):
        for name,group in self.sections.items():
            points=[p for surf in group.values() for p in surf['vertices']]
            low,high=min(p[2] for p in points),max(p[2] for p in points)
            if name=='body':
                self.assertTrue(low<91 and high<152)
                continue
            side=1 if name.startswith('right') else -1
            self.assertGreater(min(side*p[1] for p in points),-1.)
            if name.endswith('Shoe'):
                self.assertEqual(low,0.)
                self.assertGreater(high,8.)
                self.assertGreater(max(p[0] for p in points),19.)
            elif name.endswith('Shin'):
                self.assertTrue(low<8. and high>49.)
            else:
                self.assertTrue(low<49. and high>91.)

    def test_geometry(self):
        total=0
        materials=set()
        for name,group in self.sections.items():
            for key,surf in group.items():
                v,t=surf['vertices'],surf['triangles']
                total+=len(t)
                materials.add(key)
                normals=[[0.,0.,0.] for _ in v]
                for a,b,c in t:
                    q=U._cross(U._sub(v[b],v[a]),U._sub(v[c],v[a]))
                    self.assertTrue(isfinite(hypot(*q)) and hypot(*q)>1.e-5,(name,key))
                    for i in (a,b,c):
                        for j,x in enumerate(q):
                            normals[i][j]+=x
                self.assertTrue(all(hypot(*q)>1.e-5 for q in normals),(name,key))
        self.assertEqual(materials,MATERIALS)
        self.assertLessEqual(total,20000)

    def test_badge(self):
        plate=self.sections['body']['id']
        v,t=plate['vertices'],plate['triangles']
        self.assertEqual(len(v),4)
        for a,b,c in t:
            q=U._cross(U._sub(v[b],v[a]),U._sub(v[c],v[a]))
            self.assertTrue(q[0]>0 and q[2]>0)
        for i,j in enumerate((2,3,1,0)):
            self.assertAlmostEqual(U.BADGE[i][0]-v[j][0],.08)
            self.assertEqual(U.BADGE[i][1:],v[j][1:])

    def test_worn_left_heel(self):
        left=self.sections['leftShoe']['sole']['triangles']
        right=self.sections['rightShoe']['sole']['triangles']
        self.assertLess(len(left),len(right))
