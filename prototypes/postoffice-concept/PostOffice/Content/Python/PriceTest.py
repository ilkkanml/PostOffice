# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do notebook and local inlet transactions debit exactly the planned price?
"""Unreal -ShiftTest -PriceTest, then repeat with -RestoreCampaign. Synthetic balances only."""
import unreal as u
import CampaignStore as store
import PlantAccess
from Campaign import PATH
from EconomyPlan import ROUTE
from ShiftGuideTest import _wait


def _state(c):
    return (dict(c.levels),list(c.panels),list(c.pipes.data['paid']),
            {k:list(v) for k,v in c.unplaced.items()})


def _purchase(c,key,zone,tier,price):
    """Change local context only within this frame. No travel, production or door test."""
    g=c.g
    g.active=zone or 0
    c.unlocked=max(1,g.active)
    pipe=key=='tube'
    page='pipe/%d:0'%zone if pipe else 'item/'+key
    before=_state(c)
    c.credit(price-1)
    c.go(page)
    label,buy=c.rows()[1][0]
    if pipe:
        assert buy is None and '1 P' in label,label
        assert not c.pipes.connect(zone)
    else:
        assert c.level(key)==tier-1 and label.endswith('/   %d para'%price),label
        buy()
    assert c.page==page and c.money==price-1 and _state(c)==before,(key,zone,tier)
    c.credit(1)
    label,buy=c.rows()[1][0]
    assert buy is not None,label
    if pipe:
        assert '10.000 P' in label and price==10000,label
        g.active=0
        buy()
        assert _state(c)==before and c.money==price
        g.active=zone
    buy()
    assert c.money==0,(key,tier,c.money)
    levels,panels,paid,pending=before
    if pipe:
        paid.append(zone)
        # Repeat with sufficient funds to expose accidental double charges.
        c.credit(price)
        buy()
        assert c.pipes.connect(zone) and c.money==price
        c.credit(-price)
        for lane in c.lanes:
            if lane.startswith(str(zone)+':'):
                c.go('pipe/'+lane)
                assert any('ödendi' in r[0] for r in c.rows()[1]),lane
    elif key=='panel':
        panels[zone]+=1
    else:
        levels[key]+=1
        if PlantAccess.FIRST.get(key)==tier:
            pending[key]=list(c.lanes)
            assert c.page=='setup/'+key,c.page
    assert _state(c)==before,(key,zone,tier)
    c.go(None)


def check(g):
    flags=u.SystemLibrary.get_command_line().split()
    assert {'-ShiftTest','-PriceTest'}<=set(flags) and PATH.name=='PriceTest.json'
    c=g.campaign
    c.save_delay=99999
    yield from _wait(22)
    assert not c.money
    if '-RestoreCampaign' not in flags:
        c.book=g.guide.done=True
        assert not any(c.panels) and c.pipes.data['paid']==[0]
        for i,stage in enumerate(ROUTE):
            for entry in stage:
                _purchase(c,*entry)
            u.log('ECONOMY stage %d / %d purchases / %d P'%
                  (i+1,len(stage),sum(row[3] for row in stage)))
        g.active=0
        c.unlocked=14
        c.apply()
        c.manual_save()
    levels={k:v[3] for k,v in store.ITEMS.items()}
    panels=[0]*15
    paid=[0]
    for stage in ROUTE:
        for key,zone,tier,_ in stage:
            if key=='tube':
                paid.append(zone)
            elif key=='panel':
                panels[zone]=tier
            else:
                levels[key]=tier
    pending={k:list(c.lanes) for k,n in PlantAccess.FIRST.items() if levels[k]>=n}
    assert c.book and not c.money and c.unlocked==14
    assert _state(c)==(levels,panels,paid,pending)
    saved=store.load(PATH)
    assert saved['levels']==levels and saved['panels']==panels and saved['unplaced']==pending
    assert saved['pipes']['paid']==paid and not saved['money']
    u.log('ECONOMY prices PASS / restore=%s / %d purchases / %d P / paid=%s'%(
        '-RestoreCampaign' in flags,sum(map(len,ROUTE)),sum(r[3] for s in ROUTE for r in s),paid))
