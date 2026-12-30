# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player find the tabletop waste slot by the inspection lamp?
# Date: 2026-12-29
"""Gise 2 shredder. Local origin on the desktop, front towards negative Y."""


def build(s):
    """Build the 40 x 30 x 32 cm housing, with a top-feed slit at (0, 0, 32)."""
    b, c = s.box, s.cyl
    front = (0, 0, 90)
    # Inset rubber feet, rolled metal sill and removable scrap drawer.
    for x in (-15, 15):
        for y in (-10, 10):
            c((x, y, .6), 4, 1.2, 'black')
    b((0, 0, 2.0), (38, 27, 1.6), 'iron')
    b((0, 0, 3.0), (38.5, 27.5, .4), 'brass')
    b((0, 0, 12.6), (37, 26, 18.8), 'teal')
    b((0, -13.1, 12.5), (31, .5, 14.2), 'black')
    b((0, -13.5, 12.5), (29.7, .4, 13), 'iron')
    b((0, -13.8, 14), (13, .35, 3.4), 'brass')
    b((0, -14.35, 14), (11, 1.1, 1.8), 'ebony')
    for side in (-1, 1):
        for z in (8, 10, 12, 14):
            b((side*18.55, 1, z), (.28, 16, .85), 'black')

    # Leave 5 mm of clearance each side of a 31 cm letter in the automatic feed.
    # The contact rollers
    # remain below the two separate lips, leaving the incoming paper visible.
    b((0, 0, 22.5), (39, 28, 1), 'brass')
    b((0, 0, 23.5), (39, 28, 1), 'black')
    for side in (-1, 1):
        b((side*17.9, 0, 27.25), (3.8, 28, 6.5), 'iron')
        b((0, side*9, 27.25), (32, 10, 6.5), 'teal')
        c((0, side*2, 27.6), 3.8, 31.95, 'black', (90, 0, 0))
        b((0, side*8.35, 31), (40, 13.3, 1), 'iron')
        b((0, side*2.25, 31.75), (32, 1.1, .5), 'brass')
        b((side*18, 0, 31), (4, 3.4, 1), 'iron')
        c((side*16.8, 10.2, 31.7), 1.45, .4, 'brass')
        c((side*16.8, -10.2, 31.7), 1.45, .4, 'brass')

    # The pilot lamp and the ribbed brass reset dial face the operator.
    c((-10, -14.23, 27.3), 4.6, .46, 'brass', front)
    c((-10, -14.68, 27.3), 3, .5, 'jade', front)
    c((10, -14.19, 27.3), 5.1, .38, 'black', front)
    c((10, -14.56, 27.3), 3.8, .4, 'brass', front)
    b((10, -14.86, 27.3), (.65, .22, 3.1), 'ebony', (16, 0, 0))
