# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one gesture mount only the matching prints on the physical wall?
"""Shared centimetre survey for the editor, the player ray and offline tests."""
import math
from ShiftLayout import AXES, WIDTH, DIVIDER, START
from StampStock import ORDINARY,PER_PAGE

LEVEL='/Game/Night/ProvinceGallery/Exhibit'
ROOT='/Game/Night/ProvinceGallery/'
GROUPS=(7,7,6,6,7,7)
SEATS=((17,4),(0,4),(-17,4),(8.5,-11.5),(-8.5,-11.5))


def _survey():
    # Entrance pier beside the public doors. Rail top is 140.7 in both corridors.
    yield 6,(-259.,-52.,168.,0)
    codes=iter(n for n in range(1,82) if n!=6)
    for axis,side in zip(AXES,(1,-1)):
        # The 14 SALON sign is now on its own pier. Centre each row between sills.
        widths=GROUPS if side==1 else (6,7,7,6,7,7)
        for section,count in enumerate(widths):
            centre=2290+450+section*900
            for i in range(count):
                yield next(codes),(centre+(i-(count-1)/2)*82,axis-side*(WIDTH/2-.6),168.,90*side)

FRAMES=dict(_survey())

def normal(yaw):
    return {90:(0,1),-90:(0,-1),0:(1,0)}[yaw]

def local(code,depth,offset=0,height=0):
    x,y,z,yaw=FRAMES[code]
    nx,ny=normal(yaw)
    return x+depth*nx-offset*ny,y+depth*ny+offset*nx,z+height

def series(code):
    first=ORDINARY+(code-1)*PER_PAGE
    return range(first,first+PER_PAGE)

def province(stamp):
    return 1+(stamp-ORDINARY)//PER_PAGE

def area(code):
    return 'Giriş' if code==6 else '1. koridor' if code<=41 else '2. koridor'

def locked(c):
    import PrintLedger
    return not PrintLedger.auto(c) and not PrintLedger.complete(c)

def aim(eye,look):
    """Intersect the frame front, rejecting a ray from the other corridor."""
    ex,ey,ez=eye
    if ex<START:
        candidates=(6,)
    elif ex>DIVIDER:
        return None
    else:
        candidates=range(1,42) if ey>sum(AXES)/2 else range(42,82)
    for code in candidates:
        x,y,z,yaw=FRAMES[code]
        if abs(ex-x)>198 or abs(ey-y)>198:
            continue
        nx,ny=normal(yaw)
        front=(ex-x)*nx+(ey-y)*ny
        facing=-look[0]*nx-look[1]*ny
        if facing<.28 or front<=0:
            continue
        distance=front/facing
        if distance>198 or abs(ez+look[2]*distance-z)>25:
            continue
        if abs((ex+look[0]*distance-x)*ny-(ey+look[1]*distance-y)*nx)<=34:
            return code
    return None
