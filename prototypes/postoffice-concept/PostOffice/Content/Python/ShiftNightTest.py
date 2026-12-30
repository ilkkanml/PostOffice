# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do all four local cues fire once and return the original lighting?
# Date: 2026-12-29
"""Only used with -ShiftTest -NightTest. Never uses the player's session."""
import unreal as u
import ShiftLayout as L
from ShiftTest import _shot

VIEWS={3:(408,287,-3,47),5:(130,511,-9,40),
       11:(688,809,-24,-31),14:(574,276,-12,-85)}
SHOTS={3:.57,5:1.47,11:2.3,14:3.1}
BEAM_ONLY='-BeamCheck' in u.SystemLibrary.get_command_line()


def input_for(g):
    if BEAM_ONLY:
        return {'T'} if 11<=g.frames<=14 or g.frames==22 else set()
    if 38<=g.frames<=44 or g.frames==66:
        return {'T'}
    return set()


def tick(g):
    f=g.frames
    night=g.night
    e=night.events
    if BEAM_ONLY:
        if f==6:
            g.place((*L.world(L.ROOMS[10],635,841)[:2],-12,-32))
        if f==16:
            assert night.torch_on and night.lights.enabled
            _shot(g,'NightBeam')
        if f==28:
            assert not night.torch_on and not night.lights.enabled
            u.log('NIGHT HUD beam check complete')
            u.SystemLibrary.execute_console_command(g.w,'Quit')
        return
    if f==21:
        g.place(L.waypoint(L.ROOMS[0],135))
        assert all(night.audio.clips.values())
        assert all(len(c)>3 for c in night.lights.circuits.values())
        g.beat_shots=set()
        g.other=g.runs[2][0]
        g.other.enabled=True
    if f==34:
        _shot(g,'NightNormal')
    if f==58:
        assert night.torch_on and night.lights.enabled
        _shot(g,'NightTorch')
    if f==74:
        assert not night.torch_on and not night.lights.enabled
        g.to_see=list(VIEWS)
        g.inspecting=None
        g.speed=10
    if f<76:
        return
    if g.clock>90.:
        raise AssertionError((g.inspecting,g.active,e.active,e.elapsed,g.eye))
    if g.inspecting is None:
        if not g.to_see:
            assert len(e.finished)==4 and len(g.beat_shots)==4
            assert not g.order and not g.bag and not g.till.money
            u.log('NIGHT verified torch edges, 4 local events, recovery and independent room')
            u.SystemLibrary.execute_console_command(g.w,'Quit')
            return
        n=g.inspecting=g.to_see.pop(0)
        x,y,pitch,yaw=VIEWS[n]
        g.place((*L.world(L.ROOMS[n-1],x,y)[:2],pitch,yaw))
        lane=g.runs[n][-1]
        if n==5:
            lane.data.step(26.)
            lane.render(True)
            assert lane.data.processed>0
        else:
            lane.enabled=True
        g.recovered=0
        g.cue_start=None
        g.voltage=[c.intensity for c,_,_,_,_,kind in night.lights.circuits[n] if kind=='nightlamp']
        return
    n=g.inspecting
    d=g.runs[n][-1].data
    if e.active:
        assert e.active==n and not d.powered
        if g.cue_start is None:
            g.cue_start=(d.processed,d.delivered,g.other.data.processed)
        assert (d.processed,d.delivered)==g.cue_start[:2]
        if n not in g.beat_shots and e.elapsed>=SHOTS[n]:
            _shot(g,'NightRoom%02d'%n)
            u.log('NIGHT shot %d time %.2f'%(n,e.elapsed))
            g.beat_shots.add(n)
    elif n in e.finished:
        g.recovered+=1
        assert d.powered
        assert [c.intensity for c,_,_,_,_,kind in night.lights.circuits[n] if kind=='nightlamp']==g.voltage
        if g.recovered==12:
            assert g.other.data.processed>g.cue_start[2] or n==3
            if n==3:
                _shot(g,'NightRestored')
            u.log('NIGHT restored %d'%n)
        if g.recovered>20:
            g.inspecting=None
