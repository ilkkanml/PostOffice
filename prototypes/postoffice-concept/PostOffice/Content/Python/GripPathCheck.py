# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the payload supported continuously through both transfer directions?
import math
import unittest
from GripPath import sample, reach


class Contact(unittest.TestCase):
    def test_loaded_travel(self):
        for mail in (True,False):
            for qty in ((1,32,256) if mail else (1,4)):
                height=qty*(.2 if mail else 6)
                for yaw in (0,90,148,260):
                    for inbound in (True,False):
                        for i in range(101):
                            t=i*.01
                            station=(45.,40.,83.)
                            bottom,angle,arms=sample(mail,(105.,40.),0,0,qty,station,yaw,t,inbound)
                            self.assertGreaterEqual(bottom[2],46 if mail else 28)
                            if abs(t-.5)<.15:
                                self.assertGreaterEqual(bottom[2],56)
                            if i==(0 if inbound else 100):
                                self.assertEqual(bottom,station)
                                self.assertAlmostEqual(math.remainder(angle-yaw,360),0.)
                            if i==(100 if inbound else 0):
                                self.assertEqual(bottom,(98. if mail else 105.,40.,46. if mail else 28.))
                            for shoulder,elbow,wrist,pad in arms:
                                self.assertGreater(reach(shoulder,elbow)[2],0.)
                                self.assertGreater(reach(elbow,wrist)[2],0.)
                                if 16<=i<=84:
                                    self.assertAlmostEqual(bottom[2]+height,pad[2])
                                    dx,dy=(pad[j]-bottom[j] for j in (0,1))
                                    a=math.radians(angle)
                                    self.assertLess(abs(math.cos(a)*dx+math.sin(a)*dy),5.6)
                                    self.assertLess(abs(-math.sin(a)*dx+math.cos(a)*dy),10)

