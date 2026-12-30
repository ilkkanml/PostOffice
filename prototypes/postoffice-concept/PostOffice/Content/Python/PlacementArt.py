# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the full-size preview sit exactly where the installed unit will stand?
"""A non-colliding assembly borrowed from the active floor's spare mesh pool."""
from types import SimpleNamespace
import unreal as u
from FloorPlan import UNITS,rotate
from PlantPlacement import CONFIG
from ShiftRoute import put


class Preview:
    def __init__(self,art,c,move):
        self.art=art
        self.parts=[]
        self.marks=[]
        self.pickups={}
        self.covered=None
        self.frame=c.floor._frames[move.origin]
        self.last=None
        self.skin=None
        k=move.key
        if k in ('heater','dock'):
            self._kit('Heater' if k=='heater' else 'Charger',(0,0,0))
        elif k in ('sorter','case'):
            local=SimpleNamespace(world=lambda x,y,z:(x,y,z),angle=lambda q:q)
            # Same cabinet and cartridge construction as the installed machine.
            type(art)._drawer(self,local,[0,0,0],k=='sorter',move.origin)
            if k=='case' and self.pickups:
                shell=self.pickups[move.origin,'case'][0]
                self.parts.append((shell,(0,0,85),0,0,0))
        else:
            tag=move.origin if self.frame.n else '9:0'
            reference=c.floor._frames[tag]
            for source,kind,hull,position,angles in art.kits[tag]:
                if kind!=k or hull:
                    continue
                sc=source.static_mesh_component
                a=art._actor(False,sc.get_editor_property('static_mesh'))
                if a is None:
                    break
                a.static_mesh_component.set_material(0,sc.get_material(0))
                a.set_actor_scale3d(u.Vector(1,1,1))
                x,y=reference.local(position)
                dx,dy=x-UNITS[k][1],y-UNITS[k][2]
                if self.frame.n:
                    ax,ay=self.frame.world(dx,dy)[:2]
                    bx,by=self.frame.world(0,0)[:2]
                    dx,dy=rotate(ax-bx,ay-by,-self.frame.angle(0))
                rel=angles[0]-reference.angle(0) if self.frame.n else 0
                self.parts.append((a,(dx,dy,position[2]),rel,angles[1],angles[2]))
        width,depth=UNITS[k][3:]
        w=width/2+CONFIG['gap']
        h=depth/2+CONFIG['gap']
        t=CONFIG['edge']
        for sign in (-1,1):
            self._mark((sign*w,0,1),(t,2*h+t,1.35))
            self._mark((0,sign*h,1),(2*w,t,1.35))
            self._mark((w+14,sign*5,1),(16,t+1,1.4),-sign*40)

    def _actor(self):
        return self.art._actor(False)

    def _hull(self,*args):
        # Deliberately omit the physical body until the player commits.
        pass

    def _box(self,pos,size,mat,heading=0,pitch=0,solid=False):
        a=self.art._part(size,mat,False)
        if a:
            self.parts.append((a,pos,heading,pitch,0))
        return a

    def _kit(self,key,pos,yaw=0):
        a=self.art._kit(key,(0,0,-1500))
        if a:
            self.parts.append((a,pos,yaw,0,0))
        return a

    def _mark(self,pos,size,angle=0):
        a=self._box(pos,size,'tube',angle)
        if a:
            self.marks.append(a)

    def draw(self,move):
        """Only transforms and the registration mark change while aiming."""
        shade='brick' if move.reason else 'bulb' if move.dropped else 'tube'
        if self.skin!=shade:
            for a in self.marks:
                a.static_mesh_component.set_material(0,self.art.mats[shade])
            self.skin=shade
        if self.last==tuple(move.pose):
            return
        self.last=tuple(move.pose)
        x,y,z=self.frame.world(*move.pose[:2])
        yaw=self.frame.angle(move.pose[2])
        for a,(dx,dy,dz),turn,pitch,roll in self.parts:
            u1,v=rotate(dx,dy,yaw)
            put(a,(x+u1,y+v,z+dz+CONFIG['lift']),yaw+turn,pitch,roll)

