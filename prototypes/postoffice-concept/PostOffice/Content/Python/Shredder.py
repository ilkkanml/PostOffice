# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Hand-off from the held envelope to the motor, independent of player input."""
import math

SLOT = (8.,158.,116.)
HEADING = 45.
COS, SIN = math.cos(math.radians(HEADING)),math.sin(math.radians(HEADING))
REACH = 180.

def desktop():
    """Select the worktop intake in the alternate training scene."""
    global SLOT,HEADING,COS,SIN
    SLOT=(-2.,48.,116.)
    HEADING=18.
    COS,SIN=math.cos(math.radians(HEADING)),math.sin(math.radians(HEADING))

def world_at(x,y,z):
    """All stand parts and animations share one origin at the feed rollers."""
    dx,dy = x-4.,y-37.
    return SLOT[0]+COS*dx-SIN*dy,SLOT[1]+SIN*dx+COS*dy,SLOT[2]+z-116.

def local_vector(x,y,z):
    return COS*x+SIN*y,-SIN*x+COS*y,z

FLIGHT, CUT, FALL = .28,.58,.26
LANES = 14
COUNT = 5

def hits_machine(eye, direction):
    """Intersect the reticle ray with the physical case and the bouncing arrow."""
    delta = tuple(e-s for e,s in zip(eye,SLOT))
    if math.hypot(*delta)>REACH:
        return False
    eye,direction = local_vector(*delta),local_vector(*direction)
    near, far = 0., REACH+25.
    mag = math.hypot(*direction)
    if mag == 0:
        return False
    for origin, vector, low, high in zip(eye,direction,(-13.,-23.,-30.),(14.,23.,12.)):
        if abs(vector) < .000001:
            if not low <= origin <= high:
                return False
            continue
        a,b = (low-origin)*mag/vector, (high-origin)*mag/vector
        near,far = max(near,min(a,b)),min(far,max(a,b))
        if near > far:
            return False
    return True

def cutting_pose(fraction):
    """Clip at the intake, keeping the bottom edge flush with the rollers."""
    length = 19.*(1.-fraction)
    return SLOT[2]+length*.5,length

def parts(shape,R):
    """Bake the moving paper and the two intake guide chevrons."""
    for i in range(COUNT):
        for j in range(LANES):
            code = ['#FFE6AE','#F4E7CA','#FFFAE4','#E6BB85'][(i+j)%4]
            shape(f'PO_Strip{i}_{j}', 'box', (0,0,-50), (.16,1.85,1), code)
    for j,side in enumerate((-1,1)):
        shape('PO_Guide'+str(j),'box',(-5.61,37+side*1.58,110.5),
              (.4,4.3,1.16),'#183D39',R(roll=-side*36))
        shape('PO_Arrow'+str(j),'box',(4,37+side*2.,127),
              (.48,5.6,1.55),'#B63228',R(roll=-side*36))
    # Keep the address markings when the pulled stamp has moved to the next letter.
    for j,w in enumerate([10.,14.,12.,7.5]):
        shape('PO_Address'+str(j),'box',(0,0,-50),(.28,w,.07),'#63594B')
    for j in range(10):
        shape('PO_Address'+str(4+j),'box',(0,0,-50),(.52,1.95,.07),
              '#BC493B' if j%2 else '#204A64')

def smooth(t):
    t = min(1.,max(0.,t))
    return t*t*(3.-2.*t)

class Mill:
    def __init__(self, items, engine, put, point, sound):
        self.u, self.put, self.point = engine,put,point
        self.sound = sound
        self.light = items['PO_Ready'].static_mesh_component
        self.lamps = [engine.load_asset('/Game/Postal/Inks/MI_Paper_'+name)
                      for name in ('183D39','FCD07F','60EDAF')]
        self.arrows = [items['PO_Arrow'+str(i)] for i in range(2)]
        self.strips = [[items[f'PO_Strip{i}_{j}'] for j in range(LANES)] for i in range(COUNT)]
        self.ink = [items['PO_Address'+str(i)] for i in range(14)]
        self.light_mode = None
        self.reset()

    def reset(self):
        self.jobs = []
        self.received = 0
        self.ink_owner = None
        self.last = None
        self.lower = 0.
        for group in self.strips:
            for a in group:
                a.set_actor_hidden_in_game(True)
        for a in self.ink:
            a.set_actor_hidden_in_game(True)
        self.indicate(False,False,0.)

    def indicate(self,empty,aimed,t):
        mode = (2 if aimed else 1) if empty else 0
        if mode != self.light_mode:
            self.light_mode = mode
            self.light.set_material(0,self.lamps[mode])
            for a in self.arrows:
                a.set_actor_hidden_in_game(not empty)
                a.static_mesh_component.set_material(0,self.lamps[mode])
        if empty:
            for i,a in enumerate(self.arrows):
                a.set_actor_location(self.u.Vector(*world_at(4.,35.+4*i,125.+1.2*math.sin(t*7))),False,True)

    def markings(self,actor,pos,pitch,yaw,consumed=0.):
        if self.ink_owner is not actor:
            return
        for i,a in enumerate(self.ink):
            if i<4:
                dx,dy=-1.15-1.34*i,-9.+[10.,14.,12.,7.5][i]*.5
            else:
                dx,dy=8.15,-13.9+(i-4)*3.08
            # Hide each line as it crosses the intake, without compressing its print.
            if dx+9.5<=consumed+.24:
                a.set_actor_hidden_in_game(True)
            else:
                self.put(a,self.point(pos,pitch,yaw,dx,dy,.575),pitch,yaw)

    def hold(self,actor,eye,rot,dt):
        if self.lower == 0:
            self.ink_owner = actor
            for a in self.ink:
                a.set_actor_hidden_in_game(False)
        self.lower = min(1.,self.lower+dt/.23)
        t = smooth(self.lower)
        pos = self.point(eye,rot.pitch,rot.yaw,27.+14.*t,-11.*t,-16.*t)
        self.last = (actor,pos,rot.pitch+90.-18.*t,rot.yaw)
        self.put(*self.last)
        self.markings(*self.last)

    def feed(self):
        # A separate job owns each accepted letter. The next lift need not wait.
        actor,pos,pitch,yaw = self.last
        self.jobs.append([self.received, actor, pos, pitch, yaw, 0.])
        self.received += 1
        self.last = None
        self.lower = 0.

    def step(self,dt):
        for job in self.jobs[:]:
            idx,actor,start,pitch,yaw,elapsed = job
            clock = elapsed+dt
            job[-1] = clock
            if clock < FLIGHT:
                t = smooth(clock/FLIGHT)
                end = (SLOT[0],SLOT[1],SLOT[2]+9.5)
                x,y,z = (a+(b-a)*t for a,b in zip(start,end))
                pose=(actor,(x,y,z+19.*math.sin(t*math.pi)),
                      pitch+(90.-pitch)*t,HEADING+((yaw-HEADING+180.)%360.-180.)*(1.-t))
                self.put(*pose)
                self.markings(*pose)
                continue
            if elapsed < FLIGHT:
                self.sound()
            fraction = (clock-FLIGHT)/CUT
            if fraction < 1.:
                z,length = cutting_pose(fraction)
                actor.set_actor_scale3d(self.u.Vector(length*.01,.32,.01))
                self.put(actor,(SLOT[0],SLOT[1],z),90.,HEADING)
                self.markings(actor,(SLOT[0],SLOT[1],SLOT[2]+length-9.5),90.,HEADING,19.-length)
            elif elapsed < FLIGHT+CUT:
                actor.set_actor_hidden_in_game(True)
                if self.ink_owner is actor:
                    self.ink_owner = None
                    for a in self.ink:
                        a.set_actor_hidden_in_game(True)
            for j,a in enumerate(self.strips[idx]):
                delay = .065+.013*((j*7+idx)%5)
                t = clock-FLIGHT-delay
                if t<0:
                    continue
                if t<dt:
                    a.set_actor_hidden_in_game(False)
                # Stagger the free ends, then fold each ribbon into the tray.
                land = 91.25+idx*.83+(j%3)*.19
                extent = 105.-land
                drop = smooth(t/.41)
                fold = smooth((t-.42)/FALL)
                y = 37.+(j-(LANES-1)*.5)*2.12
                x = -3.9+.38*math.sin(j*3.7+idx)+1.3*fold
                length = extent*drop*(1.-.68*fold)
                z = 105.-extent*drop+.5*length*math.cos(fold*math.pi*.5)
                a.set_actor_scale3d(self.u.Vector(.0016,.0185,max(.0001,.01*length)))
                self.put(a,world_at(x,y,z),fold*(87.+5.*math.sin(j+idx)),HEADING+fold*5.*math.sin(j))
            if clock >= FLIGHT+CUT+FALL:
                self.jobs.remove(job)
                self.u.log('POST: shredded envelope='+str(idx+1))
