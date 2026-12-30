# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a visitor cancel, resume and reach exactly one real payment?
"""Integration + UI, BLOCKING. Run with -ShiftTest -GuideTest.
Retain the 1280x720 Guide* captures under production/qa/evidence.
Only submit inputs. Game.update owns time, camera transitions and transactions.
"""
import math

import unreal as u
from ShiftPress import FOCUS
from ShiftTest import _shot

_RUN=None
_NEXT=None
_E=('E',None)
_LEFT=('LeftMouseButton',None)
_RIGHT=('RightMouseButton',None)
_DRAG=('LeftMouseButton',(0.,11.5))


def _wait(frames,button=None):
    for _ in range(frames):
        yield button


def _until(g,ready,label,button=None,limit=3.):
    start=g.clock
    while not ready():
        assert g.clock-start<limit,(label,g.press.phase,g.sale.state,g.guide.cue)
        yield button


def _expect(g,step,*cues):
    guide=g.guide
    assert guide.visible and guide.step==step and guide.cue in cues,(
        step,cues,guide.visible,guide.step,guide.cue,g.press.phase,g.sale.state)


def _view(g,name,step,*cues,button=None):
    # Let the temporal history settle on a new card. Heat and payment are timed.
    yield from _wait(5 if name in ('Heat','Paid') else 13,button)
    _expect(g,step,*cues)
    _shot(g,'Guide'+name)
    u.log('GUIDE capture %s step=%d cue=%s'%(name,step,g.guide.cue))
    yield from _wait(3,button)


def _pose(g):
    return (*g.eye,g.pitch,g.yaw)


def _restored(g,pose):
    assert g.view_start is None and math.dist(_pose(g),pose)<2.,(pose,_pose(g))


def _journey(g):
    p,s,t,guide=g.press,g.sale,g.till,g.guide
    yield from _wait(24)
    assert g.intro==5 and not g.order and not t.money and not t.count
    yield from _view(g,'Start',1,'desk','take')
    for key in ('H','G'):
        yield (key,None)
        yield from _wait(2)
        assert not guide.visible and not guide.done,(key,guide.cue)
        assert not (g.ui if key=='H' else g.furnished)
        yield (key,None)
        yield from _wait(4)
        assert g.ui and g.furnished and guide.visible and not guide.done

    yield ('F',None)
    yield from _wait(10)
    assert g.find()==(None,4)
    yield from _view(g,'Desk',1,'take')
    origin=_pose(g)

    # Holding the pickup button cannot place the letter. Right click returns it.
    yield _E
    first=(g.face,g.stamp)
    yield from _until(g,lambda:p.age>.35,'held pickup',_E)
    assert p.phase=='carry' and g.intro==4 and not p.released
    _expect(g,2,'releasePlace')
    yield _RIGHT
    yield from _wait(4)
    assert g.intro==5 and not g.order and p.phase=='idle' and not t.count
    assert first==(g.mix.face(0,0,0,5),g.stock.peek(0,0,0,5))
    _expect(g,1,'take')

    yield _E
    yield from _until(g,lambda:p.released and p.age>.25,'release after pickup')
    assert (g.face,g.stamp)==first and p.phase=='carry'
    yield from _view(g,'Place',2,'place')
    yield _LEFT
    yield from _until(g,lambda:p.phase=='tray','tray')
    yield from _view(g,'Tray',3,'tray')
    yield _E
    yield from _until(g,lambda:p.phase=='lever','press focus')
    yield from _view(g,'Lever',4,'lever')
    assert math.dist((g.pitch,g.yaw),FOCUS[2:])<1.
    yield _E
    yield from _until(g,lambda:p.phase=='heating','heat',_E)
    yield from _view(g,'Heat',4,'heating',button=_E)
    yield from _until(g,lambda:p.phase=='peel','locked peel',_E)
    yield from _wait(3,('E',(0.,23.)))
    assert not g.ready and not g.drag and not t.count and not g.stamps
    _expect(g,5,'releasePeel')
    yield from _view(g,'Peel',5,'peel')
    yield _DRAG
    assert math.isclose(g.drag,.5)
    yield from _view(g,'Resume',5,'resume')
    assert math.isclose(g.drag,.5) and not t.count and g.order==(None,4)
    yield _DRAG
    assert g.peeled and g.flying and p.phase=='dispatch' and g.stamps==1
    yield from _until(g,lambda:p.phase=='shred','automatic shred')
    yield from _until(g,lambda:p.phase=='idle','camera return')
    yield from _wait(5)
    _restored(g,origin)
    assert not g.order and not g.flying and g.intro==4 and g.bag=={first[1]:1}

    # A full bag blocks another ordinary pickup. Face the adjacent window.
    yield _E
    assert not g.order and t.full and g.intro==4
    g.place((523.,136.,-12.,40.))
    yield from _view(g,'Walk',6,'cashier')
    g.place((680.,143.,-16.,85.))
    yield from _view(g,'Cashier',6,'offer')
    till_pose=_pose(g)
    yield _E
    yield from _until(g,lambda:s.state=='quote','held quote',_E)
    yield from _wait(6,_E)
    assert t.offer==1 and not s.armed and t.full and not t.money
    _expect(g,6,'releaseSale')
    yield from _view(g,'Quote',6,'confirm')
    assert s.armed and t.full and t.offer==1
    yield _RIGHT
    yield from _until(g,lambda:not s.busy,'cancel quote')
    yield from _wait(5)
    _restored(g,till_pose)
    assert not t.offer and not t.money and g.bag=={first[1]:1}
    _expect(g,6,'offer')

    yield _E
    yield from _until(g,lambda:s.state=='quote' and s.armed,'retry quote')
    yield from _wait(4)
    _expect(g,6,'confirm')
    assert not guide.done and t.offer==1 and not t.money
    yield _E
    paid_at=g.clock
    assert s.state=='paid' and t.money==1 and not t.offer and not g.bag
    yield from _view(g,'Paid',6,'complete',button=_E)
    yield from _until(g,lambda:not s.busy,'payment return',_E)
    yield from _wait(4)
    _restored(g,till_pose)
    assert guide.visible and t.money==1
    yield from _until(g,lambda:g.clock-paid_at>=3.3,'completion timeout',limit=4.)
    assert guide.done and not guide.visible and not guide.step
    yield ('F',None)
    yield from _wait(10)
    assert g.find()==(None,3) and guide.done and not guide.visible
    _shot(g,'GuideAfter')
    yield from _wait(6)
    yield _E
    assert g.order==(None,3) and not guide.visible
    yield _RIGHT
    yield from _wait(4)
    assert not g.order and guide.done and not guide.visible and g.intro==4
    assert t.money==1 and not t.offer and not t.count and g.stamps==1
    u.log('GUIDE verified six steps, cancellations, curl, cameras, one payment and dismissal')
    u.SystemLibrary.execute_console_command(g.w,'Quit')


def input_for(game):
    """Supply this tick's held buttons and mouse displacement before Game.control."""
    if _NEXT is None:
        return set(),None
    key,delta=_NEXT
    return {key},delta


def tick(game):
    """Advance the test only after the normal control and HUD update has finished."""
    global _RUN,_NEXT
    if _RUN is None:
        _RUN=_journey(game)
    assert game.clock<60.,(game.press.phase,game.sale.state,game.guide.cue)
    if not game.till.money:
        assert not game.guide.done and game.guide.cue!='complete'
    _NEXT=next(_RUN,None)
