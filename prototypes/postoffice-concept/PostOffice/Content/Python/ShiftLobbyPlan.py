# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can another million letters fill the arcade without blocking the counters?
"""Floor plan in centimetres. Windows, centre piers, then the flanks of the counters."""
import math
from random import Random

# Each parcel of floor belongs to a single architectural bay. Leave two full
# walkways down the arcade and keep the cross aisles at x=460 and x=1420.
# Shift the end bank as one unit. Its nearest edges clear the open walnut
# door by 8 cm and the pier by 9 cm without altering a single stock ID.
BANKS = ([(x,-476,8,100000) for x in (-20,460,940)]
         + [(1839,-468,8,100000)]
         + [(x,-150,10,120000) for x in (-20,940,1900)]
         + [(-20,205,8,68000),(1180,205,8,86000),(1660,205,8,86000)])
COLS = 14
TOTAL = 1_000_000


def layout():
    """Distribute whole letters. A smooth crest runs through each bank."""
    rng=Random(940967)
    cells=[]
    regions=[]
    for bank,(cx,cy,rows,amount) in enumerate(BANKS):
        first=len(cells)
        entries=[]
        for col in range(COLS):
            x=cx+25*(col-6.5)
            for j in range(rows):
                y=cy+14*(j-(rows-1)/2)
                ridge=math.sin(math.pi*(j+.5)/rows)
                wave=.11*math.sin(col*.89+bank)+.06*math.cos(col*.41-j*.8)
                weight=.66+.36*ridge+wave+rng.uniform(-.075,.075)
                if col in (0,13):
                    weight*=.78
                entries.append((x,y,weight))
        total_weight=sum(e[2] for e in entries)
        scaled=[w*amount/total_weight for _,_,w in entries]
        counts=[int(v) for v in scaled]
        order=sorted(range(len(entries)),key=lambda i:counts[i]-scaled[i])
        for i in order[:amount-sum(counts)]:
            counts[i]+=1
        for (x,y,_),n in zip(entries,counts):
            cells.append((x,y,n))
        regions.append((cx,cy,rows,first))
    assert sum(p[2] for p in cells)==TOTAL
    return tuple(cells),tuple(regions)


CELLS,REGIONS=layout()


def height(i,n):
    return n*(.181+.006*math.sin(i*1.59)+.004*math.cos(i*.43))


def target(piles,eye,look,reach=1.):
    """Pick the aimed exposed top. No reaching through a bank to the other side.
    Horizontal reach lets the last few letters be picked up at floor level.
    """
    x,y,z=eye
    dx,dy,dz=look
    best=None
    score=math.inf
    for cx,cy,rows,first in REGIONS:
        if abs(x-cx)>340*reach or abs(y-cy)>235*reach:
            continue
        start=0 if y<cy else rows-1
        step=1 if y<cy else -1
        for col in range(COLS):
            base=first+col*rows
            for j in range(start,rows if step==1 else -1,step):
                i=base+j
                a,b,n=piles[i]
                if not n:
                    continue
                vx,vy,vz=a-x,b-y,height(i,n)-z
                horizontal=math.hypot(vx,vy)
                if horizontal<165*reach:
                    dist=max(.1,math.hypot(horizontal,vz))
                    alignment=(dx*vx+dy*vy+dz*vz)/dist
                    # Looking straight down the public aisle must keep the control hints.
                    if alignment>.91:
                        cost=dist*(1.08-alignment)
                        if cost<score:
                            best,score=i,cost
                break
    return best
