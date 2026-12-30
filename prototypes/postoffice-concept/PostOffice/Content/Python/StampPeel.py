# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one hand rig reproduce the original peel at every archive stack?
# Date: 2026-12-29
"""Desk stamp coordinates and motion, independent of the archive stock simulation."""
import math


def _pieces():
    # BakeRoom.tabletop measurements. The archive paper face is at .1 instead of .5.
    for i in range(12):
        x=6.75-.45*i
        key='peel%02d_'%i
        yield key+'border',x,10.6,.196,.456,5.15 if i%2==0 else 4.81,'FFFAE4'
        if i in (0,11):
            continue
        yield key+'field',x,10.6,.282,.458,4.34,'B63228'
        if i<=6:
            width=(.85,1.52,1.86,1.86,1.52,.85)[i-1]
            yield key+'sun',x,10.8,.37,.459,width,'FBC34F'
        if i in (8,9):
            yield key+'line',x,10.6,.37,.452,3.12 if i==8 else 1.8,'FFF0C9'
    yield 'peel00_lip',6.9,10.6,.38,.3,4.8,'FCD97B'


PIECES=tuple(_pieces())


def travel(dx,dy):
    """Match the original mouse distance. Holding a button adds no travel."""
    return math.hypot(dx,dy)/23.


def curl(x,z,progress):
    """Return the offset and pitch of a strip around the receding glue line."""
    bend=7.-5.65*progress
    d=max(0.,x-bend)
    if not d:
        return x,z,0.
    arc=min(2.4,d/.82)
    tail=d-arc*.82
    return (bend+.82*math.sin(arc)+tail*math.cos(arc),
            z+.82*(1.-math.cos(arc))+tail*math.sin(arc),math.degrees(arc))
