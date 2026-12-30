# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can hands rest at the seams without following where the player looks?
"""Presentation transforms only. The existing movement and item poses are authoritative."""
import math

ROOT='/Game/Night/Clerk/HandsB/'
HANDS=tuple(p+s for p in ('relaxed','letter','support') for s in 'LR')


def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def idle(side,phase,weight,forward,clock):
    """Swing from the elbow behind the opposite stride. Input units are centimetres."""
    amount=min(1.24,weight)
    swing=-side*math.cos(phase)*amount*forward
    breath=math.sin(clock*1.56+.32*side)
    pitch=9.2+13.*swing+.45*breath+side*1.3
    x=-6.5+side*1.5+.25*breath+11.8*swing
    y=side*(26.4+.55*amount+.35*breath)
    z=-83.-min(1.,amount)*(3.15+1.1*math.cos(2.*phase))+1.6*swing*swing+.43*side
    curl=.22+.08*side+.035*breath+.19*amount*(.5+.5*math.cos(phase))
    return (x,y,z),pitch,side*1.5,side*4.,curl


def opening(phase,t,side):
    """Relax the first thumb a few frames earlier. Stamp drag never drives the pose."""
    delay=.035 if side<0 else 0.
    if phase=='carry':
        return 1.-smooth((t-.49-delay)/.42)
    if phase=='place':
        return smooth((t+.02-delay)/.45)
    if phase=='lift':
        return 1.-smooth((t-.56-delay)/.4)
    if phase=='dispatch':
        return smooth((t+.04-delay)/.26)
    return 0.

