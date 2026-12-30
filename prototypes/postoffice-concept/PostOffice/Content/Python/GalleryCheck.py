# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do all 405 prints belong to exactly one reachable frame?
from unittest import TestCase
from types import SimpleNamespace as NS
from StampStock import ORDINARY,FIRST_WONDER
from CampaignStore import ITEMS


class GalleryChecks(TestCase):
    def test_all_twelve_rows_centred_between_sills(self):
        import ProvinceGallery as G
        for yaw in (90,-90):
            for bay in range(6):
                left=2290+900*bay
                right=left+900
                row=sorted(x for x,_,_,a in G.FRAMES.values() if a==yaw and left<x<right)
                self.assertIn(len(row),(6,7))
                self.assertEqual(row[0]-left,right-row[-1])
                self.assertTrue(all(b-a==82 for a,b in zip(row,row[1:])))

    def test_unique_positions_and_correct_walls(self):
        import ProvinceGallery as G
        self.assertEqual(set(G.FRAMES),set(range(1,82)))
        self.assertEqual(len(set(G.FRAMES.values())),81)
        self.assertEqual([sum(f[3]==a for f in G.FRAMES.values()) for a in (0,90,-90)],[1,40,40])
        self.assertEqual(G.FRAMES[6][3],0)
        for code,(x,y,z,yaw) in G.FRAMES.items():
            if code!=6:
                self.assertEqual(yaw,90 if code<=41 else -90)
                self.assertGreater(min(abs(x-2290-900*i) for i in range(7)),141.5+33.)
            dx,dy=G.normal(yaw)
            eye=x+dx*120,y+dy*120,z
            self.assertEqual(G.aim(eye,(-dx,-dy,0)),code)
            self.assertIsNone(G.aim(eye,(dx,dy,0)))
            self.assertIsNone(G.aim((x-dx*10,y-dy*10,z),(dx,dy,0)))
            self.assertIsNone(G.aim((x+dx*350,y+dy*350,z),(-dx,-dy,0)))
        self.assertEqual([s for n in range(1,82) for s in G.series(n)],list(range(ORDINARY,FIRST_WONDER)))

    def test_unlock_requires_five_installed_on_one_frame(self):
        import ProvinceGallery as G
        c=NS(levels={'autoPrint':-1},album=set(),trade=NS(data={}))
        self.assertTrue(G.locked(c))
        c.album.update(G.series(n)[0] for n in range(1,82))
        self.assertTrue(G.locked(c))
        c.album.update(G.series(81)[:4])
        self.assertTrue(G.locked(c))
        c.album.add(G.series(81)[4])
        self.assertFalse(G.locked(c))
        self.assertEqual(ITEMS['autoPrint'][3:6],[-1,[1],[540]])
        c.levels['autoPrint']=0
        c.album.clear()
        self.assertFalse(G.locked(c))
