# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a visitor read the archive ranges from the last stone arch?
# Date: 2026-12-29
"""Open walnut portals in the two end bays of the public hall."""
import math


def build(s, y, main, shift=False):
    """Dress a 248 x 294 cm opening, with the hall facing the negative X side."""
    def panel(x, dy, z, depth, width, height, mat, solid=False):
        s.box((x, y+dy, z), (depth, width, height), mat, solid=solid)

    for side in (-1, 1):
        # The inner sleeve touches the cut edges of the masonry on both sides.
        panel(2154, side*117, 147, 32, 14, 294, 'ebony', True)
        panel(2135, side*130, 143, 15, 32, 286, 'oak')
        panel(2126, side*141, 145, 6, 6, 290, 'walnut')
        panel(2125, side*116, 144, 7, 8, 288, 'ebony')
        panel(2121, side*124, 147, 1, 1.4, 266, 'brass')
        panel(2172, side*123, 143, 9, 24, 286, 'walnut')
        panel(2177, side*132, 142, 3, 3, 284, 'oak')
        panel(2130, side*130, 15, 23, 34, 30, 'darkstone')
        panel(2130, side*130, 33, 24, 36, 6, 'stone')
        panel(2128, side*130, 284, 26, 37, 13, 'walnut')

        # Each leaf folds back into the nave. The centre strip stays free.
        dy = side*110
        panel(2077, dy, 120, 110, 7, 236, 'walnut', True)
        for x in (2027, 2127):
            panel(x, dy, 120, 10.8, 9, 236.8, 'oak')
        for z in (17, 88, 229):
            panel(2077, dy, z, 90, 9, 14, 'oak')
        panel(2077, dy, 10, 108, 9.4, 13, 'brass')
        panel(2077, dy, 52, 83, 9, 50, 'ebony')
        panel(2077, dy, 52, 76, 10, 43, 'oak')
        panel(2077, dy, 52, 66, 11, 34, 'walnut')
        panel(2077, dy, 158, 85, 8, 124, 'frosted' if main else 'glass')
        for x in (2049, 2077, 2105):
            panel(x, dy, 158, 2, 9, 126, 'iron')
        for z in (124, 158, 192):
            panel(2077, dy, z, 86, 9, 2.3, 'iron')
        for z in (30, 121, 216):
            s.cyl((2130, y+side*104, z), 3, 13, 'brass')
        for z in (96, 123):
            panel(2028, side*102, z, 4, 9, 5, 'brass')
        s.cyl((2028, y+side*98, 109.5), 3.2, 31, 'brass')

    panel(2154, 0, 267, 29, 248, 54, 'walnut')
    for z in (243, 290):
        panel(2154, 0, z, 47, 263, 7, 'oak')
    panel(2131, 0, 296, 35, 298, 11, 'ebony')
    panel(2129, 0, 302, 40, 306, 4, 'stone')
    for sign, text, width in ((-1, '01 - 07' if main else ('13 - 08' if shift else '14 - 08'), 152),
                              (1, 'SALON', 128)):
        panel(2154+sign*19, 0, 266, 11, width, 43, 'brass')
        panel(2154+sign*25, 0, 266, 2, width-5, 38, 'ebony')
        for i in (-1, 1):
            panel(2154+sign*26, i*(width/2-8), 266, 1.4, 3, 3, 'brass')
        s.text((2154+sign*27, y, 266), text, 25, 180 if sign < 0 else 0, '#FFE4A8')

    # Elliptical blind fanlight set in front of the masonry, entirely hall-side.
    for i in range(-10, 11):
        h = 76*math.sqrt(1-(i/10.5)**2)
        panel(2134, 12*i, 304+h*.5, 8, 12.05, h, 'glass')
    for i in range(20):
        a, b = i*math.pi/20, (i+1)*math.pi/20
        u, v = 130*math.cos(a), 80*math.sin(a)
        du, dv = 130*math.cos(b)-u, 80*math.sin(b)-v
        s.box((2127, y+u+du*.5, 304+v+dv*.5),
              (math.hypot(du, dv)+1.8, 18, 12), 'stone',
              rot=(math.degrees(math.atan2(dv, du)), 90, 0))
        if i and i%2 == 0:
            s.box((2127, y+u*.5, 304+v*.5), (math.hypot(u, v), 5, 3), 'iron',
                  rot=(math.degrees(math.atan2(v, u)), 90, 0))
    panel(2123, 0, 308, 12, 264, 8, 'ebony')
    panel(2117, 0, 309, 2, 253, 2, 'brass')
    s.light((2018, y, 240), '#FFD19A', 29 if main else 17, 388, source=20)
