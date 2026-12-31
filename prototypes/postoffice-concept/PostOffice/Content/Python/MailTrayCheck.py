# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does each tray level fit a single frame with no extra visual mail?
"""Blender geometry and first-person placement checks, no editor required."""
import json
import math
from pathlib import Path
from unittest import TestCase
import MailTray as Tray
from CampaignStore import ITEMS, letter_capacity

class TrayVisuals(TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).resolve().parents[2]/'SourceArt'/'MailTray'/'TrayMesh.json'
        cls.models=json.loads(path.read_text(encoding='utf8'))['models']
        cls.maximum=letter_capacity(max(ITEMS['hand'][4]),max(ITEMS['tray'][4]))

    def test_all_counts_grow_from_same_bed(self):
        for count in range(1,self.maximum+1):
            packets=list(Tray.packets(count-1))
            self.assertLessEqual(len(packets),4)
            self.assertEqual(sum(int(name[4:]) for _,name,_ in packets),count-1)
            for i,name,(dx,dy,z) in packets:
                points=self.models[name]['vertices']
                self.assertAlmostEqual(z,i*10*Tray.STEP)
                self.assertLess(max(abs(x+dx) for x,y,h in points),10.12)
                self.assertLess(max(abs(y+dy) for x,y,h in points),16.82)
                self.assertLess(max(h+z for x,y,h in points),Tray.top(count-1))
        self.assertLess(Tray.top(self.maximum-1)+.1,5.1)

    def test_camera_clearance(self):
        # A 90-degree horizontal field of view, positive X forward, 16:9.
        pitch=math.radians(Tray.PITCH)
        a,b,c=Tray.ANCHOR
        pts=self.models['Cradle']['vertices']+[(x,y,h) for x in (-9,9)
             for y in (-15.5,15.5) for h in (.21,Tray.top(self.maximum-1)+.1)]
        for x,y,z in pts:
            depth=a+x*math.cos(pitch)-z*math.sin(pitch)
            u=.5+(b+y)/(2*depth)
            v=.5-(c+x*math.sin(pitch)+z*math.cos(pitch))*8/(9*depth)
            self.assertTrue(.5<u<.98 and .54<v<.96,(u,v))
