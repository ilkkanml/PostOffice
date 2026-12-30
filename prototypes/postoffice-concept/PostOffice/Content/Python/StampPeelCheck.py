# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the archive reproduce the original paper curl and manual travel?
# Date: 2026-12-29
"""Check the archive against the original desk's input and geometry, without Unreal."""
import math
from Hand import Hand
from StampPeel import PIECES, curl, travel


def check():
    """Verify a press, release, pause and re-grip against the original Hand."""
    assert len(PIECES) == 31
    assert len({p[0] for p in PIECES}) == len(PIECES)
    rows = [p for p in PIECES if p[0].endswith('border')]
    assert len(rows) == 12
    assert all(abs(x)+sx/2 < 9 and abs(y)+sy/2 < 15.5 and z > .135
               for _,x,y,z,sx,sy,_ in PIECES)
    assert curl(6.75,.196,0.) == (6.75,.196,0.)
    assert curl(1.8,.196,.5) == (1.8,.196,0.)
    x,z,tilt = curl(6.75,.196,.5)
    assert 3.9 < x < 4.5 and z > 1.9 and math.isclose(tilt,math.degrees(2.4))
    assert all(curl(p[1],p[3],1.)[2] > 0 for p in rows)
    hand=Hand()
    assert hand.step(True,True,True,False,0.)=='lift'
    total=0.
    for down,dx,dy in [(False,0,0),(True,0,0),(True,3,4),(False,32,0),
                       (True,0,0),(True,0,17),(True,1.5,0)]:
        event=hand.step(False,False,down,False,math.hypot(dx,dy)/23.)
        if down:
            total=min(1.,total+travel(dx,dy))
        assert math.isclose(total,1. if event=='stamp' else hand.progress)
    assert hand.empty and total==1.
    print('StampPeel OK: original travel, paused drag, 12 rows, 31 parts, curl and release')


if __name__=='__main__':
    check()
