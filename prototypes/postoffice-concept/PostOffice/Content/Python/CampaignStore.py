# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a save keep every envelope, delivery, discovery and stamp exactly once?
import os
import math
import json
from pathlib import Path

CONFIG=json.loads(Path(__file__).with_name('CampaignData.json').read_text(encoding='utf8'))
ITEMS={r[0]:r for r in CONFIG['tiers']}
CATALOG=tuple(ITEMS)
CHAPTERS=(0,CATALOG.index('bag'),CATALOG.index('press'),len(CATALOG))
VERSION=1

def letter_capacity(hand,tray):
    """One hand before purchase. The tray rating includes that first bundle."""
    return hand*max(1,tray)

def can_afford(money,price):
    """The current notebook price is the full cost. Keys never reserve cash."""
    return 0<=price<=money

def load(path):
    if not path.exists():
        return None
    state=json.loads(path.read_text(encoding='utf8'))
    if state['version']!=VERSION:
        raise ValueError('Kayıt sürümü uyumsuz')
    # Normalize optional fittings in memory only. A pre-network save owns
    # neither the hub nor any connection, even on a fully automated floor.
    if 'levels' in state:
        for name,entry in ITEMS.items():
            state['levels'].setdefault(name,entry[3])
    for plan in state.get('layout',{}).values():
        plan['links'].setdefault('tube',False)
        plan['bends'].setdefault('tube',[])
    return state

def save(path,state):
    """Atomic replacement on the same volume. Never parse or execute user code."""
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.saving')
    with tmp.open('w',encoding='utf8') as out:
        json.dump(state,out,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp,path)

def encode(c):
    g=c.g
    assert not g.order and not g.sale.busy and not g.flying
    pawn=g.pawn.get_actor_location()
    return dict(version=VERSION,run=c.run,levels=c.levels,panels=c.panels,
        unlocked=c.unlocked,album=sorted(c.album),book=c.book,taught=g.guide.done,
        lesson=getattr(c,'lesson','ready'),pawn_xy=[pawn.x,pawn.y],
        coord=[*g.eye[:2],g.pitch,g.yaw],intro=g.intro,stamps=g.stamps,
        bag=dict(g.bag),money=c.money,torch=g.night.torch_on,
        stock=g.stock.seed,mix=g.mix.seed,unchecked=sorted(g.stock.unchecked),
        wonders=g.stock.wonder_envelopes,
        marks=[[list(k),v] for k,v in g.stock._marks.items()],
        faces=[[list(k),v] for k,v in g.mix._returned.items()],
        piles={key:([row[2] for row in lane.data.piles],lane.manual) for key,lane in c.lanes.items()},
        echoes=sorted(g.night.echoes.visit.seen),outages=sorted(g.night.events.finished),
        reflection=g.night.echoes.glass.state.pose if g.night.echoes.glass.state.held else None,
        desk=c.hands.desk,trade=c.trade.data,story=c.story.data,
        layout=c.floor.data,factory=c.factory.data,seller=c.seller.data,
        unplaced=getattr(c,'unplaced',{}),
        pipes=c.pipes.data if hasattr(c,'pipes') else {})

def _pawn_pose(state,pawn):
    """Place the capsule at its own position, keeping the saved view angles."""
    x,y,pitch,yaw=state['coord']
    if 'pawn_xy' in state:
        return (*state['pawn_xy'],pitch,yaw)

    # Older saves only recorded the camera. Rotate the live component offset
    # into the saved heading before subtracting it from the saved eye position.
    from unreal import CameraComponent
    eye=pawn.get_component_by_class(CameraComponent).get_world_location()
    centre=pawn.get_actor_location()
    dx,dy=eye.x-centre.x,eye.y-centre.y
    angle=math.radians(yaw-pawn.get_actor_rotation().yaw)
    co,si=math.cos(angle),math.sin(angle)
    return (x-dx*co+dy*si,y-dx*si-dy*co,pitch,yaw)


def restore(c,state):
    from ShiftRoute import show
    g=c.g
    c.run=state['run']
    c.levels={name:item[3] for name,item in ITEMS.items()}
    c.levels.update(state['levels'])
    # A pre-placement campaign already owns its physical layouts.
    c.unplaced={k:list(lines) for k,lines in state.get('unplaced',{}).items()}
    c.panels=state['panels']
    c.book=state['book']
    c.unlocked=state['unlocked']
    c.album=set(state['album'])
    g.intro=state['intro']
    g.guide.done=state['taught']
    g.stamps=state['stamps']
    g.till._money=state['money']
    g.bag.clear()
    g.bag.update({int(k):v for k,v in state['bag'].items()})
    g.night.torch_on=state['torch']
    g.night.events.finished=set(state['outages'])
    g.night.echoes.visit.seen=set(state['echoes'])
    from ShiftEcho import SPAN
    for n in g.night.echoes.visit.seen:
        g.night.echoes.art.pose(n,SPAN,SPAN)
    mirror=g.night.echoes.glass.state
    mirror.pose=state.get('reflection')
    mirror.held=mirror.pose is not None
    g.stock.unchecked=set(state['unchecked'])
    g.stock.wonder_envelopes={int(k):tuple(v) for k,v in state['wonders'].items()}
    g.stock._marks={tuple(k):{int(d):s for d,s in v.items()} for k,v in state['marks']}
    g.mix._returned={tuple(k):tuple(v) for k,v in state['faces']}
    for i in range(5):
        for prefix in ('intro','stamp'):
            show(g.actors[prefix+str(i)],i<g.intro)
    for origin,(counts,manual) in state['piles'].items():
        lane=c.lanes[origin]
        lane.manual=manual
        assert len(counts)==len(lane.stock)
        for i,n in enumerate(counts):
            if lane.data.piles[i][2]!=n or (lane.r['n'],lane.side,i) in g.mix._returned:
                lane.data.piles[i][2]=n
                lane.restock(i,True)
    c.hands.desk=state['desk']
    c.trade.data=state['trade']
    c.seller.data=state['seller']
    c.factory.data=state['factory']
    c.factory.migrate()
    import PrintLedger
    PrintLedger.restore_losses(c)
    c.floor.data=state['layout']
    if hasattr(c,'pipes'):
        c.pipes.restore(state.get('pipes',{}))
    c.story.data=state['story']
    g.place(_pawn_pose(state,g.pawn))

