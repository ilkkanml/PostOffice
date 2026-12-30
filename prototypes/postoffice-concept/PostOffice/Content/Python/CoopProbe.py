# PROTOTYPE - NOT FOR PRODUCTION
"""In-engine acceptance checks. Activated only with -CoopProbe on loopback."""
from pathlib import Path
import math
import time
import unreal as u


def shot(session, name):
    """Capture this viewport only. Each role has its own evidence files."""
    role = 'host' if session.host else 'guest'
    dest = Path(__file__).resolve().parents[2]/'Saved'/'CoopTests'/(role+'-'+name+'.png')
    dest.parent.mkdir(parents=True, exist_ok=True)
    u.SystemLibrary.execute_console_command(session.g.w, 'Shot ShowUI -nosuffix filename='+dest.as_posix())


def wait(g, condition, label, limit=45):
    """Keep both network pumps and simulation ticks alive while awaiting the peer."""
    deadline = time.monotonic()+limit
    while not condition():
        assert time.monotonic() < deadline, (label, g.press.phase, g.sale.state, g.coop.link.status)
        yield


def walk(s):
    """Drive the actual UE character on two independent headings and compare the received poses."""
    g = s.g
    sign = 1 if s.host else -1
    g.place((460-220*sign, 32, -6, 0 if s.host else 180))
    yield from wait(g, lambda: s.remote and g.frames > 12, 'connect', 150)
    # Announce the initial location before either pawn starts moving.
    s.mark('ready')
    yield from wait(g, lambda: 'ready' in s.peer_marks, 'movement barrier')
    start = g.pawn.get_actor_location().x
    peer = s.remote[0]
    while (g.pawn.get_actor_location().x-start)*sign < 66:
        assert g.clock < 190, 'pawn blocked'
        g.pawn.add_movement_input(u.Vector(float(sign),0.,0.), 1.)
        yield
    s.mark('walked')
    yield from wait(g, lambda: 'walked' in s.peer_marks and (peer-s.remote[0])*sign > 40, 'remote pawn')
    for _ in range(15):
        yield
    here = g.pawn.get_actor_location()
    assert math.cos(math.radians(g.yaw-s.remote[3])) < -.9
    u.log('COOP WALK OK local %.2f -> %.2f peer %.2f -> %.2f yaw %.1f / %.1f' %
          (start, here.x, peer, s.remote[0], g.yaw, s.remote[3]))
    shot(s,'walk')
    for _ in range(15):
        yield
    s.mark('seen')
    yield from wait(g, lambda: 'seen' in s.peer_marks, 'viewports')


def run(session):
    """Run two-peer checks with edge input through Game.update, then exit this test process."""
    yield from walk(session)
    for _ in range(15):
        yield
    u.log('COOP PROBE PASS')
    u.SystemLibrary.execute_console_command(session.g.w, 'Quit')
    while True:
        yield
