# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can an unstaffed buying counter communicate a single-stamp offer?
# Date: 2026-12-29
"""Gişe 1. Geometry in centimetres, facing -Y. No inventory or sale logic."""
from math import cos, radians, sin

# The Blender export pivot is independent of its position in the lobby.
KIT_ORIGIN = (688., 246., 106.)
SHIFT_Y = -12.
_ORIGIN = (KIT_ORIGIN[0], KIT_ORIGIN[1]+SHIFT_Y, KIT_ORIGIN[2])
TRAY = (_ORIGIN[0], _ORIGIN[1]-9., _ORIGIN[2]+16.45)
_X_AXIS = (90, 0, 0)
_Y_AXIS = (0, 0, 90)


def _moving(opening):
    """Absolute poses for the till drawer, coin trays and side lever."""
    y = -20.1 - opening * 16.
    yield (0, y + 9.6, 3.65), (32, 19, .8), 'walnut', (0, 0, 0)
    yield (0, y + 9.5, 4.14), (31, 18, .2), 'teal', (0, 0, 0)
    for x in (-15.8, -5.2, 5.2, 15.8):
        yield (x, y + 9.5, 5.4), (.64, 18, 3.1), 'oak', (0, 0, 0)
    yield (0, y, 7.3), (32.6, 1.6, 8.1), 'brass', (0, 0, 0)
    yield (0, y - .86, 7.3), (31.2, .36, 6.85), 'ebony', (0, 0, 0)
    for x in (-4.8, 4.8):
        yield (x, y - 2.1, 7.6), (1.3, 2.4), 'brass', _Y_AXIS
    yield (0, y - 3.4, 7.6), (1.56, 11.1), 'brass', _X_AXIS
    for x, dy, h in ((-10, 6, 1.9), (-11, 10, .48), (0, 7, 1.4),
                     (10.8, 8.8, 2.1), (10, 4, .64)):
        yield (x, y + dy, 4.23 + h/2), (3.86, h), 'brass', (0, 0, 0)
        yield (x, y + dy, 4.25 + h), (3.25, .08), 'goldtile', (0, 0, 0)

    # The crank swings around a horizontal spindle on the operator's right.
    angle = 14. + 58.*opening
    sn, cs = sin(radians(angle)), cos(radians(angle))
    yield (-25.8, 5-8*sn, 18+8*cs), (1.8, 2.6, 16), 'brass', (0, 0, -angle)
    tip = (5-16*sn, 18+16*cs)
    yield (-31.5, *tip), (1.7, 14), 'brass', _X_AXIS
    yield (-32.5, *tip), (3.9, 9.8), 'ebony', _X_AXIS
    for x in (-37.6, -27.4):
        yield (x, *tip), (4, .54), 'brass', _X_AXIS


def table_parts():
    """Keep the first seven tag numbers intact and leave 5 cm to the stone rim."""
    x,y,z=_ORIGIN
    yield (x,y,z-4),(113,50,8),'walnut',True
    yield (x,y-25.25,z-4),(112.6,.5,2),'brass',False
    for along in (-14.5,14.5):
        for across in (-44,44):
            yield (x+across,y+along,53),(10,10,90),'walnut',True
            yield (x+across,y+along,4),(11,11,8),'ebony',False
        if along<0:
            yield (x,y,z+.08),(109.5,46,.16),'teal',False


def build(s, Group, tag):
    """Bake the freestanding sales table below the existing brass number 1."""
    table = Group(s, 'DeskTillTable')
    for pos,size,skin,solid in table_parts():
        table.box(pos,size,skin,solid=solid)

    body = Group(s, 'DeskTillBody', _ORIGIN)
    b, c = body.box, body.cyl
    # Iron plinth and hollow drawer slot with brass runners.
    b((0, 0, 1.46), (47, 41, 2.6), 'iron')
    b((0, 0, 2.79), (47.6, 41.5, .46), 'brass')
    b((0, 10.9, 7.38), (44.5, 18, 8.6), 'black')
    for sign in (-1, 1):
        b((19.55*sign, 0, 7.34), (5.9, 40, 8.68), 'iron')
        c((19.5*sign, -20.2, 7.5), 1.1, .52, 'brass', _Y_AXIS)
        b((16.25*sign, -8, 3.19), (.45, 23, .25), 'brass')
    b((0, 0, 12.96), (45, 40, 2.5), 'iron')
    b((0, 0, 14.32), (46, 40.6, .4), 'brass')

    # Low horizontal inlet. The printed postage stamp sits above the felt.
    b((0, -9, 15.3), (43.8, 20.5, 1.5), 'iron')
    b((0, -9, 16.15), (28.2, 15.2, .26), 'black')
    for sign in (-1, 1):
        b((0, -9 + sign*7.5, 16.57), (29.5, .86, 1), 'brass')
        b((sign*14.38, -9, 16.57), (.83, 14.6, 1), 'brass')
        for j in range(4):
            b((sign*18.2, -13.3 + j*2.95, 16.15), (4, .96, .18), 'black')

    # Rear housing with a recessed brass-trimmed four-wheel register.
    b((0, 10.85, 25.56), (43.9, 18.6, 22), 'iron')
    b((0, 10.85, 36.8), (44.9, 19.4, .75), 'brass')
    b((0, 10.85, 37.56), (43.8, 18.5, .8), 'black')
    for sign in (-1, 1):
        b((20.7*sign, 1.25, 26.08), (1.42, 1.12, 20.38), 'brass')
        for z in (18.1, 34.5):
            c((20.7*sign, .6, z), .84, .36, 'black', _Y_AXIS)
    b((0, 1.12, 29.6), (29.5, 1.45, 11.4), 'brass')
    b((0, .21, 29.6), (28, .57, 10.12), 'black')
    for x in (10.05, 3.35, -3.35, -10.05):
        b((x, -.17, 29.6), (5.83, .41, 8.22), 'chalk')
        for z in (25.46, 33.74):
            c((x, -.15, z), .85, 5.83, 'goldtile', _X_AXIS)
    for x, mat in ((16.64, 'jade'), (-16.64, 'black')):
        c((x, 1.15, 29.65), 3.97, 1.74, 'brass', _Y_AXIS)
        c((x, .18, 29.65), 2.92, .82, mat, _Y_AXIS)
    c((-22.23, 5, 18), 7.2, 2.94, 'iron', _X_AXIS)
    c((-24, 5, 18), 5.3, 2.5, 'brass', _X_AXIS)
    c((-26.38, 5, 18), 3.6, 2.43, 'iron', _X_AXIS)
    # Enamel plate and embossed product name, using the arcade's sign colours.
    b((0, 7, 41.76), (39, 3.6, 9), 'brass')
    b((0, 4.98, 41.76), (37.6, .67, 7.74), 'ebony')
    for sign in (-1, 1):
        c((sign*17.42, 4.5, 41.76), .75, .38, 'brass', _Y_AXIS)

    def label(key, xyz, text, height, color):
        name = 'DeskTill' + key
        x,y,z=xyz
        tag(s.text((x,y+SHIFT_Y,z), text, height, -90, color), name, False)

    label('Plate', (688, 250.5, 147.76), 'PUL ALIM', 4.88, '#FFDEAA')
    for i, x in enumerate((10.05, 3.35, -3.35, -10.05, -10.05)):
        label('Dial'+str(i), (688+x, 245.48, 135.6), str(int(i==4)), 6.4, '#171718')

    drawer = Group(s, 'DeskTillAction', _ORIGIN, moving=True)
    for pos, size, mat, rot in _moving(0.):
        if len(size)==2:
            drawer.cyl(pos, size[0], size[1], mat, rot)
        else:
            drawer.box(pos, size, mat, rot)
    s.light((707, 204, 192), '#FFDB9C', 16, 174, source=13, shadow=False)


class Motion:
    """Display the supplied offer and register opening, never modify game data."""

    def __init__(self, actors, put, show):
        self.put, self.show = put, show
        self.action = tuple(actors['desktillaction_'+str(i+1)]
                            for i, _ in enumerate(_moving(0.)))
        self.zero, self.one = actors['desktilldial3'], actors['desktilldial4']
        self.last = 0.

    def pose(self, opening, amount):
        """Move the drawer from 0 to 1 and expose the last numeral of 0000 or 0001."""
        self.show(self.zero, not amount)
        self.show(self.one, bool(amount))
        opening = min(1., max(0., opening))
        if opening == self.last:
            return
        self.last = opening
        for actor, (pos, _, _, (pitch, yaw, roll)) in zip(self.action, _moving(opening)):
            world = tuple(a+b for a, b in zip(pos, _ORIGIN))
            self.put(actor, world, yaw, pitch, roll)
