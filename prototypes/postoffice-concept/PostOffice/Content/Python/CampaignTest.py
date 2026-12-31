# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the playable campaign join the original tutorial to progress, orders and automation?
import unreal as u
from ShiftTest import _shot,_move,_both
from ShiftGuideTest import _wait,_until,_E,_RIGHT,_DRAG
from CampaignStore import ITEMS
from Campaign import PATH
import ShiftLayout as L
import Progression
import json
_CMD=u.SystemLibrary.get_command_line()
_S=None
_NEXT=None

def frame(g,name):
    u.log('CAMPAIGN step '+name)
    if 'RenderOffscreen' in _CMD:
        yield from _wait(7)
        _shot(g,('RunEconomy' if '-EconomyTest' in _CMD else 'Run')+name)
        yield from _wait(4)
    else:
        yield from _wait(2)

def act(k):
    yield (k,None)
    yield from _wait(2)

def prepare_key(c):
    """Seed a late room. Its last print must be collected and hung to pass."""
    import PrintLedger as Prints
    from ProvinceGallery import province
    n=c.unlocked
    assert not Progression.can_buy_key(c)
    before=c.money
    c.buy_key()
    assert c.unlocked==n and c.money==before
    # The separate gallery test exercises normal acquisition. Keep loaded floors
    # playable here by resolving just the unique IDs, not emptying whole aisles.
    ids=Progression.room_stamps(n)
    for stamp in ids:
        assert c.g.stock.take(*c.g.stock.positions[stamp])==stamp
    c.album.update(ids[:-1])
    last=ids[-1]
    c.g.stock.collect(last)
    c.trade._inspect(c,last,'desk','checker')
    assert not Progression.can_buy_key(c)
    assert last in Prints.take(c,'desk')
    assert not Progression.can_buy_key(c)
    assert last in Prints.place(c,province(last))
    assert Progression.can_buy_key(c) and c.money==before

def journey(g):
    c=g.campaign
    yield from _wait(12)
    if '-ContinueTransit' in _CMD:
        original=json.loads(PATH.read_text(encoding='utf8'))
        assert c.seller.data['slips'] and c.trade.data['transit']
        assert c.factory.data['lines']['1:0']['on']
        assert c.money==original['money'] and c.g.stock.seed==original['stock']
        for _ in range(2400):
            c.seller.tick(c,.08)
            if c.seller.data['cycle']:
                break
            assert c.money==original['money']
        assert not c.trade.data['transit'] and c.money>original['money']
        assert not c.trade.data['jobs'] and c.trade.data['done']==1
        u.log('CAMPAIGN shipment restored, order paid at counter')
        c.manual_save()
        return
    for r in L.ROOMS[c.unlocked:]:
        _move(g,L.entry(r),False)
        assert _move(g,L.waypoint(r),True)>80,('unlocked early',r['n'])
    assert _both(g,[L.entry(L.ROOMS[0]),L.waypoint(L.ROOMS[0])],'first door')
    g.place(L.entry(L.ROOMS[c.unlocked]))
    yield from frame(g,'Gate')
    g.place(L.START_POSE)
    yield from _wait(6)
    if '-RestoreCampaign' in _CMD:
        assert c.book and c.unlocked==2 and g.guide.done and g.intro==4
        assert g.till.capacity==2 and c.money==0,(g.till.capacity,c.money)
        yield from act('Tab')
        yield from frame(g,'Restore')
        c.go(None)
    else:
        assert c.unlocked==1 and not c.book and g.till.capacity==1
        pos=g.eye
        for button in ('J','L','G','R'):
            yield from act(button)
        assert g.speed==1 and g.furnished and abs(g.eye[0]-pos[0])<2
        yield from frame(g,'Start')
        g.place((458,139,-24,90))
        yield from _wait(5)
        yield _E
        yield from _until(g,lambda:g.press.released and g.press.age>.3,'pickup')
        yield _E
        yield from _until(g,lambda:g.press.phase=='tray','tray')
        yield from _wait(4)
        yield _E
        yield from _until(g,lambda:g.press.phase=='lever','lever')
        yield from frame(g,'Press')
        yield _E
        yield from _until(g,lambda:g.press.phase=='peel' and g.ready,'peel')
        yield _DRAG
        yield from _wait(3)
        assert g.drag==.5
        yield _DRAG
        yield from _until(g,lambda:not g.order,'dispatch')
        g.place((680,143,-16,85))
        yield from _wait(6)
        yield _E
        yield from _until(g,lambda:g.sale.armed,'offer')
        yield from frame(g,'Offer')
        yield _RIGHT
        yield from _until(g,lambda:not g.sale.busy,'cancel')
        assert c.money==0 and not g.guide.done and g.till.count==1
        yield from _wait(6)
        yield _E
        yield from _until(g,lambda:g.sale.armed,'second offer')
        yield _E
        yield from _until(g,lambda:not g.sale.busy,'return')
        assert c.money==1 and g.guide.done
        yield from _wait(12)
        yield from frame(g,'Drawer')
        yield from act('E')
        assert c.page=='book',c.page
        yield from frame(g,'Book')
        yield from act('E')
        yield from frame(g,'Skills')
        yield from act('RightMouseButton')
        yield from act('Down')
        yield from act('E')
        yield from act('E')
        yield from frame(g,'Bag')
        yield from act('E')
        assert c.money==0 and g.till.capacity==2
        yield from act('Tab')
        assert c.money==0
        c.go('key')
        yield from frame(g,'KeyLocked')
        prepare_key(c)
        yield from frame(g,'KeyReady')
        yield from act('E')
        assert c.unlocked==2 and c.money==0
        c.manual_save()
        assert json.loads(PATH.read_text(encoding='utf8'))['unlocked']==2
        if '-PrepareRestore' in _CMD:
            return
    # Synthetic late-game coverage only. Real play starts at zero.
    c.credit(sum(sum(row[5]) for row in ITEMS.values()))
    for k,v in ITEMS.items():
        if k=='autoPrint':
            # The gallery fixture covers its separate physical 5/5 requirement.
            continue
        while c.level(k)+1<len(v[4]):
            lv=c.level(k)
            c.purchase(k)
            if c.page=='setup/'+k:
                c.go(None)  # Defer commissioning until the first room.
            assert c.level(k)>lv,k
    c.until=0
    assert g.till.capacity==30 and c.value('grab')==5 and c.value('hand')==10
    g.place((460.,-319.,-4.,-90.))
    yield from _wait(8)
    stock=g.lobby.remain()
    yield from act('E')
    yield from _until(g,lambda:g.press.released,'hand')
    assert c.hands.count(c)==5 and g.lobby.remain()==stock-5,(g.eye,g.order)
    yield from act('E')
    assert c.hands.count(c)==10 and g.lobby.remain()==stock-10
    yield from act('RightMouseButton')
    yield from _until(g,lambda:not g.order,'hand cancel')
    assert g.lobby.remain()==stock
    u.log('CAMPAIGN hand 5+5 returned to pile')
    g.place((458,139,-24,90))
    yield from _wait(5)
    g.bag.update([0])
    c.trade._inspect_bag(c)
    yield from _until(g,lambda:c.trade.data['waiting'],'inspection')
    assert not c.trade.data['started']
    c.trade._sort_one(c)
    assert c.trade.data['started']
    c.go('orders')
    yield from frame(g,'Orders')
    c.go(None)
    g.place((680,143,-16,85))
    yield from _wait(6)
    c.trade.data['store']['till']=[10,5,5,5]
    initial=c.money
    assert g.till.count==0
    yield from act('E')
    assert c.page=='till_actions' and c.rows()[1][0][0]=='Teklifi gör'
    yield from act('E')
    yield from _until(g,lambda:g.sale.armed,'checked delivery')
    yield from frame(g,'Checked')
    paid=g.sale.ticket['total']
    assert g.sale.ticket['mastery']==15 and paid>25
    yield _E
    yield from _until(g,lambda:not g.sale.busy,'checked payment')
    assert c.money==initial+paid
    if '-SaveTransit' in _CMD:
        job=c.trade.data['offers'][0]
        c.trade._accept(c,job)
        assert c.trade.data['jobs']==[job]
    c.go('story')
    yield from frame(g,'Evidence')
    c.go(None)
    g.travel(1)
    yield from _wait(6)
    from PlantAccess import FIRST
    for key in FIRST:
        if c.installed('1:0',key):
            continue
        assert c.placement.start('1:0',key),key
        c.placement.control({'E'},set())
        c.placement.menu(c.page)[1][4][1]()
        c.placement.menu(c.page)[1][0][1]()
        assert c.installed('1:0',key),(key,c.placement.reason,c.placement.dropped)
    yield from frame(g,'FirstRoom')
    c.go('floor')
    yield from frame(g,'Plan')
    c.go('floor_units')
    yield from frame(g,'Layout')
    c.go(None)
    c.lane=1
    c.go('plant')
    yield from _wait(2)
    assert c.lane==0 and c.page=='plant',(c.lane,c.page,g.active)
    yield from act('E')
    assert c.page=='plant_overload'
    c.factory.switch('1:0',True)
    yield from _wait(3)
    assert c.factory.tripped(1)
    c.factory.switch('1:0')
    c.factory.reset(1)
    assert c.factory.powered(1)
    c.go(None)
    c.panels[1]=3
    c.factory.switch('1:0')
    if '-SaveTransit' in _CMD:
        picks=[i for i,n in enumerate(job['need']) for _ in range(n)]
        assert c.trade.feed(c,picks,'1:0',True,True)
        for i in range(2400):
            c.seller.tick(c,.08)
            if c.seller.data['slips']:
                break
        assert c.seller.data['slips'] and c.trade.data['transit']
        c.manual_save()
        u.log('CAMPAIGN saved live parcel en route')
        return
    line=c.factory.data['lines']['1:0']
    # The robot travels in real seconds. A frame count cuts the route short
    # on fast machines before the heater and its belt have time to prime.
    yield from _until(g,lambda:line['done']>3,'robot, heater and first stamps',limit=24.)
    u.log('CAMPAIGN first stamps on belt '+str(line['done']))
    yield from frame(g,'Belt')
    c.trade.flush('1:0')
    balance=c.money
    for i in range(2400):
        c.seller.tick(c,.08)
        if c.seller.data['cycle']:
            break
        assert c.money==balance
    assert c.seller.data['cycle'] and c.money>balance,(c.seller.data,c.money,balance)
    u.log('CAMPAIGN Gişe 1 reached, payment '+str(c.money-balance))
    yield from frame(g,'Courier')
    from StampStock import ORDINARY,FIRST_WONDER
    import PrintLedger
    assert len(c.album)==25 and PrintLedger.complete(c)
    c.purchase('autoPrint')
    assert PrintLedger.auto(c)
    c.go('album')
    yield from frame(g,'Album')
    c.story._view(c,2)
    yield from frame(g,'Close')
    for i in range(7):
        stamp=FIRST_WONDER+i
        if stamp in g.stock.positions:
            assert g.stock.take(*g.stock.positions[stamp])==stamp
        c.trade._inspect(c,stamp,'desk','case')
    c.story._turn(c,81)
    yield from frame(g,'Wonders')
    c.go(None)
    for room in range(3,15):
        before=c.money
        prepare_key(c)
        c.buy_key()
        assert c.unlocked==room and c.money==before
    for r in L.ROOMS:
        assert _both(g,[L.entry(r),L.waypoint(r,75)],str(r['n']))
    u.log('CAMPAIGN physical gates and all 14 thresholds verified')
    if '-FinalCheck' in _CMD:
        import CampaignFinalCheck
        keep=dict(c.levels)
        assert CampaignFinalCheck.verify(c)
        yield from _wait(10)
        c=g.campaign
        assert c.run==2 and c.book and c.unlocked==1
        assert not c.money and not c.album and not g.stock.wonders
        assert g.lobby.remain()==1000000 and len(g.stock.positions)==412
        assert c.levels==keep and not g.bag
        assert not c.story.data['complete']
        c.manual_save()
        yield from frame(g,'Finished')
        return
    c.story.data['stage']=10
    g.place((1420,-1950,-10,-90))
    yield from _wait(5)
    c.story._cross(c,True)
    yield from _wait(7)
    assert c.story.in_platform(g),g.eye
    yield from frame(g,'Platform')
    g.place((-5195.,-28.,0.,-90.))
    c.story.data['stage']=11
    yield from _wait(7)
    yield from frame(g,'Receipt')
    c.story._cross(c,False)
    yield from _wait(4)
    c.manual_save()
    u.log('CAMPAIGN actual cart to conveyor '+str(line['done']))

def input_for(g):
    if _NEXT is None:
        return set(),None
    return {_NEXT[0]},_NEXT[1]

def tick(g):
    global _S,_NEXT
    if _S is None:
        if '-TrayTest' in _CMD.split():
            from TrayTest import check
            _S=check(g)
        elif '-DecisionTest' in _CMD.split():
            from DecisionTest import check
            _S=check(g)
        elif '-SaveMenuTest' in _CMD.split():
            from SaveMenuTest import check
            _S=check(g)
        elif '-TutorialPracticeTest' in _CMD.split():
            from TutorialPracticeTest import check
            _S=check(g)
        elif '-CharacterTest' in _CMD:
            from CharacterTest import check
            _S=check(g)
        elif '-StationTest' in _CMD:
            from StationTest import check
            _S=check(g)
        elif '-HomeTest' in _CMD:
            from HomeTest import check
            _S=check(g)
        elif '-QuantityTest' in _CMD:
            from QuantityTest import check
            _S=check(g)
        elif '-GalleryTest' in _CMD.split():
            from GalleryTest import check
            _S=check(g)
        elif '-PriceTest' in _CMD.split():
            from PriceTest import check
            _S=check(g)
        elif '-BookTest' in _CMD:
            from BookTest import check
            _S=check(g)
        elif '-QuietCheck' in _CMD:
            from QuietCheck import check
            _S=check(g)
        elif '-SurfaceAudit=' in _CMD:
            from SurfaceProbe import survey
            _S=survey(g)
        else:
            _S=journey(g)
    assert g.clock<(240. if '-SurfaceAudit=' in _CMD else 120.)
    try:
        _NEXT=next(_S)
    except StopIteration:
        u.log('CAMPAIGN passed')
        u.SystemLibrary.execute_console_command(g.w,'Quit')

