# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a player follow an envelope from the cart to the two outputs?
# Date: 2026-12-28
"""Static sorting line. All dimensions are centimetres in the SortingRoom frame."""


def build(shape, label, R):
    """Build a front-loading separator, illuminated inspection lens and belt."""
    ink, enamel, teal = '#10292B', '#154744', '#256864'
    mint, brass, bronze = '#65AEA0', '#E4AC4C', '#8C5328'
    ivory, amber, red = '#F6E6C9', '#FCD07F', '#B63228'
    lens, ready = '#8ECCDB', '#60EDAF'
    along_x, along_y = R(pitch=90), R(roll=90)
    serial = 0

    def part(tag, pos, size, color, kind='box', rotation=0, solid=False):
        nonlocal serial
        serial += 1
        shape(f'Line{tag}_{serial:03}', kind, pos, size, color, rotation, solid=solid)

    def disc(tag, pos, diameter, depth, color, axis=0):
        part(tag, pos, (diameter, diameter, depth), color, 'cylinder', axis)

    # Recessed plinth, lacquered cabinet and brass trim shared by both units.
    for x, y, width, depth in [(-226, -218, 76, 56), (-302, -220, 60, 52)]:
        front = y + depth/2
        part('Foot', (x, y, 3), (width-4, depth-3, 6), ink)
        part('Sill', (x, y, 7), (width, depth, 2), brass)
        part('Case', (x, y, 36), (width, depth, 56), teal, solid=True)
        part('Trim', (x, y, 64.5), (width+2, depth+2, 1), brass)
        part('Cap', (x, y, 67), (width+4, depth+3, 4), enamel)
        part('Panel', (x, front+.4, 24), (width-10, 1, 25), enamel)
        for z in (19, 24, 29):
            part('Louvre', (x, front+1.4, z), (width*.44, 1.5, 1.75), ink)
        for sign in (-1, 1):
            disc('Rivet', (x+sign*(width/2-9), front+1, 24), 2.6, 1, brass, along_y)

    # A cart stops at y=-136 facing the +Y side of the separator. The slotted
    # shelf meets the bottom of its tray at z=46 without intruding into its path.
    part('Mouth', (-220,-189,53), (52,2,17), ink)
    part('TrayBase', (-220,-180,44), (50,20,3), enamel)
    part('Tray', (-220,-180,45.5), (48,20,1), brass)
    part('TrayBed', (-220,-180,45.8), (44,19,0.6), ink)
    for x in (-244, -196):
        part('Clamp', (x,-180,47), (2,20,5), teal)
        part('ClampEdge', (x,-180,50), (2,20,1), mint)
        part('Journal', (x,-186,56), (5,10,11), enamel)
        disc('JournalCap', (x,-180.5,56), 4, 1.5, brass, along_y)
    disc('FeedRoll', (-220,-186,56), 7, 44, bronze, along_x)
    for x in (-238,-202):
        disc('Grip', (x,-186,56), 7.6, 7, amber, along_x)

    # Raised flywheel and fluted motor cover above the feed throat.
    part('Hood', (-226,-224,83), (74,38,28), teal, solid=True)
    part('HoodRail', (-226,-224,97), (75,39,2), brass)
    part('HoodTop', (-226,-224,99), (72,36,3), enamel)
    for x in (-252,-200):
        part('CapRib', (x,-224,100.7), (2,30,1), mint)
    for x in range(-238,-212,6):
        part('Vent', (x,-224,100.7), (3,14,1), ink)
    for y,d,c in [(-204,23,bronze),(-202,20,brass),(-200,16,ink),(-198,6,brass)]:
        disc('Motor', (-248,y,84), d, 2.2, c, along_y)
    for angle in (0,60,120):
        part('Spoke', (-248,-198.5,84), (15,1.4,1.8), brass, rotation=R(pitch=angle))
    part('NamePlate', (-216,-204,84), (39,2,15), brass)
    part('Badge', (-216,-202.8,84), (37,1,13), ink)
    label('LineSeparatorLabel', 'AYIRICI', (-216,-202,84), 7, ivory, yaw=90)
    for x,c in [(-258,ready),(-251,red)]:
        disc('Switch', (x,-189,54), 5, 2, ink, along_y)
        disc('Dot', (x,-187.5,54), 3.6, 1.5, c, along_y)

    # Stamp outlet across the gap and a glass reading lens on a cast arm.
    part('Bridge', (-267,-217,70), (30,18,2), brass)
    part('BridgeChannel', (-267,-217,71), (30,15,1), ink)
    part('ReaderMat', (-301,-216,70), (45,31,2), brass)
    part('Mat', (-301,-216,71.5), (43,29,1), ink)
    part('Proof', (-301,-216,72.4), (15,12,.6), ivory)
    part('Stamp', (-301,-216,72.9), (13,10,.5), red)
    disc('Seal', (-301,-216,73.3), 6, .4, amber)
    disc('ColumnFoot', (-302,-239,72), 12, 6, bronze)
    disc('Column', (-302,-239,89), 7, 31, brass)
    part('Arm', (-302,-228,102), (9,30,6), teal)
    part('Highlight', (-302,-228,105), (4,26,1), brass)
    for z,d,h,c in [(96,16,8,enamel),(91,20,3,bronze),(88,24,4,brass),(85,23,3,ink),
                    (83,20,1.8,lens)]:
        disc('ReaderLens', (-301,-216,z), d,h,c)
    part('ReadLamp', (-301,-205.5,88), (8,2,2.3), ready)
    part('ReaderTable', (-302,-193,51), (51,2,16), brass)
    part('Name', (-302,-191.7,51), (49,1,14), ink)
    label('LineScannerLabel','KONTROL',(-302,-190.8,51),7,ivory,yaw=90)
    for x in (-321,-283):
        disc('Stud', (x,-191,51),2,1,brass,along_y)

    # The active belt is 110 cm long and has a 40 cm clear width. Marks are
    # flush to the belt so the moving letters can pass above them at z=70.6.
    part('BeltBed', (-127,-218,64.5), (110,42,9), enamel, solid=True)
    part('Rubber', (-127,-218,69.5), (110,40,1), ink)
    for x in (-178,-76):
        disc('EndRoll', (x,-218,65), 10,43,bronze,along_y)
    for x in (-164,-90):
        part('Trestle', (x,-218,31), (8,34,61), teal, solid=True)
        part('Base', (x,-218,2), (19,43,4), enamel)
        part('Boot', (x,-218,6), (9,35,4), brass)
        part('Stripe', (x,-200.7,32), (2,1,46), mint)
    part('TieRod', (-127,-218,16), (74,5,5), bronze)
    for sign in (-1,1):
        y = -218+sign*21.5
        part('Rail', (-127,y,66), (110,3,9), teal)
        part('RailEdge', (-127,y,71), (110,3,1.5), brass)
        for x in range(-177,-71,15):
            disc('Bearing', (x,y+sign*1.5,66), 5,2,bronze,along_y)
    for x in range(-165,-78,20):
        for sign in (-1,1):
            part('Arrow', (x,-218+sign*4,70.025), (1.7,10,.05), mint,
                 rotation=sign*36)
