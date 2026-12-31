# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the living campaign reopen the siding, prove delivery and start NG+?
"""Synchronous -ShiftTest final passage. Never writes to the player's save."""
import json
import math

import ArchiveStory as A
import CampaignStore as S
import ShiftLayout as L
from StampStock import FIRST_WONDER, LAST_WONDER


def verify(c):
    """Exercise production movement, Tab, E, evidence, ledger restore and restart.

    Called at the very end of a disposable automation run. Travel, remaining
    introductory work and award counts are test fixtures. No chapter is skipped.
    The caller, or Game.update on the next frame, handles the pending reset.
    """
    import unreal as u
    from ShiftPlay import point
    if '-ShiftTest' not in u.SystemLibrary.get_command_line():
        raise RuntimeError('CampaignFinalCheck requires -ShiftTest')
    g,s=c.g,c.story
    assert not (g.order or g.flying or g.sale.busy or c.restart)
    c.go(None)
    s.data=A.ArchiveStory(None).data
    s.restore(c)
    c.unlocked=14
    c.apply()
    g.ui=True
    levels,panels,run=c.levels.copy(),c.panels[:],c.run

    def sync(pose,place=True):
        # The camera manager updates next frame. Mirror the actual pawn location
        # for this synchronous check, including after the game's own crossings.
        x,y,pitch,yaw=pose
        if place:
            g.place(pose)
        p=g.pawn.get_actor_location()
        assert math.hypot(p.x-x,p.y-y)<1.,(p,pose)
        g.eye=(p.x,p.y,166.)
        g.active=(L.inside(p.x,p.y) or {}).get('n',0)
        g.pitch,g.yaw=pitch,yaw
        g.look=point((0,0,0),pitch,yaw,1.,0.,0.)
        s.tick(c,.02)

    def press(key):
        c.control(.016,{key},{key},None)

    def open_story():
        if c.page!='story':
            c.go(None)
            press('Tab')
            assert c.page=='home'
            choose('Kanıtlar ve gece vardiyası')
        assert c.page=='story'

    def choose(label):
        title,rows=c.rows()
        for i,(text,callback) in enumerate(rows):
            if callback and text==label:
                c.cursor=i
                c.hud.draw()
                press('E')
                return
        raise AssertionError((s.data['stage'],title,label,[row[0] for row in rows]))

    def reload_story():
        c.go(None)
        state=json.loads(json.dumps(S.encode(c),allow_nan=False))
        expected=s.data.copy()
        s.data=A.ArchiveStory(None).data
        S.restore(c,state)
        s.restore(c)
        sync(state['coord'],False)
        assert s.data==expected and c.levels==levels and c.panels==panels

    def cross_back():
        open_story()
        choose('Kepenkten 14’e geri dön')
        sync(A.BOOK['returnPose'],False)
        assert g.active==14 and not s.in_platform(g)

    def award_wonders():
        for stamp in range(FIRST_WONDER,LAST_WONDER+1):
            address=g.stock.positions.get(stamp)
            if address:
                assert g.stock.take(*address)==stamp
            g.stock.collect(stamp)
        assert len(g.stock.wonders)==7

    desk=(458.,140.,-18.,90.)
    poses={'desk':desk,'poster':(242.,101.,-8.,90.),
           'shutter':tuple(A.BOOK['returnPose']),'train':(-5195.,-13.,18.,-90.),
           'cabinet':(-5440.,113.,-7.,180.)}
    for key,x,y in (('print',484.,715.),('wire',798.,819.)):
        r=L.ROOMS[A.BOOK['rooms'][key]-1]
        poses[key]=(*L.world(r,x,y)[:2],-22.,0.)
    sync(L.START_POSE)
    for i,(_,where,_,action) in enumerate(A.CHAPTERS[:-1]):
        assert s.data['stage']==i,(s.data['stage'],i)
        if i==4:
            g.intro=0
            c.go(None)
            sync(desk)
            s.tick(c,A.BOOK['echoDelay']+.2)
            assert s.data['answered']
        if where in ('print','wire','shutter'):
            c.go(None)
            n=A.BOOK['rooms'][where]
            if n==6:
                sync((*L.world(L.ROOMS[5],484.,646.)[:2],-22.,0.))
                g.night.step(.08,set())
                sync(poses['print'])
                assert s._missing(c)
                for _ in range(50):
                    g.night.step(.08,set())
                assert 6 in g.night.echoes.visit.seen and not g.night.echoes.active
            else:
                from ShiftNightTest import VIEWS
                from ShiftNight import SECONDS
                x,y,pitch,yaw=VIEWS[n]
                sync((*L.world(L.ROOMS[n-1],x,y)[:2],pitch,yaw))
                for _ in range(8):
                    g.night.step(.08,set())
                assert g.night.events.active==n,(n,g.eye,g.look)
                for _ in range(int(SECONDS[n]/.08)+2):
                    g.night.menu_step(.08)
                assert n in g.night.events.finished
        if i==A.SHUTTER:
            lane=g.runs[14][0]
            if sum(a.remain() for a in g.runs[14])==L.ROOMS[13]['count']:
                sync(poses['shutter'])
                addr=14,lane.side,0,lane.data.piles[0][2]
                stamp=g.stock.take(*addr)
                lane.data.piles[0][2]-=1
                lane.restock(0,True)
                c.hands.desk.append([14,lane.side,0,0,stamp])
                s._advance(c,i)
                assert s.data['stage']==i and not s.in_platform(g)
                c.hands.desk.pop()
                g.stock.collect(stamp)
                assert not s._missing(c)
                u.log('CAMPAIGN shutter withheld while letter pending, released after separation')
        if i==16:
            sync(poses['shutter'])
            open_story()
            choose('Perona geri dön')
            sync(A.BOOK['arrival'],False)
        if where in poses:
            sync(poses[where])
        if i==11:
            assert s.in_platform(g)
            reload_story()
            assert s.in_platform(g)
            sync((-5195.,-13.,0.,90.))
            open_story()
            choose(action)
            assert s.data['stage']==i and c.page is None
            sync(poses['train'])
        if i==14:
            for j in range(6):
                open_story()
                choose('Mühürleri eşleştir')
                assert s.data['matched']==j+1
            reload_story()
            assert s.data['matched']==6
            action='Mühürleri eşleştir'
        if i==17:
            award_wonders()
            c.new_game()
            assert not c.restart
            open_story()
            choose('Yedi Harika’yı yeşil lambaya tut')
            assert c.page=='albumLight' and s.data['revealed']
            s.tick(c,.02)
            choose('Yaprağı indir')
        open_story()
        choose(action)
        assert s.data['stage']==i+1,(i,s.data)
        if i==A.END-2:
            assert c.page=='postbox'
            press('RightMouseButton')
            assert c.page=='story' and not s.data['complete']
        if i==A.SHUTTER:
            sync(A.BOOK['arrival'],False)
            assert s.in_platform(g) and s._near(g,'bell')
        if i in (13,16):
            cross_back()

    assert s.data['complete'] and s.data['matched']==7
    reload_story()
    assert s.data['revealed'] and len(g.stock.wonders)==7
    lost=g.stock.wonder_envelopes.pop(LAST_WONDER)
    c.new_game()
    assert not c.restart
    g.stock.wonder_envelopes[LAST_WONDER]=lost
    open_story()
    choose('Yeni tur • Yedi Harika')
    choose('Mevcut turda kal')
    assert not c.restart and c.page=='story'
    choose('Yeni tur • Yedi Harika')
    choose('Yeni turu başlat')
    assert c.restart and c.page is None
    assert (c.levels,c.panels,c.run)==(levels,panels,run)
    u.log('CAMPAIGN FINAL passed: 24 chapters, two crossings, three reloads, NG+ requested')
    return True
