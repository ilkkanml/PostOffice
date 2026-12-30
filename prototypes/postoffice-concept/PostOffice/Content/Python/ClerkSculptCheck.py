# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is each generated pose one connected hand with closed garment layers?
import unittest
from collections import Counter
from math import isfinite

from ClerkSculpt import build, _cross, _dot, _sub

POSES=('letter','support','relaxed')


class ClerkSculptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models={pose:build(pose) for pose in POSES}

    def test_buffers(self):
        for pose,model in self.models.items():
            self.assertEqual(set(model),{'hand','trim','ring','sleeve','cuff','seam','brass'})
            self.assertLess(min(p[0] for p in model['sleeve']['vertices']),-38.)
            for key,mesh in model.items():
                with self.subTest(pose=pose,key=key):
                    pts=mesh['vertices']
                    self.assertTrue(all(len(p)==3 and all(map(isfinite,p)) for p in pts))
                    triangles=mesh['triangles']
                    edges=Counter((face[i-1],j) for face in triangles for i,j in enumerate(face))
                    self.assertEqual(set(edges.values()),{1})
                    self.assertEqual(set(edges),{(j,i) for i,j in edges})
                    self.assertEqual({i for i,j in edges},set(range(len(pts))))
                    if key=='hand':
                        self.assertEqual(len(pts)-len(edges)//2+len(triangles),2)
                        todo={0}
                        seen=set()
                        neighbors=[set() for p in pts]
                        for i,j in edges:
                            neighbors[i].add(j)
                        while todo:
                            a=todo.pop()
                            seen.add(a)
                            todo.update(neighbors[a]-seen)
                        self.assertEqual(len(seen),len(pts))
                    volume=0.
                    for i,j,k in triangles:
                        p,q,r=pts[i],pts[j],pts[k]
                        normal=_cross(_sub(q,p),_sub(r,p))
                        self.assertGreater(_dot(normal,normal),1.e-10)
                        volume+=_dot(p,normal)/6.
                    self.assertGreater(volume,0.)

    def test_grasp(self):
        for key,mesh in self.models['letter'].items():
            points=mesh['vertices']
            for i,j,k in mesh['triangles']:
                for a,b in ((i,j),(j,k),(k,i)):
                    p,q=points[a],points[b]
                    if p[2]*q[2]<0.:
                        x=p[0]+p[2]*(q[0]-p[0])/(p[2]-q[2])
                        y=p[1]+p[2]*(q[1]-p[1])/(p[2]-q[2])
                        self.assertFalse(x>=0 and -25<=y<=6,(key,x,y))
        paper=[z for x,y,z in self.models['letter']['hand']['vertices'] if x>=0 and -25<=y<=6]
        self.assertGreater(max(paper),1.)
        self.assertLess(min(paper),-1.)
        self.assertLess(min(z for z in paper if z>0),.2)
        self.assertLess(min(-z for z in paper if z<0),.35)
        for mesh in self.models['support'].values():
            for x,y,z in mesh['vertices']:
                self.assertFalse(abs(x)<7 and y<0 and 0<z<6)
        tray=self.models['support']['hand']['vertices']
        self.assertLess(min(-z for x,y,z in tray if abs(x)<7 and y<0),.28)
        self.assertGreater(max(z for x,y,z in tray if abs(x)<7 and y>0),5.)

    def test_letter_grip(self):
        # The thumb rests on the front, with a small arc of ring below the edge.
        grip=self.models['letter']
        thumb=[(x,y,z) for x,y,z in grip['hand']['vertices'] if z>0 and x>0]
        self.assertTrue(2.85<max(x for x,y,z in thumb)<3.65)
        self.assertLess(min(z for x,y,z in thumb),.10)
        band=grip['ring']['vertices']
        self.assertGreater(sum(x<0 for x,y,z in band),len(band)//2)
        self.assertTrue(all(z<0 for x,y,z in band))

    def test_topology_is_stable(self):
        for key,mesh in self.models['relaxed'].items():
            for pose in POSES[:2]:
                other=self.models[pose][key]
                self.assertEqual(len(mesh['vertices']),len(other['vertices']))
                self.assertEqual(mesh['triangles'],other['triangles'])

