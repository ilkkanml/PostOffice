# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a fixed HUD survive camera movement in the campaign viewport?
import re
import math
import unreal as u
import ShiftLayout as L
from ShiftGuideTest import _wait,_until,_E,_RIGHT,_DRAG

CMD=u.SystemLibrary.get_command_line()


def check(g):
    """Drive the real controls in the isolated -ShiftTest world."""
    assert '-ShiftTest' in CMD and '-RestoreCampaign' not in CMD
    c=g.campaign
    ui=g.quiet
    c.save_delay=99999
    run=re.search(r'-QuietId=(\w+)',CMD)[1]
    def shot(name):
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+name+'.png'
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
    def anchor(name):
        assert name in ui.visible
        widget,slot=ui.widgets[name]
        assert widget.get_visibility()==u.SlateVisibility.HIT_TEST_INVISIBLE
        p=slot.get_position()
        return p.x*ui.size[2],p.y*ui.size[2]
    def rotate():
        anchors={n:anchor(n) for n in ('Aim','Stamp','count')}
        w,h=g.pc.get_viewport_size()
        assert math.dist(anchors['Aim'],(w/2,h/2))<1,anchors
        worst=0.
        angles=set()
        for i in range(40):
            g.pc.set_control_rotation(u.Rotator(pitch=45*math.sin(i*.63),yaw=i*29.))
            yield None
            angles.add(round(g.yaw))
            for k,p in anchors.items():
                worst=max(worst,math.dist(anchor(k),p))
            if '-PixelSeries' in CMD and i<30:
                shot('R%dF%02d'%(g.active,i))
            if i==15 and not g.active:
                shot('Turning')
        u.log('QUIET turn %d, %d angles, max %.3f px %s'%(g.active,len(angles),worst,anchors))
        assert worst<=1. and len(angles)>=30
    if '-RotateOnly' in CMD:
        c.book=g.guide.done=True
        yield from _wait(30)
        yield from rotate()
        g.place(L.waypoint(L.ROOMS[0],115))
        yield from _wait(16)
        yield from rotate()
        return
    yield from _wait(50)
    shot('Guide')
    yield from _wait(6)
    g.place((458,139,-24,90))
    yield from _wait(18)
    shot('Desk')
    yield from _wait(4)
    yield _E
    yield from _until(g,lambda:g.press.released and g.press.age>.3,'pickup')
    yield _E
    yield from _until(g,lambda:g.press.phase=='tray','tray')
    yield from _wait(4)
    yield _E
    yield from _until(g,lambda:g.press.phase=='lever','lever')
    yield _E
    yield from _until(g,lambda:g.press.phase=='heating','heating')
    yield from _wait(2)
    shot('Heat')
    yield from _until(g,lambda:g.press.phase=='peel' and g.ready,'peel')
    yield _DRAG
    yield from _wait(5)
    assert g.drag==.5
    shot('Peel')
    yield from _wait(4)
    yield _DRAG
    yield from _until(g,lambda:g.flying>0,'flight')
    assert 'Stamp' in ui.visible and g.till.count==1
    yield from _until(g,lambda:not g.order,'dispatch')
    g.place((680,143,-16,85))
    yield from _wait(8)
    yield _E
    yield from _until(g,lambda:g.sale.armed,'offer')
    yield from _wait(12)
    assert {'quote','risk','money'}<=ui.visible
    shot('Offer')
    yield from _wait(5)
    yield _RIGHT
    yield from _until(g,lambda:not g.sale.busy,'cancel')
    assert not c.money and g.till.count==1
    yield from _wait(8)
    g.guide.done=True
    yield _E
    yield from _until(g,lambda:g.sale.armed,'second')
    yield from _wait(8)
    shot('Sale')
    yield from _wait(5)
    yield _E
    yield from _until(g,lambda:not g.sale.busy,'return')
    assert c.money==1 and g.till.count==0
    c.book=True
    g.place(L.START_POSE)
    yield from _wait(38)
    shot('Hall')
    yield from _wait(6)
    yield from rotate()
    yield ('Escape',None)
    yield from _wait(3)
    assert c.page=='pause'
    c.cursor=2
    yield _E
    yield from _wait(3)
    assert not ui.visible
    yield ('Tab',None)
    yield from _wait(2)
    yield ('Tab',None)
    yield from _wait(4)
    c.unlocked=14
    c.apply()
    c.save_delay=99999
    g.place(L.waypoint(L.ROOMS[-1],115))
    yield from _wait(18)
    shot('Entry')
    yield from _wait(12)
    yield from rotate()
    g.place(L.waypoint(L.ROOMS[-1],115))
    yield from _wait(50)
    shot('Room')
    yield from _wait(5)
    g.place((289.43545,-379.657,-15.1256,-34.825))
    yield from _wait(38)
    shot('Stack')
    yield from _wait(6)
    yield ('Tab',None)
    yield from _wait(5)
    assert c.page and 'Stamp' not in ui.visible
    shot('Wallet')
    yield from _wait(8)
    u.log('QUIET verified')

