# PROTOTYPE - NOT FOR PRODUCTION
"""Gişe 2 support, clearance and reach in the playable campaign."""
import math
from unittest import TestCase
from unittest.mock import Mock
import NightCounter
import ShiftPress as P
import ShiftPressArt as Art
import PressRefit


class PressLayoutChecks(TestCase):
    def test_ground_and_clearance(self):
        counter=Mock()
        NightCounter.build(counter,468)
        rim=min(314+p[0]-size[0]/2 for call in counter.box.call_args_list
                for p,size,mat in [call.args] if mat=='darkstone')
        parts=list(Art.table_parts())
        (x,y,z),(w,d,h),_,_=parts[0]
        self.assertEqual(rim-y-d/2,5)
        self.assertEqual(parts[1][0][1]-parts[1][1][1]/2,P.FRONT)
        legs={p[:2]:(p[2]-s[2]/2,p[2]+s[2]/2) for p,s,m,solid in parts[1:] if solid}
        shoes={p[:2]:(p[2]-s[2]/2,p[2]+s[2]/2) for p,s,m,_ in parts if m=='ebony' and len(s)==3}
        self.assertEqual(len(legs),4)
        self.assertEqual(legs.keys(),shoes.keys())
        for xy,(low,high) in legs.items():
            self.assertEqual(shoes[xy],(0,low))
            self.assertEqual(high,z-h/2)
            self.assertTrue(xy[0]+5<416 or xy[0]-5>540)

    def test_felt_devices_letters_and_bell(self):
        parts=list(Art.table_parts())
        (x,y,z),(w,d,h),_,_=parts[0]
        (a,b,c),(mw,md,mh),_,_=parts[2]
        self.assertLess(abs(a-x)+mw/2,w/2)
        self.assertLess(abs(b-y)+md/2,d/2)
        self.assertAlmostEqual(c-mh/2,z+h/2)
        for (cx,cy,cz),xs,ys in ((P.FEED_ORIGIN,18.8,12.58),(P.BODY_ORIGIN,27.6,19.6)):
            self.assertLess(abs(cx-a)+xs,mw/2)
            self.assertLess(abs(cy-b)+ys,md/2)
            self.assertAlmostEqual(cz,c+mh/2)
        tx,ty,tz=P.TOOL_ORIGIN
        self.assertLess(abs(tx-x)+20,w/2)
        self.assertLess(abs(ty-y)+15,d/2)
        self.assertGreater(tx-20,a+mw/2)
        self.assertEqual(tz,z+h/2)
        self.assertGreaterEqual(P.PARK[1]-6,b-md/2)
        bell,size,_,_=parts[5]
        self.assertLess(bell[1]+size[0]/2,b+md/2)
        for i in range(5):
            angle=math.radians(-2+i*1.6)
            radius=16*abs(math.sin(angle))+9*math.cos(angle)
            letter,_=Art.starter(i)
            self.assertGreater(letter[1]-radius,P.PARK[1]+6)
            self.assertLess(letter[1]+radius,bell[1]-size[0]/2)

    def test_migration_and_reach(self):
        items=list(PressRefit._fixtures())
        self.assertEqual(len(items),95)
        self.assertEqual(len({k for k,old,new in items}),95)
        self.assertEqual(dict((k,p) for k,_,p in items)['deskpilot_1'],(459.2,218.2,111.99))
        for where in (P.STACK,P.TRAY,P.BED,P.MOUTH):
            self.assertLess(math.dist((458,139,168),where),P.REACH)
        self.assertLess(P.FOCUS[1],P.FRONT)
