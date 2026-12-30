# PROTOTYPE - NOT FOR PRODUCTION
"""Two editor-game processes, one local camera each, one shared shift."""
import math
import os
import time

import unreal as u
from CoopAvatar import Avatar
from postoffice_coop_net import Link


def valid_pose(p):
    """Only feed finite, bounded transforms to the renderer."""
    return (isinstance(p, list) and len(p) == 6 and isinstance(p[5], bool)
            and all(type(v) in (float, int) and -100000 < v < 100000 for v in p[:5]))


class Session:
    """Keep the connection running independently of the current station."""
    def __init__(self, g):
        self.g = g
        self.host = os.environ['POST_COOP_ROLE'] == 'host'
        address = os.environ['POST_COOP_IP']
        self.link = Link(self.host, address, 47651, os.environ.pop('POST_COOP_CODE'))
        self.avatar = Avatar(g)
        self.remote = None
        self.next_pose = 0.
        self.generation = 0
        self.peer_marks = set()
        self.probe = None
        g.guide.done = True
        if not self.host:
            g.place((130, 23, 0, 180))
        if '-CoopProbe' in u.SystemLibrary.get_command_line().split():
            if address != '127.0.0.1':
                raise ValueError('Test yalnız yerel bilgisayarda çalışır')
            import CoopProbe
            self.probe = CoopProbe.run(self)
        u.log('COOP started '+('host' if self.host else 'guest')+' pid='+str(os.getpid()))

    def mark(self, name):
        """Synchronize test inputs only, never exchange executable steps."""
        assert self.probe and self.link.send({'type':'mark', 'name':name})

    def poll(self, dt):
        """Poll nonblocking IO on the game thread, including during animations."""
        frames = self.link.poll()
        if self.link.connected and self.generation != self.link.generation:
            self.generation = self.link.generation
            u.log('COOP connected generation='+str(self.generation))
        if not self.link.connected:
            self.remote = None
        for frame in frames:
            kind = frame.get('type')
            if kind == 'pose' and valid_pose(frame.get('p')):
                self.remote = frame['p']
            elif self.probe and kind == 'mark' and isinstance(frame.get('name'),str):
                self.peer_marks.add(frame['name'])
        now = time.monotonic()
        if self.link.connected and now >= self.next_pose:
            g = self.g
            p = g.pawn.get_actor_location()
            pose = [p.x, p.y, p.z, g.yaw, g.pitch, g.press.phase == 'carry']
            self.link.send({'type':'pose','p':pose})
            self.next_pose = now + .04
        self.avatar.update(dt, self.remote)

    def control(self, dt, buttons, held, delta):
        """Let the local character and camera own movement."""
        self.g.campaign.movement(dt, held)
        return ''

    def draw(self, dt, hint):
        """Only tick manual campaign presentation. Solo saves and robots stay dormant."""
        g = self.g
        c = g.campaign
        c.clerk.tick(c,dt)
        g.quiet.draw(g,hint)
        g.focus_pickup.draw(hint)

    def hud(self, ui):
        """Show connection state and team funds on the normal HUD."""
        from QuietHUD import CREAM, GOLD, number
        role = 'Ev sahibi' if self.host else 'Misafir'
        status = '2/2' if self.link.connected else self.link.status
        ui.text('coop', role+'   ·   '+status,48,56,23,CREAM,0,limit=ui.w*.62)
        if not self.g.sale.busy:
            money = number(self.g.till.money)
            ui.image('Coin', ui.w-75-len(money)*14,106,32)
            ui.text('money', money, ui.w-44,106,23,GOLD,1)
