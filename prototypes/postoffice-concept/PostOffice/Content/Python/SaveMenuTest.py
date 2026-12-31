# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a failed replace leave the game running and the old save intact?
"""Unreal test only. Repeat -SaveMenuTest with -RestoreCampaign to verify exit."""
import math
from unittest.mock import patch
import unreal as u
from Campaign import PATH
import CampaignStore as S
import Progression as P
from ShiftGuideTest import _wait,_E,_RIGHT
from ClerkBook import desk


def shot(g,label):
    yield from _wait(7)
    path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/SaveMenu'+label+'.png'
    u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
    yield from _wait(5)


def check(g):
    flags=u.SystemLibrary.get_command_line().split()
    assert '-ShiftTest' in flags and PATH.name=='SaveMenuTest.json'
    c=g.campaign
    yield from _wait(20)
    if '-RestoreCampaign' in flags:
        assert c.money==37 and c.unlocked==2
        assert P.collection(c,1)==(24,1,25) and 28 not in c.album
        assert c.saves.last and not c.saves.failed
        u.log('CAMPAIGN saved exit reloaded with 24 hung and 1 lost')
        return

    def click(label):
        rows=c.rows()[1]
        i=next(i for i,(text,fn) in enumerate(rows) if text==label)
        x,_,start=desk(c,len(rows))
        w,h=g.pc.get_viewport_size()
        f=w/(42*math.tan(math.radians(g.cam.get_fov_angle()*.5)))
        return 'LeftMouseButton',(w/2+x*f,h/2-(4.41-1.42*(i-start))*f)

    g.place((458,139,-24,90))
    yield from _wait(8)
    yield _E
    yield from _wait(6)
    assert g.order
    yield ('Escape',None)
    yield from _wait(5)
    assert c.page=='pause' and not c.rows()[1][-1][1]
    yield click('Kaydet ve çık')
    yield from _wait(4)
    assert not c.saves.quitting and g.order
    yield from shot(g,'Busy')
    yield ('Escape',None)
    yield from _wait(3)
    yield _RIGHT
    yield from _wait(5)
    assert not g.order and c.page is None

    # Exercise a real uninspected sale. The other 24 prints are a gallery fixture.
    c.book=g.guide.done=True
    g.place((680,143,-16,85))
    yield from _wait(6)
    for stamp in P.room_stamps(1):
        assert g.stock.take(*g.stock.positions[stamp])==stamp
    c.album.update(range(4,28))
    g.bag[28]=1
    g.stock.collect(28)
    ticket=c.trade.receipt(c)
    assert not P.can_buy_key(c)
    assert c.trade.settle(c,ticket)==1
    assert P.collection(c,1)==(24,1,25)
    c.go('key')
    yield from shot(g,'Loss')
    yield click('Anahtarı al   /   Ücretsiz')
    yield from _wait(6)
    assert c.unlocked==2 and c.money==1
    c.go(None)
    yield ('Escape',None)
    yield from _wait(4)
    yield click('Kaydet')
    yield from _wait(5)
    original=PATH.read_bytes()
    assert S.load(PATH)['money']==1
    yield from shot(g,'Pause')
    c.credit(36)
    # Only fail the test profile's final rename. Auto-replacement of arbitrary
    # files is untouched because the mock belongs to the save module alone.
    with patch.object(S,'os',wraps=S.os) as fake_os:
        fake_os.replace.side_effect=PermissionError('test')
        yield click('Kaydet ve çık')
        yield from _wait(5)
        fake_os.replace.assert_called_once()
    assert PATH.read_bytes()==original and c.saves.failed and c.page=='pause'
    assert not c.saves.quitting and c.money==37
    yield from shot(g,'Retry')
    u.log('CAMPAIGN failed replace preserved prior save and kept pause open')
    yield click('Kaydet ve çık')
    assert c.saves.quitting and S.load(PATH)['money']==37
    u.log('CAMPAIGN menu requested exit after successful retry')
    yield from _wait(120)
    raise AssertionError('Save and exit did not close this process')
