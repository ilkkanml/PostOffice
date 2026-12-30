# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player identify one control independently of its machine?
"""Rehearsed Blender ports, latched push buttons and electrically driven indicators."""
import math
import unreal as u
from PortFocus import Port, ports
from ShiftRoute import put,show

# Ledger rectangles 130..153 and glyphs 190..213 stay independent. Nine old
# avatar slots are parked by Clerk.__init__ before this renderer first ticks.
# Each line has at most 3 x 3 switch parts, 6 plates, 6 sockets and one feed.
SLOTS=(*range(154,190),255,256,257,*range(294,300))
MOUTHS={'SM_In14','SM_In25','SM_In48','SM_Out14','SM_Out25','SM_Out48','SM_Charger'}


def _depth(age,start,latched):
    """Four centimetre plunger with a short return spring, in world centimetres."""
    stop=.88 if latched else 0.
    if age>=.21:
        return stop
    if age<.085:
        t,a,b=age/.085,start,1.32
    else:
        t,a,b=(age-.085)/.125,1.32,stop
    return a+(b-a)*t*t*(3.-2.*t)


class Art:
    """Only bind new actors on floor rebuild. Share the single pickup glow pass."""
    def __init__(self,c):
        self.highlight=None
        self.pool=[c.pool('extra',i) for i in SLOTS]
        import Sightlines
        self.pool.extend(c.pool('port',i) for i in range(Sightlines.capacity(c,'port')))
        self.meshes={}
        self.last_draw=None
        self.count=0
        self.actors={}
        self.latches=[]
        self.outlets={}

    def _mesh(self,actor,name):
        if name not in self.meshes:
            mesh=u.load_asset('/Game/Night/PostalRobots/SM_'+name)
            if not mesh:
                raise RuntimeError('Missing port asset SM_'+name)
            self.meshes[name]=mesh,mesh.get_material(0)
        mesh,material=self.meshes[name]
        part=actor.static_mesh_component
        part.set_static_mesh(mesh)
        part.set_material(0,material)

    def _part(self,p,name,tilt=0):
        actor=self.pool[self.count]
        self.count+=1
        self._mesh(actor,name)
        actor.set_actor_scale3d(u.Vector(1.,1.,1.))
        actor.set_actor_enable_collision(False)
        put(actor,p.xyz,p.yaw,tilt)
        show(actor,True)
        return actor

    @staticmethod
    def _mouths(art):
        """Index current roller mouths by world position after FloorArt drew the room."""
        for actor in art.pool[:art.count]:
            mesh=actor.static_mesh_component.get_editor_property('static_mesh')
            if mesh and mesh.get_name() in MOUTHS:
                xyz=actor.get_actor_location()
                yield (xyz.x,xyz.y,xyz.z),actor

    @staticmethod
    def _lamp(c,key,on):
        if not c.factory.powered(int(key.split(':')[0])):
            return 'IndicatorDark'
        return 'IndicatorOn' if on else 'IndicatorStandby'

    def _rebuild(self,c,art):
        old=self.count
        self.count=0
        self.actors={}
        self.latches=[]
        self.outlets={(d['origin'],d['kind']):d for d in art.drops}
        mouths=list(self._mouths(art))
        for p in ports(c,art.visible):
            if p.unit=='dock':
                # Focus the flush charger, never the cart standing above it.
                position=c.floor.pose(p.origin,'dock')
                self.actors[p]=tuple(a for xyz,a in mouths if math.dist(xyz,position)<.2)
            elif p.kind=='button':
                on=bool(c.factory.data['lines'][p.origin]['on'])
                lens=self._lamp(c,p.origin,on)
                base=self._part(p,'Switch')
                cap=self._part(p,'SwitchCap')
                led=self._part(p,lens)
                self.actors[p]=(base,cap,led)
                self.latches.append(dict(port=p,cap=cap,led=led,lens=lens,on=on,
                                         age=.21,start=0.,depth=None))
            elif p.kind=='panel':
                self.actors[p]=(self._part(p,'Control'),)
            elif p.kind=='socket':
                angle=90 if p.unit in ('checker','sorter') else 0
                self.actors[p]=(self._part(p,'Connection',angle),)
            elif p.unit=='heater' and p.kind=='input':
                self.actors[p]=(self._part(p,'In25'),)
            elif p.kind=='output' and p.item=='case':
                self.actors[p]=art.pickups.get((p.origin,'case'),())
            elif p.xyz[2]>30:
                self.actors[p]=tuple(a for xyz,a in mouths if math.dist(xyz,p.xyz)<.2)
        for actor in self.pool[self.count:old]:
            show(actor,False,True)
        self.last_draw=art.visuals

    def _animate(self,c,state,dt):
        p=state['port']
        on=bool(c.factory.data['lines'][p.origin]['on'])
        if state['on']!=on:
            state.update(on=on,start=state['depth'] or 0.,age=0.)
        lens=self._lamp(c,p.origin,on)
        if lens!=state['lens']:
            state['lens']=lens
            self._mesh(state['led'],lens)
        state['age']+=dt
        depth=_depth(state['age'],state['start'],on)
        if depth!=state['depth']:
            state['depth']=depth
            x,y,z=p.xyz
            put(state['cap'],(x,y,z-depth),p.yaw)

    def tick(self,c,dt):
        """Read machine state after floor placement, just before the glow pass."""
        self.highlight=None
        art=c.floor.art
        if art is None:
            return
        # FloorArt replaces this list on every draw, including a new shift.
        if self.last_draw is not art.visuals:
            self._rebuild(c,art)
        for state in self.latches:
            self._animate(c,state,dt)
        p=c.ports.focus
        if (not isinstance(p,Port) or c.page or not c.g.ui or c.placement.active or
                c.g.sale.busy or c.g.flying):
            return
        if p.xyz[2]<30 and p.kind=='output':
            drop=self.outlets.get((p.origin,'warm' if p.item=='warm' else 'waste'))
            if drop:
                self.highlight=tuple(drop['basket']+drop['stack'][:drop['count'] or 0])
        else:
            self.highlight=self.actors.get(p)

