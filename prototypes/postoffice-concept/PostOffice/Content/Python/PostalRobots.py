# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can both carts reuse the Blender mounts and retain their simulated route?
"""Cosmetic local poses only. The campaign owns all cart positions, loads and timing."""
from functools import lru_cache
import math

ROOT='/Game/Night/PostalRobots/SM_'
RADIUS=8.5
TRACK_HALF=16.75
TELEPORT_CM=96.
WHEELS=((12.,-TRACK_HALF),(12.,TRACK_HALF),(-12.,-TRACK_HALF),(-12.,TRACK_HALF))


@lru_cache(maxsize=48)
def _mesh(name):
    import unreal as u
    mesh=u.load_asset(ROOT+name)
    if not mesh:
        raise RuntimeError('Missing Blender robot mesh '+ROOT+name)
    return mesh


def _roll(angles,previous,current):
    """Integrate the signed travel at each axle end, skipping room/placement jumps."""
    x,y,yaw=current
    dx,dy=x-previous[0],y-previous[1]
    if math.hypot(dx,dy)>TELEPORT_CM:
        return
    heading=math.radians(yaw)
    travel=dx*math.cos(heading)+dy*math.sin(heading)
    turn=math.radians(math.remainder(yaw-previous[2],360.))
    for i,side in enumerate((-TRACK_HALF,TRACK_HALF)):
        # Positive yaw takes the left wheel around the larger arc.
        change=math.degrees((travel-side*turn)/RADIUS)
        angles[i]=math.remainder(angles[i]-change,360.)


class Rig:
    """Eight dedicated actors per vehicle, plus the mail cart's existing paper load."""
    def __init__(self,c,start,role):
        import unreal as u
        from ShiftRoute import put,show
        if role not in ('Mail','Sale'):
            raise ValueError(role)
        self._put,self._show=put,show
        self._mail=role=='Mail'
        self._role=role
        self._vector=u.Vector
        self._pool=c.pool
        self._bay=1+(start-258)//9 if self._mail else 0
        self._working=False
        self._tools=[]
        self._head_z=61. if self._mail else 59.
        names=(role+'Body',role+'Head',role+'ArmL',role+'ArmR','TyreL','TyreR','TyreL','TyreR')
        self.parts=[]
        for i,name in enumerate(names):
            actor=c.pool('extra',start+i)
            mesh=_mesh(name)
            actor.static_mesh_component.set_static_mesh(mesh)
            actor.static_mesh_component.set_material(0,mesh.get_material(0))
            actor.set_actor_scale3d(u.Vector(1.,1.,1.))
            actor.set_actor_enable_collision(False)
            show(actor,False)
            self.parts.append(actor)
        self.cargo=None
        if self._mail:
            self.cargo=c.pool('extra',start+8)
            self.cargo.set_actor_enable_collision(False)
            letters=_mesh('MailLoad')
            self.cargo.static_mesh_component.set_static_mesh(letters)
            self.cargo.static_mesh_component.set_material(0,letters.get_material(0))
            show(self.cargo,False)
            self._vector=u.Vector
        self._last=None
        self._spin=[0.,0.]
        self._load=0
        self._gesture=0.
        self._exchange=False

    def hide(self):
        """Release the old pose so the next visible frame does not roll across rooms."""
        self._fold()
        if self._last is None:
            return
        for actor in self.parts:
            self._show(actor,False)
        if self._mail and self._load:
            self._show(self.cargo,False)
        self._last=None
        self._load=0
        self._exchange=False

    def _pulse(self,mode,load,wait):
        # A mail handoff changes load, then enters an idle pause. Other idle
        # timers (including polling an empty lane) must leave the arms at rest.
        if self._mail:
            if mode!='idle' or wait<=0.:
                self._exchange=False
            elif load!=self._load and self._last is not None:
                self._exchange=True
            if not self._exchange:
                return 0.
            duration=.85
        else:
            if mode not in ('load','unload'):
                return 0.
            duration=.65
        if not 0.<wait<duration:
            return 0.
        return math.sin(math.pi*wait/duration)**2

    def _bind(self,actor,name):
        mesh=_mesh(name)
        sc=actor.static_mesh_component
        sc.set_static_mesh(mesh)
        sc.set_material(0,mesh.get_material(0))
        actor.set_actor_enable_collision(False)
        actor.set_actor_scale3d(self._vector(1.,1.,1.))

    def _fold(self):
        if self._working:
            for i,side in enumerate(('L','R')):
                self._bind(self.parts[2+i],self._role+'Arm'+side)
            for actor in self._tools:
                self._show(actor,False)
            self._working=False
            self._gesture=-1.

    def _extend(self):
        if self._working:
            return
        if not self._tools:
            # 90..129 are outside the floor kit, the character and the HUD.
            first=90+self._bay*8
            names=[self._role+'Boom','PickLink','PickPad']*2
            if self._mail:
                names.append('MailLoad')
            for j,name in enumerate(names):
                obj=self._pool('extra',first+j)
                self._bind(obj,name)
                self._tools.append(obj)
        for obj in self._tools:
            self._show(obj,True)
        for actor in self.parts[2:4]:
            self._bind(actor,self._role+'Crank')
        self._working=True

    def transfer(self,xy,facing_yaw,base_load_count,moving_count,station_xyz_bottom,
                 station_yaw,progress,inbound):
        """Visual-only attachment. Only the ledger moves stock or credits money."""
        from GripPath import sample,reach,point
        self._render(xy,facing_yaw,'transfer',base_load_count,True)
        bottom,angle,arms=sample(self._mail,xy,facing_yaw,base_load_count,
            moving_count,station_xyz_bottom,station_yaw,progress,inbound)
        self._extend()
        def place(link,start,end):
            yaw,pitch,stretch=reach(start,end)
            link.set_actor_scale3d(self._vector(stretch,1.,1.))
            self._put(link,start,yaw,pitch)
        for i,(shoulder,elbow,wrist,pad) in enumerate(arms):
            boom,rod,shoe=self._tools[i*3:i*3+3]
            self._put(self.parts[2+i],shoulder,facing_yaw)
            place(boom,shoulder,elbow)
            place(rod,elbow,wrist)
            self._put(shoe,pad,angle)
        self._put(self.parts[1],point(xy,facing_yaw,13.,0.,self._head_z),facing_yaw,
                  22.-7.*math.sin(math.pi*progress))
        if self._mail:
            self._tools[6].set_actor_scale3d(self._vector(1.,1.,.02*moving_count))
            self._put(self._tools[6],(*bottom[:2],bottom[2]+.1*moving_count),angle)
        return bottom,angle

    def settle(self,fraction):
        """Lower the inspection head with the spring, then wake on release."""
        if self._last is None or self._working:
            return
        from ChargePose import spring
        from GripPath import point
        x,y,yaw=self._last
        t=spring(fraction)
        self._put(self.parts[1],point((x,y),yaw,13,0,self._head_z-.48*t),yaw,22.-14*t)
        for i,side in enumerate((-1,1)):
            self._put(self.parts[2+i],point((x,y),yaw,12.5,side*12.5,43),yaw,-1.7*t)
        self._gesture=-1.

    def render(self,xy,yaw,mode,load,visible,wait=0.0):
        self._fold()
        self._render(xy,yaw,mode,load,visible,wait)

    def _render(self,xy,yaw,mode,load,visible,wait=0.0):
        """Project one live route sample onto the articulated, collision-free mounts."""
        if not visible:
            self.hide()
            return
        x,y=xy
        current=x,y,yaw
        moved=current!=self._last
        pulse=self._pulse(mode,load,wait)
        if not moved and pulse==self._gesture and load==self._load:
            return
        heading=math.radians(yaw)
        co,si=math.cos(heading),math.sin(heading)
        def point(dx,dy,z):
            return x+dx*co-dy*si,y+dx*si+dy*co,z
        put=self._put
        if moved:
            if self._last is not None:
                _roll(self._spin,self._last,current)
            put(self.parts[0],(x,y,0.),yaw)
            for i,(dx,dy) in enumerate(WHEELS):
                put(self.parts[4+i],point(dx,dy,RADIUS),yaw,self._spin[i%2])
        if moved or pulse!=self._gesture:
            put(self.parts[1],point(13.,0.,self._head_z),yaw,22.-4.*pulse)
            pitch=(3. if self._mail else .8)*pulse
            put(self.parts[2],point(12.5,-12.5,43.),yaw,pitch)
            put(self.parts[3],point(12.5,12.5,43.),yaw,pitch)
        if self._mail and (moved or load!=self._load):
            if load:
                h=.2*load
                if load!=self._load:
                    # The Blender master has a 10 cm stack and a fixed footprint.
                    self.cargo.set_actor_scale3d(self._vector(1.,1.,h*.1))
                put(self.cargo,point(-7.,0.,46.+h*.5),yaw)
            if bool(load)!=bool(self._load):
                self._show(self.cargo,bool(load))
        if self._last is None:
            for actor in self.parts:
                self._show(actor,True)
        self._last,self._load,self._gesture=current,load,pulse
