# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the reviewed campaign interactions survive real Unreal frames?
"""Local -ShiftTest -DecisionTest session only. No changes to a player's profile."""
import math
import unreal as u
import ShiftLayout as L
import PrintLedger as Prints
from ShiftGuideTest import _wait,_until,_E
from ShiftTest import _shot
from ArchiveStory import END
from CampaignRobots import deploy
import PortActions
from types import SimpleNamespace
from CampaignSave import blocked


def check(g):
    c=g.campaign
    s=c.story
    yield from _wait(12)
    assert g.sfx['ShiftWrapper']
    g.place((458,139,-24,-90))
    yield from _wait(8)
    yield _E
    yield from _wait(4)
    assert not g.order and g.intro==5
    g.guide.done=True
    g.place((680,143,-16,-90))
    yield from _wait(8)
    yield _E
    yield from _wait(4)
    assert not c.book and not c.page
    g.place((680,143,-16,85))
    yield from _wait(8)
    yield _E
    yield from _wait(4)
    assert c.book and c.page=='book'
    c.go(None)
    c.unlocked=14
    c.levels.update(bag=1,hand=1,grab=1)
    c.apply()
    g.place((460.,-319.,-4.,-90.))
    yield from _wait(8)
    lane,index=g.find()
    assert lane is g.lobby
    pile=lane.data.piles[index]
    original_count=pile[2]
    pile[2]=1
    lane.restock(index,True)
    g.place((pile[0],-319.,-59.,-90.))
    yield from _wait(10)
    assert g.find()==(lane,index),(g.eye,index,g.find())
    assert 'tek zarf' in str(g.quiet.widgets['action'][0].get_text())
    name=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/DecisionSingle.png'
    u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+name)
    yield from _wait(5)
    pile[2]=original_count
    lane.restock(index,True)
    c.lesson='done'
    c.apply()
    g.place((*L.world(L.ROOMS[13],574,276)[:2],-12,-85))
    yield from _until(g,lambda:g.night.events.active==14,'shutter blackout',limit=4.)
    yield ('Tab',None)
    yield from _wait(5)
    assert c.page=='home'
    yield from _until(g,lambda:14 in g.night.events.finished,'menu clock',limit=10.)
    assert not c.day_paused and c.page=='home'
    c.go(None)
    u.log('DECISIONS drawer aim, outage finished behind shift menu')
    g.place((458.,139.,-24.,90.))
    yield from _wait(10)
    original=g.eye,g.pitch,g.yaw
    s.data.update(stage=END-2,answered=True)
    c.go('story')
    s._advance(c,END-2)
    yield from _wait(14)
    assert c.page=='postbox' and blocked(c)
    u.log('DECISIONS eye '+str((g.eye,g.pitch,g.yaw)))
    assert math.dist(g.eye,(352,65,281))<3 and abs(g.pitch+42.55)<1,(g.eye,g.pitch)
    _shot(g,'DecisionSlot')
    yield from _until(g,lambda:c.page=='story','slot restore',limit=5.)
    yield from _wait(8)
    assert math.dist(g.eye,original[0])<3 and abs(g.pitch-original[1])<1 and abs(g.yaw-original[2])<1
    assert not s.data['complete']
    s._advance(c,END-1)
    assert s.data['complete']
    c.go(None)
    yield from _wait(7)
    _shot(g,'DecisionRestored')
    yield from _wait(6)
    c.run=2
    s.data.update(stage=0,complete=False)
    yield from _wait(5)
    assert s.data.get('wrapper')
    u.log('DECISIONS slot, view restore and wrapper OK')
    c.levels.update(heater=0,dock=0,robot=0,checker=0,bag=2)
    c.apply()
    k,peer='7:0','7:1'
    other=c.lanes[peer]
    point=c.floor.sources(peer)[0][0]
    g.place((*point,-21.,-12.))
    yield from _wait(8)
    assert g.active==7 and deploy(c,k),(g.active,g.eye,c.notice)
    line=c.factory.data['lines'][k]
    n=other.remain()
    c.factory.switch(k)
    yield from _until(g,lambda:other.remain()<n,'opposite lane',limit=8.)
    assert n-other.remain()==64 and not c.factory.data['lines'][peer]['on']
    assert len(line['cart'][0]['load'])==64
    u.log('DECISIONS robot crossed lanes for 64 letters')
    room=L.ROOMS[6]
    x,y=L.local(room,*point)
    g.place((*L.world(room,x-182,y+34)[:2],-30.,170.))
    yield from _wait(9)
    _shot(g,'DecisionRobot')
    yield from _wait(8)
    for origin,letters in (('1:0',[4,0]),('2:0',[1])):
        room=int(origin[0])
        g.place(L.waypoint(L.ROOMS[room-1]))
        yield from _wait(6)
        if room==1:
            assert g.stock.take(*g.stock.positions[4])==4
            g.stock.collect(4)
        g.bag.update(letters)
        PortActions._input(c,SimpleNamespace(origin=origin,unit='checker'),True)
        assert not g.bag
        if room==1:
            yield from _until(g,lambda:Prints.alarm(c,origin)==4,'alarm')
        else:
            yield from _until(g,lambda:not c.trade.checking(origin),'independent checks')
    assert c.trade.checking('1:0') and Prints.alarm(c,'1:0')==4
    assert c.trade._pool('2:0')[1]==1
    u.log('DECISIONS room 02 clear while room 01 alarm is still active')
