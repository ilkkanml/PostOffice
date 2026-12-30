# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Static geometry for the freestanding, hand-fed shredder."""


def build(shape, label, R):
    """Build the machine in local centimetres with its feed at (4, 37, 116)."""
    enamel, mint, teal = '#154744', '#65AEA0', '#256864'
    brass, bronze, light = '#E4AC4C', '#8C5328', '#FCD07F'
    recess = '#10292B'
    across = R(pitch=90, yaw=90)
    facing = R(pitch=90)

    def part(name, pos, size, color, kind='box', rotation=0):
        shape('Shredder' + name, kind, pos, size, color, rotation)

    # The cast legs splay in both directions, from a 24 x 40 cm pattern
    # under the apron to a 38 x 50 cm pattern at the four floor pads.
    for side, sy in [('Left', -1), ('Right', 1)]:
        for end, sx in [('Near', -1), ('Far', 1)]:
            stem = side + end
            foot = (4 + 19 * sx, 37 + 25 * sy)
            part(stem + 'Pad', (*foot, 1.2), (9.6, 9.6, 2.4), recess, 'cylinder')
            part(stem + 'Shoe', (*foot, 3.7), (9.1, 9.1, 2.7), enamel, 'cylinder')
            part(stem + 'Ferrule', (*foot, 5.4), (8.9, 8.9, 1), brass, 'cylinder')
            lean = R(pitch=5 * sx, roll=-3.6 * sy)
            x, y = 4 + 15.5 * sx, 37 + 22.5 * sy
            part(stem + 'Leg', (x, y, 43.5), (6, 6, 80), teal, rotation=lean)
            part(stem + 'Fluting', (x + 3 * sx, y, 43.5),
                 (.4, 1.5, 60), mint, rotation=lean)
            # Knee braces on the two sides leave the front open.
            part(stem + 'Knee', (4 + 7 * sx, 37 + 21.4 * sy, 65),
                 (25, 3.5, 4), enamel, rotation=R(pitch=-54 * sx))
        part(side + 'Stretcher', (4, 37 + 24 * sy, 20), (36, 4, 5), enamel)
        part(side + 'Boss', (-17.9, 37 + 24 * sy, 20), (4.1, 4.1, 1), brass,
             'cylinder', facing)
    part('FootRail', (-14, 37, 20), (3.5, 3.5, 48), bronze, 'cylinder', across)
    part('RailSleeve', (-14, 37, 20), (3.8, 3.8, 30), brass, 'cylinder', across)
    part('RearTie', (22, 37, 20), (4, 48, 5), teal)

    # Stepped shoulders carry the head, with an enamel and brass medallion.
    part('Apron', (4, 37, 78), (33, 49, 12), teal)
    part('Rebate', (-12.6, 37, 78), (.6, 45, 8.5), enamel)
    for row, width in enumerate((32, 25, 18)):
        part('Wing' + str(row), (-13, 37, 79.8 - 1.8 * row), (.5, width, .8), brass)
    for name, x, diameter, color in [('Rim', -13.4, 9.2, brass),
                                     ('Seal', -14, 7, teal),
                                     ('Stud', -14.5, 3.6, light)]:
        part('Badge' + name, (x, 37, 78), (diameter, diameter, .8), color,
             'cylinder', facing)
    part('Shoulder', (4, 37, 84.5), (35, 51, 1), brass)
    part('Saddle', (4, 37, 86.5), (36, 52, 3), enamel)
    for end, x in [('Near', -14), ('Far', 22)]:
        part(end + 'Bead', (x, 37, 86.5), (3, 3, 52), mint, 'cylinder', across)

    for side, y in [('Left', 19), ('Right', 55)]:
        part(side + 'Column', (5, y, 97.9), (19, 4, 14.2), teal)
        part(side + 'Rail', (-4.5, y, 98), (1.6, 1.6, 14), mint, 'cylinder')
        part(side + 'Inlay', (-5.3, y, 98), (.15, .42, 13), brass)
    part('Footing', (5, 37, 89), (22, 42, 2), enamel)
    part('Plinth', (5, 37, 90.4), (21, 41, .8), teal)
    part('Pinstripe', (-5.95, 37, 89.5), (.2, 41, .42), brass)
    # The dark well contrasts with the strips moving at x=-4, z=105..91.
    part('Well', (7.5, 37, 97.9), (14, 32, 14.2), recess)
    part('Tray', (-2.5, 37, 90.9), (6.2, 32, .2), bronze)
    part('TrayLip', (-5.65, 37, 91), (.65, .65, 32.4), brass, 'cylinder', across)

    # Split the shell around the vertical paper path. The brass rollers
    # leave a 1.6 cm gap and 34 cm of clear width between bearing blocks.
    part('Front', (-1.25, 37, 110), (7, 40, 10), enamel)
    part('Back', (10.25, 37, 110), (9, 40, 10), teal)
    part('Fascia', (-4.95, 37, 110.5), (.6, 39, 7.5), mint)
    part('LowerTrim', (-4.8, 37, 106), (.5, 40, .55), brass)
    part('UpperTrim', (-5.25, 37, 113.9), (.16, 38, .35), light)
    for side, y in [('Left', 18.5), ('Right', 55.5)]:
        part(side + 'Bearing', (4, y, 110.55), (4, 3, 10.9), enamel)
        part(side + 'Cap', (4, y, 116), (4.6, 4.6, 2.95), mint, 'cylinder', across)
        part(side + 'Bolt', (4, y, 118.25), (1.1, 1.1, .3), brass, 'cylinder')
    for edge, rim, roller in [('Near', -3, 2), ('Far', 13, 6)]:
        part(edge + 'Rim', (rim, 37, 114.5), (3.8, 3.8, 40), mint, 'cylinder', across)
        part(edge + 'Deck', ((rim + roller) / 2, 37, 115.4),
             (abs(roller - rim), 39.8, .9), mint)
        part(edge + 'Guide', (roller, 37, 114.5), (1.8, 34, 2.8), recess)
        part(edge + 'Roller', (roller, 37, 116), (2.4, 2.4, 34), brass, 'cylinder', across)

    # Front-panel pilot light, intake louvers and a fluted tension dial.
    for y, diameter, color in [(21, 4, bronze), (53, 5.6, enamel)]:
        part('Bezel' + str(y), (-5.3, y, 110.5), (diameter, diameter, .4),
             color, 'cylinder', facing)
    shape('PO_Ready', 'sphere', (-5.35, 21, 110.5), (1.9, 2.85, 2.85), light)
    for i in range(3):
        part('Vent' + str(i), (-5.27, 26 + i * 1.3, 110.5), (.12, .55, 3.3), enamel)
    part('Dial', (-5.93, 53, 110.5), (4.1, 4.1, 1.35), bronze, 'cylinder', facing)
    for angle in range(0, 180, 30):
        part('Flute' + str(angle), (-6, 53, 110.5), (1.1, .56, 4.6), brass,
             rotation=R(roll=angle))
    part('DialFace', (-6.62, 53, 110.5), (3.8, 3.8, .3), brass, 'cylinder', facing)
    part('Pointer', (-6.8, 53, 111.35), (.1, .42, 1.55), enamel)
