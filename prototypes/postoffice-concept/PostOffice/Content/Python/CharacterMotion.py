# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player feel the weight of parcels without disturbing the sightline?
"""All world distances and speed settings use Unreal centimetres."""
import math
import json
from pathlib import Path

PROFILE=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))


def speed(fast,bonus):
    """Apply the same acquired skill once to each of the two walking speeds."""
    return PROFILE['fast' if fast else 'walk']*(1.+bonus*.01)


def offset(gait,anchor):
    """Share a camera-space offset between the load, its contents and both hands."""
    return tuple(a+b for a,b in zip(anchor,gait.sway)) if gait else anchor


class Gait:
    def __init__(self):
        self.last=None
        self.phase=self.distance=self.weight=0.
        self.sway=(0.,0.,0.)
        self.contact=False

    def update(self,dt,xy,pace,free):
        """Advance on horizontal ground travel. Never turn camera cuts into steps."""
        moved=math.dist(xy,self.last) if self.last is not None else 0.
        self.last=xy if free else None
        self.contact=False
        if not free or moved>max(40.,650.*dt):
            self.phase=self.distance=self.weight=0.
            self.sway=(0.,0.,0.)
            return
        real=moved>.02 and pace>6.
        fraction=max(0.,min(1.,(pace-PROFILE['walk'])/(PROFILE['fast']-PROFILE['walk'])))
        stride=PROFILE['step']+(PROFILE['fastStep']-PROFILE['step'])*fraction
        if real:
            self.distance+=moved
            next_phase=self.phase+math.pi*moved/stride
            self.contact=int(next_phase/math.pi)>int(self.phase/math.pi)
            self.phase=next_phase%math.tau
        target=min(1.,pace/PROFILE['walk'])*(1.+.24*fraction) if real else 0.
        self.weight+=(target-self.weight)*(1.-math.exp(-dt/PROFILE['fadeIn' if real else 'fadeOut']))
        if not real and self.weight<.001:
            self.weight=0.
        x,y,z=PROFILE['sway']
        p,w=self.phase,self.weight
        self.sway=(w*x*math.sin(2*p+.4),w*y*math.sin(p),-w*z*math.cos(2*p))

