# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the dock indicate real charge, paused power and concurrent carriers?
"""Read-only presentation of the room circuit. Perches never change a saved route."""
import math
from GripPath import point,ease,blend
from CampaignRobots import _inside


def state(factory,n,token,capacity):
    queue=factory.data['charge'].get(str(n),{})
    if token not in queue:
        return 'off',0.
    fraction=max(0.,min(1.,queue[token]/3.))
    if not factory.powered(n):
        return 'out',fraction
    if list(queue).index(token)>=capacity:
        return 'wait',fraction
    return 'live',fraction


def spring(t):
    return ease(t/.13)*ease((1.-t)/.13)


def park(c,key,token,xy,returning):
    station=getattr(getattr(c.floor,'art',None),'stations',{}).get(key)
    return station.parking(token,xy,returning) if station else xy


def locations(f,key,pos,angle):
    """Optional flush induction wings stay clear of the route graph's expanded walls."""
    frame=f._frames[key]
    net=f._network(key)
    out=[pos]
    for reach in (71.,82.,103.):
        for delta in (90,-90,180,0,45,-45,135,-135):
            xy=point(pos,angle+delta,reach,0,0)[:2]
            if any(math.dist(xy,p)<62. for p in out):
                continue
            if _inside(frame,xy) and not net.blocked(pos,xy):
                out.append(xy)
                if len(out)==3:
                    return out
    return out


class Dock:
    def __init__(self,art,f,key,frame,unit):
        from ShiftRoute import show
        self.key=key
        self.frame=frame
        self.xy=frame.world(*unit[:2])[:2]
        self.yaw=frame.angle(unit[2])
        self.slots=locations(f,key,self.xy,self.yaw)
        self.assigned={}
        self.activity={}
        self.lamps=[]
        self.stations=[]
        self.last={}
        def part(name,pos,angle=0):
            obj=art._kit(name,pos,angle)
            if obj is not None:
                show(obj,False)
            return obj
        art._kit('Charger',(*self.xy,0),self.yaw)
        for side in range(4):
            a=self.yaw+90*side
            for i in range(6):
                pos=point(self.xy,a,36.34,(i-2.5)*10.31,2.46)
                lamp=part('LiveBar',pos,a)
                self.lamps.append((lamp,i))
        self.hold=[part('HoldBar',point(self.xy,self.yaw+90*j,36.34,5.155,2.46),self.yaw+90*j)
                   for j in range(4)]
        for i,xy in enumerate(self.slots):
            p=(*xy,0)
            self.stations.append((part('Collector',(*xy,.24)),part('Wing',p) if i else None,
                                  part('PilotBand',p) if i else None))

    def parking(self,token,xy,returning):
        d=math.dist(xy,self.xy)
        if d>=75:
            self.assigned.pop(token,None)
            return xy
        if token not in self.assigned:
            if not returning and d>1.:
                return xy
            free=next((i for i in range(len(self.slots)) if i not in self.assigned.values()),None)
            if free is None:
                return xy
            self.assigned[token]=free
        slot=self.assigned[token]
        self.activity[token]=(slot,d)
        if not slot:
            return xy
        # Shift off the common approach as the wheels enter its final 75 cm.
        target=self.slots[slot]
        return blend(xy,target,ease(1.-d/75.))

    def update(self,c):
        import unreal as u
        from ShiftRoute import show
        def lit(obj,yes):
            if obj is not None:
                show(obj,yes)
        self.assigned={i:j for i,j in self.assigned.items() if i in self.activity}
        plant=getattr(c,'factory',None)
        state_by_slot={}
        for token,(slot,distance) in self.activity.items():
            if distance>1.:
                continue
            mode,t=state(plant,self.frame.n,token,c.value('dock'))
            state_by_slot[slot]=mode,t
            if mode in ('live','out'):
                if token=='sales':
                    rig=c.seller.art.rig
                else:
                    j=int(token.rsplit('#',1)[1])
                    rig=plant.rigs.get(258+(self.frame.i*2+j)*9)
                if rig is not None:
                    rig.settle(t)
        waiting=any(m=='wait' for m,t in state_by_slot.values())
        current=max([t for m,t in state_by_slot.values() if m=='live'],default=None)
        bars=0 if current is None else min(6,1+int(current*6.))
        if self.last.get('bars')!=(bars,waiting):
            for lamp,i in self.lamps:
                lit(lamp,i<bars and not (waiting and i==3))
            for lamp in self.hold:
                lit(lamp,waiting)
            self.last['bars']=bars,waiting
        for i,(contact,wing,ring) in enumerate(self.stations):
            mode,t=state_by_slot.get(i,('off',0.))
            docked=i in self.assigned.values()
            if self.last.get(i)==(mode,t,docked):
                continue
            self.last[i]=mode,t,docked
            lit(wing,docked)
            lit(ring,mode=='live' and int(t*10)%2==0)
            lit(contact,i==0 or docked)
            if contact is not None:
                contact.set_actor_scale3d(u.Vector(1.,1.,.17+.83*spring(t)))
        self.activity.clear()

