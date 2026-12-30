# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do visible items follow their actual product route and motor state?
import unittest
import math
from BeltTravel import Traffic,sample

class Motion(unittest.TestCase):
    def test_items_are_not_cloned_across_products(self):
        b=Traffic()
        for edge in ('heat','check','sort','case','paper'):
            b.add('a',edge,0,30)
        b.advance('a',.1,True,{'heat':1})
        self.assertEqual(set(b.live),{('a','heat',0)})
        b.advance('a',.26,True,{'stamp':1})
        self.assertEqual(set(b.live),{('a','check',0)})
        b.advance('a',.27,True,{'paper':1})
        self.assertEqual(set(b.live),{('a','sort',0),('a','paper',0)})
        b.advance('a',.29,True,{})
        self.assertEqual(set(b.live),{('a','case',0)})
        b.advance('a',.21,True,{})
        self.assertFalse(b.live)
    def test_second_line_and_stopped_drive(self):
        b=Traffic()
        for key in ('a','b'):
            for i in range(2):
                b.add(key,'paper',i,130)
            b.advance(key,.2,True,{'paper':2})
            self.assertEqual(len([t for t in b.live if t[0]==key]),1)
            b.advance(key,.25,True,{})
            self.assertGreaterEqual(b.live[key,'paper',0][0]-b.live[key,'paper',1][0],29.)
        state=b.live.copy(),b.travel.copy()
        b.advance('a',1,False,{})
        self.assertEqual((b.live,b.travel),state)
        self.assertNotIn(('a','paper'),b.motion)
        self.assertIn(('b','paper'),b.motion)
        b.advance('a',1.1,True,{})
        self.assertFalse(any(t[0]=='a' for t in b.live))
        self.assertEqual(set(b.live),{('b','paper',0),('b','paper',1)})
    def test_bend_and_ramp(self):
        pts=[(0,0,83),(60,0,83),(60,52,94)]
        lengths=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
        p,angle,_=sample(pts,lengths,60.)
        self.assertEqual(angle,45.)
        self.assertAlmostEqual(p[2],83.09)
        p,angle,tilt=sample(pts,lengths,sum(lengths))
        self.assertEqual(p[:2],(60.,52.))
        self.assertAlmostEqual(tilt,math.degrees(math.atan2(11,52)))
