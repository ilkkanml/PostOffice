# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is every lobby stack reachable from an aisle down to its final letter?
"""Offline coverage for the actual hit selection and stock layout."""
import math
import ShiftLobbyPlan as plan
from StampStock import Stock, ORDINARY
from EnvelopeMix import Mix


def check():
    mix=Mix(5702)
    stamps=Stock(seed=5702)
    marks=stamps.positions
    faces=set()
    prints=set()
    assert len(marks)==412 and all(pos[0]>0 for pos in marks.values())
    assert sum(p[2] for p in plan.CELLS)==1_000_000
    piles=[list(p) for p in plan.CELLS]
    angle=math.radians(5.)
    assert plan.target(piles,(-125,-19,165),(math.cos(angle),0,math.sin(angle))) is None
    seen=set()
    assert len(piles)==1204 and len({(x,y) for x,y,_ in piles})==1204
    # The outermost loose papers stay inside their 25 x 14 cm bays, in both LODs.
    # Check the complete door-side block against pier, sill, leaf and handle.
    for x,y,_ in piles[336:448]:
        assert x+12.5<=2022-8 and y-7>=-533+9, (x,y)
        assert y+7<=-366-46, (x,y)
    for cx,cy,rows,first in plan.REGIONS:
        # A character can stay outside the whole footprint while reaching inward.
        for j in range(rows):
            # The double-sided banks between piers have a walkway on both sides.
            side=1 if cy<0 and (cy!=-150 or j%2==0) else -1
            depth=j//2 if cy==-150 else j
            y=cy+side*(rows*7+50)
            for col in range(plan.COLS):
                i=first+col*rows+(rows-1-depth if side>0 else depth)
                x,b,count=piles[i]
                key=(0,1,i,count)
                faces.add(mix.face(*key))
                prints.add(stamps.peek(*key))
                eye=(x,y,161)
                for n in (count,1):
                    piles[i][2]=n
                    delta=(0,b-y,plan.height(i,n)-eye[2])
                    look=tuple(v/math.hypot(*delta) for v in delta)
                    assert plan.target(piles,eye,look)==i,(i,eye,n)
                piles[i][2]=0
                seen.add(i)
    assert len(seen)==len(piles) and not sum(p[2] for p in piles)
    assert faces==set(range(3)) and prints==set(range(ORDINARY))
    assert marks==stamps.positions
    assert plan.target(piles,(460,-320,161),(0,-1,0)) is None
    print('LOBBY: %d full and final tops reachable, 3 covers, 4 ordinary prints, 412 archive marks intact'%len(seen))


if __name__=='__main__':
    check()
