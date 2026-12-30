# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Runtime geometry for one bank. Share printed faces across the visible tops."""
import math
import unreal as u
import ShiftLayout as L
from ShiftCourier import Lane

V,R=u.Vector,u.Rotator
PAPER=None


def prepare_paper():
    """Load on the game thread after the map is ready. Keep previous launchers intact."""
    global PAPER
    if '-LayeredPaper' in u.SystemLibrary.get_command_line():
        from ShiftStrata import SharedPaper
        PAPER=SharedPaper()


def put(a,xyz,yaw=0,pitch=0,roll=0):
    a.set_actor_location_and_rotation(V(*xyz),R(yaw=yaw,pitch=pitch,roll=roll),False,True)


def show(a,value,collide=False):
    a.set_actor_hidden_in_game(not value)
    if collide:
        a.set_actor_enable_collision(value)


class Run:
    def __init__(self,r,side,actors,mix,prints,stamps,stamp_prints):
        self.r,self.side=r,side
        self.mix,self.prints=mix,prints
        self.stamps,self.stamp_prints=stamps,stamp_prints
        prefix='l%d_%d_'%(r['n'],side)
        self.mirror=L.mirror(r,side)
        self.yaw=180 if r['side']==1 else 0
        self.start=L.piles(r,side)
        self.data=Lane([p[:] for p in self.start],r['base'])
        self.robot=[]
        self.equipment=[]
        self.queue=[]
        self.spare=True
        self.stock=[]
        for key,a in actors.items():
            if not key.startswith(prefix):
                continue
            k=key[len(prefix):]
            if k.startswith('e_'):
                self.equipment.append(a)
            if k.startswith('q_'):
                self.queue.append(a)
            if k.startswith('r_'):
                a.set_actor_enable_collision(False)
                p=a.get_actor_location()
                rot=a.get_actor_rotation()
                # The builder stores the robot geometry 400 cm below each room.
                ox,oy,_=L.world(r,0,0)
                self.robot.append((a,p.x-ox,p.y-oy,p.z+400,rot.yaw,rot.pitch,rot.roll))
        self.cargo=actors[prefix+'cargo']
        self.belt=actors[prefix+'belt']
        self.belt.set_actor_enable_collision(False)
        self.cargo.set_actor_enable_collision(False)
        self.staged=False
        self.enabled=False
        self.visible=True
        self.manual=0
        self.cache=None
        for i,p in enumerate(self.start):
            k=prefix+'p'+str(i)
            group=[actors[k+t] for t in ('','t','s')]
            # Only the shrinking body blocks movement. The visible face and stamp
            # are separate movable props and must never remain as floating blockers.
            for decal in group[1:]:
                decal.set_actor_enable_collision(False)
            self.stock.append((group,[a.get_actor_rotation().yaw for a in group],p[2]))
        for i in range(len(self.stock)):
            self.restock(i,True)
        self.render(True)

    def position(self,x,y,z):
        return L.world(self.r,*L.xy(self.r,self.side,x,y),z)

    def cross(self,i):
        return self.staged and i>=len(self.stock)-L.BAND

    def locate(self,i):
        if self.cross(i):
            j=i-len(self.stock)+L.BAND
            return (287+14*(j//2),1037.5-25*(j%2))
        return self.start[i][:2]

    def height(self,i):
        return self.data.piles[i][2]*(.2+.017*math.sin(i*1.23)+.012*math.cos(i*.39))

    def restock(self,i,force=False):
        group,rot,old=self.stock[i]
        n=self.data.piles[i][2]
        if old==n and not force:
            return
        self.stock[i]=(group,rot,n)
        self.mix.sync(self.r['n'],self.side,i,n)
        if force or not n:
            for j,a in enumerate(group):
                show(a,self.visible and n>0,j==0)
        if not n:
            return
        x,y=self.locate(i)
        # Thickness varies with the paper stock. Keep a deterministic height for each count.
        h=self.height(i)
        turn=90 if self.cross(i) else 0
        # A mirrored lane needs a half turn, not a reflection of the printed text.
        if PAPER:
            PAPER.dress(group,self.r['n'],self.side,i,n)
        face=self.mix.face(self.r['n'],self.side,i,n)
        group[1].static_mesh_component.set_material(0,self.prints[face])
        self.stamp_prints.stack(group[2],self.stamps.peek(self.r['n'],self.side,i,n))
        group[0].set_actor_scale3d(V(.22,.112,h*.01))
        put(group[0],self.position(x,y,h*.5),rot[0]+turn)
        angle=rot[1]-turn+(180 if self.mirror else 0)
        top=self.position(x+.25,y-.16,h+.075)
        put(group[1],top,angle)
        # Anchor the stamp to the actual jittered paper, including the rotated bank.
        a=math.radians(angle)
        dx,dy=22*10.6/31,-11.2*4.275/18
        put(group[2],(top[0]+dx*math.cos(a)-dy*math.sin(a),
                      top[1]+dx*math.sin(a)+dy*math.cos(a),h+.19),angle)

    def display(self,value):
        self.visible=value
        active=value and not self.staged
        for a in self.equipment:
            show(a,active,True)
        self.park(self.spare)
        for a,*_ in self.robot:
            show(a,active)
        for i in range(len(self.stock)):
            self.restock(i,True)
        self.render(True)

    def park(self,value):
        self.spare=value
        for a in self.queue:
            show(a,value and self.visible and not self.staged,True)

    def render(self,force=False):
        d=self.data
        active=self.visible and not self.staged
        for i in range(len(self.stock)):
            self.restock(i)
        show(self.belt,active and d.belt is not None)
        if active and d.belt is not None:
            put(self.belt,self.position(435,self.r['base']+210+d.belt*180,82.8),self.yaw)
        show(self.cargo,active and d.load>0)
        state=(d.x,d.y,d.yaw,d.load)
        if not active or (self.cache==state and not force):
            return
        self.cache=state
        yaw=self.yaw+(180-d.yaw if self.mirror else d.yaw)
        a=math.radians(yaw-self.yaw)
        c,s=math.cos(a),math.sin(a)
        x,y,z=self.position(d.x,d.y,.44)
        for obj,dx,dy,dz,ry,pitch,roll in self.robot:
            put(obj,(x+c*dx-s*dy,y+s*dx+c*dy,z+dz),ry+yaw-self.yaw,pitch,roll)
        if d.load:
            h=.2*d.load
            self.cargo.set_actor_scale3d(V(.22,.112,h*.01))
            put(self.cargo,(x,y,z+46+h/2),yaw)

    def advance(self,dt,seen):
        if self.enabled and not self.staged:
            self.data.step(dt)
            if seen:
                self.render()

    def available(self,i):
        if not self.data.piles[i][2]:
            return False
        if self.r['banks']==2 and i%2 and self.data.piles[i-1][2]:
            return False
        return True

    def remain(self):
        return sum(p[2] for p in self.data.piles)
