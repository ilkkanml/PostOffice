# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can we recognize every archive at the threshold, before seeing its machines?
# Date: 2026-12-29
"""Archive interiors in centimetres. The entrance is centred on the high-Y edge."""
import math


def _shell(s, n, w, d, h):
    """Reserve the full inner rectangle. The corridor supplies the fourth wall."""
    b = s.box
    floor = 'terrazzo' if n in (1, 4, 7, 8, 11) else 'tile'
    b((w/2, d/2, -9), (w, d, 18), floor, solid=True)
    b((w/2, d/2, h+7), (w, d, 14), 'plaster', solid=True)
    upper = 'brick' if n in (12, 14) else 'plaster'
    for side in (-1, 0, 1):
        def strip(z, tall, depth, offset, mat, solid=False):
            if side:
                x = (w if side > 0 else 0) - side*offset
                b((x, d/2, z), (depth, d, tall), mat, solid=solid)
            else:
                b((w/2, offset, z), (w+24 if solid else w, depth, tall), mat, solid=solid)

        strip(h/2, h, 12, -6, upper, True)
        strip(68, 136, 1.2, .45, 'walnut' if n == 9 else 'teal')
        strip(8, 16, 4, 2, 'darkstone')
        strip(136, 6, 3, 1.5, 'oak')
        strip(139, 1.3, 3.1, 1.65, 'brass')
        strip(h-8, 16, 10, 5, 'iron' if n >= 12 else 'chalk')
        if h > 400:
            strip(h-93, 9, 8, 4, 'iron' if n >= 12 else 'stone')

    # Beam rhythm and a narrow service pipe tying the rooms to the main building.
    for fraction in (.22, .72):
        y = d*fraction
        b((w/2, y, h-10), (w, 26, 20), 'iron' if n >= 12 else 'plaster')
        b((w/2, y, h-21), (w, 32, 3), 'iron' if n >= 12 else 'chalk')
    for z in (h-35, h-49):
        s.cyl((23, d/2, z), 6, d, 'iron', rot=(90, 90, 0))
        for y in (d*.28, d*.66):
            s.cyl((23, y, z), 9, 8, 'brass', rot=(90, 90, 0))


def _window(s, x, span, low, high, right=0, cols=4, frosted=True):
    """Timber surround and glazed transom facing into the room."""
    def piece(offset, depth, z, width, size, height, mat):
        if right:
            s.box((right-depth, x+offset, z), (size, width, height), mat)
        else:
            s.box((x+offset, depth, z), (width, size, height), mat)

    z = (low+high)/2
    height = high-low
    piece(0, 5, z, span+12, 8, height+13, 'ebony')
    piece(0, 10, z, span, 3, height, 'frosted' if frosted else 'glass')
    for i in range(cols+1):
        piece((i/cols-.5)*span, 14, z, 6, 9, height+6, 'walnut')
    for j in (.0, .36, .76, 1.):
        piece(0, 15, low+j*height, span+11, 9, 5, 'iron')
    sill=low-5
    if abs(sill-4-133)<.01:  # underside flush with the oak dado
        sill+=.45
    piece(0, 13, sill, span+22, 26, 8, 'stone')


def _lamp(s, x, y, h, z, cd, cool=False, shadow=True):
    """Warm enamel shade or twin suspended fluorescent tubes."""
    if cool:
        for offset in (-56, 56):
            s.cyl((x+offset, y, (z+h)/2), 1.6, h-z, 'iron')
        s.box((x, y, z+5), (142, 23, 7), 'iron')
        for offset in (-5, 5):
            s.cyl((x, y+offset, z), 4.4, 133, 'tube', rot=(90, 0, 0))
        color = '#C1D8D1'
    else:
        s.cyl((x, y, (h+z)/2), 2.2, h-z, 'iron')
        for dz, width, ht, mat in ((17, 10, 11, 'brass'), (11, 22, 6, 'iron'),
                                   (7, 34, 4, 'iron'), (4, 40, 3, 'brass'),
                                   (1, 32, 3, 'bulb'), (-2, 12, 5, 'bulb')):
            s.cyl((x, y, z+dz), width, ht, mat)
        color = '#FFD097'
    s.light((x, y, z-15), color, cd, 820, source=21, shadow=shadow)


def _alcove(s, x, z, r, depth=20):
    """Round head formed from individually angled stone voussoirs."""
    for i in range(13):
        angle = math.pi*(i+.5)/13
        s.box((x+r*math.cos(angle), depth, z+r*math.sin(angle)),
              ((r+6)*.252, 20, 18 if i == 6 else 13), 'stone',
              rot=(math.degrees(angle)-90, 0, 0))


def _cubbies(s, w, d):
    for side in (-1, 1):
        x = 0 if side < 0 else w
        mid = d/2
        span = d-176
        # The brass wall strip projects 3.2 cm. Recess it behind the backboard.
        s.box((x-side*2.5, mid, 159), (2.2, span, 248), 'black')
        for i in range(16):
            y = mid+span*(i/15-.5)
            s.box((x-side*2.5, y, 159), (4.7, 3.4, 250), 'walnut')
        for i in range(10):
            s.box((x-side*2.5, mid, 35+i*27.5), (5.6, span+5, 3.2),
                  'oak' if i > 1 else 'ebony')
        for i in range(8):
            y = mid+span*((i*2+.5)/15-.5)
            s.box((x-side*4.8, y, 145), (.6, 12, 3), 'brass')


def _screen(s):
    # Clear apertures between wires keep the crew's sight line through the partition.
    b = s.box
    b((195, 242, 53), (390, 12, 106), 'walnut', solid=True)
    for x in (4, 99, 194, 289, 386):
        b((x, 242, 131), (8.8, 12.8, 262), 'ebony')
    for z in (104, 225, 262):
        b((195, 242, z), (390, 13, 6), 'oak')
    b((195, 242, 244), (382, 4, 30), 'glass')
    for x in (51, 146, 241, 336):
        b((x, 242, 53), (78, 13, 72), 'ebony')
        b((x, 242, 53), (70, 14, 64), 'walnut')
    for i in range(1, 32):
        b((i*12, 242, 164), (.78, .8, 119), 'iron')
    for j in range(7):
        b((195, 242.7, 119+15*j), (382, .8, .78), 'iron')


def _truss(s, w, y, h):
    s.box((w/2, y, h-88), (w, 16, 10), 'iron')
    run = w/8
    for i in range(8):
        s.box(((i+.5)*run, y, h-54), (math.hypot(run, 68), 9, 7), 'iron',
              rot=((1 if i % 2 else -1)*math.degrees(math.atan2(68, run)), 0, 0))


def _shutter(s, mid):
    b = s.box
    b((mid, 6, 159), (434, 12, 318), 'black')
    for i in range(26):
        b((mid+(i-12.5)*15.7, 13, 148), (15.3, 6, 294), 'oak' if i % 7 == 2 else 'walnut')
    for sign in (-1, 1):
        b((mid+sign*211, 12, 155), (17, 24, 310), 'iron')
        b((mid+sign*201, 19, 158), (3, 8, 316), 'brass')
    for z in (20, 118, 253):
        b((mid, 17, z), (410, 4, 10), 'iron')
        for x in (-186, -92, 0, 92, 186):
            s.cyl((mid+x, 20, z), 3.8, 3, 'brass', rot=(90, 90, 0))
    b((mid, 16, 310), (470, 32, 26), 'iron')
    b((mid, 22, 119), (58, 5, 4), 'brass')
    b((mid+18, 26, 115), (4, 6, 14), 'iron')
    b((mid+114, 22, 155), (131, 6, 40), 'brass')
    b((mid+114, 26, 155), (126, 3, 35), 'ebony')
    s.text((mid+114, 28, 155), 'YÜKLEME PERONU', 10, 90, '#E9CDA2')
    s.text((mid+114, 28, 142), 'KAPALI', 7, 90, '#F1BA7B')

def build(s, r):
    """Build one archive from the approved metric plan in the provided Hall frame."""
    n, w, d, h = (r[k] for k in ('n', 'w', 'd', 'h'))
    mid = w/2
    b = s.box
    _shell(s, n, w, d, h)

    if n == 1:
        _window(s, mid, 360, 89, h-37, cols=6)
        s.light((mid, 62, 203), '#92BFF4', 112, 620, source=54)
        for sign in (-1, 1):
            x = 31 if sign == -1 else w-31
            y = d*.61
            b((x+sign*25, y, 208), (10, 19, 49), 'walnut')
            b((x+sign*12, y, 199), (29, 5, 5), 'brass')
            s.cyl((x, y, 218), 14, 34, 'bulb')
            for z in (199, 236):
                s.cyl((x, y, z), 20, 5, 'brass')
            s.light((x-sign*26, y, 212), '#FFCB88', 69, 600, source=17)

    elif n == 2:
        _cubbies(s, w, d)
        _window(s, mid, 192, 145, h-32, cols=3)
        s.light((mid, 65, 212), '#9CB9ED', 139, 720, source=45)
        _lamp(s, mid, d*.63, h, h-59, 99, True)

    elif n == 3:
        _window(s, mid-67, 187, 120, h-59, cols=3)
        _screen(s)
        s.light((mid-80, 65, 174), '#A6CCFF', 151, 760, source=35)
        _lamp(s, w*.24, d*.52, h, h-79, 76)
        _lamp(s, w*.72, d*.81, h, h-53, 40, True, False)

    elif n == 4:
        y = d-142.5
        for x in (41, w-41):
            b((x, y, h/2), (76, 37, h), 'stone', solid=True)
            for z, ht, mat in ((18, 36, 'darkstone'), (132, 7, 'oak'), (h-32, 32, 'chalk')):
                b((x, y, z), (80, 42, ht), mat)
        b((mid, y, h-24), (w, 40, 48), 'stone')
        for offset in (0, 19, 32):
            s.cyl((mid, y+offset, h-62), 8, w, 'iron', rot=(90, 0, 0))
        _lamp(s, mid, d*.31, h, h-71, 175, True)
        s.light((mid, d*.73, 230), '#A0B3BF', 47, 643, source=77, shadow=False)

    elif n == 5:
        # Grille over the old drain, flush with the surrounding stone.
        b((63, 70, .25), (42, 42, .5), 'black')
        for i in range(7):
            b((45+6*i, 70, .68), (2.6, 43, .4), 'iron')
        for x in (97, 125):
            s.cyl((x, 16, h/2), 12, h, 'iron')
            for z in (25, 137, 250):
                s.cyl((x, 16, z), 17, 6, 'brass')
        for y, length, z in ((135, 160, 65), (408, 320, 63), (737, 250, 66)):
            b((1.2, y, z), (.5, length, 3), 'darkstone')
        _window(s, mid+67, 223, 209, h-37, cols=5, frosted=False)
        s.light((119, 125, 142), '#88B7D6', 61, 554, source=31)
        _lamp(s, mid+84, d*.64, h, h-70, 75, True)

    elif n == 6:
        x, y = 704, 550
        b((x, y, h/2), (68, 72, h), 'plaster', solid=True)
        for z, tall, mat in ((9, 18, 'darkstone'), (73, 110, 'teal'),
                             (131, 5, 'oak'), (h-28, 38, 'stone')):
            b((x, y, z), (70, 74, tall), mat)
        b((mid, y, h-19), (w, 60, 38), 'plaster')
        for xx in (123, 144, 169):
            s.cyl((xx, d/2, h-54), 13, d, 'iron', rot=(90, 90, 0))
            for yy in (132, 550, 897):
                s.cyl((xx, yy, h-54), 18, 8, 'brass', rot=(90, 90, 0))
        _lamp(s, 536, 177, h, 263, 125, True)
        _lamp(s, 301, d-225, h, 254, 104)
        s.light((827, 568, 130), '#98ABB7', 12, 362, source=41, shadow=False)

    elif n == 7:
        _window(s, w-208.5, 343, 104, h-49, cols=6)
        _window(s, 161, 254, 148, h-49, right=w, cols=4)
        for x in (212, 513):
            b((x, 6, h/2), (32, 12, h), 'stone')
            b((x, 11, h-44), (51, 20, 32), 'darkstone')
        s.light((w-213, 81, 346), '#A0CAFF', 315, 946, source=41)
        s.light((w-102, 204, 250), '#89B8EB', 143, 845, source=34, shadow=False)
        _lamp(s, mid-112, d*.69, h, 321, 171)

    elif n == 8:
        _window(s, mid, 484, 142, 229, cols=7)
        s.light((mid, 119, 184), '#D4E4E9', 116, 675, source=83, shadow=False)
        _lamp(s, mid, d*.67, h, h-32, 81, True, False)

    elif n == 9:
        b((806, 454, 112), (212, 18, 224), 'walnut', solid=True)
        b((709, 523, 112), (18, 156, 224), 'walnut', solid=True)
        for x in (741, 807, 873):
            for z, height in ((53, 76), (155, 98)):
                b((x, 454, z), (59, 20, height), 'ebony')
                b((x, 454, z), (52, 21, height-8), 'oak')
        for y in (488, 558):
            b((709, y, 110), (20, 56, 190), 'ebony')
            b((709, y, 110), (21, 48, 180), 'walnut')
        for z in (12, 98, 224):
            b((806, 454, z), (212, 24, 7), 'ebony')
            b((709, 523, z), (25, 161, 7), 'ebony')
        b((mid, 5, 158), (w-75, 9, 19), 'iron')
        for z in (155, 162):
            s.cyl((mid, 11, z), 2, w-85, 'brass', rot=(90, 0, 0))
        _lamp(s, 789, 216, h, h-43, 68, True)
        _lamp(s, mid-137, d*.63, h, h-80, 141)
        s.light((167, 211, 209), '#9FBCC8', 31, 450, source=32, shadow=False)

    elif n == 10:
        # A shallow elliptical vault clears the central walking path.
        for x in (41, w-41):
            b((x, 204.5, 120), (76, 37, 240), 'stone', solid=True)
            for z in (16, 227):
                b((x, 204.5, z), (81, 46, 23), 'darkstone')
        for i in range(23):
            a, a2 = math.pi*i/23, math.pi*(i+1)/23
            x1, x2 = (mid+(mid-42)*math.cos(v) for v in (a, a2))
            z1, z2 = (233+143*math.sin(v) for v in (a, a2))
            tilt = math.degrees(math.atan2(z1-z2, x1-x2))
            x, z = (x1+x2)/2, (z1+z2)/2
            b((x, 204, z), (math.hypot(x1-x2, z1-z2)+2, 49, 32), 'stone', rot=(tilt, 0, 0))
            b((x, 204, (z+h)/2), (x1-x2+.05, 32, h-z), 'plaster')
        for y, a, ht, mat in ((5, 159, 93, 'ebony'), (11, 145, 76, 'brass'),
                              (15, 135, 67, 'walnut'), (18, 117, 16, 'black')):
            b((mid, y, 147), (a, 7, ht), mat)
        s.light((mid, 110, 196), '#A1C5DE', 74, 616, source=23)
        _lamp(s, mid-107, 521, h, 293, 113, True)
        _lamp(s, mid+128, d-283, h, 304, 157)

    elif n == 11:
        for i in range(3):
            _window(s, 499.5+i*140, 49, 192, h-36, cols=1)
        s.cyl((w-5, d/2, 20), 1.7, d-49, 'brass', rot=(90, 90, 0))
        for y in range(51, 1270, 93):
            b((w-4, y, 20), (7, 3, 8), 'iron')
        s.light((636, 46, 279), '#A7D0FF', 201, 799, source=24)
        _lamp(s, mid-91, d*.45, h, 292, 101)
        _lamp(s, mid+74, d*.8, h, 309, 113, True)

    elif n == 12:
        for x, y, a, depth in ((72, 93, 144, 54), (w-76.5, d-128.5, 153, 51)):
            b((x, y, h/2), (a, depth, h), 'brick', solid=True)
            for z in (13, h-34):
                b((x, y, z), (a+.8, depth+7, 23), 'iron')
        for y in (d*.22, d*.72):
            _truss(s, w, y, h)
        # Recess for the archive drawing. Leave the sight line from the door open.
        for off, width, tall, mat in ((6, 265, 147, 'walnut'), (11, 252, 134, 'brass'),
                                      (14, 245, 127, 'chalk')):
            b((mid, off, 158), (width, 4, tall), mat)
        for v in (-1, 1):
            for z in (22, 47):
                b((mid, 16.85, 158+z*v), (208, .6, 1.5), 'iron')
            for i in range(8):
                b((mid-104+i*29.7, 16.5, 158+34*v), (1.5, .6, 26), 'iron')
        b((mid+61, 17, 157), (79, 1, 3), 'brick', rot=(12, 0, 0))
        _lamp(s, mid, 109, h, 266, 103, True)
        _lamp(s, 188, 681, h, 294, 119)
        _lamp(s, w-242, 955, h, 291, 121, True)

    elif n == 13:
        for i in range(3):
            x = 250.5+i*315
            b((x, 7, 177), (224, 12, 210), 'brick')
            for sign in (-1, 1):
                b((x+sign*113, 13, 174), (16, 21, 227), 'stone')
            b((x, 17, 67), (255, 29, 15), 'stone')
            _alcove(s, x, 282, 113, 13)
            for j in range(9):
                dx = (j-4)*24
                tall = math.sqrt(104**2-dx**2)
                b((x+dx, 7, 282+tall/2), (24, 12, tall), 'brick')
        _lamp(s, mid+99, 276, h, 279, 128)
        for y in (d*.22, d*.72):
            _truss(s, w, y, h)
        s.light((198, 685, 262), '#A0B0CA', 79, 690, source=44, shadow=False)
        s.light((w-378, d-220, 243), '#BBC4C4', 82, 657, source=38, shadow=False)

    elif n == 14:
        for y in (d*.22, d*.72):
            _truss(s, w, y, h)
        for x in (41, w-41):
            b((x, 154.5, h/2), (76, 37, h), 'stone', solid=True)
            for z in (20, 276, h-28):
                b((x, 154.5, z), (79, 46, 27), 'iron')
        _shutter(s, mid)
        _lamp(s, mid+81, 146, h, 314, 104)
        _lamp(s, mid-218, 759, h, 343, 163, True)
        _lamp(s, mid+206, d-299, h, 339, 128)
