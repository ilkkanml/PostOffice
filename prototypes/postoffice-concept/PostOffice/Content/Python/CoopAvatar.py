# PROTOTYPE - NOT FOR PRODUCTION
"""One remote museum clerk in the campaign map. No pawn, collision or local input."""
import math
import unreal as u
from CharacterMotion import Gait
from ClerkGeometry import mesh_path
from ClerkGait import rotate, stance
from ShiftRoute import put, show


# Offsets from the face centre, diameters in cm and local tilt. The cap,
# hair and face move as a unit about the neck when the clerk looks down.
_HEAD = [
    ('skin', (0, 0, 0), (20, 18, 24), 0),
    ('skin', (4.1, 0, -4.7), (10.3, 13.6, 12.8), 0),
    ('walnut', (-4, 0, .3), (18, 19.6, 25.5), 0),
    ('walnut', (-11, 0, -4), (11, 12, 12), 0),
    ('skin', (9.6, 0, -.7), (3.4, 2.6, 4.5), -12),
    ('lip', (9.13, 0, -4.5), (1, 4.3, .7), 0),
    ('black', (9, 0, 6.9), (17, 22.3, 1.7), -9),
    ('teal', (0, 0, 9), (24, 22, 8), -3),
    ('brass', (0, 0, 8), (24, 22.1, 1.5), -3),
    ('teal', (.5, 0, 12), (28, 26, 8.5), -4),
    ('brass', (13.9, 0, 10.8), (1.6, 4.7, 4.7), -4),
    ('black', (14.6, 0, 10.8), (1, 3.1, 1.8), -4),
]
for _s in (-1, 1):
    _HEAD.extend([
        ('skin', (0, 8.9*_s, -1), (4.1, 2.9, 5.8), 0),
        ('brass', (1, 9.6*_s, -3.5), (1.7, 1.7, 1.7), 0),
        ('walnut', (2.1, 8.2*_s, 3.5), (9.1, 3.2, 9.8), 18),
        ('black', (9.26, 3.43*_s, 1), (1, 1.6, 2.4), 0),
        ('chalk', (9.69, 3.34*_s, 1.45), (.24, .49, .49), 0),
        ('walnut', (8.77, 3.38*_s, 3.51), (1.08, 4.3, .88), 0),
    ])


class Avatar:
    """Draw the partner with the existing tailored clerk meshes and gait solver."""

    def __init__(self, g):
        self.g = g
        self.pose = None
        self.gait = Gait()
        self.visible = set()
        self.parts = {}
        self.height = g.pawn.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_half_height()
        # Multiplayer keeps the automation overlay inactive. Its last 40
        # movable slots are independent from the local mail, press and till.
        slots = iter(range(56, 96))
        sphere = u.load_asset('/Engine/BasicShapes/Sphere')
        cube = u.load_asset('/Engine/BasicShapes/Cube')
        uniform = u.load_asset('/Game/Night/Clerk/M_ArchiveClerk')
        materials = dict(g.campaign.hud.materials, skin=uniform,
                         lip=u.load_asset('/Game/Postal/Inks/MI_Paper_832F26'))

        def part(name, mesh, material, size=(100, 100, 100)):
            actor = g.campaign.pool('port', next(slots))
            show(actor, False)
            actor.set_actor_enable_collision(False)
            comp = actor.static_mesh_component
            comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            comp.set_static_mesh(mesh)
            comp.set_material(0, material)
            comp.set_cast_shadow(name in ('body', 'left', 'right', 'leftShin', 'rightShin', 0))
            actor.set_actor_scale3d(u.Vector(*(x*.01 for x in size)))
            self.parts[name] = actor

        for key in stance(0., 0., 0., 0.):
            part(key, u.load_asset(mesh_path(key)), uniform)
        for side in ('L', 'R'):
            part(side, sphere, materials['teal'], (14, 14, 38))
            for pose in ('relaxed', 'letter'):
                key = pose + side
                part(key, u.load_asset(mesh_path(key)), uniform, (79, 79, 79))
        part('paper', cube, g.hand_prints[0], (18, 31, .2))
        part('stamp', cube, materials['teal'], (4.5, 4, .1))
        part('neck', sphere, uniform, (12, 12, 19))
        for i, (mat, _, size, _) in enumerate(_HEAD):
            part(i, sphere, materials[mat], size)
        u.log('COOP clerk ready: %d parts' % len(self.parts))

    def _show(self, active):
        for key in active-self.visible:
            show(self.parts[key], True)
        for key in self.visible-active:
            show(self.parts[key], False)
        self.visible = active

    def update(self, dt, pose):
        """Interpolate one network pose in world cm. None clears a disconnected peer."""
        if pose is None:
            if self.pose is not None:
                self.pose = None
                self.gait = Gait()
                self._show(set())
            return
        x, y, z, yaw, pitch, carrying = pose
        pitch = max(-29., min(26., ((pitch+180.) % 360.-180.)*.62))
        cut = self.pose is None or math.dist(self.pose[:3], pose[:3]) > 220.
        if cut:
            self.gait = Gait()
            dx = dy = 0.
        else:
            px, py, pz, heading, tilt = self.pose
            t = 1.-math.exp(-dt/.072)
            dx, dy = (x-px)*t, (y-py)*t
            x, y, z = px+dx, py+dy, pz+(z-pz)*t
            yaw = (heading+((yaw-heading+180.) % 360.-180.)*t) % 360.
            pitch = tilt+(pitch-tilt)*t
        self.pose = x, y, z, yaw, pitch
        distance = math.hypot(dx, dy)
        gait = self.gait
        gait.update(dt, (x, y), distance/max(dt, .0001), True)
        # Avoid occluding an eye or camera moving into the press closeup.
        if math.dist((x, y), self.g.eye[:2]) < 52.:
            self._show(set())
            return

        co, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        active = set()

        def place(key, xyz, tilt=0., roll=0.):
            a, b, h = xyz
            put(self.parts[key], (x+a*co-b*si, y+a*si+b*co, z-self.height+h), yaw, tilt, roll)
            active.add(key)

        forward = (dx*co+dy*si)/max(distance, .001)
        lateral = (dy*co-dx*si)/max(distance, .001)
        legs = stance(gait.phase, gait.weight, forward, lateral)
        for key, transform in legs.items():
            place(key, *transform)
        dz = legs['body'][0][2]
        place('neck', (-1, 0, 150+dz))
        for i, (_, (a, b, h), _, angle) in enumerate(_HEAD):
            a, b, h = rotate((a, b, h+10), pitch, 0.)
            place(i, (a, b, h+152+dz), pitch+angle)

        # Anchor the forearm at its sculpted elbow ring. Both letter grips
        # share the paper's tilt so the thumb stays above its near edge.
        for sign, side in ((-1, 'L'), (1, 'R')):
            if carrying:
                tilt, roll = 11.+pitch*.22, 0.
                elbow = (0, sign*27.5, 114+dz)
                bind = (-43.8, sign*26.1, 2.4)
                name = 'letter'+side
            else:
                swing = -sign*min(1., gait.weight)*math.cos(gait.phase)*forward
                tilt, roll = -94.+15.*swing, sign*57.
                elbow = (6.*swing, sign*24., 114+dz)
                bind = (-44.8, sign*11.2, -7.3)
                name = 'relaxed'+side
            ex, ey, ez = elbow
            place(side, (ex*.5, (ey+sign*19)*.5, ez+13),
                  math.degrees(math.atan2(ex, 26.)), math.degrees(math.atan2(sign*19-ey, 26.)))
            grip = tuple(p-.79*q for p, q in zip(elbow, rotate(bind, tilt, roll)))
            place(name, grip, tilt, roll)
        if carrying:
            for key, offset in [('paper', (9., 0., 0.)), ('stamp', (14., 11., .17))]:
                a, b, h = rotate(offset, tilt, 0.)
                place(key, (grip[0]+a, b, grip[2]+h), tilt)
        self._show(active)
