"""Low-relief arcade stonework and joinery for the night post office.

All modules are centred in a 100 cm cube. Coordinates follow Hall's primitive
axes, including the local Z of a cylinder. The oak preview slot is deliberately
shared. The map supplies the original material of each fitting.
"""

PREVIEW = 'oak'


def _chamfer(radius, cut):
    a = radius - cut
    return [(-a, -radius), (a, -radius), (radius, -a), (radius, a),
            (a, radius), (-a, radius), (-radius, a), (-radius, -a)]


def _sweep(asset, key, section, axis):
    asset(key).profile(section, axis, -50, 50, PREVIEW, bevel=0)


def _post():
    # A pair of stopped-looking reeds on all four faces lets the same stile
    # serve both glazing orientations. A narrow fillet catches the side light.
    edge = [(-45, -50), (-30, -50), (-25, -44), (-18, -44),
            (-13, -50), (13, -50), (18, -44), (25, -44), (30, -50), (45, -50)]
    loop = []
    for _ in range(4):
        loop.extend(edge)
        edge = [(-y, x) for x, y in edge]
    return loop


def _panel(s, axis):
    # The panel is finished on both faces. Place the raised centre inside
    # a darker setback so thin leaves still read from the end of a corridor.
    def plank(u, v, w, h, depth):
        p = (0, u, v) if axis == 0 else (u, 0, v)
        size = (depth, w, h) if axis == 0 else (w, depth, h)
        s.box(p, size, PREVIEW, bevel=0)

    plank(0, 0, 84, 84, 78)
    for sign in (-1, 1):
        plank(45*sign, 0, 10, 100, 100)
        plank(0, 45*sign, 80, 10, 100)
    # An inset panel with clipped shoulders and a small crown above and below.
    s.profile([(-26, -36), (26, -36), (28, -32), (35, -29),
               (35, 29), (28, 32), (26, 36), (-26, 36),
               (-28, 32), (-35, 29), (-35, -29), (-28, -32)],
              axis, -49, 49, PREVIEW, bevel=0)


def build(asset):
    """Emit the normalized ornament library with one material slot per shape."""
    # A long axis through each joint keeps neighbouring arch stones in contact.
    _sweep(asset, 'voussoir', _chamfer(50, 7), 0)
    cap = asset('capital')
    cap.profile(_chamfer(46, 5), 2, -50, 50, PREVIEW)
    for z in (-31, 31):
        cap.profile(_chamfer(50, 4), 2, z-11, z+11, PREVIEW)

    # The diamond string-course below the arcade windows is viewed from -Y.
    rose = asset('rosette')
    rose.profile(_chamfer(50, 12), 1, -24, 50, PREVIEW)
    rose.profile([(0, -42), (42, 0), (0, 42), (-42, 0)], 1, -39, -20, PREVIEW)
    rose.profile(_chamfer(17, 5), 1, -50, -34, PREVIEW)

    _sweep(asset, 'post', _post(), 2)
    rail = [(-43, -50), (43, -50), (50, -42), (50, -31), (42, -23),
            (42, -8), (47, 2), (50, 9), (50, 22), (45, 29), (45, 37),
            (50, 40), (50, 50), (-50, 50), (-50, 40), (-45, 37), (-45, 29),
            (-50, 22), (-50, 9), (-47, 2), (-42, -8), (-42, -23),
            (-50, -31), (-50, -42)]
    _sweep(asset, 'railx', rail, 0)
    _sweep(asset, 'raily', rail, 1)
    _panel(asset('panelx'), 0)
    _panel(asset('panely'), 1)
    asset('rod').cyl((0, 0, 0), 100, 100, PREVIEW, bevel=0, sides=12)

    # Turned brass couplings on the service pipe, lamp collars and sconces.
    ring = asset('collar')
    ring.cyl((0, 0, 0), 83, 100, PREVIEW, bevel=0, sides=16)
    for z in (-26, 26):
        ring.cyl((0, 0, z), 100, 24, PREVIEW, bevel=0, sides=16)

    # Cast outer shell. The existing tubes and circuits stay independent.
    _sweep(asset, 'housing', [
        (-50, -50), (50, -50), (50, -30), (46, -26), (46, -10),
        (38, 35), (33, 50), (-33, 50), (-38, 35), (-46, -10),
        (-46, -26), (-50, -30)], 0)

    # Exposed rolled web at the end of the archive route.
    _sweep(asset, 'girder', [
        (-50, -50), (50, -50), (50, -37), (13, -34), (9, -27), (9, 27),
        (13, 34), (50, 37), (50, 50), (-50, 50), (-50, 37), (-13, 34),
        (-9, 27), (-9, -27), (-13, -34), (-50, -37)], 0)

    # Room 14's raised bead faces local +Y. Existing iron straps and latch
    # operate outside the slats, so no part can project beyond the old box.
    _sweep(asset, 'shutter', [
        (-50, -50), (50, -50), (50, 39), (46, 50), (38, 50), (35, 42),
        (31, 42), (29, 48), (26, 50), (-26, 50), (-29, 48), (-31, 42),
        (-35, 42), (-38, 50), (-46, 50), (-50, 39)], 2)
    # Room 11's static fixings. The separate, animated lead is never captured.
    _sweep(asset, 'clip', [
        (-50, -26), (-32, -44), (34, -44), (37, -50), (50, -50),
        (50, 50), (37, 50), (34, 44), (-32, 44), (-50, 26)], 1)
