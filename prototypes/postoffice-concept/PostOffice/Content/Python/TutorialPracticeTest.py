# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a fresh clerk learn the three upgrades using only stamp proceeds?
"""-ShiftTest -TutorialPracticeTest, optionally pause with -ParkPair and resume
with -RestoreCampaign. Only moves between stations are simulated by teleport."""
import unreal as u
from Campaign import PATH
import CampaignStore as Store
import FollowGuide as Guide
from ShiftGuideTest import _wait,_until,_E,_RIGHT,_DRAG

DESK=(458,139,-24,90)
TILL=(680,143,-16,85)
LOBBY=(460.,-319.,-4.,-90.)


def move(g,pose):
    g.place(pose)
    yield from _wait(7)


def shot(g,name):
    c=g.campaign
    u.log(f'CAMPAIGN lesson {name} {Guide.stage(c)} {c.lesson} {c.money} P bag={g.till.count}')
    if '-RenderOffscreen' in u.SystemLibrary.get_command_line():
        yield from _wait(5)
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/TutorialPractice'+name+'.png'
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
        yield from _wait(4)


def process(g,parked=False):
    yield from move(g,DESK)
    if not g.order:
        yield _E
        yield from _wait(3)
    if not parked:
        yield from _until(g,lambda:g.press.released and g.press.age>.3,'pickup')
        yield _E
    yield from _until(g,lambda:g.press.phase=='tray','tray')
    yield from _wait(4)
    yield _E
    yield from _until(g,lambda:g.press.phase=='lever','lever')
    yield from _wait(4)
    yield _E
    yield from _until(g,lambda:g.press.phase=='peel' and g.ready,'peel')
    yield _DRAG
    yield from _wait(3)
    assert g.drag==.5
    yield _DRAG
    yield from _until(g,lambda:not g.order,'dispatch')
    yield from _wait(4)


def sell(g,cancel=False):
    yield from move(g,TILL)
    yield _E
    yield from _until(g,lambda:g.sale.armed,'offer')
    yield _RIGHT if cancel else _E
    yield from _until(g,lambda:not g.sale.busy,'return')
    yield from _wait(5)


def check(g):
    flags=u.SystemLibrary.get_command_line().split()
    assert '-ShiftTest' in flags and PATH.name=='TutorialPracticeTest.json'
    yield from _wait(18)
    c=g.campaign
    w,h=g.pc.get_viewport_size()
    scale=min(w/1600.,h/900.)

    def click(x,y):
        yield ('LeftMouseButton',(w*.5+(x-540)*scale,h*.5+(y-333)*scale))
        yield from _wait(3)

    def buy(key,cost):
        assert Guide.recommended(c)==key and c.money>=cost,(c.page,key,c.money)
        before=c.money
        if c.page is None:
            yield ('Tab',None)
            yield from _wait(4)
            assert c.page=='home'
            yield ('LeftMouseButton',(320*scale,h/2-178*scale))
            yield from _wait(5)
        assert c.page=='book',c.page
        yield from click(220,314 if key=='bag' else 255)
        if key=='grab':
            assert Guide.cue(c).target=='grab'
            yield from click(220,314)
        assert Guide.cue(c).target=='inspect',(c.page,c.cursor)
        yield from click(931,563)
        assert c.page=='item/'+key and Guide.cue(c).target=='buy'
        yield from shot(g,key.title())
        yield from click(710,563)
        assert c.levels[key]==1 and c.money==before-cost
        yield ('Tab',None)
        yield from _wait(6)
        assert c.page is None

    if '-RestoreCampaign' not in flags:
        assert c.money==0 and not c.book and not g.guide.done
        yield from shot(g,'Start')
        yield from process(g)
        yield from sell(g)
        assert Guide.stage(c)==7 and c.money==1
        yield _E
        yield from _wait(5)
        yield from buy('bag',1)
        assert Guide.stage(c)==9 and g.till.capacity==2
        yield from process(g)
        yield from process(g)
        assert g.till.count==2
        yield from sell(g)
        yield from buy('hand',2)
        assert Guide.stage(c)==10 and c.value('hand')==2 and c.value('grab')==1
        yield from move(g,LOBBY)
        yield _E
        yield from _until(g,lambda:g.press.released,'first single')
        assert c.hands.count(c)==1 and c.lesson=='ready'
        yield from shot(g,'OneInHand')
        yield _E
        yield from _wait(4)
        assert c.hands.count(c)==2 and c.lesson=='ready'
        yield from process(g)
        yield from process(g,True)
        yield from sell(g)
        if c.money<3:
            yield from process(g)
            yield from sell(g)
        yield from buy('grab',3)
        assert Guide.stage(c)==11 and c.value('grab')==2
        yield from move(g,LOBBY)
        yield from shot(g,'Lobby')
        stock=g.lobby.remain()
        yield _E
        yield from _wait(6)
        assert c.lesson=='first' and c.hands.count(c)==2
        yield _RIGHT
        yield from _wait(5)
        assert c.lesson=='ready' and g.lobby.remain()==stock
        yield _E
        yield from _wait(6)
        assert g.lobby.remain()==stock-2 and c.lesson=='first'
        yield from shot(g,'Carry')
        yield from process(g)
        assert c.lesson=='parked' and len(c.hands.desk)==1 and g.till.count==1
        yield from shot(g,'Parked')
        Store.save(PATH,Store.encode(c))
        assert Store.load(PATH)['lesson']=='parked'
        if '-ParkPair' in flags:
            return
    assert c.lesson=='parked' and g.till.count==1 and len(c.hands.desk)==1
    yield from process(g,True)
    assert c.lesson=='sell' and g.till.count==2
    yield from shot(g,'Pair')
    before=c.money
    yield from sell(g,True)
    assert Guide.stage(c)==11 and c.lesson=='sell' and c.money==before and g.till.count==2
    yield from shot(g,'Cancel')
    yield from sell(g)
    assert c.money>=before+2 and not g.bag and not Guide.stage(c) and c.lesson=='done'
    yield from shot(g,'Done')
    Store.save(PATH,Store.encode(c))
    assert Store.load(PATH)['lesson']=='done'
    u.log('CAMPAIGN three upgrades, one pull, two manual peels, cancel and payment verified')
