# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the heating and hand-operated hinge readable from the desk?
"""Tabletop press in desk centimetres. No Unreal imports on the playback path."""
from math import cos, radians, sin
import ShiftPress as P


_PIVOT = (477., 258.8+P.SHIFT_Y, 111.24)
_OPEN = 61.
_DIAL = (477., 229.9+P.SHIFT_Y, 111.06)


def table_parts():
    """Keep tags 1–8 in their original order. The bell uses diameter and height."""
    yield (468,234,102),(188,50,8),'walnut',True
    yield (468,208.75,102),(187.6,.5,2),'brass',False
    yield (442,234,106.15),(132,48,.30),'teal',False
    for x in (395,549):
        yield (x,219.5,53),(10,10,90),'walnut',True
    yield (396,250.5,108.8),(14,5),'ebony',False
    yield (396,250.5,112),(11,4),'brass',False
    yield (396,250.5,115),(4,3),'brass',False
    for x in (395,549):
        yield (x,248.5,53),(10,10,90),'walnut',True
    for y in (219.5,248.5):
        for x in (395,549):
            yield (x,y,4),(11,11,8),'ebony',False


def starter(i):
    x,y,_=P.STACK
    return (x,y,106.45+i*.32),(x-12,y+5,106.64+i*.32)


def _lid():
    # Parts are expressed relative to the hinge, in the CLOSED pose. Cylinders
    # with an axial mount remain parallel to the pin throughout the stroke.
    yield (0, -12.8, .42), (34, 21, .84), 'iron'
    yield (0, -12.8, 1.01), (34.4, 21.4, .34), 'brass'
    yield (0, -12.8, 2.26), (33.6, 20.6, 2.16), 'teal'
    yield (0, -12.8, 3.54), (30, 17.6, .4), 'iron'
    yield (0, -12.8, 3.92), (28.8, 16.4, .36), 'teal'
    for side in (-1, 1):
        yield (side*12, -2, 1.5), (3.3, 6, 2.2), 'iron'
        yield (side*12, -.35, .35), (3.7, 4.3, 2.4), 'brass'
        for y in (-19.1, -6.5):
            yield (side*12.4, y, 4.19), (.96, .18), 'brass'
    for i in range(-3, 4):
        yield (2.35*i, -12.8, 4.18), (.86, 9.1, .16), 'black'

    # Dogleg steel arm and a ribbed Bakelite grip, offset from the paper.
    yield (22, -1.4, 3.1), (2.6, 3, 7), 'iron'
    yield (22, -17.1, 6.44), (2.6, 33, 1.5), 'iron'
    yield (22, -17.1, 7.26), (1.05, 30, .15), 'brass'
    yield (22, -32.4, 7.8), (3.1, 3.6, 3.8), 'iron'
    yield (18, -32.4, 8.25), (2.3, 17, 'axle'), 'brass'
    yield (14.6, -32.4, 8.25), (3.65, 11.7, 'axle'), 'black'
    for x in (8.85, 20.35):
        yield (x, -32.4, 8.25), (3.9, .62, 'axle'), 'brass'
    for x in (10, 11, 18.2, 19.2):
        yield (x, -32.4, 8.25), (3.87, .38, 'axle'), 'black'


def _swing(parts, closure):
    angle = _OPEN*(1.-closure)
    sn, cs = sin(radians(angle)), cos(radians(angle))
    px, py, pz = _PIVOT
    for (x, y, z), size, mat in parts:
        pos = (px+x, py+y*cs+z*sn, pz-y*sn+z*cs)
        # Unreal rotation tuples follow the Hall builder's pitch, yaw, roll.
        rot = (90, 0, 0) if size[-1] == 'axle' else (0, 0, angle)
        yield pos, size, mat, rot


def build(s, Group):
    """Build a continuous feed surface at Z 110.86 with an open tray exit."""
    tray = Group(s, 'DeskFeed', P.FEED_ORIGIN)
    tray.box((0, 0, 1.85), (36.2, 24, 3.7), 'walnut')
    tray.box((0, 0, 3.95), (37.6, 24.8, .5), 'brass')
    tray.box((0, 0, 4.38), (37.5, 24.7, .36), 'teal')
    tray.box((-18, 0, 5.3), (1.4, 24.6, 2.6), 'walnut')
    tray.box((-18, 0, 6.72), (1.5, 24.7, .24), 'brass')
    for side in (-1, 1):
        tray.box((0, 11.8*side, 5.23), (37.6, 1.3, 2.4), 'walnut')
        tray.cyl((0, 11.8*side, 6.43), .91, 37.6, 'brass', (90, 0, 0))
        tray.box((0, 9.96*side, 4.62), (33, .22, .12), 'brass')
    tray.box((0, -12.13, 2.48), (12, .54, 2.38), 'brass')
    tray.box((0, -12.46, 2.48), (10, .14, 1.5), 'chalk')

    g = Group(s, 'DeskPress', P.BODY_ORIGIN)
    b, c = g.box, g.cyl
    b((3, 0, .55), (47, 37, 1.1), 'black')
    b((3, 0, 2.24), (49, 39, 2.28), 'teal')
    b((3, 0, 3.49), (49.2, 39.2, .22), 'brass')
    b((3, 0, 3.93), (48.6, 38.6, .66), 'iron')
    b((0, 0, 4.41), (36.8, 21.8, .30), 'black')
    b((-20.6, 0, 4.41), (4.2, 21.8, .30), 'brass')
    for side in (-1, 1):
        for y in (-17.5, 17.5):
            c((3+side*22.3, y, 4.42), 1.38, .32, 'brass')
        c((side*17.8, 12.8, 5.2), 5, 4, 'teal', (90, 0, 0))
        b((side*17.8, 14.25, 5), (4.1, 3.5, 1.9), 'teal')
        for i in range(4):
            b((side*(9.9+i*1.6), -16, 4.35), (.78, 4, .18), 'black')
    c((2, 12.8, 4.94), 2.76, 45, 'iron', (90, 0, 0))
    c((22, 12.8, 4.94), 5.6, 4.4, 'brass', (90, 0, 0))
    c((24.6, 12.8, 4.94), 3.4, .95, 'black', (90, 0, 0))

    # Recessed thermometer with a sliding brass pointer and an amber pilot.
    b((0, -16.1, 4.51), (16, 4.5, .5), 'brass')
    b((0, -16.1, 4.85), (15.1, 3.64, .18), 'black')
    for i in range(-5, 6):
        b((i*1.25, -15.05, 4.99), (.15, 1.16 if i%5==0 else .68, .1), 'chalk')
    c((-17.8, -15.8, 4.66), 4.38, .8, 'brass')
    c((-17.8, -15.8, 5.16), 3.34, .4, 'black')
    Group(s, 'DeskPilot', moving=True).cyl((459.2, 230.2+P.SHIFT_Y, 111.99), 2.63, .7, 'bulb')
    Group(s, 'DeskNeedle', moving=True).box(_needle(0), (.62, 2.1, .17), 'brass')

    lid = Group(s, 'DeskLid', moving=True)
    for pos, size, mat, rot in _swing(_lid(), 0):
        if len(size) == 2 or size[-1] == 'axle':
            lid.cyl(pos, size[0], size[1], mat, rot)
        else:
            lid.box(pos, size, mat, rot)


def _needle(heat):
    x, y, z = _DIAL
    return x+6.25-12.5*heat, y-.56, z+.29


class Motion:
    """Apply absolute poses so repeated cycles never accumulate drift."""

    def __init__(self, actors, put, show):
        self.put, self.show = put, show
        self.parts = tuple(_lid())
        self.lid = [actors['desklid_'+str(i+1)] for i in range(len(self.parts))]
        self.needle = actors['deskneedle_1']
        self.pilot = actors['deskpilot_1']
        self.last = None

    def pose(self, closure, heat):
        """0 = open/cold, 1 = shut/hot. Reapply pilot visibility on desk reveal."""
        closure = max(0., min(1., closure))
        heat = max(0., min(1., heat))
        if self.last != closure:
            for actor, (pos, _, _, (pitch, yaw, roll)) in zip(self.lid, _swing(self.parts, closure)):
                self.put(actor, pos, yaw, pitch, roll)
            self.last = closure
        self.put(self.needle, _needle(heat))
        self.show(self.pilot, heat > 0)
