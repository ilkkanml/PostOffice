# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a railway exchange feel unnerving without props or scripted events?
# Date: 2026-12-29
"""The enclosed train-post hall. The only open route is on the ground floor."""
import math


def build(s):
    """Build the two-storey postal court in centimetres around the entry sightline."""
    box, cyl = s.box, s.cyl

    def beam(a, b, width, height, material='iron'):
        dx, dy, dz = (b[j]-a[j] for j in range(3))
        rot = (math.degrees(math.atan2(dz, math.hypot(dx, dy))),
               math.degrees(math.atan2(dy, dx)), 0)
        centre = tuple((i+j)*.5 for i, j in zip(a, b))
        box(centre, (math.dist(a, b)+1, width, height), material, rot=rot)

    # Pool a little light in the centre. The outer gallery stays in shadow.
    box((1100, 0, -15), (2870, 1670, 30), 'tile', solid=True)
    for side in (-1, 1):
        box((1100, side*816, 380), (2800, 32, 760), 'brick', solid=True)
        box((1100, side*787, 42), (2800, 26, 84), 'darkstone', solid=True)
        box((1100, side*782, 87), (2800, 38, 9), 'stone')
        for z, h in [(337, 17), (365, 8), (705, 14), (745, 25)]:
            box((1100, side*785, z), (2800, 32, h), 'iron')
        # Flush floor borders suggest the width of the original loading apron.
        for y, width, mat in [(257, 26, 'darkstone'), (241, 2, 'brass'), (273, 2, 'brass')]:
            box((1100, side*y, .08), (2800, width, .15), mat)
    for x in (-316, 2516):
        box((x, 0, 535), (32, 1660, 1070), 'brick', solid=True)

    # The glass canopy is set between the purlins. Tie beams are below pane level.
    def height(y):
        return 1060-abs(y)*.39

    for side in (-1, 1):
        beam((1100, 0, 1060), (1100, side*810, height(810)), 2810, 10, 'glass')
        for y in (100, 200, 300, 400, 500, 600, 700, 790):
            box((1100, side*y, height(y)-8), (2810, 6, 13), 'iron')
        for i in range(28):
            x = -250+i*100
            if i%4 in (1, 2):
                beam((x, side*100, height(100)-5),
                     (x, side*500, height(500)-5), 92, 3, 'frosted')
            beam((x, 0, 1053), (x, side*800, height(800)-7), 5, 8)
    box((1100, 0, 1045), (2820, 29, 25), 'iron')
    for x in range(-300, 2501, 400):
        for side in (-1, 1):
            y = side*760
            # Built-up riveted piers and short diagonal knee braces.
            box((x, y, 375), (22, 36, 750), 'iron', solid=True)
            box((x, y-side*18, 375), (40, 5, 750), 'iron')
            for z in (42, 90, 331, 376, 614, 698):
                box((x, y, z), (45, 55, 9), 'iron')
            beam((x, y, 528), (x, side*583, 704), 18, 23)
            beam((x, 0, 1034), (x, side*800, 722), 20, 21)
            for i in range(4):
                a, b = 200*i, 200*(i+1)
                beam((x, side*a, 696), (x, side*b, height(b)-26), 9, 10)
                if a or side==1:
                    box((x, side*a, (696+height(a)-26)*.5),
                        (11, 12, height(a)-26-696), 'iron')
                box((x, side*a, 705), (28, 32, 27), 'iron')
        box((x, 0, 696), (27, 1585, 19), 'iron')
    # Clerestory light, projected down through a weathered canopy.
    for x, y, cd in ((180,-85,405), (1120,135,535), (2130,-80,480)):
        s.light((x, y, 772), '#8BB8DB', cd, 1250, source=90)
    for i in range(7):
        x = -100+i*400
        for side in (-1, 1):
            # A high band of cast windows over the ticket windows and gallery.
            y = side*792
            box((x, y, 534), (295, 12, 232), 'iron')
            box((x, y-side*8, 534), (272, 6, 211), 'glass')
            for off in (-93, -46, 0, 46, 93):
                box((x+off, y-side*14, 534), (5, 8, 211), 'iron')
            for z in (491, 574):
                box((x, y-side*15, z), (273, 10, 6), 'iron')
            box((x, y-side*12, 410), (313, 34, 16), 'darkstone')
            if i in (0, 3, 5):
                beam((x-180, side*744, 389), (x+180, side*744, 682), 7, 9)
                beam((x+180, side*744, 389), (x-180, side*744, 682), 7, 9)

    # A long outward-facing mezzanine, with square-section rail and turned iron posts.
    box((690, -574, 342), (1980, 451, 24), 'oak')
    for y in (-367, -621, -742):
        box((690, y, 316), (1980, 24, 30), 'iron')
    for z, h, mat in [(335, 10, 'iron'), (363, 16, 'iron'),
                      (394, 4, 'iron'), (450, 5, 'iron'), (457, 8, 'walnut')]:
        box((690, -348, z), (1980, 12, h), mat)
    for x in range(-296, 1681, 19):
        box((x, -348, 411), (3.2, 4, 88), 'iron')
    for x in range(-300, 1681, 198):
        cyl((x, -348, 411), 10, 107, 'iron')
        cyl((x, -348, 463), 14, 5, 'brass')
    for x in (-50, 360, 770, 1180, 1590):
        y = -367
        cyl((x, y, 158), 29, 316, 'iron', solid=True)
        box((x, y, 17), (57, 57, 34), 'darkstone', solid=True)
        for z, d, h in ((38, 49, 9), (66, 39, 47), (94, 43, 9),
                        (107, 34, 5), (242, 34, 5), (267, 38, 8),
                        (282, 48, 20), (295, 57, 8)):
            cyl((x, y, z), d, h, 'iron')
        for direction in (-1, 1):
            beam((x, y, 215), (x+direction*104, y, 311), 11, 11)
        beam((x, y, 208), (x, -486, 319), 12, 13)
        box((x, -566, 319), (20, 439, 21), 'iron')
    # Stair in a caged-off bay. One continuous collision hull prevents snagging.
    box((1950, -606, 169), (540, 243, 338), 'darkstone', solid=True)
    box((1950, -476, 164), (551, 18, 328), 'brick', solid=True)
    box((1950, -474, 334), (565, 27, 12), 'stone')
    for j in range(20):
        x, z = 1693+j*27, 341-j*17
        box((x, -408, z), (28, 120, 7), 'iron')
        if j%2==0:
            box((x, -352, z+49), (4, 5, 100), 'iron')
    for height_offset, mat, h in ((-10, 'iron', 15), (95, 'walnut', 7)):
        beam((1678, -352, 352+height_offset), (2230, -352, 5+height_offset), 9, h, mat)
    for x in (1675, 2230):
        box((x, -338, 155), (11, 12, 310), 'iron')
    # Physical barrier at rail line, preserving the central walkway.
    for j in range(32):
        box((1680+17*j, -338, 154), (3, 3, 308), 'iron')
    for z in (12, 140, 306):
        box((1953, -338, z), (557, 9, 8), 'iron')
    for y in (-335, -462):
        box((2230, y, 148), (12, 12, 296), 'iron')
    for y in range(-447, -339, 13):
        box((2230, y, 147), (3, 3, 294), 'iron')
    box((1953, -338, 52), (557, 10, 104), 'iron', solid=True)
    box((2230, -399, 52), (12, 132, 104), 'iron', solid=True)
    box((2230, -399, 279), (14, 132, 14), 'iron')
    box((1678, -396, 115), (9, 140, 230), 'darkstone', solid=True)
    s.light((1575, -552, 254), '#88B6C6', 40, 520, source=18)
    s.light((60, -619, 240), '#6993B7', 33, 510, source=24)

    # Postal hall, bare counters, rough brick responds to warm cone lamps.
    s.counter(1100, 678, 90, 950)
    for x in (525, 1675):
        box((x, 714, 174), (198, 167, 348), 'brick', solid=True)
        box((x, 712, 40), (213, 179, 80), 'darkstone')
        box((x, 712, 83), (220, 186, 10), 'stone')
        box((x, 712, 335), (220, 186, 21), 'darkstone')
        for dx in (-71, 71):
            box((x+dx, 625, 204), (10, 15, 233), 'iron')
    box((1100, 711, 353), (1378, 194, 18), 'darkstone')
    box((1100, 704, 370), (1395, 218, 19), 'stone')
    for x in (505, 1575):
        y = 432
        cyl((x, y, 541), 3, 304, 'iron')
        for z, d, h, material in ((388, 15, 20, 'iron'), (373, 31, 10, 'iron'),
                                  (364, 45, 9, 'iron'), (359, 43, 2, 'bulb'),
                                  (354, 14, 10, 'bulb')):
            cyl((x, y, z), d, h, material)
        s.light((x, y, 330), '#FFB462', 71, 613, source=18)

    # Fanlights at opposite ends of the historic transfer court.
    for x, side in ((2493, -1), (-293, 1)):
        for sign in (-1, 1):
            for y in (sign*410, sign*699):
                box((x, y, 374), (52, 64, 748), 'brick', solid=True)
                for z in (76, 345, 719):
                    box((x, y, z), (70, 82, 19), 'stone')
        box((x, 0, 375), (46, 1560, 24), 'darkstone')
        for j in range(-12, 13):
            y = j*26
            top = math.sqrt(335**2-y*y)
            box((x, y, 410+top/2), (14, 26, top), 'glass')
            box((x+side*10, y, 410+top/2), (9, 3, top), 'iron')
        for i in range(24):
            a, b = i*math.pi/24, (i+1)*math.pi/24
            for r, mat in ((336, 'iron'), (359, 'stone'), (139, 'iron')):
                beam((x+side*9, r*math.cos(a), 410+r*math.sin(a)),
                     (x+side*9, r*math.cos(b), 410+r*math.sin(b)),
                     26 if mat=='stone' else 16, 20 if mat=='stone' else 9, mat)
            if i%3==0:
                beam((x+side*17, 0, 410),
                     (x+side*17, 335*math.cos(a), 410+335*math.sin(a)), 12, 11)
        box((x+side*13, 0, 410), (30, 736, 14), 'iron')
        for sign in (-1, 1):
            y = sign*61
            box((x+side*7, y, 132), (16, 121, 258), 'walnut', solid=True)
            for z, h, mat in ((59, 82, 'oak'), (181, 111, 'glass')):
                box((x+side*16, y, z), (3, 88, h), 'ebony')
                box((x+side*19, y, z), (3, 77, h-10), mat)
            for dz in (161, 201):
                box((x+side*22, y, dz), (4, 78, 4), 'iron')
            box((x+side*23, y, 181), (4, 4, 101), 'iron')
            box((x+side*21, sign*17, 112), (6, 6, 32), 'brass')
            box((x+side*7, sign*134, 137), (57, 25, 274), 'darkstone', solid=True)
        box((x+side*8, 0, 282), (64, 315, 27), 'darkstone')
        box((x+side*11, 0, 270), (18, 246, 17), 'brass')
    box((2473, 0, 3), (4, 235, 4), 'bulb')
    box((2448, 0, 279), (10, 60, 34), 'ebony')
    s.text((2442, 0, 279), '01', 24, 180, '#e6c890')
    # A cool reflected fill separates the dark ironwork from its background.
    s.light((520,-308,230),'#82B7D7',56,786,source=80,shadow=False)
    s.light((1710,-207,299),'#7DA9CE',65,830,source=75,shadow=False)
    s.light((1080,442,249),'#FFE1B8',33,510,source=28)
    s.light((2304,70,239),'#ADBCC4',27,420,source=34)
    s.light((2460, 0, 8), '#FFB769', 4, 155, source=5, shadow=False)
    s.light((2340, 0, 535), '#6499C6', 110, 670, source=65)
    s.light((-89, 0, 504), '#6499C6', 124, 750, source=65)
