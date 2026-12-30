# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can physical samples traverse connected links without becoming extra stock?
"""One presentation sample per branch, plus at most one following batch per route."""
import math
from FloorPlan import C


class Traffic:
    def __init__(self):
        self.lengths={}
        self.live={}
        self.next={}
        self.turn={}
        self.travel={}
        self.motion=set()

    def add(self,origin,name,side,length):
        self.lengths.setdefault((origin,name),[]).append(length)

    def _start(self,key,route,over=0.):
        if not route:
            return
        name=route[0]
        edge=key,name
        spans=self.lengths[edge]
        # Both branches share the first and last plates. Stagger their samples
        # by one product length, including a margin for the diagonal crossing.
        clearance=29. if name in ('heat','paper') else 8.
        if len(spans)>1 and any(abs(distance-over)<clearance
                                for tag,(distance,_) in self.live.items() if tag[:2]==edge):
            self.next[edge]=route
            return
        for j in range(len(spans)):
            arm=(self.turn.get(edge,0)+j)%len(spans)
            tag=key,name,arm
            if tag not in self.live:
                self.turn[edge]=(arm+1)%len(spans)
                if over<spans[arm]:
                    self.live[tag]=(over,route[1:])
                else:
                    self._start(key,route[1:],over-spans[arm])
                return
        self.next[edge]=route

    def advance(self,key,seconds,running,events):
        step=C['beltSpeed']*seconds if running else 0.
        self.motion={e for e in self.motion if e[0]!=key}
        if not running:
            return
        arrivals=[]
        for tag,(d,rest) in list(self.live.items()):
            if tag[0]!=key:
                continue
            edge=tag[:2]
            length=self.lengths[edge][tag[2]]
            self.motion.add(edge)
            if d+step>=length:
                del self.live[tag]
                arrivals.append((rest,d+step-length))
            else:
                self.live[tag]=(d+step,rest)
        for route,over in arrivals:
            self._start(key,route,over)
        for e in list(self.next):
            if e[0]==key:
                self._start(key,self.next.pop(e))
        for kind,count in events.items():
            order=('check','sort','case') if kind=='stamp' else (kind,)
            route=tuple(k for k in order if (key,k) in self.lengths)
            if route and count:
                for _ in range(min(count,len(self.lengths[key,route[0]]))):
                    self._start(key,route)
        for tag in self.live:
            if tag[0]==key:
                self.motion.add(tag[:2])
        for edge in self.motion:
            if edge[0]==key:
                self.travel[edge]=(self.travel.get(edge,0.)+step)%(6*math.pi)


def sample(points,lengths,d):
    """Use the actual 3D slope. Smooth heading across the small chords of a bend."""
    def heading(i):
        a,b=points[i:i+2]
        return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    for i,(a,b,span) in enumerate(zip(points,points[1:],lengths)):
        if d<=span+.001 or i==len(lengths)-1:
            f=min(1.,max(0.,d/max(.0001,span)))
            yaw=heading(i)
            offset=min(8.,span/2.)
            if i and d<offset:
                yaw+=.5*(1-d/offset)*math.remainder(heading(i-1)-yaw,360.)
            elif i+1<len(lengths) and span-d<offset:
                yaw+=.5*(1-max(0.,span-d)/offset)*math.remainder(heading(i+1)-yaw,360.)
            pos=tuple(x+(y-x)*f for x,y in zip(a,b))
            pitch=math.degrees(math.atan2(b[2]-a[2],math.dist(a[:2],b[:2])))
            return (*pos[:2],pos[2]+.09),yaw,pitch
        d-=span
