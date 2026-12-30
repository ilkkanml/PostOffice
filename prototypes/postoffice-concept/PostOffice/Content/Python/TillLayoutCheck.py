# PROTOTYPE - NOT FOR PRODUCTION
"""The Gişe 1 table must be independent of the projecting counter ledge."""
from unittest import TestCase
from unittest.mock import Mock
import NightCounter
import ShiftTillArt as till


class TillLayoutChecks(TestCase):
    def test_clearance_and_feet(self):
        counter=Mock()
        NightCounter.build(counter,702)
        # Arcade placement rotates the front of the counter from -X to -Y.
        rim=min(314+p[0]-size[0]/2 for call in counter.box.call_args_list
                for p,size,mat in [call.args] if mat=='darkstone')
        parts=list(till.table_parts())
        (x,y,z),(w,d,h),_,_=parts[0]
        self.assertGreaterEqual(rim-(y+d/2),5.)
        legs={p[:2]:(p[2]-s[2]/2,p[2]+s[2]/2) for p,s,m,solid in parts[1:] if solid}
        shoes={p[:2]:(p[2]-s[2]/2,p[2]+s[2]/2) for p,s,m,_ in parts if m=='ebony'}
        self.assertEqual(len(legs),4)
        self.assertEqual(legs.keys(),shoes.keys())
        for xy,(bottom,top) in legs.items():
            self.assertEqual(shoes[xy],(0,bottom))
            self.assertEqual(top,z-h/2)

    def test_pad_and_register_stay_on_top(self):
        parts=list(till.table_parts())
        (x,y,z),(w,d,h),_,_=parts[0]
        (a,b,c),(mw,md,mh),skin,_=parts[6]
        self.assertEqual(skin,'teal')
        self.assertLess(abs(a-x)+mw/2,w/2)
        self.assertLess(abs(b-y)+md/2,d/2)
        self.assertAlmostEqual(c-mh/2,z+h/2)
        # Width and depth of the brass plinth, and the footprint of the telex.
        for cx,cy,width,depth in ((till.TRAY[0],till.TRAY[1]+9,47.6,41.5),
                                  (728,243+till.SHIFT_Y,29,34)):
            self.assertLessEqual(abs(cx-a)+width/2,mw/2)
            self.assertLessEqual(abs(cy-b)+depth/2,md/2)
