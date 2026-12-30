"""Gülseren B portrait study. +X front, Z up, centimetres. All UVs are Blender UVs."""
from math import sin, cos, exp, pi, tau, sqrt
from random import Random
import bpy
from mathutils import Vector

# Height, facial plane, occiput, half breadth, temple depth. Eye plane z = 0.
_SECTIONS = (
    (-12,-2.5,-2.55,.15,-2.52), (-11.6,-.6,-6,2.1,-3),
    (-10.9,.32,-8,3.6,-3.7), (-9.7,.72,-10.5,4.8,-4.7),
    (-8.6,.76,-12.1,5.4,-5.6), (-7,1.64,-13.7,5.85,-6.6),
    (-5.,1.02,-15.,6.14,-6.8),(-3,.79,-16.35,6.53,-7.1),
    (-1.7,.63,-17.2,6.8,-7.3), (0,.38,-17.6,6.73,-7.6),
    (1.7,.71,-17.75,6.84,-7.8),(3.8,.57,-17,6.93,-7.86),
    (6.,.1,-15.85,6.63,-7.7), (8.,-1.28,-14.4,5.72,-7.4),
    (9.5,-3.5,-12,3.84,-7.4), (10.4,-5.6,-9.5,1.76,-7.4),
    (10.65,-7.45,-7.55,.1,-7.5)
)

# Cross sections from the leftmost portrait frame. Surface UVs follow the
# tilted eye line; the hand measured margins keep window light off the jaw.
_PLATE = (
    (-12,340,379,416),(-11.5,320,382,430),(-10.6,292,380,453),
    (-9.7,266,380,466),(-8,245,377,474),(-7,241,375,476),
    (-5,228,368,476),(-3.6,220,363,476),(-1.6,213,351,471),
    (0,213,347,466),(2,217,336,454),(5,218,327,444),
    (7,223,310,422),(11,263,288,340)
)


def _at(rows,z):
    for k,(a,b) in enumerate(zip(rows,rows[1:])):
        if z <= b[0]:
            p,q = rows[max(k-1,0)],rows[min(k+2,len(rows)-1)]
            d = b[0]-a[0]
            t = max(0.,(z-a[0])/d)
            def cubic(i):
                m = d*(b[i]-p[i])/(b[0]-p[0])
                n = d*(q[i]-a[i])/(q[0]-a[0])
                return a[i]+t*(m+t*(3*(b[i]-a[i])-2*m-n+t*(2*(a[i]-b[i])+m+n)))
            return tuple(cubic(i) for i in range(1,len(a)))
    return rows[-1][1:]


def _face(y,z):
    a = abs(y)
    def g(x,h,w,d):
        return exp(-((a-x)/w)**2-((z-h)/d)**2)
    # Nasal root, bridge and tip, wings, alar creases, columella.
    x = 1.23*g(0,-1.76,.97,2.76)+1.61*g(0,-3.55,1.19,1.19)
    x += .83*g(1.11,-3.99,.57,.53)-.24*g(1.77,-4.18,.22,.48)
    x += .34*g(0,-4.53,.38,.42)-.25*g(1.03,-4.41,.4,.19)
    # Orbital ridge, inner corner, cheek and lid.
    h = -.13*((a-3.18)/1.53)**2+.05*(a-3.18)
    x += .37*g(3.13,1.76,1.87,.71)-.69*g(3.04,.2,2.15,1.12)
    x += .41*g(3.16,h,1.14,.65)+.13*g(3.14,h+.47,1.28,.16)
    x -= .105*g(3.17,h+.74,1.2,.14)+.12*g(3.2,-.91,1.45,.22)
    x += .74*g(4.17,-2.45,2.04,1.83)+.31*g(3.07,-4.59,1.35,1.43)
    x -= .2*g(1.5-.41*(z+4),-5.6,.27,1.49)
    # Cupid's bow, philtrum, parted lip line and mental crease.
    line = -7.13+.073*a*a
    x += .17*g(.33,-5.46,.25,.74)+.42*g(.55,line+.44,1.32,.35)
    x -= .22*g(0,line,2.46,.13)+.28*g(2.68,-6.69,.45,.58)
    x += .46*g(0,line-.44,1.74,.36)-.21*g(0,-8.34,1.56,.33)
    return x


def _head(t,z,detail=True):
    f,b,w,m = _at(_SECTIONS,z)
    c = cos(t)
    y = w*sin(t)
    x = m+(f-m)*c**1.1 if c>=0 else m+(b-m)*(-c)
    if detail and c>0:
        x += _face(y,z)*min(1,c*4)
    return Vector((x,y,z+167.52))


def _uv(x,y):
    return x/1536,1-y/1024


def _skin_uv(t,z):
    l,mid,r = _at(_PLATE,z)
    s = sin(t)
    if cos(t)<0:
        s *= 1-.06*cos(t)**2
    u = mid+s*(r-mid if s>0 else mid-l)
    if s<0.:
        margin = 5+28*exp(-((z+7.5)/3.9)**2)
        u += margin*s*s
        u -= 4.5*s*(1-abs(s))*exp(-((z+4)/3.5)**2)
    v = 258-19.43*z-.163*(u-mid)
    # Pull the tip toward the reference landmarks without projecting the
    # bright background on the ears or the line of the jaw.
    return _uv(u,min(v,484.5-.00087*(u-379)**2))


class _Mesh:
    def __init__(self):
        self.points,self.uv,self.polys = [],[],[]

    def grid(self,rows,columns,func,reverse=False,caps=True):
        start = len(self.points)
        for j in range(rows):
            for i in range(columns):
                p,uv = func(i*tau/columns,j/(rows-1))
                self.points.append(p)
                self.uv.append(uv)
                if j:
                    a = start+j*columns+i
                    b = start+j*columns+(i+1)%columns
                    face=(a-columns,b-columns,b,a)
                    self.polys.append(face[::-1] if reverse else face)
        if caps:
            lo = tuple(range(start,start+columns))
            hi = tuple(range(len(self.points)-columns,len(self.points)))
            self.polys.extend([lo if reverse else lo[::-1],hi[::-1] if reverse else hi])

    def finish(self,name,material,profile=None):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.polys)
        mesh.update()
        mesh.materials.append(material)
        uv=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:
            uv.data[loop.index].uv=self.uv[loop.vertex_index]
        for p in mesh.polygons:
            p.use_smooth=True
            if profile and p.index < len(profile) and profile[p.index]:
                for j in p.loop_indices:
                    x,_,z=mesh.vertices[mesh.loops[j].vertex_index].co
                    h=z-167.52
                    u=1191-12*x-.27*h
                    v=149-11.92*h
                    uv.data[j].uv=_uv(min(1390,u),min(v,272.0))
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)


def _skin(material):
    m = _Mesh()
    def surface(t,u):
        z = -12+22.65*u
        # Allocate more samples to the front half.
        angle = t-.45*sin(t)
        return _head(angle,z),_skin_uv(angle,z)
    m.grid(112,108,surface)
    # Use the side panel of the same plate beyond the temples, splitting
    # layer-zero loop UVs only. Preserve both hemispheres on the same mesh.
    profile=[]
    for face in m.polys:
        x,y,z=sum((m.points[i] for i in face),Vector((0,0,0)))/len(face)
        profile.append(x< -6.79 if z>161 else x< -6.7+(161-z)*.41)
    for side in (-1,1):
        def ear(t,u):
            h = 2*u-1
            r = sqrt(max(.001,1-h*h))
            dx = r*cos(t)
            dy = r*sin(t)
            x = -7.71+1.68*dx-.54*h
            z = -1.95+3.0*h
            rim = .17*exp(-((sqrt(dx*dx+h*h)-.81)/.12)**2)
            bowl = -.36*exp(-((dx-.1)/.47)**2-((h-.05)/.6)**2)
            y = side*(6.39+.97*dy-.27*dx+rim+bowl)
            uv = _uv(1320-20*dx+5*h,180.5-36*h)
            return (x,y,167.52+z),uv
        m.grid(30,24,ear,reverse=side<0)
    m.finish('B_Head',material,profile)

def _coat(t,v):
    k = abs((t+pi)%tau-pi)
    edge = (6.65-.88*exp(-(k/.28)**2)-.86*sin(k*2.3)**2
            -6.4/(1+exp(-11*(k-1.005)))
            -7.43/(1+exp(-8*(k-1.77)))+.11*sin(11*t)+.13*sin(6*t))
    z = edge+(10.64-edge)*v
    p = _head(t,z,False)
    outward = Vector((p.x+8,p.y*1.25,z*.97)).normalized()
    fringe = min(1.,.21+v*7.)
    wave = .12*sin(t*12+4*v)+.11*cos(t*7-v*6)
    depth = fringe*(1.04+.74*max(0,cos(t))*sin(pi*v)+wave)*(1-v**7)+v**7
    return p+outward*depth,outward


def _lock(m,route,w,n=24,detail=5):
    points = [route(i/n) for i in range(n+1)]
    axes = []
    right = Vector((0,0,1))
    for j in range(n+1):
        d = (points[min(j+1,n)]-points[max(0,j-1)]).normalized()
        if abs(d.dot(right))>.999:
            right = Vector((0,1,0))
        left = d.cross(right).normalized()
        right = left.cross(d).normalized()
        axes.append((right,left))
    def tube(t,v):
        j = round(v*n)
        a,b = axes[j]
        r = w*(.085+.915*sin(v*pi)**.5)
        return points[j]+r*(a*cos(t)+b*sin(t)),(t/tau,v)
    m.grid(n+1,detail,tube)


def _hair(mats):
    rng = Random(712)
    hair = [_Mesh() for _ in mats]
    hair[0].grid(32,84,lambda t,v:(_coat(t,v)[0],(t/tau,v)),caps=False)
    for side in (-1,1):
        for i in range(23):
            f = i/23
            start = .03+1.76*f+rng.uniform(-.045,.045)
            phase = rng.random()*tau
            def arc(v,delta=0):
                t = side*(start+(pi-start)*v**1.35+.042*sin(v*16+phase)+delta)
                u = .018+(1.-.72*f)*sin(pi*v)**.84
                u += .025*sin(v*17+phase)-delta*.38
                p,normal = _coat(t,max(.01,min(.999,u)))
                return p+normal*(-.055+delta*2.64+.06*sin(phase+v*21))
            _lock(hair[0],arc,.19+.135*rng.random(),29,6)
            _lock(hair[1],lambda v:arc(v,.061),.059,29)
            if i%3==0:
                _lock(hair[2],lambda v:arc(v,.15),.023,24,4)
        for i in range(7):
            phase = rng.random()
            def temple(v):
                x=-5.6+.78*sin(v*13+phase)-1.8*v+phase
                y=6.54+.54*sin(3*v)+.44*cos(9*v+phase)+phase*.55
                z=171.5-(10.4+phase*4.8)*v
                return Vector((x,side*y,z))
            _lock(hair[i%2],temple,.038+.065*phase,23)
    center = Vector((-17.35,-.36,162.86))
    def bun(t,a,depth=0.):
        r = 1+depth+.026*cos(t*6+2*a)
        return center+Vector((4.45*r*cos(a)*cos(t),4.84*r*cos(a)*sin(t),4.32*r*sin(a)))
    hair[0].grid(18,28,lambda t,v:(bun(t,(v-.5)*3.12),(t/tau,v)))
    for i in range(23):
        start = tau*i/23
        def twist(v,offset=0):
            return bun(start+v*2.97+.21*cos(6*v+start)+offset,(v-.5)*2.89,offset*.91)
        _lock(hair[0],twist,.4,20,7)
        _lock(hair[1],lambda v:twist(v,.096),.08,20)
        if i%5==0:
            _lock(hair[2],lambda v:twist(v,.124),.026,20,4)
    for obj,mat in zip(hair,mats):
        obj.finish(mat.name+'_locks',mat)


def _material(tag,color,roughness):
    mat=bpy.data.materials.new('B_'+tag)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=mat.diffuse_color
    bsdf.inputs['Roughness'].default_value=roughness
    bsdf.inputs['Specular IOR Level'].default_value=.2
    return mat


def build(refpath):
    """Create a portrait head in the current collection from the B concept plate."""
    portrait=_material('Portrait',(.42,.192,.119),.65)
    nodes=portrait.node_tree.nodes
    sampler=nodes.new('ShaderNodeTexImage')
    sampler.image=bpy.data.images.load(str(refpath),check_existing=True)
    if not sampler.image.packed_file:
        sampler.image.pack()
    sampler.location=(-400,310)
    portrait.node_tree.links.new(sampler.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
    _skin(portrait)
    _hair([_material('Chestnut',(.021,.011,.008),.66),
           _material('Auburn',(.055,.03,.019),.64),
           _material('Silver',(.205,.162,.125),.53)])
