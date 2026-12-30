"""Blender tooling for the six reusable archive-line models, in centimetres.

The fabrication datum is the aisle corner of the bay, +Y towards the cutter.
The active cart and its parked twin share a separate wheel-contact origin.
Call build(asset) with the Blender kit's asset factory. No scene state is read.
"""

import math

import ShiftEquipment as source


_AX = (90, 0, 0)
_AY = (0, 0, 90)
# Index ranges from ShiftBuild.Group, inclusive. Host collision, status lights,
# transport, power, inventory and the extra parked-cart plate stay in the game.
_EQUIPMENT = (('checker', 1, 23), ('sorter', 24, 56), ('belt', 57, 84),
              ('mill', 85, 121), ('dock', 122, 135))
_SOLIDS = (2, 25, 38, 57, 86, 100)


class _Parts:
    """Collect authored transforms without depending on Unreal or a live scene."""

    def __init__(self):
        self.items = []

    def box(self, p, size, m, rot=(0, 0, 0), solid=False):
        self.items.append((p, size, m, rot, solid))

    def cyl(self, p, d, h, m, rot=(0, 0, 0), solid=False):
        self.items.append((p, (d, h), m, rot, solid))


def _cast(s, parts, start, end, fillets, omit=()):
    # Keep stock positions and footprints. Papers and moving equipment
    # are never baked into the cabinet castings. Small trim needs only one cut.
    for i in range(start, end + 1):
        if i in omit:
            continue
        p, dims, mat, rot, _ = parts[i - 1]
        small = min(dims) < 2.1
        r = fillets.get(i, min(.18 * min(dims), .55))
        steps = 1 if small or r < .4 else 2
        if len(dims) == 3:
            s.box(p, dims, mat, rot, bevel=r, seg=steps)
        else:
            sides = 24 if dims[0] >= 18 else 16
            s.cyl(p, *dims, mat, rot, bevel=r, seg=steps, sides=sides)


def _bolt(s, p, axis, finish='brass', d=1.75):
    s.cyl(p, d, .54, finish, axis, bevel=0, sides=6)


def _checker(s, parts):
    # Brass slide pulls, index cards and a milled lens barrel identify the
    # optical station. Keep the illuminated plate and pickup under the lens.
    _cast(s, parts, 1, 23, {2: 3.2, 4: 1, 14: 1.3, 16: 1.8, 17: 1.8, 19: 1.6},
          omit=(7, 10, 13))
    b, c = s.box, s.cyl
    for z in (23, 43, 63):
        for y in (42, 58):
            c((127.55, y, z+1), 3.6, 3.45, 'brass', _AX, bevel=.3, seg=1, sides=10)
        c((126.35, 50, z+1), 2.5, 19.6, 'brass', _AY, bevel=.45, sides=12)
        b((128.6, 68, z), (1, 13, 6), 'brass', bevel=.3, seg=1)
        b((128, 68, z), (.25, 10, 3.8), 'chalk', bevel=0)
        b((127.8, 69, z), (.2, 5.5, .52), 'ebony', bevel=0)
    for y in (24.8, 75.2):
        b((169, y, 83.7), (55, 1.55, 1.5), 'black', seg=1)
        for x in (145, 193):
            _bolt(s, (x, y, 84.52), (0, 0, 0))
    for z in (117.25, 120.55):
        c((170, 50, z), 32.65, .78, 'iron', bevel=0, sides=24)
    c((170, 50, 124.2), 23, 1.75, 'brass', bevel=.3, seg=1)
    c((170, 50, 112.3), 28.5, 1.4, 'black', bevel=.15, seg=1)
    c((202, 50, 84.2), 18.5, 10.4, 'iron', bevel=.85)
    c((202, 50, 89.4), 18.1, 1.4, 'brass', seg=1)
    for x in (155.4, 176.6):
        b((x, 90, 90.65), (1.8, 41, 2.55), 'brass', seg=1)


def _sorter(s, parts):
    # A large, readable mechanical dial, recessed louvres and the knurled
    # drum distinguish the input end from the guarded cutting head.
    _cast(s, parts, 24, 56, {25: 3.8, 27: 1, 28: 1.15, 38: 4.6, 39: 1.4,
                              40: 2.85, 42: 2, 44: 2, 56: 2.1}, omit=(31, 49))
    b, c = s.box, s.cyl
    # The loose payload and parked plate start at z=46. Extend the tray
    # surface to the datum without adding a step across the transfer path.
    b((106, 150, 45.87), (36.2, 53, .26), 'brass', bevel=.09, seg=1)
    for y in (121, 179):
        b((106, y, 53.35), (31.5, 1.25, .78), 'brass', seg=1)
    for y in (126, 138, 150, 162, 174):
        c((122, y, 58), 8.85, 5.6, 'black', _AY, bevel=.4, seg=1, sides=14)
    for z in (17, 22, 27):
        b((122.83, 150, z+1.17), (2.25, 55.5, 1.35), 'iron', (12, 0, 0), seg=1)
    for y in (118.9, 181.1):
        for z in (39, 66):
            _bolt(s, (122.45, y, z), _AX)
    for i in range(-6, 7):
        a = math.radians(i * 19)
        length = 2.7 if i % 3 == 0 else 1.45
        r = 10.25 - length / 2
        b((125.93, 151 + r * math.sin(a), 99 + r * math.cos(a)),
          (.25, .82 if i % 3 == 0 else .46, length),
          'black' if i < 5 else 'brass', (0, 0, i * 19), bevel=0)
    b((125.53, 149.05, 102.13), (.57, .85, 11), 'black', (0, 0, -32), bevel=.14, seg=1)
    _bolt(s, (123.96, 151, 99), _AX, d=2.4)
    for y in range(120, 177, 7):
        b((144, y, 126.95), (9.5, 2.45, 1.14), 'iron', bevel=.52, seg=1)
    for x in (159, 180, 201):
        c((x, 193, 99), 19.65, 4.5, 'iron', _AX, bevel=.48, seg=1)
    b((180, 197.5, 80.07), (49.5, 24.9, 3.88), 'black', bevel=.78)
    for x in (153.75, 206.25):
        b((x, 201.3, 82), (2.5, 17, 7.45), 'iron', seg=1)


def _belt(s, parts):
    # The conveyor envelope sweeps y=203..397. Rounded runners and roller
    # crowns all stay below z=82.685 throughout that sweep.
    _cast(s, parts, 57, 76, {57: 1.8, 58: 1, 73: 1, 75: 1})
    b, c = s.box, s.cyl
    for i in range(77, 85):
        _, y, _ = parts[i-1][0]
        c((180, y, 78.31), 7.9, 49.5, 'iron', _AX, bevel=0, sides=16)
        for sign in (-1, 1):
            _bolt(s, (180 + sign * 30, y, 80.6), _AX, d=2.55)
    for y in (244, 356):
        b((180, y, 16), (55, 4, 4), 'iron', seg=1)
        for x in (152, 208):
            b((x, y, 61), (8.5, 11, 9), 'teal', bevel=.92, seg=1)
            b((x, y, 56.4), (8, 10.5, 1.5), 'brass', seg=1)
    # A pair of fixed, raised chevrons flanks the flow, away from the paper.
    for y in (261, 329):
        for x in (161, 199):
            for sign in (-1, 1):
                b((x + sign * 2, y, 82.12), (5.5, 1.24, .24),
                  'brass', (0, -sign * 38, 0), bevel=0)


def _mill(s, parts):
    _cast(s, parts, 85, 121, {86: 4.6, 88: 1.2, 100: 4.8, 101: 1.24, 102: 2.85,
                               104: 2, 106: 2, 117: 1.65, 119: 1.65})
    b, c = s.box, s.cyl
    # Guard slots run parallel to the row of eight cutting disks.
    for x in range(151, 212, 8):
        b((x, 406, 119.2), (3, 21, .68), 'black', bevel=.27, seg=1)
    b((180, 406.5, 81.54), (49.6, 33, 1.08), 'black', seg=1)
    b((180, 389.62, 116.92), (83.5, .82, 2.45), 'brass', seg=1)
    for x in (140, 220):
        for y in (393, 419):
            _bolt(s, (x, y, 119.06), (0, 0, 0), d=2.42)
    for z in (22, 29, 36, 43, 50):
        b((129.68, 439, z+1.4), (2.16, 54, 1.8), 'teal', (18, 0, 0), seg=1)
    c((131.5, 455, 100), 33, 4.3, 'iron', _AX, bevel=1.05)
    c((129.18, 455, 100), 27, 1.45, 'brass', _AX, bevel=.65, seg=1)
    c((128.16, 455, 100), 25.1, 1.5, 'black', _AX, bevel=.39, seg=1)
    for offset in range(-9, 10, 3):
        width = 2 * math.sqrt(12 ** 2 - offset ** 2)
        b((127.24, 455, 100 + offset), (1.1, width, 1.18), 'iron', seg=1)
    for x in (158, 202):
        b((x, 491.38, 34), (28, 1.1, 29), 'iron', seg=1)
        b((x, 491.92, 34), (25, .68, 26), 'teal', seg=1)
        for dx in (-8, 8):
            _bolt(s, (x + dx, 493.53, 57), _AY, 'black')


def _dock(s, parts):
    # Contacts lie below the chassis, and the wheel paths stay clear of
    # upright obstacles. Leave the approach open all the way to the aisle.
    _cast(s, parts, 122, 135, {})
    b, c = s.box, s.cyl
    for sign in (-1, 1):
        b((60 + sign * 31.8, 270, .306), (3, 54, .1), 'iron', bevel=0)
        for offset in (-32, 32):
            c((60 + sign * 32, 270 + offset, .31), 3.75, .1,
              'brass', bevel=0, sides=8)
        for x in (39, 81):
            b((x, 270 + sign * 21, .309), (14, 6, .1), 'iron', bevel=0)
        b((27.5, 400 + sign * 26, .2), (2.8, 14, .13), 'goldtile', bevel=0)
        for mid in (150, 400):
            for x in range(39, 90, 10):
                b((x, mid + sign * 29, .21), (6, 1.6, .12),
                  'goldtile', (0, sign * 28, 0), bevel=0)


def _robot(s, parts):
    # The tray clears the 22 x 11 cargo proxy. Wheel hubs stay inside the
    # existing 49.6 cm track width, including the inset hex stub.
    _cast(s, parts, 1, 21, {1: 2, 2: 3, 3: .84, 4: 1.45, 6: 1.45,
                             9: 1.45, 11: 1.45, 14: 1.65, 16: .76, 17: .76,
                             18: .76, 19: .84, 20: .41}, omit=(5, 7, 10, 12))
    b, c = s.box, s.cyl
    for sign in (-1, 1):
        for x in (-14, 14):
            for y, diameter, width, finish in ((23.75, 12.8, 1.25, 'iron'),
                                                (24.32, 9, .52, 'brass')):
                c((x, sign * y, 9), diameter, width, finish, _AY,
                  bevel=.18, seg=1, sides=16)
            _bolt(s, (x, sign * 24.53, 9), _AY, 'black', 4.6)
        # Plated side hatches and stamped radiator slots underneath the tray.
        b((0, sign * 18.6, 24), (34, .7, 10), 'iron', bevel=.3, seg=1)
        for x in range(-12, 13, 4):
            b((x, sign * 19.04, 24), (1.7, .39, 6.3), 'black', (14, 0, 0),
              bevel=.18, seg=1)
        b((10, sign * 13, 37), (3.8, 4.8, 11), 'brass', (30, 0, 0), seg=1)
        for x in (-17, 17):
            _bolt(s, (x, sign * 20, 47.14), _AY)
        for x in (-14, 14):
            b((x, sign * 13, 46.035), (12, 1.25, .105), 'iron', bevel=0)
    # The original cool front slit and jade rear lens remain independent.
    for y in (-16, 16):
        c((22.55, y, 24), 5, 2.1, 'brass', _AX, bevel=.34, seg=1, sides=12)
        _bolt(s, (23.71, y, 24), _AX, 'iron', 2.8)
    for y in (-6, 0, 6):
        b((-23.85, y, 25), (.55, .88, 4.28), 'black', seg=1)


def build(asset):
    """Create six independent visual assets. Example: build(kit.asset)."""
    line, cart = _Parts(), _Parts()
    source.build(line)
    source.robot(cart)
    solids = tuple(i for i, part in enumerate(line.items, 1) if part[4])
    if len(line.items) != 135 or solids != _SOLIDS or len(cart.items) != 21:
        raise ValueError('Line tags have changed. Reconcile the visual and collision parts.')
    makers = (_checker, _sorter, _belt, _mill, _dock)
    for (name, _, _), make in zip(_EQUIPMENT, makers):
        make(asset(name), line.items)
    _robot(asset('robot'), cart.items)
