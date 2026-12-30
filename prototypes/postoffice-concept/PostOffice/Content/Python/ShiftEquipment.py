# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are the two outputs and the robot's approach legible under archive lighting?
# Date: 2026-12-29
"""Archive machinery in local centimetres. The aisle is on the negative X side."""


def _cabinet(s, x, y, width, depth, top, finish):
    """Recessed plinth, painted skin, brass lip and heavy cap."""
    b = s.box
    b((x, y, 4), (width-7, depth-7, 8), 'black')
    b((x, y, (top+4)/2), (width-3, depth-3, top-12), finish, solid=True)
    b((x, y, top-3.5), (width-1, depth-1, 1), 'brass')
    b((x, y, top-1.5), (width, depth, 3), 'iron')


def _checker(s):
    # Optical reader and illuminated inspection table adjacent to the stamp port.
    b, c = s.box, s.cyl
    _cabinet(s, 170, 50, 80, 70, 79, 'teal')
    for z in (23, 43, 63):
        b((131, 50, z), (2, 59, 18), 'ebony')
        b((130, 50, z), (2, 56, 15), 'walnut')
        b((128, 50, z+2), (3, 19, 3), 'brass')
    b((170, 50, 81), (60, 53, 4), 'brass')
    b((170, 50, 83), (54, 48, 1), 'frosted')
    b((202, 50, 107), (9, 15, 56), 'iron')
    b((186, 50, 135), (39, 13, 6), 'iron')
    c((170, 50, 128), 15, 12, 'black')
    c((170, 50, 119), 32, 9, 'teal')
    c((170, 50, 114), 34, 2, 'brass')
    c((170, 50, 112), 24, 2, 'tube')
    b((166, 90, 87), (24, 41, 5), 'iron')
    b((166, 90, 89.7), (17, 41, .6), 'black')


def _sorter(s):
    # Broad intake with a low tray aligned to the robot and fluted drive housing.
    b, c = s.box, s.cyl
    normal_x = (90, 0, 0)
    _cabinet(s, 180, 150, 114, 110, 78, 'teal')
    b((124, 150, 52), (3, 69, 32), 'brass')
    b((122, 150, 53), (2, 65, 25), 'black')
    b((106, 150, 44), (36, 60, 4), 'iron')
    b((106, 150, 46), (36, 53, .5), 'brass')
    for sign in (-1, 1):
        b((106, 150+sign*29, 49), (36, 2, 8), 'iron')
    c((122, 150, 58), 8, 56, 'iron', (0, 0, 90))
    for z in (17, 22, 27):
        b((124, 150, z), (2, 55, 2), 'black')
    b((181, 146, 98), (95, 78, 40), 'iron', solid=True)
    b((181, 146, 118), (98, 80, 4), 'brass')
    b((181, 146, 123), (90, 74, 7), 'teal')
    # The belt leaves through an open slot beneath the output drum.
    c((180, 193, 99), 19, 65, 'black', normal_x)
    for x in (144, 216):
        b((x, 195, 91), (8, 20, 30), 'teal')
        c((x, 193, 99), 11, 10, 'brass', normal_x)
    c((132, 151, 99), 31, 5, 'black', normal_x)
    c((129, 151, 99), 27, 3, 'brass', normal_x)
    c((127, 151, 99), 22, 2, 'chalk', normal_x)
    b((125.7, 149, 102), (1, 1.2, 13), 'black', (0, 0, 32))
    c((125, 151, 99), 4, 2, 'iron', normal_x)
    c((132, 119, 100), 9, 4, 'brass', normal_x)
    c((129, 119, 100), 6, 2, 'bulb', normal_x)
    b((190, 145, 128), (44, 7, 3), 'black')
    for x in (170, 210):
        b((x, 145, 133), (4, 6, 12), 'brass')
    b((190, 145, 139), (44, 7, 5), 'walnut')


def _belt(s):
    b, c = s.box, s.cyl
    b((180, 300, 73), (58, 180, 12), 'iron', solid=True)
    b((180, 300, 80.5), (50, 180, 3), 'black')
    for x in (152, 208):
        b((x, 300, 81), (4, 180, 10), 'iron')
        b((x, 300, 86.4), (4, 180, .8), 'brass')
        for y in (244, 356):
            b((x, y, 34), (6, 8, 68), 'iron')
            b((x, y, 1.5), (10, 15, 3), 'black')
        b((x, 300, 21), (5, 119, 6), 'teal')
    for y in (212, 388):
        c((180, y, 73), 16, 62, 'iron', (90, 0, 0))
        c((180, y, 73), 8, 65, 'brass', (90, 0, 0))
    for y in range(220, 385, 22):
        b((180, y, 82.04), (49, .54, .08), 'iron')


def _shredder(s):
    b, c = s.box, s.cyl
    _cabinet(s, 180, 440, 100, 100, 81, 'iron')
    # Pull-out front bins and the lever that releases the cutting head.
    for x in (158, 202):
        b((x, 488, 41), (41, 4, 62), 'black')
        b((x, 490, 41), (38, 2, 59), 'teal')
        b((x, 492, 57), (21, 3, 4), 'brass')
    for z in (22, 29, 36, 43, 50):
        b((131, 439, z), (2, 54, 3), 'black')
    b((180, 455, 101), (94, 62, 40), 'teal', solid=True)
    b((180, 455, 121), (97, 65, 3), 'brass')
    b((180, 455, 125), (95, 63, 6), 'iron')
    b((180, 424, 90), (66, 2, 17), 'black')
    for x in (142, 218):
        b((x, 408, 99), (12, 33, 36), 'iron')
        c((x, 407, 102), 17, 14, 'brass', (90, 0, 0))
    c((180, 407, 102), 23, 65, 'black', (90, 0, 0))
    for x in range(151, 212, 8):
        c((x, 407, 102), 24, 1.5, 'iron', (90, 0, 0))
    b((180, 407, 117), (90, 35, 4), 'teal')
    c((149, 455, 131), 13, 7, 'black')
    c((149, 455, 136), 11, 5, 'brick')
    c((210, 455, 130), 8, 4, 'brass')
    c((210, 455, 133), 5, 3, 'bulb')


def build(s):
    """Construct one line inside a 240 by 500 cm bay, including its flush dock."""
    _checker(s)
    _sorter(s)
    _belt(s)
    _shredder(s)
    b = s.box
    b((60, 270, .095), (82, 82, .19), 'iron')
    b((60, 270, .22), (74, 74, .08), 'black')
    for sign in (-1, 1):
        b((60, 270+sign*13, .30), (45, 5, .10), 'brass')
        b((60, 270+sign*35, .30), (62, 2, .10), 'jade')
        for mid in (150, 400):
            b((60, mid+sign*34, .20), (68, 2.8, .13), 'goldtile')
            b((94, mid+sign*26, .20), (2.8, 16, .13), 'goldtile')


def robot(s):
    """One low rolling cart, local forward +X, tray surface at z=46 cm."""
    b, c = s.box, s.cyl
    b((0, 0, 12), (43, 36, 12), 'black')
    b((0, 0, 24), (45, 37, 16), 'teal')
    b((0, 0, 32), (46, 38, 2), 'brass')
    for sign in (-1, 1):
        for x in (-14, 14):
            c((x, sign*21, 9), 18, 6, 'black', (0, 0, 90))
            c((x, sign*24.3, 9), 10, 1, 'iron', (0, 0, 90))
        b((-7, sign*13, 37), (8, 5, 9), 'iron')
    b((0, 0, 43), (48, 39, 4), 'iron')
    b((0, 0, 45.5), (46, 37, 1), 'brass')
    for sign in (-1, 1):
        b((0, sign*19, 47), (48, 2, 5), 'iron')
    b((-23, 0, 47), (2, 38, 7), 'iron')
    b((22.8, 0, 24), (2, 22, 9), 'black')
    b((24, 0, 24), (1, 14, 2), 'tube')
    b((-22.8, 0, 25), (2, 18, 4), 'jade')
