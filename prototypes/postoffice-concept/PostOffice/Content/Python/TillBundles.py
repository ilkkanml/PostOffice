# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is a single stamp, small fan or large consignment legible before payment?
"""Read-only stamp display for the existing Gişe 1 tray and its sale animation."""
import math
from ShiftTillArt import TRAY

MODEL='/Game/Night/Quantities/SM_Stamps'
# Five paper faces and four independent thickness meshes. These slots remain
# world-space so the tray never moves with the clerk's camera.
FACES=233
BODIES=238


def delivered(data):
    """Exclude carried mail, remote shipments and stock reserved for a job."""
    known=tuple(data['store'].get('till',()))
    return sum(known)+len(data['raw'])+len(data.get('province',())),known


def layout(count,plain):
    """Return local X, Y, base rise, yaw, paper depth and a safe surface motif."""
    if count<=0:
        return ()
    motifs=[i for i,n in enumerate(plain[:4]) if n] or [0]
    if count<=5:
        return tuple((2.7*x,-.24*abs(x),.105*i,-7.*x,0.,motifs[i%len(motifs)])
                     for i in range(count) for x in [i-(count-1)*.5])
    stacks=min(4,(count+249)//250)
    heights=[]
    for i in range(stacks):
        sheets=min(250,count-250*i)
        h=4.55*((sheets-1)/249.)**.64
        heights.append(((i-(stacks-1)*.5)*6.5,(-.38,.47,-.08,.26)[i],0.,
                        (-3.9,2.8,-1.6,4.1)[i],h,motifs[i%len(motifs)]))
    return tuple(heights)


class Tray:
    """Use the original face for single-stamp offers. Bulk actors are pooled."""
    def __init__(self,paper,put,show):
        self.paper,self.put,self.show=paper,put,show
        self.parts=[]
        self.waiting=None
        self.parked=False
        self.mesh=None

    def clear(self):
        for actor,*_ in self.parts:
            self.show(actor,False)
        self.parts.clear()
        self.waiting=None

    def _prepare(self,g,c,count,plain):
        self.clear()
        if not count:
            return
        if count==1:
            g.prints.stack(self.paper,next((i for i,n in enumerate(plain[:4]) if n),0))
            self.parts.append((self.paper,0.,0.,0.,0.))
            return
        import unreal as u
        for i,(x,y,z,angle,h,motif) in enumerate(layout(count,plain)):
            if h:
                if self.mesh is None:
                    self.mesh=u.load_asset(MODEL)
                    if not self.mesh:
                        raise RuntimeError('Missing layered stamp mesh '+MODEL)
                body=c.pool('extra',BODIES+i)
                body.set_actor_enable_collision(False)
                sc=body.static_mesh_component
                sc.set_static_mesh(self.mesh)
                sc.set_material(0,self.mesh.get_material(0))
                body.set_actor_scale3d(u.Vector(1.,1.,h))
                self.parts.append((body,x,y,z+h*.5-.04,angle))
            top=c.pool('extra',FACES+i)
            top.set_actor_enable_collision(False)
            top.set_actor_scale3d(u.Vector(.056,.054,.0008))
            g.prints.stack(top,motif)
            self.parts.append((top,x,y,z+h,angle))

    def rest(self,g,c):
        """Refresh delivered stock only on a change in quantity or motif."""
        if not c or not hasattr(c,'pool'):
            return
        key=delivered(c.trade.data)
        if key==self.waiting:
            return
        self._prepare(g,c,*key)
        self.waiting=key
        self._pose(TRAY,180.,0.)

    def start(self,g,c,ticket,sample):
        """Remember the batch pose after the receipt itself is cancelled or settled."""
        self.parked=bool(self.waiting and self.waiting[0])
        if ticket and hasattr(c,'pool'):
            self._prepare(g,c,ticket['n'],ticket['plain'])
        else:
            # Standalone Studio and the original single-sample counter.
            self.clear()
            g.prints.stack(self.paper,sample)
            self.parts.append((self.paper,0.,0.,0.,0.))

    def _pose(self,center,yaw,pitch):
        """Carry each print and its body together on the same tilted plane."""
        a,b=math.radians(yaw-180.),math.radians(-pitch)
        ca,sa,cb,sb=math.cos(a),math.sin(a),math.cos(b),math.sin(b)
        for actor,x,y,z,turn in self.parts:
            dx=x*cb-z*sb
            pos=(center[0]+dx*ca-y*sa,center[1]+dx*sa+y*ca,center[2]+z*cb+x*sb)
            self.put(actor,pos,yaw+turn,pitch)
            self.show(actor,True)

    def present(self,amount):
        """Move from the player's side, or keep previously delivered stock on the tray."""
        if self.parked or amount==1.:
            self._pose(TRAY,180.,0.)
            return
        x,y,z=TRAY
        start=1.-amount
        self._pose((x-13*start,y-28*start,z+6.*math.sin(math.pi*amount)),180.+19.*start,-25.*start)

    def pay(self,progress):
        """Withdraw the entire display into the existing mechanical inlet."""
        if not self.parts:
            return
        if progress>=1.:
            self.clear()
            return
        x,y,z=TRAY
        self._pose((x,y+13*progress,z),180.,0.)
