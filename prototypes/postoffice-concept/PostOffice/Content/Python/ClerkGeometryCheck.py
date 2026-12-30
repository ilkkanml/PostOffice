# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are all nine visible parts registered in the same centimetre frame?
import math
import unittest
import ClerkGeometry as G


class GeometryTest(unittest.TestCase):
    def test_surface_and_normals(self):
        for key in G.PARTS:
            with self.subTest(key=key):
                m=G.combine(key)
                self.assertTrue(m['triangles'])
                self.assertEqual(len(m['normals']),len(m['uv']))
                self.assertEqual(len(m['normals']),len(m['vertices']))
                self.assertLess(len(m['triangles']),24000)
                for i,j,k in m['triangles']:
                    ids={int(m['uv'][a][0]) for a in (i,j,k)}
                    self.assertEqual(len(ids),1)
                    self.assertLess(max(ids),len(G.SURFACES))
                for n in m['normals']:
                    self.assertAlmostEqual(math.hypot(*n),1.,places=5)

    def test_ring_and_mirror(self):
        for pose in ('letter','support','relaxed'):
            a=G.combine(pose+'R')
            b=G.combine(pose+'L')
            code=G.SURFACES.index('ring')
            self.assertTrue(any(int(u)==code for u,v in a['uv']))
            self.assertFalse(any(int(u)==code for u,v in b['uv']))
            hand=G.SURFACES.index('hand')
            for p,q in zip(*[[pt for pt,(u,v) in zip(m['vertices'],m['uv']) if int(u)==hand] for m in (a,b)]):
                self.assertEqual(p,(q[0],-q[1],q[2]))

