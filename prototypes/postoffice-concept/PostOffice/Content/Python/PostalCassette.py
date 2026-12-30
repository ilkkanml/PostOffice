# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one physical cassette keep its identity across the three mounts?
"""One shared, centred 20 × 14 × 6 cm asset. Only the caller supplies its pose."""
from functools import lru_cache

ROOT='/Game/Night/Cassette/'
MODEL=ROOT+'SM_PulKaseti'
DEPTH,WIDTH,HEIGHT=14.,20.,6.


@lru_cache(maxsize=1)
def _model():
    import unreal as u
    mesh=u.load_asset(MODEL)
    if not mesh:
        raise RuntimeError('Build the postal cassette with BakeCassette.py')
    return mesh


def fit(actor,*,window=False):
    """Bind a pooled actor at physical scale, replacing any previous material override."""
    import unreal as u
    mesh=_window('Sight') if window else _model()
    comp=actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_material(0,mesh.get_material(0))
    actor.set_actor_scale3d(u.Vector(1.,1.,1.))
    actor.set_actor_enable_collision(False)


BED=-1.44


def depth(count,cap):
    """Clearance beneath the back label in cm. One sheet first, then true fill."""
    return .076+3.87*min(1.,count/max(1,cap)) if count>0 else 0.


def wells(count,cap):
    """Fill the back three pockets first. The front row indicates the second half."""
    limit=max(1,cap)
    return max(0,min(6,count,(6*count+limit-1)//limit))


def held(data):
    if data['hand']:
        box=data.get('transit',{}).get(str(data['hand'][0]['id']))
        if box and not box.get('bag'):
            return box['n'],box['cap']


def rack_view(queue,loading=0):
    """The last box is filling, while older sealed boxes await dispatch below it."""
    boxes=[box for box in queue[loading:] if not box.get('bag')]
    if boxes:
        return len(boxes),boxes[-1]['n'],boxes[-1]['cap']
    return (0 if loading else 1),0,1


@lru_cache(maxsize=7)
def _window(name):
    import unreal as u
    mesh=u.load_asset('/Game/Night/Quantities/SM_'+name)
    if not mesh:
        raise RuntimeError('Quantity asset unavailable '+name)
    return mesh


def insert(actor,n,cap):
    """The six wells have neutral postal prints, independent of unchecked IDs."""
    import unreal as u
    mesh=_window('Load'+str(wells(n,cap)))
    h=depth(n,cap)
    comp=actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_material(0,mesh.get_material(0))
    actor.set_actor_enable_collision(False)
    actor.set_actor_scale3d(u.Vector(1.,1.,h))
    return BED+h/2


class Rack:
    """One upper open tray and up to three queued cases, independent of stamp count."""
    def __init__(self,art,origin,centre,yaw):
        from CounterTrade import CONFIG
        from ShiftRoute import show
        self.origin,self.centre,self.yaw=origin,centre,yaw
        self.shells=[]
        self.last=None
        self.sliding=False
        for _ in range(CONFIG['maxBoxes']):
            a=art._actor()
            if a is not None:
                show(a,False)
                self.shells.append(a)
        self.paper=art._actor()
        if self.paper is not None:
            show(self.paper,False)
        if self.shells:
            art.pickups[origin,'case']=(self.shells[0],)

    def update(self,c):
        from ShiftRoute import show,put
        # Layout previews have neither a live trade queue nor delivery robots.
        if not hasattr(c,'trade'):
            if self.shells and self.last is None:
                fit(self.shells[0])
                put(self.shells[0],self.centre,self.yaw)
                show(self.shells[0],True)
                self.last=(1,0,1)
            return
        q=c.trade.data['out'].get(self.origin,[])
        loading=getattr(c.seller.art,'lifting',{}).get(self.origin,0)
        view=rack_view(q,loading)
        if self.sliding and not q:
            view=(0,0,1)
        if self.last==view:
            return
        size,n,cap=view
        x,y,z=self.centre
        if self.last is None or size!=self.last[0]:
            for i,a in enumerate(self.shells):
                show(a,i<size)
                if i<size:
                    fit(a,window=i==size-1)
                    put(a,(x,y,z+i*HEIGHT),self.yaw)
        if self.paper is not None:
            show(self.paper,n>0 and size<=len(self.shells))
            if n and size<=len(self.shells):
                h=insert(self.paper,n,cap)
                put(self.paper,(x,y,z+(size-1)*HEIGHT+h),self.yaw)
        self.last=view

