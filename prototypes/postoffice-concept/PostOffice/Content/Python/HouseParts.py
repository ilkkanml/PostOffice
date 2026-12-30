# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one ornament library dress the arcade without moving a room boundary?
"""Assign profiles only while authoring fixed architecture, before the event overlays.

The input is Hall.shape's local centimetre specification. No actor names, lookup
tables of generated indices or loaded-world scans. A None result retains the
ordinary shape. Each replacement keeps its source transform and material slot.
"""

_WOOD = ('oak', 'walnut', 'ebony')
_MASONRY = ('stone', 'darkstone')
_TRIM = _WOOD + _MASONRY + ('iron', 'chalk')


def _box(scope, p, size, m, rot):
    x, y, z = size
    # Blunt the edges of individual stones without opening a gap between arches.
    if m in _MASONRY and x >= 12 and 18 <= y <= 68 and 7 <= z <= 42:
        if ((scope == 'hall' and y in (31, 54, 55, 62, 68) and p[2] > 365)
                or (scope == 'corridor' and y == 18 and z == 12)
                or (scope == 10 and y == 49 and z == 32)
                or (scope == 13 and y == 20 and z in (13, 18))):
            return 'voussoir'

    if scope == 'hall':
        if m == 'stone' and size == (13, 4, 13) and rot[0] == 45:
            return 'rosette'
        if m in _MASONRY and x == y and 76 <= x <= 98 and z <= 24:
            return 'capital'
        # Brass fanlight bars in NightCounter's rotated frame. The wicket
        # and each of its cut-outs are still individual, full-length pieces.
        if m == 'brass' and x <= 1.6 and y <= 1.35 and z >= 38:
            return 'rod'
    if scope == 'corridor' and m == 'darkstone' and size == (23, 45, 28):
        return 'capital'

    # The rear wall of 14 retains the existing bolt, latch and moving catch.
    if scope == 14 and m in ('oak', 'walnut') and size == (15.3, 6, 294):
        return 'shutter'
    if scope == 11 and m == 'iron' and size == (7, 3, 8):
        return 'clip'
    if scope in (12, 13, 14) and m == 'iron' and (y, z) in ((16, 10), (9, 7)):
        return 'girder'
    if scope in (4, 6, 10, 14) and m in _MASONRY + ('iron', 'chalk'):
        if 70 <= x <= 81 and 42 <= y <= 74 and 18 <= z <= 38:
            return 'capital'

    # Leave tubes, glass and circuit identities intact. Dress the metal hood.
    if m == 'iron' and size in ((152, 27, 10), (142, 23, 7)):
        return 'housing'

    # Rails on glazing, cubbies, door jambs, cornices and wainscots. Small
    # wires, lettering, strips of light, wall finishes and floors stay flat.
    if m in _WOOD + _MASONRY and 3 <= min(x, y) and max(x, y) <= 45 and z >= 90:
        return 'post'
    if m in _TRIM and 2.5 <= z <= 23 and min(x, y) >= 2.5 and max(x, y) >= 54:
        return 'railx' if x >= y else 'raily'

    # Raised panels have two good faces. This covers both sides of the
    # cabinet in 09 and the +/-Y and +/-X leaves in the arcade.
    if scope != 10 and m in ('walnut', 'oak') and 30 <= z <= 186 and 40 <= max(x, y) <= 175:
        if min(x, y) <= 21:
            return 'panelx' if x < y else 'panely'
    if scope == 12 and m == 'brass' and size == (252, 4, 134):
        return 'panely'
    return None


def select(scope, kind, p, size, m, rot, solid):
    """Choose a normalized single-slot module for a static, non-solid fitting."""
    if solid or p[2] <= 1 or min(size) < .5:
        return None
    if scope not in ('hall', 'corridor') and scope not in range(1, 15):
        return None
    if kind == 0:
        return _box(scope, p, tuple(size), m, rot)
    if kind == 1 and m in ('brass', 'iron'):
        diameter, _, height = size
        if diameter >= 8 and height <= 12:
            return 'collar'
    return None
