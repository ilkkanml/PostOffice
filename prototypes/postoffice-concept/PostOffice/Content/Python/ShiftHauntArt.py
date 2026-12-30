# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the old building answer without taking control of the camera?
# Date: 2026-12-30
"""Small, non-colliding pieces for the four local power cuts."""
import math
import random
import unreal as u
import ShiftLayout as L

DUST = 24
SPAN = 93
CLIPS = 9
TAPS = (.55, .92)


def _clerk(s, tag):
    # A dark wool coat, high collar and peaked cap in the last bay of the grille.
    sphere = u.load_asset('/Engine/BasicShapes/Sphere')

    def piece(key, offset, dims, rot=(0, 0, 0), fabric='black'):
        x, y, z = offset
        a = s.box((311+x, 196+y, z), dims, fabric, rot)
        a.static_mesh_component.set_static_mesh(sphere)
        a.static_mesh_component.set_cast_shadow(False)
        tag(a, 'haunt_clerk_'+key, True)
        a.set_actor_hidden_in_game(True)

    piece('coat', (0, 0, 92), (49, 28, 96))
    piece('yoke', (0, 1, 132), (53, 24, 27))
    piece('neck', (0, 2, 146), (14, 14, 24))
    piece('collar', (-1, 1, 144), (25, 19, 11), (-9, 0, 0))
    piece('face', (-2, 6, 161), (17, 21, 26), (8, 0, -7))
    piece('brim', (-3, 15, 169), (23, 19, 2), (8, 0, -7))
    piece('crown', (-3, 6, 172), (25, 25, 10), (8, 0, -7))
    piece('arm', (-22, 2, 109), (15, 17, 61), (-6, 0, 0))
    piece('sleeve', (23, 4, 120), (14, 17, 43), (11, 0, -7))
    piece('cuff', (25, 20, 123), (13, 14, 49), (0, 0, 47))
    piece('hand', (24, 37, 147), (9, 9, 18), (0, 0, 26))
    # Two short reflections on the upper pane at the moment of contact.
    for i in range(2):
        a = s.box((356+5*i, 244.4, 244), (1.2, .1, 21-i*8), 'frosted', (18, 0, 0))
        tag(a, 'haunt_glint'+str(i), True)
        a.set_actor_hidden_in_game(True)


def _lead(s, r, tag):
    # Thin spring wire riding just above the rigid brass conduit on the skirting.
    for i in range(CLIPS+1):
        y = 237+i*SPAN
        s.box((r['w']-5, y, 25), (9, 3, 14), 'iron')
        s.cyl((r['w']-10, y, 29), 4, 3, 'brass', (90, 0, 0))
        if i < CLIPS:
            for j in range(2):
                a = s.box((r['w']-11, y+(j+.5)*SPAN/2, 29),
                          (SPAN/2+.6, 1.25, 1.25), 'brass', (0, 90, 0))
                tag(a, 'haunt_lead'+str(i*2+j), True)


def _bolt(s, r, tag):
    mid = r['w']/2
    # A clipped cable vanishes into the crack between the boards and threshold.
    path = [(mid+365, 172), (mid+365, 83), (mid+331, 49),
            (mid+114, 49), (mid+91, 26), (mid+91, 10)]
    for (x, y), (ex, ey) in zip(path, path[1:]):
        dx, dy = ex-x, ey-y
        s.box(((x+ex)/2, (y+ey)/2, 1.2),
              (math.hypot(dx, dy)+1, 2, 2), 'brass', (0, math.degrees(math.atan2(dy, dx)), 0))
    for k in (144, 232, 314):
        s.box((mid+k, 49, 2.4), (3.6, 10, 2), 'iron')
    # A loose brass pull rattles against the original closed bolt.
    for i, (dx, dz, width, tall) in enumerate(((0, 0, 14, 2), (-6, -6, 2, 12),
                                              (6, -6, 2, 12), (0, -12, 14, 2))):
        a = s.box((mid+18+dx, 30, 116+dz), (width, 3, tall), 'brass')
        tag(a, 'haunt_pull'+str(i), True)


def build(s, r, tag):
    """Bake only the effects belonging to this archive in its local frame."""
    if r['n'] == 3:
        _clerk(s, tag)
    elif r['n'] == 5:
        rng = random.Random(505)
        for i in range(DUST):
            size = rng.uniform(.45, 1.9)
            a = s.box((4, 410, 189), (size, 1.3*size, .48*size),
                      'chalk' if i % 3 else 'frosted', (i*47, i*83, 0))
            tag(a, 'haunt_flake'+str(i), True)
            a.set_actor_hidden_in_game(True)
    elif r['n'] == 11:
        _lead(s, r, tag)
    elif r['n'] == 14:
        _bolt(s, r, tag)


class Props:
    """Reversible poses; no time integration, letter interaction or collision."""

    def __init__(self, actors):
        self.a = actors
        self.clerk = [a for k, a in actors.items() if k.startswith('haunt_clerk_')]
        for a in self.clerk + [actors['haunt_glint'+str(i)] for i in range(2)]:
            a.set_actor_hidden_in_game(True)
        for i in range(DUST):
            actors['haunt_flake'+str(i)].set_actor_hidden_in_game(True)

    def pose(self, n, t, duration):
        """Animate the live event; a call at its duration also clears an interrupted cue."""
        r = L.ROOMS[n-1]
        if t >= duration:
            t = 0.

        def loc(x, y, z):
            return u.Vector(*L.world(r, x, y, z))

        if n == 3:
            hidden = not (.12*duration < t < .78*duration)
            for a in self.clerk:
                a.set_actor_hidden_in_game(hidden)
            for i in range(2):
                blink = any(0 <= t-beat-i*.04 < .14 for beat in TAPS)
                self.a['haunt_glint'+str(i)].set_actor_hidden_in_game(not blink)
        elif n == 5:
            for i in range(DUST):
                a = self.a['haunt_flake'+str(i)]
                dt = t-1.1-(i*7 % 24)*.022
                z = 175+(i*13 % 47)-420*dt*dt
                live = dt > 0 and z > 1.
                a.set_actor_hidden_in_game(not live)
                p = loc(5+(i*41 % 65)*dt, 410+math.sin(i*7)*32, z) if live else loc(4, 410, 189)
                a.set_actor_location(p, False, True)
        elif n == 11:
            # A pulse travels toward the back wall. Both ends stay on their clips.
            for i in range(CLIPS):
                elapsed = t-1.7-(CLIPS-1-i)*.23
                dz = 0. if elapsed <= 0 else 6.*math.sin(22*elapsed)*math.exp(-2.7*elapsed)
                angle = math.degrees(math.atan2(dz, SPAN/2))
                for j in range(2):
                    p = loc(r['w']-11, 237+(i+.25+j*.5)*SPAN, 29+dz/2)
                    rot = u.Rotator(yaw=90, pitch=angle if not j else -angle)
                    self.a['haunt_lead'+str(i*2+j)].set_actor_location_and_rotation(p, rot, False, True)
        elif n == 14:
            dt = max(0., t-3.)
            kick = 2.4*math.sin(29*dt)*math.exp(-2.8*dt)
            for i, (dx, dz) in enumerate(((0, 0), (-6, -6), (6, -6), (0, -12))):
                p = loc(r['w']/2+18+dx+kick, 30+abs(kick), 116+dz)
                self.a['haunt_pull'+str(i)].set_actor_location(p, False, True)
