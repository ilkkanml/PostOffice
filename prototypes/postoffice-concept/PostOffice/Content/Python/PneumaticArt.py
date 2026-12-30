# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk trace a cassette to the public counter without a corridor belt?
"""Wall-fed pneumatic lines. All dimensions are centimetres in the campaign level."""
import math
import BeltTravel
import PostalCassette
import ShiftLayout as L
from PneumaticDesk import HUB,HUB_SCALE
from Pneumatic import CONFIG
from FloorPlan import C


def front(p,x,y,z):
    a,b,yaw=p
    r=math.radians(yaw)
    return a+x*math.cos(r)-y*math.sin(r),b+x*math.sin(r)+y*math.cos(r),z


def _segment(art,p,q):
    length=math.dist(p,q)
    if length<.5:
        return
    yaw=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))
    pitch=math.degrees(math.asin((q[2]-p[2])/length))
    art._kit('Tube',tuple((a+b)*.5 for a,b in zip(p,q)),yaw,pitch,(length/100.,1.,1.))


# The lip bevel stretches with the tube. Seat it 1.35 cm inside each 36 cm
# knee so the longest run has no daylight at the join.
TRIM=36.-1.35
HALF_RING=3.8
HALL_Z=352.
HALL_SOUTH=-514.
SOUTH_Z=324.    # Below the raised stone string course on the window side.
TRUNK_Z=271.


def _bend(art,p,yaw,roll):
    elbow=art._kit('Elbow',p,yaw)
    if elbow:
        from ShiftRoute import put
        put(elbow,p,yaw,0,roll)


def _run(art,*points):
    """Trim right-angle pipe runs to the tangents of the Blender cast elbow."""
    start=points[0]
    for a,b,c in zip(points,points[1:],points[2:]):
        before,after=math.dist(a,b),math.dist(b,c)
        incoming=tuple((y-x)/before for x,y in zip(a,b))
        outgoing=tuple((y-x)/after for x,y in zip(b,c))
        _segment(art,start,tuple(x-TRIM*d for x,d in zip(b,incoming)))
        start=tuple(x+TRIM*d for x,d in zip(b,outgoing))
        # The unrotated knee enters along +X and exits along +Z. Traverse it
        # backwards for a vertical entry so the mesh retains its handedness.
        if incoming[2]:
            incoming,outgoing=tuple(-v for v in outgoing),tuple(-v for v in incoming)
        yaw=math.degrees(math.atan2(incoming[1],incoming[0]))
        side=incoming[0]*outgoing[1]-incoming[1]*outgoing[0]
        roll=math.degrees(math.atan2(side,outgoing[2]))
        _bend(art,b,yaw,roll)
    _segment(art,start,points[-1])


def _inlet(frame):
    """Room wall sockets overlook the stack side, clear of the central door trim."""
    r=frame.r
    n=r['n']
    side=r['side']
    # Route around the screen columns in 04 and the tall brick pier in 12.
    inset=108 if n==4 else 180 if n==12 and frame.i else 68
    x=frame.world(inset,0)[0]
    if n==14:
        # The two narrow piers between the hall windows are the only clear bays.
        return (1108.,1728.)[frame.i],x,HALL_SOUTH,SOUTH_Z,28
    return x,x,L.AXES[side<0]+side*129,220. if n==8 else TRUNK_Z,20


def _outside(art,frame):
    tap,_,axis,z,wall=_inlet(frame)
    side=frame.r['side']
    end=frame.r['edge']-side*(wall+HALF_RING)
    high=SOUTH_Z if frame.n==14 else TRUNK_Z
    art._kit('Collar',(tap,axis,high),0,0,(4.,1.,1.))
    a=(tap,axis,high)
    b=(tap,end,z)
    if z==high:
        _segment(art,a,b)
    else:
        # Room 08 has a 265 cm ceiling. Step down before entering the wall.
        _run(art,a,(tap,axis,z),b)
    art._kit('Collar',b,90)


def _branch(art,frame,location):
    x,y,_=location
    if not frame.n:
        return   # The lobby riser is part of the continuous main return.
    tap,rail,_,z,_=_inlet(frame)
    side=frame.r['side']
    edge=frame.r['edge']
    points=[(tap,edge+side*HALF_RING,z)]
    art._kit('Collar',points[0],90)
    if tap!=rail:
        points.extend(((tap,edge+side*76,z),(rail,edge+side*76,z)))
    # Climb after the wall sleeve in the taller vaults, below their trusses.
    top={7:470,10:369,11:362,13:352,14:426}.get(frame.n,z)
    if top!=z:
        rise=edge+side*(170 if frame.n==14 else 84)
        points.extend(((rail,rise,z),(rail,rise,top)))
    if frame.n==10:
        # Cross the vault opening below the voussoirs, not through their crown.
        points.extend(((rail,y-side*190,top),(rail,y-side*190,z),
                       (rail,y-side*94,z),(x,y-side*94,z)))
    elif frame.n==6:
        # Three old steam lines run between the wall and the inlet here.
        points.extend(((rail,y,z),(rail,y,199)))
        z=199
    else:
        z=top
        points.append((rail,y,z))
    _run(art,*points,(x,y,z),(x,y,155))
    art._kit('Collar',(x,y,159),0,90)


def _header(art,c):
    x,y,_=HUB
    z=HALL_Z
    south=HALL_SOUTH
    # Perimeter return under the arch springers. The headers enter the solid
    # service chase alongside each portal, never the glazed transoms or signs.
    end=2140-HALF_RING
    _run(art,(x,y,220),(x,y,z),(end,y,z))
    a,b,_=c.floor.terminal('0:0')
    if c.floor.terminal_clear('0:0'):
        _run(art,(a,b,155),(a,b,SOUTH_Z),(a,south,SOUTH_Z),(end,south,SOUTH_Z))
    else:
        # A machine can occupy the original inlet on pre-pneumatic saves.
        _segment(art,(1108,south,SOUTH_Z),(end,south,SOUTH_Z))
    _segment(art,(2068,south,SOUTH_Z),(2068,y,z))
    for axis,height in ((y,z),(south,SOUTH_Z)):
        art._kit('Collar',(2068,axis,height),0,0,(4.,1.,1.))
        art._kit('Collar',(end,axis,height),0,0,(1.,.92,.92))
    for sign,centre in zip((1,-1),L.AXES):
        axis=centre+sign*129
        sleeve=(2212,centre+sign*(170-HALF_RING),TRUNK_Z)
        art._kit('Collar',sleeve,90)
        last=(L.BAY_END-42,axis,TRUNK_Z)
        _run(art,sleeve,(2212,axis,TRUNK_Z),last)
        art._kit('Collar',last,0)
    for frame in c.floor._frames.values():
        if frame.n:
            _outside(art,frame)


def _sign(c,index,p,word,x,y,z,size):
    import unreal as u
    from ShiftRoute import put,show
    a=c.pool('label',index)
    t=a.get_component_by_class(u.TextRenderComponent)
    t.set_text(word)
    t.set_world_size(size)
    put(a,front(p,x,y,z),p[2])
    show(a,True)


class Gallery:
    def __init__(self,art,c):
        from ShiftRoute import show
        self.leds=[]
        self.colors={}
        self.cases={}
        self.sold=c.pipes.data['cycles']
        # Slots 0–13 belong to the central panel, 14–32 to individual inlets.
        f=c.floor
        for i in range(14+len(f._frames)):
            show(c.pool('label',i),False)
        if not c.g.furnished:
            return
        _header(art,c)
        if 0 in art.visible:
            x,y,yaw=HUB
            uncovered=c.level('central')>=0
            art._kit('Central' if uncovered else 'CentralCover',(x,y,0),yaw,0,HUB_SCALE)
            for j in range(2,c.level('central')+2):
                art._kit('Stage'+str(j),(x,y,0),yaw,0,HUB_SCALE)
            self.solid(art,HUB,(84,176*HUB_SCALE[1],213))
            for n in range(1,15) if uncovered else ():
                lateral=(75-10*n)*HUB_SCALE[1]
                _sign(c,n-1,HUB,f'{n:02d}',45.2,lateral,179,5.1)
                self.leds.append((art._kit('Lamp',front(HUB,44.6,lateral,188),yaw),n,None))
        for label,(origin,frame) in enumerate(f._frames.items(),14):
            if frame.n not in art.visible or not f.terminal_clear(origin):
                continue
            p=f.terminal(origin)
            x,y,yaw=p
            uncovered=c.pipes.paid(frame.n)
            art._kit('Inlet' if uncovered else 'InletCover',(x,y,0),yaw)
            self.solid(art,p,(49,72,151))
            if uncovered:
                _sign(c,label,p,f'{frame.n:02d}',23,0,60,6.5)
                self.leds.append((art._kit('Lamp',front(p,26.5,-15,116),yaw),frame.n,origin))
            _branch(art,frame,p)
            if not c.pipes.connected(origin):
                continue
            points=[frame.world(*v) for v in f._paths[origin]['tube'][2]]
            # Carry the physical shell from the top of its cabinet to the
            # rollers and through the throat, including very short couplings.
            cabinet=f.pose(origin,'case')
            points.insert(0,(*cabinet[:2],82.))
            points.append(front(p,16,0,83))
            spans=[math.dist(a,b) for a,b in zip(points,points[1:])]
            # More than one case can occupy the same long local conveyor.
            actors=[]
            for _ in range(1+int((sum(spans)/C['beltSpeed'])/min(CONFIG['interval']))):
                a=art._actor()
                if a:
                    PostalCassette.fit(a)
                    show(a,False)
                    actors.append(a)
            self.cases[origin]=(points,spans,actors)
        # Connection changes invalidate the floor drawing. Resolve the room
        # lamps once per drawing, not once per visible lamp on every frame.
        self.links={}
        for _,n,k in self.leds:
            keys=[k] if k else [j for j,fm in f._frames.items() if fm.n==n]
            self.links[n,k]=[j for j in keys if c.pipes.connected(j)]

    @staticmethod
    def solid(art,p,size):
        from ShiftRoute import show
        hull=art._box((*p[:2],size[2]*.5),size,'iron',p[2],solid=True)
        if hull:
            show(hull,False)

    def advance(self,art,c):
        from ShiftRoute import put,show
        d=c.pipes.data
        if not self.leds:
            return
        if d['cycles']!=self.sold:
            if not c.g.active and math.dist(c.g.eye[:2],HUB[:2])<440:
                c.g.sound('TillLatch',.23)
            self.sold=d['cycles']
        for actor,n,key in self.leds:
            if not actor:
                continue
            color='ebony'
            if c.pipes.paid(n):
                connected=self.links[n,key]
                on=c.factory.powered(0) and c.factory.powered(n)
                color='Ready' if connected and on else 'bulb'
                if on and any(q['origin'] in connected for q in d['queue']):
                    color='tube'
            if self.colors.get((n,key))!=color:
                self.colors[n,key]=color
                finish=art.service['Lamp'][1] if color=='Ready' else art.mats[color]
                actor.static_mesh_component.set_material(0,finish)
        for k,(points,spans,actors) in self.cases.items():
            samples=[]
            for q in d['queue']:
                if q['origin']!=k:
                    continue
                frac=(q['travel']-q['left'])/q['loading']
                if frac<1.:
                    samples.append(frac)
            parked=art.pickups.get((k,'case'))
            if k in getattr(art,'racks',{}):
                art.racks[k].sliding=bool(samples)
            elif parked:
                show(parked[0],not samples and k!=getattr(getattr(c.seller,'art',None),'covered',None))
            for i,a in enumerate(actors):
                show(a,i<len(samples))
                if i<len(samples):
                    pos,yaw,pitch=BeltTravel.sample(points,spans,sum(spans)*samples[i])
                    put(a,(*pos[:2],pos[2]+3.2),yaw,pitch)
            if samples and c.factory.powered(0) and c.factory.powered(c.floor._frames[k].n):
                edge=(k,'tube')
                art.traffic.motion.add(edge)
                art.traffic.travel[edge]=sum(spans)*samples[-1]

