"""G01–G06. Fixed desk assemblies in local centimetres, front facing -Y.

The local origins follow ShiftPressArt.build, ShiftBuild.desk and ShiftTillArt.
No letters, ink, lights, text, drawer parts or crank animation are baked here.
"""
from math import cos, radians, sin


_X = (90, 0, 0)
_FRONT = (0, 0, 90)


def _screw(s, x, y, top, diameter, angle=0):
    """Slotted brass fixing, flush with its supporting plate."""
    s.cyl((x, y, top+.046), diameter, .10, 'brass', sides=12, bevel=.023, seg=1)
    s.box((x, y, top+.096), (.70*diameter, .09, .017), 'black',
          (0, angle, 0), bevel=0)


def _tray(s):
    """A shallow walnut carrier. The +X end is open all the way to the press."""
    b, c = s.box, s.cyl
    b((0, 0, 1.85), (36.2, 24, 3.7), 'walnut', bevel=.49, seg=3)
    b((0, 0, .39), (36.36, 24.08, .23), 'brass', bevel=.084)
    b((0, 0, 3.95), (37.6, 24.8, .5), 'brass', bevel=.19, seg=3)
    # Loaded paper underside z=4.6. The felt top and press bed are both 4.56.
    b((0, 0, 4.38), (37.5, 24.7, .36), 'teal', bevel=.12, seg=3)
    b((-18, 0, 5.3), (1.4, 22.35, 2.6), 'walnut', bevel=.19)
    b((-18, 0, 6.72), (1.5, 22.73, .24), 'brass', bevel=.10)
    for side in (-1, 1):
        y = side * 11.8
        # The incoming letter crosses the front edge late in its settling arc.
        # A low rolled lip clears that arc and the back rail still stops the paper.
        front = side < 0
        z = 4.76 if front else 6.43
        d = .46 if front else .91
        timber = .66 if front else 2.4
        b((0, y, z-timber/2), (37.6, 1.3, timber), 'walnut', bevel=.19, seg=3)
        c((0, y, z), d, 37.6, 'brass', _X, bevel=.095, sides=16)
        b((0, side*9.96, 4.62), (33, .22, .12), 'brass', bevel=.044)
        for x in (-17.76, 17.76):
            # Bent end caps stop short of the letter path (abs(y) <= 9).
            height = .56 if front else 2.12
            b((x, y, z+.09-height/2), (1.65, 1.46, height), 'brass', bevel=.16)
            c((x, y, z), d+.13, 1.56, 'brass', _X, sides=16, bevel=.10)
        for y0 in (-10, 10):
            x = side*16.85
            _screw(s, x, y0, 4.56, .54, 21*side)
        _screw(s, -18, 9.04*side, 6.84, .72, 22*side)
    # Slide-in paper label with a dark fold and captive brass pins.
    b((0, -12.13, 2.48), (12, .54, 2.38), 'brass', bevel=.20, seg=3)
    b((0, -12.41, 2.48), (10.28, .13, 1.71), 'black', bevel=.045)
    b((0, -12.50, 2.48), (10, .10, 1.5), 'chalk', bevel=.03)
    for x in (-5.51, 5.51):
        c((x, -12.45, 2.48), .38, .15, 'black', _FRONT, sides=10, bevel=.04)
        c((x, -12.54, 2.48), .22, .08, 'brass', _FRONT, sides=10, bevel=.02)


def _desktop(s):
    """Desktop mill. The 31 cm feed stays hollow through the full 19 cm stroke."""
    b, c = s.box, s.cyl
    for x in (-15, 15):
        for y in (-10, 10):
            c((x, y, .6), 4, 1.2, 'black', bevel=.22, sides=16)
    b((0, 0, 2.0), (38, 27, 1.6), 'iron', bevel=.57, seg=3)
    b((0, 0, 3.0), (38.5, 27.5, .4), 'brass', bevel=.16, seg=3)
    # Lowest envelope edge z=13.2. The sump is 4 mm below that edge.
    b((0, 0, 8), (37, 26, 9.6), 'teal', bevel=.59, seg=3)
    b((0, 0, 12.83), (32, 6, .10), 'black', bevel=.02)
    for side in (-1, 1):
        b((0, side*7.54, 17.37), (37, 10.92, 9.26), 'teal', bevel=.47, seg=3)
        b((side*17.24, 0, 17.37), (2.52, 5.22, 9.26), 'teal', bevel=.42)
        for z in (8, 10, 12, 14):
            b((side*18.53, 1, z), (.29, 16, .83), 'black', bevel=.11)
            b((side*18.68, 1, z+.28), (.19, 15.81, .28), 'iron', bevel=.08)

    # Removable scrap drawer with inset reveal, folded pull and riveted cheeks.
    b((0, -13.1, 12.5), (31, .5, 14.2), 'black', bevel=.22, seg=3)
    b((0, -13.5, 12.5), (29.7, .4, 13), 'iron', bevel=.17)
    b((0, -13.8, 14), (13, .35, 3.4), 'brass', bevel=.16, seg=3)
    b((0, -14.16, 14), (11, .49, 2.22), 'black', bevel=.21)
    b((0, -14.60, 14.4), (10.8, .65, 1.35), 'ebony', bevel=.27, seg=3)
    for side in (-1, 1):
        c((side*5.95, -13.99, 14), .45, .11, 'ebony', _FRONT, sides=10)
        b((side*5.08, -14.47, 14.4), (.56, .94, 1.57), 'brass', bevel=.18)
        for z in (7.31, 17.69):
            c((side*13.37, -13.72, z), .61, .18, 'brass', _FRONT, sides=12)
    b((0, -13.73, 9), (11, .17, .48), 'black', bevel=.06)
    for x in (-4, -2, 0, 2, 4):
        b((x, -13.82, 9), (.09, .03, .32), 'brass', bevel=0)

    for side in (-1, 1):
        # Edge bands are split around the channel instead of sealing the bin.
        for z, material in ((22.5, 'brass'), (23.5, 'black')):
            b((0, side*7.82, z), (39, 12.36, 1), material, bevel=.21)
            b((side*17.75, 0, z), (3.5, 3.48, 1), material, bevel=.18)
        b((side*17.9, 0, 27.25), (3.8, 28, 6.5), 'iron', bevel=.53, seg=3)
        b((0, side*9, 27.25), (32, 10, 6.5), 'teal', bevel=.34)
        c((0, side*2.1, 27.6), 3.76, 31.95, 'black', _X, sides=24, bevel=.08)
        for x in (-13.5, -9, -4.5, 0, 4.5, 9, 13.5):
            c((x, side*2.1, 27.6), 3.86, .22, 'iron', _X, sides=16, bevel=.03, seg=1)
        b((0, side*8.35, 31), (40, 13.3, 1), 'iron', bevel=.44, seg=3)
        b((side*18, 0, 31), (4, 3.72, 1), 'iron', bevel=.21)
        b((0, side*2.25, 31.75), (32, 1.1, .5), 'brass', bevel=.19, seg=3)
        for x in (-16.8, 16.8):
            _screw(s, x, side*10.2, 31.5, 1.45, x*2+side*9)
        # A pair of engraved feed chevrons on the operator side.
        for arm in (-1, 1):
            b((side*9.45+arm*.85, -6.78, 31.54), (2.38, .33, .10),
              'brass', (0, -arm*39, 0), bevel=.04)

    # Framed pilot, graduated selector, bakelite lever.
    c((-10, -14.23, 27.3), 4.6, .46, 'brass', _FRONT, bevel=.18)
    c((-10, -14.49, 27.3), 3.65, .28, 'black', _FRONT, bevel=.10)
    c((-10, -14.74, 27.3), 3, .46, 'jade', _FRONT, bevel=.20, seg=3)
    c((10, -14.19, 27.3), 5.1, .38, 'black', _FRONT, bevel=.14)
    c((10, -14.56, 27.3), 3.8, .4, 'brass', _FRONT, bevel=.16)
    b((10, -14.86, 27.3), (.65, .22, 3.1), 'ebony', (16, 0, 0), bevel=.08)
    for a in range(-90, 91, 30):
        b((10-2.21*sin(radians(a)), -14.39, 27.3+2.21*cos(radians(a))),
          (.09, .06, .37), 'brass', (a, 0, 0), bevel=0)
    for x in (-4.05, -2.7, -1.35, 0, 1.35, 2.7, 4.05):
        b((x, -14.04, 27.27), (.55, .19, 3.34), 'black', bevel=.08)


def _till(s):
    """Register chassis. Leave the drawer, crank sweep and changing figures free."""
    b, c = s.box, s.cyl
    b((0, 0, 1.46), (47, 41, 2.6), 'iron', bevel=.91, seg=4)
    b((0, 0, 2.79), (47.6, 41.5, .46), 'brass', bevel=.20, seg=3)
    b((0, 10.9, 7.38), (44.5, 18, 8.6), 'black', bevel=.55)
    for side in (-1, 1):
        b((19.55*side, 0, 7.34), (5.9, 40, 8.68), 'iron', bevel=.68, seg=3)
        c((19.5*side, -20.2, 7.5), 1.23, .52, 'brass', _FRONT, bevel=.12)
        b((19.5*side, -20.47, 7.5), (.94, .03, .12), 'black', bevel=0)
        # Drawer bottoms out at 3.25 and its top is at 11.35.
        b((16.25*side, -8, 3.11), (.45, 23, .18), 'brass', bevel=.05)
    b((0, 0, 12.96), (45, 40, 2.5), 'iron', bevel=.65, seg=3)
    b((0, 0, 14.32), (46, 40.6, .4), 'brass', bevel=.17)

    # Stamp pad. The loose printed stamp rests at (0, -9, 16.45).
    b((0, -9, 15.3), (43.8, 20.5, 1.5), 'iron', bevel=.63, seg=3)
    b((0, -9, 16.15), (28.2, 15.2, .26), 'black', bevel=.10)
    for side in (-1, 1):
        b((0, -9 + side*7.5, 16.57), (29.5, .86, 1), 'brass', bevel=.28, seg=3)
        b((side*14.38, -9, 16.57), (.83, 14.6, 1), 'brass', bevel=.28, seg=3)
        # Inlay corners leave the centre clear even when the player declines.
        for edge in (-1, 1):
            b((side*4.12, -9+edge*3.63, 16.29), (2, .17, .045), 'goldtile', bevel=.015)
            b((side*5.04, -9+edge*2.77, 16.29), (.17, 1.75, .045), 'goldtile', bevel=.015)
            _screw(s, side*19.84, -9+edge*7.45, 16.05, .90, side*edge*30)
        for j in range(4):
            y = -13.3 + j*2.95
            b((side*18.2, y, 16.15), (4, .96, .21), 'black', bevel=.09)
            b((side*18.2, y+.39, 16.25), (3.73, .25, .21), 'iron', bevel=.08)

    # The existing counter uses separate text planes at y=-.52 and y=4.5.
    b((0, 10.85, 25.56), (43.9, 18.6, 22), 'iron', bevel=1.07, seg=4)
    b((0, 10.85, 36.8), (44.9, 19.4, .75), 'brass', bevel=.31, seg=3)
    b((0, 10.85, 37.56), (43.8, 18.5, .8), 'black', bevel=.34, seg=3)
    b((0, 1.12, 29.6), (29.5, 1.45, 11.4), 'brass', bevel=.56, seg=3)
    b((0, .21, 29.6), (28, .57, 10.12), 'black', bevel=.23, seg=3)
    for x in (10.05, 3.35, -3.35, -10.05):
        b((x, -.17, 29.6), (5.83, .41, 8.22), 'chalk', bevel=.19, seg=3)
        for z in (25.46, 33.74):
            c((x, -.15, z), .85, 5.83, 'goldtile', _X, sides=16, bevel=.09)
    for x in (-6.70, 0, 6.70):
        b((x, -.13, 29.6), (.16, .16, 9.45), 'iron', bevel=.06)
    for side in (-1, 1):
        x = 20.7*side
        b((x, 1.25, 26.08), (1.42, 1.12, 20.38), 'brass', bevel=.39, seg=3)
        for z in (18.1, 34.5):
            c((x, .6, z), .84, .36, 'black', _FRONT, sides=12)
        for j in range(3):
            b((x, .67, 19.6+j*.48), (1.31, .25, .19), 'goldtile', bevel=.07)
        c((side*16.64, 1.15, 29.65), 3.97, 1.74, 'brass', _FRONT, bevel=.23)
        c((side*16.64, .18, 29.65), 2.92, .82, 'jade' if side>0 else 'black',
          _FRONT, bevel=.33, seg=3)
    # Fluted grille and stamped sill beneath the four figure wheels.
    for x in range(-10, 11, 2):
        h = 1.68 + (10-abs(x))*.13
        b((x, 1.53, 20.36), (.74, .35, h), 'black', bevel=.14)
    for z in (18.13, 22.59):
        b((0, 1.50, z), (25.5, .38, .29), 'brass', bevel=.11)
    for side in (-1, 1):
        c((side*13.68, 1.40, 20.36), 1.38, .57, 'brass', _FRONT, sides=16)
        c((side*13.68, 1.08, 20.36), .70, .18, 'black', _FRONT, sides=12)
    # Bearings stay on opposite sides of the moving arm (x=-26.7…-24.9).
    c((-22.23, 5, 18), 7.2, 2.94, 'iron', _X, bevel=.29)
    c((-23.98, 5, 18), 5.3, 1.82, 'brass', _X, bevel=.22)
    c((-27.15, 5, 18), 3.6, .86, 'iron', _X, bevel=.23)

    b((0, 7, 41.76), (39, 3.6, 9), 'brass', bevel=.97, seg=4)
    b((0, 4.98, 41.76), (37.6, .67, 7.74), 'ebony', bevel=.29, seg=3)
    for z in (38.38, 45.14):
        b((0, 4.63, z), (32.89, .16, .19), 'brass', bevel=.07)
    for side in (-1, 1):
        c((side*17.42, 4.5, 41.76), .92, .38, 'brass', _FRONT, sides=16)
        b((side*17.42, 4.29, 41.76), (.63, .06, .10), 'ebony', bevel=0)


def build(asset):
    """Emit independently replaceable counter bodies and return their desk origins."""
    _tray(asset('tray'))
    _desktop(asset('desktop'))
    _till(asset('till'))
    return {'tray': (435., 246., 106.3),
            'desktop': (532., 247., 106.),
            'till': (688., 246., 106.)}
