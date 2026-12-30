# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the C study read as loose paper inside a packed 25 x 14 cm bay?
"""Real-time counterpart of the Blender study. No Blender dependency in the game."""
from math import cos, radians, sin
from random import Random

import PaperLayers

ROOT = '/Game/Night/LooseMailC/Archive'
TIERS = PaperLayers.TIERS
# +X,-Y is reserved for the stamp, including during a mirrored placement.
CORNERS = ((-1, 1, 1.34), (-1, -1, .92), (1, 1, 1.12), (-1, 1, .64))


def loose_corner(variant):
    """Re-use print UVs so all three original designs follow the raised lip."""
    return PaperLayers.loose_corner(variant, CORNERS)


def _packets(tier, variant):
    """One continuous fan per packet. Both detail levels share its silhouette."""
    rng = Random(14581 + 373*variant + tier*1049)
    height = TIERS[tier][2]
    # Render a few broad groups with steeper folds near the top. Fine leaves
    # are resolved by the material, except for scattered projecting singles.
    units = (750, 248, 62, 1)[tier]
    i = 0
    phase = rng.uniform(0., 6.28)
    pieces = []
    while i < units:
        span = min(units-i, rng.randint(*rng.choice(((4,11),(13,26),(30,47),(50,68)))))
        bx, by = rng.uniform(-.86,.86), rng.uniform(-.39,.39)
        turn, fan = rng.uniform(-3.35,3.35), rng.uniform(-5.6,5.6)
        drift = rng.uniform(-1.1,1.1)
        ink = rng.uniform(.12,.89)
        steps = max(1, round(span / 8.5))
        left = span
        for k in range(steps):
            avg = left / (steps-k)
            size = left if k+1 == steps else min(left-(steps-k-1),
                                                  max(2, round(avg*rng.uniform(.34,1.61))))
            left -= size
            t = (i + size*.5)/units
            r = max(0., (t-.22)/.78)
            free = .42+.58*r*r*(3.-2.*r)
            q = (k+.5)/steps-.5
            x = free*(bx + drift*q + .33*sin(17.25*t+phase))
            y = free*(by - .22*q + .12*sin(30.75*t+phase))
            angle = free*(turn+fan*q)
            # Avoid parallel sides along the entire depth of a bundle.
            x += rng.uniform(-.31,.31)
            y += rng.uniform(-.24,.24)
            angle += rng.uniform(-1.7,1.7)
            if tier == 3:
                x = y = angle = 0.
            single = size > 2 and (rng.random()<.42 or i+size == units)
            pieces.append((size-int(single), x, y, angle, (ink+rng.uniform(-.13,.13))%1., False))
            if single:
                pieces.append((1, x+rng.choice((-1.,1.)), y+rng.uniform(-.69,.69),
                               angle+rng.uniform(-3.9,3.9), rng.random(), True))
            i += size
    assert sum(p[0] for p in pieces) == units
    return pieces, units, height, phase


def _simplify(rows, tier):
    """Retain the strongest silhouette breaks and both end packets at distance."""
    limit = (56, 22, 7, 1)[tier]

    def distance(i):
        # Largest squared change in the four corners at stationery scale.
        a, b = rows[i:i+2]
        r, s = radians(a[3]), radians(b[3])
        dc, ds = cos(r)-cos(s), sin(r)-sin(s)
        dx, dy = a[1]-b[1], a[2]-b[2]
        return max((dx+x*dc-y*ds)**2+(dy+x*ds+y*dc)**2
                   for x in (-11.,11.) for y in (-5.6,5.6))

    while len(rows) > limit:
        i = min(range(1, len(rows)-2), key=distance)
        a, b = rows[i:i+2]
        count = a[0]+b[0]
        values = [(a[0]*a[k]+b[0]*b[k])/count for k in range(1,5)]
        rows[i:i+2] = [[count, *values, False]]
    return rows


def geometry(tier, variant, distant=False):
    """Build convex folded strips, keeping the same top/bottom and contact planes."""
    pieces, units, height, phase = _packets(tier, variant)
    # The coarse mesh absorbs thin slivers into the preceding broad strip.
    if distant:
        merged = []
        for count, x, y, angle, seed, single in pieces:
            if single:
                merged[-1][0] += count
            else:
                merged.append([count, x, y, angle, seed, False])
        pieces = _simplify(merged, tier)
        assert sum(packet[0] for packet in pieces) == units
    fine = not distant and tier != 3
    bent = ((-1,-1),(0,-1),(1,-1),(1,1),(0,1),(-1,1))
    flat = ((-1,-1),(1,-1),(1,1),(-1,1))
    mesh = PaperLayers.Surface()
    base = 0

    def interface(t, x, y):
        # Shared tilted planes instead of a separate physics body per letter.
        fade = min(1., t*9, (1-t)*9) * min(1.,height/45)
        return t + fade*(.038*x*sin(25*t+phase)+.051*y*sin(38*t+phase*.7))/height

    for index,(count, cx, cy, angle, seed, single) in enumerate(pieces):
        start, end = base/units, (base+count)/units
        base += count
        # A rotated 21.92 x 11.06 cm single also needs room for its outer corner.
        angle = max(-3.95, min(3.95, angle))
        c, s = cos(radians(angle)), sin(radians(angle))
        hw = 10.98 if single else 10.49 + .42*seed
        hd = 5.53 if single else 5.18 + .32*seed
        # Account for the complete +/-3 degree yaw interval in both banks.
        # Keep rectangular corners by limiting the offset of the whole packet.
        mx = min(1.27, 12.14 - hw*c - hd*abs(s))
        my = min(.87, 6.31 - hd*c - hw*abs(s))
        cx = max(-mx,min(mx,cx))
        cy = max(-my,min(my,cy))
        low, high = [], []
        for sx, sy in (bent if fine and not single else flat):
            x, y = hw*sx, hd*sy
            px = cx + x*c-y*s
            py = cy + x*s+y*c
            lo = interface(start, px, py)
            hi = interface(end, px, py)
            bow = .052*(1-abs(sx))/height
            if index and not pieces[index-1][-1]:
                lo -= min(bow,lo*.35)
            if end < 1 and not pieces[index+1][-1]:
                hi -= min(bow,hi*.35)
            assert 0 <= lo < hi <= 1 and abs(px)<12.15 and abs(py)<6.32
            # A fine seam overlap closes the ends of the curved face.
            low.append((px*100/22, py*100/11.2, (max(0.,lo-.037/height)-.5)*100))
            high.append((px*100/22, py*100/11.2, (hi-.5)*100))
        mesh.packet(low, high, seed, count)
    return mesh
