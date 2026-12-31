# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the tray meet a real stack or heater without changing the route?
"""Short-lived per-view choreography. No references from the campaign save."""
import math

from FloorPlan import defaults, point
from CampaignRobots import pickup_lane

DURATION=.85  # Existing idle window after a complete exchange.
APPROACH=85.  # Distance over which the carrier presents its rear tray.


def visible(c,n,lane):
    """Headless trials and off-room simulations never need a motion track."""
    return (getattr(c.g,'active',None)==n and getattr(c.g,'furnished',False)
            and getattr(lane,'visible',False) and not getattr(lane,'staged',False))


def slot(n,lane,index):
    """One active line pair can own at most four mail rigs."""
    return 258+(lane.side*2+index if n else index)*9


def _station(c,k,lane,a,inbound,contact):
    if inbound:
        lane=pickup_lane(c,k,lane,a)
        i=a['index']
        if not hasattr(lane,'stock') or not hasattr(lane,'locate'):
            return None
        # Match Run.restock's jittered paper centre. Read the just-exposed
        # surface, including the loose top sheet when the pile is nonempty.
        x,y=lane.locate(i)
        h=lane.height(i)+.15 if lane.data.piles[i][2] else 0.
        p=lane.position(x+.25,y-.16,h)
        face=lane.stock[i][0][1].get_actor_rotation().yaw+90. if contact else 0.
        return p,face
    frames=getattr(c.floor,'_frames',{})
    if k not in frames:
        return None
    frame=frames[k]
    unit=(getattr(c.floor,'data',{}).get(k) or defaults(k))['units']['heater']
    return frame.world(*point(unit,-36.,0.),83.2),frame.angle(unit[2])


def _back_to(xy,station):
    return math.degrees(math.atan2(xy[1]-station[1],xy[0]-station[0]))


class Motion:
    """One cart owns this view until its pooled slot changes hands."""
    def __init__(self,key,cart):
        self.key=key
        self.cart=cart
        self.event=None
        self.yaw=None
        self.time=None

    def exchange(self,c,lane,clock,change):
        """Consume a committed count change, never an intent to transfer."""
        inbound=change>0
        target=_station(c,self.key,lane,self.cart,inbound,True)
        if target is None:
            return
        count=len(self.cart['load'])
        base=count-max(change,0)
        amount=abs(change)
        start=clock
        if not inbound and self.event:
            old,prior,qty,_,_,was_pick=self.event
            if not was_pick and clock-old<DURATION and prior==count+amount:
                # A fast separator can release one hopper slot every few
                # frames. Never reset the animation clock for each letter.
                amount+=qty
                start=old
        self.event=start,base,amount,*target,inbound

    def draw(self,c,lane,rig,clock,index=0):
        """Transfer a visual batch once, then ease back into route heading."""
        a=self.cart
        xy=a['xy']
        step=0. if self.time is None else clock-self.time
        self.time=clock
        if self.event:
            start,base,amount,station,face,inbound=self.event
            progress=(clock-start)/DURATION
            if 0.<=progress<1. and hasattr(rig,'transfer'):
                self.yaw=_back_to(xy,station)
                rig.transfer(xy,self.yaw,base,amount,station,face,progress,inbound)
                return
            self.event=None
        heading=a['yaw']
        if 'path' in a and a['mode'] in ('pick','drop'):
            path=a.get('path')
            stop=path[-1] if path else xy
            d=math.dist(xy,stop)
            if d<APPROACH:
                target=_station(c,self.key,lane,a,a['mode']=='pick',False)
                if target:
                    t=1.-d/APPROACH
                    heading+=math.remainder(_back_to(stop,target[0])-heading,360.)*t*t*(3.-2.*t)
        if self.yaw is not None and self.yaw!=heading:
            limit=max(0.,step)*540.
            delta=math.remainder(heading-self.yaw,360.)
            if abs(delta)>limit:
                heading=self.yaw+math.copysign(limit,delta)
        self.yaw=heading if heading!=a['yaw'] else None
        from ChargePose import park
        visible_xy=park(c,self.key,self.key+'#'+str(index),xy,a['mode']=='charge')
        rig.render(visible_xy,heading,a['mode'],len(a['load']),True,a['wait'])
