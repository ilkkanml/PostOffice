# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Archive geometry in cm. Plan x is right, y runs from back wall to threshold."""
from math import ceil

# Number of letters, width, depth, rear apron, lane side (+left, -right, 2 both), ceiling.
SCHEDULE = (
    (10000, 676, 900, 200, -1, 340),
    (15000, 676, 950, 200, 1, 360),
    (25000, 676, 1100, 300, 1, 350),
    (35000, 912, 1050, 200, 1, 370),
    (45000, 676, 1000, 200, -1, 330),
    (55000, 912, 1100, 200, 1, 330),
    (80000, 1148, 1200, 200, 2, 520),
    (40000, 676, 900, 200, 1, 265),
    (65000, 912, 1150, 200, 1, 345),
    (85000, 912, 1350, 250, 1, 430),
    (95000, 912, 1400, 200, 1, 410),
    (120000, 1148, 1300, 300, 2, 420),
    (145000, 1148, 1400, 250, 2, 470),
    (185000, 1148, 1500, 250, 2, 540),
)
AXES = (91, -366)
START = 2168
BAY_START = START + 78
BAY_END = BAY_START + 5900
DIVIDER = BAY_END + 20
END = DIVIDER + 420
TURN = DIVIDER + 210
WIDTH = 340
MAP = 'ArchiveShiftTill'
START_POSE = (-125, -19, 5, 0)
FIFTH = 5
BAND = 48


def layout():
    """Return an ordered plan in the same frame as the hall. Room 14 has a hall portal."""
    rooms = []
    for n,(count,w,d,back,mode,h) in enumerate(SCHEDULE,1):
        side = 1 if n <= 7 else -1
        if n == 1:
            x = BAY_START
        if n == 8:
            assert x == BAY_END
            x = BAY_END
        if n == 14:
            assert x == BAY_START
            centre, edge = 1420, -624
        else:
            centre = x + side*(w+32)/2
            x += side*(w+32)
            edge = AXES[side < 0] + side*(WIDTH/2+20)
        t = 2 if mode == 2 else 1
        banks = 1 if n <= 3 else 2
        cols = ceil(count/(675*banks*t))
        slots = cols*banks*t
        start = back+(d-back-200-cols*14)/2
        base = min(d-700, max(back,start+cols*7-210))
        assert 0 <= back <= start and base >= back and base+500 <= d-200
        rooms.append(dict(n=n,w=w,d=d,back=back,mode=mode,h=h,count=count,
                          banks=banks,cols=cols,slots=slots,base=base,start=start,
                          centre=centre,edge=edge,side=side,lanes=t))
    return rooms


ROOMS = layout()
assert sum(r['count'] for r in ROOMS) == 1_000_000
assert sum(r['slots'] for r in ROOMS) == 1496


def world(r, x, y, z=0):
    return (r['centre'] + r['side']*(r['w']/2-x), r['edge'] + r['side']*(r['d']-y), z)


def local(r, x, y):
    return (r['w']/2-(x-r['centre'])*r['side'],r['d']-(y-r['edge'])*r['side'])


def mirror(r, lane):
    return lane == 1 or r['mode'] < 0


def xy(r, lane, x, y):
    return (r['w']-x if mirror(r,lane) else x, y)


def piles(r,lane):
    """Return actual counts, not a capacity rounded up to the nearest full column."""
    k = r['cols']*r['banks']
    q, rem = divmod(r['count'],r['slots'])
    out = []
    for i in range(k):
        j,depth = divmod(i,r['banks'])
        out.append([42.5-25*depth,r['start']+7+14*j,q+int(i+lane*k<rem)])
    if r['n']==14 and lane==0:
        # Reserve exactly 48 x 670 letters for the staggered entrance bank.
        for i in range(k-BAND,k):
            assert out[i][2] == 670
    return out


def entry(r):
    """Outside doorway, looking into the archive."""
    return r['centre'],r['edge']-r['side']*(190 if r['n']!=14 else 245),-5,90*r['side']


def waypoint(r,depth=120):
    return r['centre'],r['edge']+r['side']*depth,-6,90*r['side']


def inside(x,y):
    for r in ROOMS:
        a,b=local(r,x,y)
        if 0<a<r['w'] and 0<b<r['d']:
            return r
    return None
