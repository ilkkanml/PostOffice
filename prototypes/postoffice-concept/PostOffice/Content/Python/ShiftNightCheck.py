# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a blackout interrupt a shift without losing any mail?
# Date: 2026-12-29
"""Run with the engine's Python, outside Unreal."""
from ShiftCourier import Lane
from ShiftCross import Cross
import ShiftLayout as L
from ShiftNight import Events, SECONDS, in_view
from types import SimpleNamespace as NS
from unittest import TestCase


class MenuClock(TestCase):
    def test_active_outage_ends_while_reading_without_starting_another(self):
        from ShiftNight import Night
        for n,seconds in SECONDS.items():
            game=NS(active=n, runs={n:[NS(data=NS(powered=False))]})
            night=Night.__new__(Night)
            night.game=game
            night.events=Events()
            night.beats=()
            night.events.step(n,.01,True)
            night.menu_step(seconds-.2)
            self.assertEqual(night.events.active,n)
            night.menu_step(.3)
            self.assertEqual(night.events.active,0)
            self.assertTrue(game.runs[n][0].data.powered)
            night.menu_step(seconds)
            self.assertEqual(night.events.finished,{n})

def bank(n, i=0):
    room=L.ROOMS[n-1]
    return Lane(L.piles(room, i), room['base'])

def verify_power(n):
    a=bank(n)
    b=bank(n,1) if n==14 else a
    route=Cross(b,a) if n==14 else a
    route.step(1.)
    previous=b.x,b.y
    b.powered=False
    route.step(100.)
    assert (b.x,b.y)!=previous
    assert b.state=='unloading' and b.load>0 and b.delivered==0
    cargo=b.load
    route.step(200.)
    assert b.load==cargo and b.delivered==0
    b.powered=True
    route.step(2.)
    assert b.delivered==cargo and 0<b.processed<cargo
    b.powered=False
    saved=b.belt,b.processed
    route.step(80.)
    assert (b.belt,b.processed)==saved
    b.powered=True
    route.step(150.)
    assert b.processed>saved[1]
    assert sum(p[2] for p in a.piles)+b.load+b.delivered==sum(p[2] for p in L.piles(L.ROOMS[n-1],0))

def verify_timing():
    events=Events()
    for n in (3,5,11,14):
        events.step(n,.3,False)
        assert not events.active and n not in events.finished
        events.step(n,.04,True)
        assert events.active==n
        events.step(n,SECONDS[n]-.1,False)
        assert events.active==n
        events.step(n,.2,True)
        assert not events.active
        events.step(n,.3,True)
        assert not events.active
    events=Events()
    events.step(3,.01,True)
    events.step(5,.05,True)
    assert not events.active and 3 in events.finished and 5 not in events.finished
    assert not in_view(3,338,1015,0,-1,True)
    assert not in_view(3,445,380,1,0,True)
    assert in_view(3,445,380,-.56,-.82,True)
    assert not in_view(5,111,490,-1,0,False)
    assert in_view(5,111,490,-.85,-.53,True)
    assert in_view(11,673,810,.84,-.49,True)
    assert in_view(14,574,268,0,-1,True)

if __name__=='__main__':
    verify_timing()
    verify_power(3)
    verify_power(14)
    a=bank(5)
    a.state='charging'
    a._pause('charging',1.,0.)
    a.powered=False
    a.step(3.)
    assert a._left==1.
    print('NIGHT timers, sightlines, battery, cargo, belt and recovery OK')
