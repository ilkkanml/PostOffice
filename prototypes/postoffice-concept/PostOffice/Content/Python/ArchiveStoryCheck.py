# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the proof independent of collection, and can a later album unlock NG+?
"""Pure investigation, save/restore and bounded display tests. Run with Python -B."""
import json
import sys
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import patch

import ArchiveStory as A
import ShiftLayout as L
from StampStock import FIRST_WONDER


class Campaign:
    """In-memory player, exercising the same menu callbacks the UE controller uses."""

    def __init__(self):
        self.page=None
        self.unlocked=14
        self.g=Obj(active=0,eye=(0.,0.,160.),intro=5,order=None,look=(0,-1,0),
                   stock=Obj(wonders=set()),place=self.place,sound=lambda *_: None,
                   runs={14:[Obj(r=L.ROOMS[-1],remain=lambda:L.ROOMS[-1]['count']-1)]},sale=Obj(busy=False),
                   furnished=True,clock=2,pitch=0,yaw=90,ui=True)
        self.hands=Obj(desk=[],extra=[])
        self.g.night=Obj(events=Obj(active=0,finished=set()),
                         echoes=Obj(active=0,visit=Obj(seen=set())))
        self.factory=Obj(data=dict(carry=dict(warm=[]),lines={}))
        self.album=set()
        self.restarted=False
        self.story=A.ArchiveStory(self)

    def place(self,pose):
        """Configure the next world location and recalculate the active room."""
        self.g.eye=(*pose[:2],160.)
        self.g.active=(L.inside(*pose[:2]) or {}).get('n',0)

    def go(self,page):
        """Drive the public page router."""
        self.page=page

    def message(self,text):
        """Capture feedback."""
        self.feedback=text

    def level(self,key):
        """Use a fully upgraded lens."""
        return 1

    def new_game(self):
        """Record approved restart calls."""
        self.restarted=True

    def visit(self,key):
        """Reach the requested clue without bypassing the location guard."""
        if not key:
            return
        x,y,_=A.BOOK['landmarks'][key]
        if key in ('wire','print'):
            x,y,_=L.world(L.ROOMS[A.BOOK['rooms'][key]-1],x,y)
        self.place((x,y))

    def choose(self,label):
        """Click a visible non-empty menu row, not the private advance function."""
        _,rows=self.story.menu(self,self.page or 'story')
        for text,cb in rows:
            if text==label and cb:
                cb()
                return
        raise AssertionError((self.page,label,rows))


class Investigation(unittest.TestCase):
    def test_wrapper_only_on_first_approach_in_a_new_shift(self):
        c=Campaign()
        c.run=1
        c.visit('desk')
        clips=[]
        c.g.sound=lambda name,*_:clips.append(name)
        c.story.tick(c,.1)
        self.assertEqual(clips,[])
        c.run=2
        c.story.tick(c,.1)
        saved=json.loads(json.dumps(c.story.data))
        c.story=A.ArchiveStory(c)
        c.story.data=saved
        c.story.tick(c,.1)
        self.assertEqual(clips,['ShiftWrapper'])

    def test_postbox_returns_to_same_page_without_advancing_receipt(self):
        c=Campaign()
        s=c.story
        moves=[]
        s.art=Obj(enter_slot=lambda g:moves.append('enter'),exit_slot=lambda g:moves.append('exit'),
                  draw=lambda *_:None,hold_slot=lambda *_:None)
        c.page='story'
        s.data['stage']=A.END-2
        c.choose(A.CHAPTERS[A.END-2][-1])
        self.assertEqual(c.page,'postbox')
        s.tick(c,1.4)
        self.assertEqual(c.page,'postbox')
        s.tick(c,4.)
        self.assertEqual(c.page,'story')
        self.assertEqual(moves,['enter','exit'])
        self.assertEqual(s.data['stage'],A.END-1)
        self.assertFalse(s.data['complete'])

    def test_location_alone_never_completes_unseen_evidence(self):
        for stage in (4,7,8,9):
            with self.subTest(stage=stage):
                c=Campaign()
                c.g.intro=0
                c.visit(A.CHAPTERS[stage][1])
                c.story.data['stage']=stage
                c.story._advance(c,stage)
                self.assertEqual(c.story.data['stage'],stage)
                if stage==4:
                    c.story.tick(c,A.BOOK['echoDelay']+.1)
                elif stage==7:
                    c.g.night.echoes.visit.seen.add(6)
                    c.g.night.echoes.active=6
                    self.assertTrue(c.story._missing(c))
                    c.g.night.echoes.active=0
                else:
                    room=11 if stage==8 else 14
                    c.g.night.events.active=room
                    self.assertTrue(c.story._missing(c))
                    c.g.night.events.active=0
                    c.g.night.events.finished.add(room)
                self.assertFalse(c.story._missing(c))
                c.story._advance(c,stage)
                self.assertEqual(c.story.data['stage'],stage+1)

    def test_room_five_has_no_desk_shred_trigger(self):
        c=Campaign()
        c.visit('desk')
        c.story.data.update(stage=7,answered=True)
        sounds=[]
        c.g.sound=lambda clip,*_:sounds.append(clip)
        c.story.tick(c,2.)
        self.assertNotIn('PaperMill',sounds)

    def test_shutter_needs_one_finished_room_14_separation(self):
        for source in ('full','desk','hand','cart','hopper','warm','ready','carry','done'):
            with self.subTest(source=source):
                c=Campaign()
                c.story.data['stage']=A.SHUTTER
                c.g.night.events.finished.add(14)
                c.visit('shutter')
                line=dict(hopper=[],warm=[],ready=[],cart=[])
                c.factory.data['lines']['14:0']=line
                if source=='full':
                    c.g.runs[14][0].remain=lambda:L.ROOMS[-1]['count']
                elif source=='desk':
                    c.hands.desk.append([14,0,0,0,0])
                elif source=='hand':
                    c.g.order=(c.g.runs[14][0],0)
                    c.g.peeled=False
                elif source=='cart':
                    line['cart']=[dict(load=[2])]
                elif source=='carry':
                    c.factory.data['carry']=dict(warm=[3],origin='14:0')
                elif source!='done':
                    line[source]=[0]
                c.story._advance(c,A.SHUTTER)
                self.assertEqual(c.story.in_platform(c.g),source=='done')
                self.assertEqual(c.story.data['stage'],A.SHUTTER+int(source=='done'))

    def _walk(self,glow=False):
        c=Campaign()
        c.g.night.echoes.visit.seen.add(6)
        c.g.night.events.finished.update((11,14))
        s=c.story
        for i,(_,where,_,act) in enumerate(A.CHAPTERS[:-1]):
            self.assertEqual(s.data['stage'],i)
            c.visit(where)
            if i==4:
                self.assertTrue(s._missing(c))
                c.g.intro=0
                s.tick(c,1.6)
                self.assertTrue(s.data['answered'])
            if i==9:
                c.unlocked=13
                s._advance(c,i)
                self.assertEqual(s.data['stage'],9)
                c.unlocked=14
            if i==11:
                c.g.look=(0,1,0)
                c.choose(act)
                self.assertEqual(s.data['stage'],11)
                c.g.look=(0,-1,0)
            if i==14:
                for _ in range(6):
                    c.choose('Mühürleri eşleştir')
                save=json.dumps(s.data)
                c.story=s=A.ArchiveStory(c)
                s.data=json.loads(save)
                s.restore(c)
                self.assertEqual(s.data['matched'],6)
                act='Mühürleri eşleştir'
            if i==17 and glow:
                c.g.stock.wonders.update(range(FIRST_WONDER,FIRST_WONDER+7))
                c.choose('Yedi Harika’yı yeşil lambaya tut')
                self.assertEqual(c.page,'albumLight')
                c.choose('Yaprağı indir')
            if i==19:
                self.assertFalse(s.data['complete'])
                self.assertFalse(c.restarted)
            c.choose(act)
            if i==9:
                self.assertTrue(s.in_platform(c.g))
                # The receiver's capsule must clear the train plinth, glass and table.
                x,y=c.g.eye[:2]
                self.assertGreater(y-(-180+139/2),50)
                self.assertGreater((-4753-35/2)-x,50)
                self.assertGreater((-4720-7)-x,50)
                self.assertTrue(s._near(c.g,'bell'))
            if i in (13,16):
                c.choose('Kepenkten 14’e geri dön')
                self.assertFalse(s.in_platform(c.g))
                self.assertEqual(c.g.active,14)
        self.assertTrue(s.data['complete'])
        self.assertEqual(s.data['revealed'],glow)
        self.assertFalse(c.album)
        return c

    def test_story_without_album(self):
        c=self._walk()
        c.story._new_run(c)
        self.assertFalse(c.restarted)
        c.g.stock.wonders.update(range(FIRST_WONDER,FIRST_WONDER+7))
        c.choose('Yeni tur • Yedi Harika')
        c.choose('Yeni turu başlat')
        self.assertTrue(c.restarted)

    def test_story_with_reveal(self):
        self._walk(True)

    def test_album(self):
        c=Campaign()
        c.go('album')
        c.choose('İl dizini')
        title,rows=c.story.menu(c,c.page)
        self.assertEqual(len(rows),81)
        self.assertIn('0/405',title)
        c.album.update(range(4,409))
        for i in range(81):
            c.story._turn(c,i)
            title,rows=c.story.menu(c,c.page)
            self.assertIn('5/5',title)
            self.assertTrue(all(cb for _,cb in rows[:5]))
        self.assertFalse(c.story._can_light(c))

    def test_world_pool(self):
        # Geometric smoke check only. UE materials and physical visibility need engine QA.
        class Dummy:
            def __getattr__(self,name):
                return lambda *args,**kw: self
        class Actor(Dummy):
            static_mesh_component=Dummy()
        c=Campaign()
        c.g.prints=Dummy()
        actors=[Actor() for _ in range(400)]
        c.pool=lambda _,i:actors[i]
        mods=dict(unreal=Dummy(), ShiftRoute=Dummy(), ShiftPlay=Obj(point=lambda *a:(1,2,3)))
        with patch.dict(sys.modules,mods):
            c.story=A.ArchiveStory(c)
            c.album.update(range(4,409))
            c.g.stock.wonders.update(range(FIRST_WONDER,FIRST_WONDER+7))
            s=c.story
            for i in (0,33,80,81):
                s._turn(c,i)
                s.tick(c,.04)
                self.assertLessEqual(s.art.used,400)
                s._view(c,0)
                s.tick(c,.04)
                self.assertLessEqual(s.art.used,400)
            c.go(None)
            s.tick(c,.04)
            self.assertEqual(s.art.start,s.art.used)
            s.data['stage']=11
            c.place((-5195,-28))
            s.tick(c,.04)
            self.assertGreater(s.art.used,s.art.start)
            self.assertLessEqual(s.art.used,400)
            c.g.ui=False
            s.tick(c,.04)
            self.assertEqual(s.art.used,s.art.start)


if __name__=='__main__':
    unittest.main()
