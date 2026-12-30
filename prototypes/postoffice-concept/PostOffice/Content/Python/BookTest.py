# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the notebook navigable without scrolling or accidental purchases?
import re
import unreal as u
from ShiftGuideTest import _wait
from CampaignStore import ITEMS, CHAPTERS

def check(g):
    cmd=u.SystemLibrary.get_command_line()
    assert '-ShiftTest' in cmd and '-RestoreCampaign' not in cmd
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    c=g.campaign
    c.book=g.guide.done=True
    c.save_delay=99999
    c.credit(5-c.money)
    yield from _wait(23)
    w,h=g.pc.get_viewport_size()
    scale=min(w/1600.,h/900.)
    def point(x,y):
        return (w*.5+(x-540)*scale,h*.5+(y-333)*scale)
    def click(x,y):
        yield ('LeftMouseButton',point(x,y))
        yield None
    def shot(name):
        yield from _wait(4)
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+name+'.png'
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
        yield from _wait(4)
    if '-EconomyTest' in cmd and '-PowerTest' in cmd:
        # Isolated fixture with two installations sharing a checker upgrade.
        from EconomyPlan import ROUTE,warning
        c.unlocked=2
        for i,stage in enumerate(ROUTE[:3]):
            for key,zone,tier,_ in stage:
                if i==2 and key=='checker':
                    break
                if zone is None:
                    c.levels[key]=tier
        c.apply()
        c.floor._dirty()
        c.credit(200-c.money)
        for origin in ('0:0','2:0'):
            c.factory.switch(origin)
        c.save_delay=99999
        c.go('machine')
        c.go('item/checker')
        boards=c.factory.overloads('checker')
        assert boards==((0,13,12),(2,13,12)),boards
        assert warning(c,'checker').count('13/12')==2
        yield from shot('PowerWarning')
        assert c.money==200 and c.level('checker')==1 and not c.factory.data['fuses']
        yield from click(700,563)
        assert c.money==45 and c.level('checker')==2
        assert all(c.factory.load(n)==13 for n in (0,2))
        u.log('ECONOMY dual panel preview and optional purchase OK')
        return
    yield ('Tab',None)
    yield None
    assert c.page=='home' and g.pc.get_editor_property('show_mouse_cursor')
    yield from shot('Home')
    yield ('LeftMouseButton',(320*scale,h/2-178*scale))
    yield None
    assert c.page=='book',c.page
    yield from shot('Book')
    yield from click(271,156)
    assert c.page=='gear'
    yield ('MouseScrollUp',None)
    yield None
    yield ('MouseScrollDown',None)
    assert c.cursor==0
    yield None
    yield from click(226,249)
    yield from click(226,249)
    assert c.page=='gear' and c.cursor==0 and c.money==5
    yield from shot('Bag')
    yield from click(940,565)
    assert c.page=='item/bag'
    yield from shot('Confirm')
    yield from click(940,565)
    assert c.page=='gear' and c.money==5
    yield from click(940,565)
    yield from click(700,563)
    yield from click(700,563)
    assert c.page=='gear' and c.money==4 and g.till.capacity==2
    yield from click(103,156)
    yield from click(123,314)
    assert c.page=='skill' and c.cursor==1
    yield from shot('Skills')
    yield from click(425,156)
    yield from click(140,432)
    assert c.page=='machine' and c.cursor==3
    yield from shot('Machine')
    yield from click(334,557)
    yield from click(334,557)
    yield from click(200,314)
    assert c.cursor==11
    yield from shot('Panel')
    yield from click(230,557)
    assert c.cursor==5
    yield from click(940,565)
    yield from click(705,563)
    assert c.page=='item/checker' and c.money==4
    yield from shot('Poor')
    yield ('RightMouseButton',None)
    yield None
    assert c.page=='machine' and c.cursor==5
    for i,key in enumerate(ITEMS):
        cat=next(j for j in range(3) if i<CHAPTERS[j+1])
        yield from click(117+153*cat,156)
        pos=i-CHAPTERS[cat]
        for _ in range(pos//5):
            yield from click(334,557)
        yield from click(200,255+59*(pos%5))
        yield from click(937,565)
        assert c.page=='item/'+key,(c.page,key)
        if key=='mastery':
            yield from shot('Mastery')
        yield from click(282,598)
    yield from click(1048,23)
    assert not c.page and not g.pc.get_editor_property('show_mouse_cursor')
    assert not g.order and c.money==4
    if '-EconomyTest' in cmd:
        # A real pointer click buys each tier on page two. No room requirement.
        c.go('book')
        yield None
        yield from click(117,156)
        yield from click(334,557)
        for rank,price in enumerate((15,360,900),1):
            yield from click(937,565)
            assert c.page=='item/mastery'
            c.credit(price-1-c.money)
            yield from click(700,563)
            assert c.level('mastery')==rank-1 and c.money==price-1
            c.credit(1)
            yield from click(700,563)
            assert c.level('mastery')==rank and c.money==0 and c.unlocked==1
        yield from shot('MasteryOwned')
        c.go(None)
        g.place((680,143,-16,85))
        yield from _wait(8)
        c.trade.data['store']['till']=[250]*4
        from ShiftGuideTest import _E, _until
        yield _E
        yield from _until(g,lambda:g.sale.armed,'mastery sale')
        assert g.sale.ticket['total']==1530,g.sale.ticket
        yield from shot('MasterySale')
        yield _E
        yield from _until(g,lambda:not g.sale.busy,'mastery paid')
        assert c.money==1530
        c.manual_save()
        u.log('ECONOMY 3 mastery tiers purchased on page 2 in room 01, 1000 stamps paid 1530 P')
    yield from shot('Exit')
    u.log(f'QUIET Book OK: all {len(ITEMS)} items, purchase, cancel, wheel, navigation and return')

