# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a real checker pause, sell once and unlock automation after a full wall frame?
"""Isolated offscreen checks with -ShiftTest -GalleryTest only."""
import re
import unreal as u
from ShiftGuideTest import _wait,_E
from Campaign import PATH

def check(g):
    cmd=u.SystemLibrary.get_command_line()
    assert PATH.name=='GalleryTest.json' and '-ShiftTest' in cmd.split()
    c=g.campaign
    c.save_delay=99999
    yield from _wait(12)
    yield from walkthrough(g,cmd)

def walkthrough(g,cmd):
    """Run the same grab and placement inputs as the player."""
    import ProvinceGallery as F
    from ShiftGuideTest import _until
    c=g.campaign
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    def shot(tag):
        yield from _wait(6)
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+tag+'.png'
        u.log('EXHIBIT '+tag+' '+str((g.eye,g.look,g.active)))
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
        yield from _wait(5)
    def visit(n,offset=116):
        a,b,z=F.local(n,offset)
        g.place((a,b,0,F.FRAMES[n][3]+180.))
    yield from _until(g,lambda:c.gallery.loaded,'gallery stream')
    if '-SignCheck' in cmd.split():
        import CorridorSign as sign
        panels=u.GameplayStatics.get_all_actors_of_class(g.w,u.StaticMeshActor)
        labels=u.GameplayStatics.get_all_actors_of_class(g.w,u.TextRenderActor)
        sign.align([*panels,*labels],inspect=True)
        assert sum(sign._at(a.get_actor_location(),sign.BOARD) for a in panels)==1
        assert sum(sign._at(a.get_actor_location(),sign.TITLE) for a in labels)==1
        assert sign.BOARD[0]==sign.TITLE[0]==2290
        g.place((2290,-486,4.5,90))
        yield from _wait(30)
        yield from shot('Front')
        g.place((2572,-434,0,118))
        yield from shot('Side')
        visit(42)
        yield from shot('Konya')
        assert F.aim(g.eye,g.look)==42
        u.log('RETURN SIGN PASS centered at 2290, Konya clear')
        return
    c.book=g.guide.done=True
    c.save_delay=9999
    assert len(c.gallery.assets)==588
    import PrintLedger as P
    import math
    import PortFocus
    from CampaignStore import ITEMS
    def press():
        yield _E
        yield from _wait(3)
    def click_buy():
        w,h=g.pc.get_viewport_size()
        scale=min(w/1600.,h/900.)
        yield ('LeftMouseButton',(w*.5+160*scale,h*.5+230*scale))
        yield from _wait(3)
    def pick(s):
        assert g.stock.take(*g.stock.positions[s])==s
        g.stock.collect(s)
        g.stamps+=1
        return s
    def desk():
        g.place((518.,120.,-39.,90.))
    def floor():
        key='0:0'
        port=next(p for p in PortFocus.ports(c) if p.origin==key and p.unit=='checker' and p.kind=='panel')
        x,y,z=port.xyz
        angle=math.radians(port.yaw)
        g.place((x+100*math.cos(angle),y+100*math.sin(angle),math.degrees(math.atan2(z-168.,112)),port.yaw+180))
    key='0:0'
    if '-RestoreCampaign' in cmd:
        assert P.auto(c) and P.complete(c) and P.drawer(c,key)==list(F.series(1)[1:4])
        assert P.held(c)==list(F.series(1)[:1])
        assert c.trade.data['sold']==5 and c.money==0
        visit(6,84)
        yield from shot('Restored')
        floor()
        yield from shot('Drawer')
        yield from press()
        assert len(P.held(c))==4 and not P.drawer(c,key)
        c.go('albumIndex')
        c.until=0
        yield from shot('Index')
        c.go(None)
        visit(1,90)
        yield from _wait(6)
        yield from press()
        assert all(s in c.album for s in F.series(1)[:4])
        yield from shot('Four')
        # Every plaque can receive a ray at normal walking distance.
        for n in range(1,82):
            visit(n)
            yield from _wait(3)
            assert F.aim(g.eye,g.look)==n,(n,g.eye,g.look)
        u.log('EXHIBIT RESTORE PASS 81/81, 5/5, 4/5, no duplicate sales')
        return
    c.levels.update(checker=4,case=0,bag=3)
    c.apply()
    c.floor._dirty()
    c.credit(540-c.money)
    visit(6)
    yield from shot('Ankara')
    visit(42)
    yield from shot('Konya')
    g.place((2572,-434,0,118))
    yield from shot('Sign')
    g.place((2450,100,0,-29))
    yield from shot('Wall')
    desk()
    yield from _wait(6)
    stamps=list(F.series(6))
    g.bag.update(pick(s) for s in stamps)
    yield from press()
    yield from _until(g,lambda:P.alarm(c,'desk') is not None,'first alarm')
    yield from shot('Alarm')
    for i,stamp in enumerate(stamps):
        yield from _until(g,lambda:P.alarm(c,'desk')==stamp,'stamp '+str(stamp))
        yield from _wait(4)
        assert len(c.trade.data['queue'])==4-i and len(P.held(c))==i
        yield from press()
        assert P.held(c)==stamps[:i+1],(P.held(c),c.ports.fixed,g.eye,g.look)
    assert not c.album and c.money==540 and c.trade.pending('desk')==5
    c.purchase('autoPrint')
    assert not P.auto(c) and c.money==540
    c.go('item/autoPrint')
    yield from shot('Locked')
    yield from click_buy()
    assert not P.auto(c) and c.money==540
    c.go(None)
    yield from _wait(4)
    yield from press()
    assert c.trade.data['hand']
    g.place((680,143,-16,85))
    yield from _wait(6)
    yield from press()
    assert not c.trade.data['hand'] and c.money==540
    yield from press()
    yield from _until(g,lambda:g.sale.armed,'originals at till')
    assert g.sale.ticket['n']==5 and g.sale.ticket['unknown']==0
    yield from shot('Sale')
    yield from press()
    yield from _until(g,lambda:not g.sale.busy,'paid')
    assert c.money==545 and c.trade.data['sold']==5
    visit(6,80)
    yield from shot('Aim')
    yield from press()
    assert c.album==set(stamps) and not P.held(c) and not P.auto(c)
    assert c.money==545
    yield from shot('Full')
    floor()
    yield from _wait(7)
    picks=[pick(s) for s in F.series(1)[:4]]
    assert c.trade.feed(c,picks[:1],key,True,False)
    yield from shot('FloorAlarm')
    assert P.alarm(c,key)==picks[0]
    yield from press()
    assert P.held(c)==picks[:1] and not P.busy(c,key)
    assert c.trade.feed(c,picks[1:2],key,True,False)
    yield from _wait(6)
    assert P.alarm(c,key)==picks[1]
    c.credit(539-c.money)
    c.go('machine')
    c.cursor=list(ITEMS).index('autoPrint')-10
    c.go('item/autoPrint')
    yield from click_buy()
    assert c.money==539 and not P.auto(c)
    c.credit(1)
    c.until=0
    yield from shot('Buy')
    yield from click_buy()
    assert c.money==0 and P.auto(c) and P.drawer(c,key)==picks[1:2]
    yield from shot('Owned')
    c.go(None)
    assert c.trade.feed(c,picks[2:],key,True,False)
    assert not P.busy(c,key) and P.drawer(c,key)==picks[1:]
    yield from shot('Auto')
    c.manual_save()
    u.log('EXHIBIT FLOW PASS 5 desk and 2 floor alarms, 5 sales, one 5/5 frame, 540 P, 3 in drawer')
