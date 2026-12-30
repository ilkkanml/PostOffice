# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the image keep its pose as the visitor moves to a different window bay?
# Date: 2026-12-29
"""Engine integration checks. Never selected during an ordinary play session."""
import math
import unreal as u
import ShiftLayout as L
from ShiftTest import _shot

GLASS_ONLY='-EchoGlass' in u.SystemLibrary.get_command_line()
GALLERY='-EchoGallery' in u.SystemLibrary.get_command_line()


def place(g,n,x,y,dx,dy,pitch=-4.):
    r=L.ROOMS[n-1]
    yaw=math.degrees(math.atan2(-dy*r['side'],-dx*r['side']))
    g.place((*L.world(r,x,y)[:2],pitch,yaw))


def check(g):
    assert g.night.echoes
    assert all(g.night.echoes.audio.clips.values())
    assert g.stamps==0 and g.intro==5 and not g.till.money
    assert sum(a.remain() for a in g.lines())==1000000
    assert not g.night.events.finished


def tick(g):
    f=g.frames
    echoes=g.night.echoes
    if GALLERY:
        gallery(g,echoes,f)
        return
    r=echoes.glass.state
    if f==5:
        check(g)
        g.ui=False
        place(g,7,891,159,0,-1)
    if f==15:
        assert r.pose and not r.held, (r.pose,g.eye)
        g.first=r.pose
        place(g,7,910,151,0,-1)
    if f==21:
        assert r.pose and r.pose!=g.first and not r.held
        _shot(g,'EchoTracked')
    if f==24:
        place(g,7,840,198,0,-1)
    if f==30:
        assert r.held and r.pose[1]>900, (r.pose,g.eye)
        g.left=r.pose
        _shot(g,'EchoRemains')
        u.log('ECHO glass tracked %.1f then fixed at %.1f while visitor moved to x=840'%(g.first[1],r.pose[1]))
    if f==35:
        place(g,8,338,675,0,-1)
    if f==41:
        assert r.held and r.pose==g.left and echoes.audio.room==8
        place(g,7,1006,151,-.42,-1)
    if f==47:
        assert r.held and r.pose==g.left and echoes.audio.dim
        _shot(g,'EchoReturn')
        u.log('ECHO reentry still fixed')
    if f==51:
        if GLASS_ONLY:
            u.SystemLibrary.execute_console_command(g.w,'Quit')
            return
        place(g,1,338,830,0,-1)
    if f==55:
        assert echoes.audio.room==1
        place(g,2,537,575,1,0)
    if f==70:
        assert echoes.visit.saw_box and 2 not in echoes.visit.seen
        place(g,2,537,575,-1,0)
    if f==76:
        assert 2 in echoes.visit.seen
        place(g,4,456,976,1,-.4)
    if f==93:
        assert 4 in echoes.visit.seen
        _shot(g,'EchoCoat')
    if f==98:
        place(g,6,536,986,0,-1,-30.)
    if f==104:
        place(g,6,536,917,0,-1,-30.)
    if f==157:
        assert 6 in echoes.visit.seen
        _shot(g,'EchoHeel')
    if f==163:
        place(g,9,560,203,0,-1)
    if f==190:
        assert 9 in echoes.visit.seen
        place(g,10,456,222,0,-1)
    if f==214:
        assert 10 in echoes.visit.seen
        _shot(g,'EchoHatch')
    if f==221:
        place(g,12,574,212,0,-1)
    if f==237:
        assert echoes.audio.plan>0.
        _shot(g,'EchoPlan')
    if f==243:
        place(g,13,574,540,0,-1,-16.)
    if f==266:
        check(g)
        assert echoes.visit.seen=={2,4,6,9,10,12,13},echoes.visit.seen
        assert r.held and r.pose==g.left
        u.log('ECHO verified all ten rooms, zero extra outages, intact inventory and collection')
        u.SystemLibrary.execute_console_command(g.w,'Quit')


VIEWS=(
    (2,535,600,1,-.15,-4,'Cubbies',3.),
    (4,456,976,1,-.36,-6,'Coat',.32),
    (6,510,999,.17,-1,-39,'Heel',3.),
    (9,566,165,0,-1,-4,'Conduit',3.),
    (10,456,181,0,-1,-7,'Hatch',1.64),
    (12,574,207,0,-1,-2,'Plan',3.),
    (13,574,404,0,-1,-19,'Tracks',3.),
)


def gallery(g,echoes,f):
    """Isolate layouts from trigger tests for repeatable rendering on slower hardware."""
    if f<6:
        return
    g.ui=False
    which,t=divmod(f-6,12)
    if which==len(VIEWS) or (which==2 and '-CoatCheck' in u.SystemLibrary.get_command_line()):
        u.log('ECHO gallery finished')
        u.SystemLibrary.execute_console_command(g.w,'Quit')
        return
    n,x,y,dx,dy,pitch,name,at=VIEWS[which]
    if t==0:
        place(g,n,x,y,dx,dy,pitch)
        echoes.visit.seen.add(n)
    echoes.art.pose(n,at,3.)
    if t==6:
        _shot(g,'Archive'+name)
