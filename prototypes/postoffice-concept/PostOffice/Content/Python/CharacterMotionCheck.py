# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does each step require a real stride without affecting workstation aiming?
import math
import unittest
from CharacterMotion import Gait,speed,offset


class Motion(unittest.TestCase):
    def test_animated_knees_and_heels(self):
        from ClerkGait import stance,rotate
        for side in (-1,0,1):
            for tick in range(100):
                parts=stance(math.pi*tick/50,1.,1.-abs(side),side)
                for sign,k in ((-1,'left'),(1,'right')):
                    def joint(name,p):
                        base,pitch,roll=parts[name]
                        return tuple(x+y for x,y in zip(base,rotate(p,pitch,roll)))
                    for a,b,z in ((k,k+'Shin',49),(k+'Shin',k+'Shoe',8)):
                        p=(0.,10.*sign,z)
                        self.assertLess(math.dist(joint(a,p),joint(b,p)),.001)
                    for toe in (-7,19):
                        self.assertGreaterEqual(joint(k+'Shoe',(toe,sign*10.,0.))[2],-.01)

    def test_shift_and_walk_bonus(self):
        for pct in (0,5,10):
            self.assertAlmostEqual(speed(False,pct),250+2.5*pct)
            self.assertAlmostEqual(speed(True,pct),450+4.5*pct)

    def test_distance_locked(self):
        for rate in (25,60,90,180):
            m=Gait()
            hits=0
            for i in range(4*rate+1):
                m.update(1/rate,(250*i/rate,0),250,True)
                hits+=m.contact
            self.assertIn(hits,(11,12))
            self.assertAlmostEqual(m.distance,1000.)
            self.assertLessEqual(max(abs(x) for x in m.sway),.7)

    def test_no_false_steps(self):
        m=Gait()
        for x,v,free in [(0,250,True),(50,250,True),(2400,250,True),
                         (2410,250,False),(2420,0,True),(2420,250,True)]:
            m.update(.04,(x,0),v,free)
            self.assertFalse(m.contact)
        self.assertEqual(m.sway,(0.,0.,0.))
        self.assertEqual(m.distance,0.)

    def test_no_sliding_and_no_sway_on_a_cut(self):
        m=Gait()
        for i in range(120):
            m.update(1/60,(i*4,0),240,True)
        self.assertGreater(m.weight,.9)
        m.update(.04,(492,0),320,False)
        self.assertFalse(m.contact)
        self.assertEqual(m.sway,(0.,0.,0.))
        for _ in range(120):
            m.update(1/60,(492,0),300,True)
            self.assertFalse(m.contact)
        self.assertLess(m.weight,.001)

    def test_identical_anchors_for_multiple_elements(self):
        m=Gait()
        for i in range(8):
            m.update(.02,(i*5,0),250,True)
        a=offset(m,(40,11,-16))
        b=offset(m,(41,22,-14))
        for v,d in zip((1,11,2),(b[i]-a[i] for i in range(3))):
            self.assertAlmostEqual(v,d)
        self.assertEqual(offset(None,(1,2,3)),(1,2,3))

