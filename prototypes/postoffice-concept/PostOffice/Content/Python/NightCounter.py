# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can an empty service counter anchor three different post office interiors?
# Date: 2026-12-29
"""Ankara postal counter in centimetres. Front at -X, writing surface at 105."""
import math


def build(s, width):
    """Build a continuous timber counter with three barred service openings."""
    box = s.box
    bay = (width - 18) / 3
    # Single collision body, with the projecting ledge clear of the player's view.
    box((0, 0, 50), (64, width-5, 100), 'walnut', solid=True)
    box((0, 0, 6), (68, width, 12), 'ebony')
    box((-33, 0, 13), (2, width, 1.5), 'brass')
    box((-33, 0, 95), (3, width, 5), 'ebony')
    box((-6, 0, 101), (80, width, 6), 'walnut')
    box((-45, 0, 102), (4, width, 2), 'brass')
    box((-8, 0, 105), (84, width, 2), 'darkstone')

    # An opaque back and recessed shelves keep the bays legible when freestanding.
    box((32, 0, 183), (4, width-6, 156), 'ebony')
    box((29, 0, 185), (1, width-8, 148), 'black')
    for y in (-(width-8)/2, (width-8)/2):
        box((5, y, 183), (55, 7, 156), 'walnut')
    for n in range(4):
        y = (n-1.5)*bay
        box((-17, y, 179), (21, 15, 146), 'walnut')
        box((-28, y, 181), (2, 11, 121), 'oak')
        for sign in (-1, 1):
            box((-29, y+sign*3.6, 181), (1, 1.6, 115), 'ebony')
        for z in (113, 245):
            box((-18, y, z), (26, 18, 12), 'walnut')
            box((-18, y, z+5), (27, 18, 1.5), 'brass')

    for index in range(3):
        y = (index-1)*bay
        w = bay-16
        # Two framed and raised walnut panels below each opening.
        for sign in (-1, 1):
            mid = y + sign*w*.25
            box((-32.4, mid, 54), (.9, w/2-4, 67), 'ebony')
            box((-33.1, mid, 54), (1.3, w/2-7, 64), 'oak')
            box((-33.8, mid, 54), (.5, w/2-12, 59), 'walnut')
        # Empty pigeonholes sit behind the bars, leaving the work surface bare.
        for n in range(7):
            box((18, y+(n-3)*w/6, 184), (22, 1.4, 146), 'walnut')
        for n in range(8):
            box((18, y, 112+n*20), (22, w, 1.6), 'oak')

        # Slender bars cut back around a wicket, with a fanlight above the transom.
        for n in range(-6, 7):
            low = 153 if abs(n)<=2 else 106
            box((-16, y+n*w/14, (low+208)/2), (1.3, 1.05, 208-low), 'brass')
        for sign in (-1, 1):
            box((-16, y+sign*w*2.5/14, 129), (4, 3, 46), 'brass')
            box((-16, y+sign*w*.34, 127), (2, w*.32, 1.4), 'brass')
        for z in (153, 185, 204):
            box((-16, y, z), (3, w, 2.1), 'brass')
        box((-16, y, 208), (9, w, 6), 'ebony')
        for n in range(-4, 5):
            dy = n*w/10
            angle = math.degrees(math.atan2(dy, 38))
            box((-16, y+dy/2, 230), (1.6, 1.35, math.hypot(dy, 38)),
                'brass', rot=(0, 0, angle))
        # Brass-framed enamel number plates.
        box((-21, y, 212), (4, 39, 31), 'brass')
        box((-23.4, y, 212), (1, 36, 28), 'ebony')
        s.text((-24.2, y, 212), str(index+1), 22, 180, '#E2C48B')

    # Cornice with a recessed central inscription.
    box((0, 0, 279), (58, width-3, 58), 'walnut')
    for z, depth, h, mat in ((251, 65, 6, 'ebony'), (255, 66, 2, 'brass'),
                              (305, 62, 7, 'oak'), (310, 66, 3, 'brass'),
                              (315, 68, 8, 'ebony'), (321, 67, 4, 'walnut')):
        box((0, 0, z), (depth, width, h), mat)
    box((-30, 0, 279), (3, 167, 38), 'brass')
    box((-32, 0, 279), (2, 163, 35), 'ebony')
    s.text((-33.5, 0, 279), 'P O S T A', 24, 180, '#C5A56A')
    for sign in (-1, 1):
        for z in (272, 279, 286):
            box((-29.8, sign*(width/4+44), z), (1.7, width/2-118, .95), 'brass')

    # Fixed brass reading lamp at window 2, with an open-bottom jade glass hood.
    y = min(44, bay*.30)
    for z, diameter, h, mat in ((107, 17, 2, 'ebony'), (108.4, 16, 1, 'brass'),
                                (109.7, 12, 1.6, 'walnut'), (111.3, 8, 1.8, 'brass'),
                                (122, 2.3, 20, 'brass'), (131, 4.5, 3, 'brass')):
        s.cyl((-32, y, z), diameter, h, mat)
    box((-32, y, 133), (2, 29, 1.7), 'brass')
    for side in (-1, 1):
        box((-32, y+side*14, 137), (2, 1.8, 10), 'brass')
        s.cyl((-32, y+side*14, 142), 4, 2.8, 'brass', rot=(0, 0, 90))
    for n in range(-3, 4):
        angle = n*25
        r = math.radians(angle)
        box((-32+7*math.sin(r), y, 141+7*math.cos(r)), (3.35, 26, .8),
            'jade', rot=(-angle, 0, 0))
    s.cyl((-32, y, 141.3), 3.2, 22, 'bulb', rot=(0, 0, 90))
    s.light((-36, y, 137), '#FFD691', 13, 246, source=4)
