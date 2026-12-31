# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a full four-bundle tray and a due offer survive one save together?
"""Run with -ShiftTest -TrayTest, then repeat with -RestoreCampaign."""
import unreal as u
from Campaign import PATH
from CampaignStore import load
from MailTray import DESK_TOP, DIVIDERS
from CounterTrade import CONFIG
from FocusPickup import _target
from TutorialPracticeTest import move, LOBBY, DESK, process
from ShiftGuideTest import _wait, _until, _E, _RIGHT


def photo(g,name):
    yield from _wait(6)
    path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/'+name+'.png'
    u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
    yield from _wait(5)


def check(g):
    flags=u.SystemLibrary.get_command_line().split()
    assert '-ShiftTest' in flags and PATH.name=='TrayTest.json'
    yield from _wait(15)
    c=g.campaign
    h=c.hands
    d=c.trade.data
    if '-RestoreCampaign' in flags:
        assert c.money==92 and h._capacity(c)==40 and len(h.desk)==39
        assert g.till.count==1 and d['delay']==0 and len(d['offers'])==2
        assert d['offers'][1]['window'] is not None
        c.trade._decline(d['offers'][0])
        yield from _wait(4)
        assert [o['id'] for o in d['offers']]==[2,3] and d['delay']>0
        assert d['offers'][1]['window'] is None
        yield from process(g,parked=True)
        assert len(h.desk)==38 and g.till.count==2
        u.log('TRAY loaded 39, processed next, normal followed express')
        return

    c.book=g.guide.done=True
    c.lesson='done'
    c.credit(200)
    c.levels.update(hand=5,grab=3,bag=6)
    c.apply()
    assert h._capacity(c)==10
    c.go('gear')
    for level,total in enumerate((20,30,40)):
        c.go('item/tray')
        if level==2:
            yield from photo(g,'TrayBook')
        c.purchase('tray')
        assert h._capacity(c)==total and c.value('grab')==5
    assert c.money==92
    c.go(None)
    yield from move(g,LOBBY)
    stock=g.lobby.remain()
    c.levels['grab']=0
    yield _E
    yield from _until(g,lambda:g.press.phase=='carry' and g.press.progress==1.,'first letter')
    assert h.count(c)==1 and 65 in h._visible
    yield from photo(g,'TrayOne')
    yield _RIGHT
    yield from _until(g,lambda:not g.order,'return one')
    yield from _wait(5)
    assert g.lobby.remain()==stock
    c.levels['grab']=3
    for turn in range(2):
        for i in range(9):
            yield _E
            yield from _wait(3)
            yield from _until(g,lambda:g.press.released,'release')
            assert h.count(c)==min(40,(i+1)*5),(i,h.count(c))
            if turn and i in (1,3):
                yield from photo(g,'Tray'+str(h.count(c)))
        assert g.lobby.remain()==stock-40
        assert set(DIVIDERS).issubset(h._visible) and 38 in h._visible
        if not turn:
            yield _RIGHT
            yield from _until(g,lambda:not g.order,'return')
            assert g.lobby.remain()==stock
            yield from _wait(5)
            loadout=c.factory.data['carry']
            loadout.update(warm=[0]*40,origin='0:0')
            yield from photo(g,'TrayWarm')
            loadout.update(warm=[],paper=40)
            yield from photo(g,'TrayEmptyMail')
            loadout.update(paper=0,origin='')
            yield from _wait(4)
    yield from photo(g,'TrayFull')
    yield from move(g,DESK)
    yield _E
    yield from _until(g,lambda:g.press.phase=='tray','park')
    assert len(h.desk)==39 and not h.extra
    yield from process(g,parked=True)
    assert len(h.desk)==39 and g.till.count==1
    yield from photo(g,'TrayDesk')
    assert _target(g,'E  /  Bekleyen tepsi')[4][0]==c.pool('extra',DESK_TOP)
    c.levels['sorter']=0
    c.trade._start(c)
    d['store']['till']=[2,1,1,2]
    d.update(done=CONFIG['urgentAfter'],delay=.1,urgent=.1)
    yield from _until(g,lambda:len(d['offers'])==2,'express')
    assert d['delay']==0 and d['offers'][1]['window'] is not None
    assert c.manual_save()
    saved=load(PATH)
    assert saved['desk']==h.desk and saved['trade']['delay']==0
    u.log('TRAY 10/20/30/40, full return, 39 parked, express first, normal queued')
