# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players follow the autonomous carrier and read its load and charge?
# Date: 2026-12-28
"""Small postal trolley, in centimetres. The front faces +X and the floor is Z=0."""
import math


def _parts():
    dark, enamel, mint = '#10292B', '#154744', '#256864'
    brass, cream, red = '#E4AC4C', '#FFF1CD', '#B63228'
    # The outer pins circle the axles independently on each side.
    for side, sy in [('L', -1), ('R', 1)]:
        for end, x in [('F', 12), ('B', -12)]:
            name = side + end
            for part, y, rad, depth, ink in [('Tire', 16, 8, 6.4, dark),
                                              ('Rim', 19.3, 5.9, .6, cream),
                                              ('Hub', 19.8, 4.2, .8, mint),
                                              ('Pin', 20.4, 1.15, .75, brass)]:
                yield part+name, 'cylinder', (x, sy*y, 8), (rad*2, rad*2, depth), ink, (0, 0, 90)
        yield 'Decal'+side, 'box', (0, sy*16.1, 21.4), (14, .5, 8.7), cream, ()
        for sign in (-1, 1):
            yield 'Fold'+side+str(sign), 'box', (sign*3.2, sy*16.45, 23.2), (8, .4, .82), red, (sign*30,)
    yield 'Chassis', 'box', (0, 0, 11), (38, 25, 6), dark, ()
    yield 'Skirt', 'box', (0, 0, 16.5), (40, 31, 2), brass, ()
    yield 'Motor', 'box', (0, 0, 22), (39, 32, 10.5), enamel, ()
    yield 'Bumper', 'box', (20.2, 0, 19), (3.4, 35, 3), red, ()
    yield 'Deck', 'box', (-1, 0, 27.8), (41, 35, 1.5), brass, ()
    yield 'Tray', 'box', (-8, 0, 28.8), (23, 32, .8), dark, ()
    for side in (-1, 1):
        yield 'Rail'+str(side), 'box', (-8, side*16.6, 30.5), (24, 1.45, 4), mint, ()
    # The rear sill carries a horizontal four-segment battery gauge.
    yield 'Gauge', 'box', (-21, 0, 29.7), (5.5, 33, 4.7), enamel, ()
    for n in range(4):
        yield 'Power'+str(n), 'box', (-21, -10.5+7*n, 32.2), (3.5, 5.5, .52), '#60EDAF', ()
    # Rounded enamel head, binocular brass bezels and a tiny postal cap.
    yield 'Neck', 'cylinder', (11, 0, 30.5), (10, 10, 5), brass, ()
    yield 'Head', 'sphere', (11, 0, 37.3), (16, 30, 17), mint, ()
    for key, sy in [('L', -1), ('R', 1)]:
        yield 'Ear'+key, 'cylinder', (11, 14*sy, 37), (8.8, 8.8, 3.5), brass, (0, 0, 90)
        for name, x, y, z, size, color in [
                ('Bezel', 16, 6.5, 39, (11.9, 11.9, 5.5), brass),
                ('Visor', 17.8, 6.85, 40.4, (10.4, 10.4, 2.4), dark),
                ('Eye', 19.1, 7.1, 41.4, (6.8, 6.8, 2.1), '#FCD07F')]:
            yield name+key, 'cylinder', (x, sy*y, z), size, color, (-53, sy*12, 0)
        yield 'Glint'+key, 'sphere', (19.65, sy*7.9, 43.25), (2.3, 2.3, 2.3), '#FFFAE4', ()
    yield 'Cap', 'cylinder', (9, 0, 45), (15, 22, 4.5), enamel, ()
    yield 'Braid', 'cylinder', (9, 0, 46.75), (16.5, 23, 1.3), brass, ()
    yield 'Crown', 'sphere', (8, 0, 48), (19, 25, 5.9), enamel, ()
    yield 'Button', 'cylinder', (8, 0, 51), (4.6, 4.6, 1.4), red, ()
    # Trim and a stamp on each letter make a partial load legible from above.
    for index, ink in enumerate(('#F6E6C9', '#E6BB85', '#FFFAE4')):
        key = 'Letter'+str(index)
        z = 30.45+index*2.65
        yield key, 'box', (-8, 0, z), (19, 29, 2.5), ink, ()
        yield key+'Stamp', 'box', (-2, 10, z+1.3), (4.5, 5, .15), red, ()
        for n in range(2):
            yield key+'Line'+str(n), 'box', (-9-2*n, -1, z+1.3), (.56, 13-3*n, .15), '#63594B', ()


def build(shape, R):
    """Bake movable parts into the practice room."""
    for name, kind, pos, size, ink, angles in _parts():
        pitch, yaw, roll = (angles+(0, 0, 0))[:3]
        shape('PO_Cart'+name, kind, pos, size, ink, R(pitch=pitch, yaw=yaw, roll=roll))


class Robot:
    """Reuse baked actors across runs without writing to the map."""

    def __init__(self, items, u):
        self.u = u
        self.parts = []
        self.bars = []
        self.leds = [u.load_asset('/Game/Postal/Inks/MI_Paper_'+c)
                     for c in ('10292B', '60EDAF', 'FCD07F', 'B63228')]
        for name, _, pos, _, _, angles in _parts():
            a = items['PO_Cart'+name]
            if name.startswith('Power'):
                self.bars.append(a.static_mesh_component)
            slot = int(name[6]) if name.startswith('Letter') else -1
            side = (1 if pos[1]>0 else -1) if name.startswith('Pin') else 0
            self.parts.append((a, pos, (angles+(0, 0, 0))[:3], slot, side))
        self.last = self.display = None
        self.spin = self.turn = 0.

    def pose(self, x, y, yaw, load, energy, charging, t):
        """Show three cargo slots, charge state, and wheel travel at the current pose."""
        units = max(0., min(1., energy))*4.
        on = int(math.ceil(units))
        lit = tuple((2 if charging else (3 if units<=1 else 1)) if n<on else 0
                    for n in range(4))
        if charging and on<4 and int(t*4)%2:
            lit = lit[:on]+(2,)+lit[on+1:]
        if self.display!=lit:
            for c, mode in zip(self.bars, lit):
                c.set_material(0, self.leds[mode])
            self.display = lit
        current = (x, y, yaw, load)
        if current == self.last:
            return
        angle = math.radians(yaw)
        co, si = math.cos(angle), math.sin(angle)
        if self.last:
            px, py, before, _ = self.last
            self.spin += ((x-px)*co+(y-py)*si)/8.
            self.turn += math.radians((yaw-before+180.)%360.-180.)*2.
        show = not self.last or load!=self.last[3]
        for a, (dx, dy, dz), (pitch, heading, roll), slot, side in self.parts:
            if slot>=0:
                if show:
                    a.set_actor_hidden_in_game(slot>=load)
                if slot>=load:
                    continue
            if side:
                phase = self.spin-side*self.turn
                dx += 2.53*math.sin(phase)
                dz += 2.53*math.cos(phase)
            pos = self.u.Vector(x+dx*co-dy*si, y+dx*si+dy*co, dz)
            rot = self.u.Rotator(pitch=pitch, yaw=yaw+heading, roll=roll)
            a.set_actor_location_and_rotation(pos, rot, False, True)
        self.last = current
