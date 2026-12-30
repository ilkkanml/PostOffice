"""Gülseren B costume study for Blender, centimetres and X forward.

Body and legs share the floor reference of the walking solver. Sleeves use
the shoulder and elbow as pivots so reaching does not shift the jacket.
"""
from pathlib import Path
from math import cos, sin, tau, asin, exp
from importlib.util import spec_from_file_location, module_from_spec

import bpy
from mathutils import Vector

_ROOT = Path(__file__).resolve().parents[3]
_LIB = _ROOT / '.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python'
_SPEC = spec_from_file_location('_clothes_base', _LIB / 'ClerkUniform.py')
U = module_from_spec(_SPEC)
exec(compile(Path(_SPEC.origin).read_bytes(), _SPEC.origin, 'exec'), U.__dict__)
_SIDES = ((-1, 'L'), (1, 'R'))


def _material(key):
    return bpy.data.materials.get(key) or bpy.data.materials.new(key)


def _shoulder(pt):
    # Retain shirt fastener and joint heights while rolling the shoulder seam up
    # into the stand. Taper under the jaw where the head joins the neckline.
    x,y,z=pt
    w=min(1.,max(0.,(z-140.)/8.))
    w=w*w*(3.-2.*w)*min(1.,max(0.,(159.-z)/8.))
    return x,y,z+w*(2.42-.058*abs(y))


def _meshes(groups, name, pivot=(0., 0., 0.)):
    result = []
    for key, g in groups.items():
        mesh = bpy.data.meshes.new('Costume_' + name + '_' + key)
        mesh.from_pydata([Vector(_shoulder(pt))-Vector(pivot) for pt in g['vertices']], [], g['triangles'])
        if mesh.validate():
            raise ValueError('Invalid geometry ' + mesh.name)
        mesh.materials.append(_material(key))
        uv = mesh.uv_layers.new(name='Fabric')
        for p in mesh.polygons:
            p.use_smooth = True
        for loop in mesh.loops:
            x, y, z = mesh.vertices[loop.vertex_index].co
            if key == 'id':
                s = (y+13.6)/8.2
                uv.data[loop.index].uv = s, 1.-(138.75-z-.36*s)/5.2
            else:
                uv.data[loop.index].uv = (x*.84+y*.51)*.1, (z+y*.87-x*.14)*.1
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = pivot
        result.append(obj)
    return result


def _interp(z, rows):
    for a,b in zip(rows, rows[1:]):
        if z <= b[0]:
            return U._mix(a,b,max(0.,(z-a[0])/(b[0]-a[0])))[1:]
    return rows[-1][1:]


def _opening(z):
    return _interp(z, [(83,10.),(83.5,8.2),(85,6.5),(89,5.4),(108,4.5),
                       (117,4.2),(123,4.6),(130,5.25),(140,6.35),(149,5.67)])[0]


def _fall(y,z):
    return (.11*cos(1.3*y+.07*z)+.11*sin(.47*y-.32*z)
            +.15*sin(.87*z+.66*abs(y))*exp(-((z-111.)/6.)**2)
            +.21*cos(y*.57+.06*z)*exp(-((z-95.)/11.)**2))


def _cut(z):
    rx,ry,cx=_interp(z,U._COAT)
    # Leave the jacket off the moving thighs and clear the belt buckle.
    ease=_interp(z,[(83,1.),(92,1.),(98,.83),(104,.65),
                    (108,.58),(112,.31),(117,.12),(122,0.)])[0]
    return rx+1.97*ease,ry+1.96*ease,cx+.97*ease


def _front(y,z,h=0.):
    rx,ry,cx=_cut(z)
    w=max(0.,1.-abs(y/ry)**2.36)**(1./2.36)
    return cx+w*(rx+U._drape(y,z)+_fall(y,z))+h


def _overlay(c,key,side,stations,h,columns=9,profile=None):
    rows=[]
    for z,a,b in stations:
        row=[]
        for i in range(columns):
            t=i/(columns-1.)
            y=side*(a+(b-a)*t)
            height=h+(profile(t,z) if profile else 0.)
            row.append((_front(y,z,height),y,z))
        rows.append(row if side>0 else row[::-1])
    c.patch(key,rows)
    return rows


def _jacket(c):
    # A single continuous open shell with separate rolled edges at the fronts.
    shell=[]
    zs=sorted({r[0] for r in U._COAT} | set(range(84,148,2)) | {83.2,84.5,87})
    for z in zs:
        rx,ry,cx=_cut(z)
        a0=asin((_opening(z)/ry)**1.18)
        row=[]
        for i in range(61):
            a=a0+(tau-2*a0)*i/60.
            w=U._pow(cos(a),2/2.36)
            y=ry*U._pow(sin(a),2/2.36)
            x=cx+rx*w+(U._drape(y,z)+_fall(y,z))*abs(w)
            row.append((x,y,z))
        shell.append(row)
    # The jacket turns inward at the trapezius beneath the ivory collar.
    rim=[]
    for i in range(61):
        a=1.15+(tau-2.3)*i/60.
        rim.append((3.2+6.12*cos(a),6.12*sin(a),150.06))
    shell.append(rim)
    c.patch('sleeve',shell)
    # Turned edge of lining is visible from above the chest.
    lining=[[(x*.954,y*.983,z) for x,y,z in row] for row in shell]
    c.patch('pants',[r[::-1] for r in lining])
    c.patch('sleeve',[shell[-1],lining[-1]])
    c.patch('sleeve',[lining[0],shell[0]])
    c.cord('lapel',shell[0],.082)
    for s,_ in _SIDES:
        edge=[row[0 if s>0 else -1] for row in shell]
        c.cord('lapel',edge,.14,7)
        c.patch('lapel',[[pt,(pt[0]-.68,*pt[1:])][::s] for pt in edge])
        # Soft roll at the inner lapel, with a cut notch and sewn edge.
        lapel=_overlay(c,'lapel',s,[
            (116,4.23,4.50),(120,4.39,5.89),(124,4.72,7.38),
            (128,5.,9.0),(130,5.3,10.1),(133,5.61,11.52),
            (136,5.94,12.25),(138,6.17,12.95),(138.9,6.25,13.16),
            (139.42,6.28,9.09),(140.1,6.33,11.14),
            (142,6.2,10.3),(145,6.,8.98),(147,5.86,7.87),(148.7,5.73,6.24)],
            .30,11,lambda t,z: .43*sin((.09+.91*t)*tau*.5)*(1-t*.64))
        c.cord('seam',[r[-1 if s>0 else 0] for r in lapel],.065)
        dart=[]
        for z in range(87,134,2):
            y=s*(9.5+.1*abs(z-113))
            dart.append((_front(y,z,.074),y,z))
        c.cord('lapel',dart,.061)
        pocket=[]
        for k in range(7):
            row=[]
            for i in range(16):
                t=i/15.
                y=s*(6.7+10.*t)
                z=97.63-2.25*t+.65*k
                row.append((_front(y,z,.24+.37*(1.-k/6.)),y,z))
            pocket.append(row[::s])
        c.patch('lapel',pocket)
        c.cord('pants',pocket[0],.115)
        c.cord('seam',pocket[-1],.09)
        for z in (108,118.4):
            y=s*(_opening(z)+1.03)
            x=_front(y,z,.28)
            if s==-1:
                _button(c,'sole',x,y,z,.83)
            else:
                c.cord('pants',[(x-.07,y+i*.25,z) for i in range(-3,4)],.097)


def _button(c,key,x,y,z,r):
    rings=[]
    for dx,rr in ((-.14,.77),(.06,1),(.18,.94),(.21,.77),(.163,.56),(.15,.13)):
        rings.append([(x+dx,y+r*rr*cos(tau*i/16),z+r*rr*sin(tau*i/16)) for i in range(16)])
    c.surface(key,rings)
    for s in (-1,1):
        c.cord('pants' if key=='cuff' else 'seam',
               [(x+.169,y+.12*s,z+.115*t) for t in (-1,1)],.047)


def _shirt(c):
    # One inset shell carries the placket. Keep collar leaves off the chest.
    def crumple(y,z):
        return .19*sin(1.61*y+.078*z)+.28*sin(1.57*z+.54*y)*exp(-((z-111.)/4.)**2)
    def blouse(y,z):
        return U._front(y,z,-.45+crumple(y,z)) + _fall(y,z)
    shirt=[]
    for z in range(107,149):
        half=min(_opening(z)+2.3,7.5)
        shirt.append([(blouse(i*half/13,z),i*half/13,z) for i in range(-13,14)])
    c.patch('cuff',shirt)
    seam=[]
    for z in range(108,138):
        y=-1.26+.085*sin(z*.25)
        seam.append((blouse(y,z)+.055,y,z))
    c.cord('cuff',seam,.105)
    for z in (111.6,119.9,128.2,136.5):
        _button(c,'cuff',blouse(.1,z)+.14,.1,z,.49)
    _overlay(c,'hand',1,[(137,-.15,.12),(139,-1.1,1.3),(142,-2.26,3.04),
                         (144,-3.1,3.76),(146.5,-3.82,4.06),(148.6,-4.,4.3)],.053)
    for s,_ in _SIDES:
        collar=_overlay(c,'cuff',s,[(137.15,.1,.36),(139,.85,2.7),(140,1.52,4.9),
            (142,2.25,6.38),(144,3.,6.60),(146,3.55,6.31),
            (147.6,3.88,6.05),(148.7,4.02,5.64)],.52,9,
            lambda t,z:.35*sin(t*tau*.5)+.32*cos(t*tau*.5))
        c.cord('cuff',[r[0 if s>0 else -1] for r in collar],.08)
    collar=[]
    for z,r in ((145,7.6),(147,7.3),(149,6.47),(151,6.25)):
        collar.append([(3.15+r*cos(1.15+i*(tau-2.3)/32),r*sin(1.15+i*(tau-2.3)/32),z)
                       for i in range(33)])
    c.patch('cuff',collar)
    c.cord('cuff',collar[-1],.12)
    for s in (-1,1):
        c.patch('cuff',[[r[0 if s>0 else -1],(r[0][0]+.7,s*4.23,r[0][2]-.42)][::-s]
                        for r in collar])


def _waist(c):
    # Upper trousers bridge the hip joints beneath the open jacket.
    def tube(key,settings):
        c.surface(key,[[(dx+rx*U._pow(cos(tau*i/48),.86),ry*U._pow(sin(tau*i/48),.86),z)
                        for i in range(48)] for z,dx,rx,ry in settings])
    tube('pants',[(85,-1.,8.6,16.2),(89,-.72,10.3,18.3),(93,-.74,11.2,19.36),
                  (99,-1.,11.8,19.2),(104,-1.,11.22,18.6),(108,-1.,10.86,17.2)])
    tube('shoe',[(104.6,-1,11.32,17.22),(104.79,-1,11.51,17.5),
                 (107.57,-1,11.38,17.36),(107.73,-1,11.17,17.2)])
    c.cord('seam',[(10.8,y,z) for y,z in ((-2,104.65),(2,104.65),(2.18,104.89),
           (2.18,107.5),(1.97,107.74),(-1.97,107.74),(-2.18,107.5),(-2.18,104.89),(-2.,104.65))],.18,8)
    c.cord('seam',[(10.87,y,106.2) for y in (2.17,-.34)],.12)
    c.cord('pants',[(10.78,-3.3,z) for z in (104.24,108.04)],.33)
    c.cord('pants',[(10.2-.023*(z-96.)**2,.33,z) for z in range(90,105)],.13)


def _badge(c):
    c.patch('id',[[U._badge(u,v) for u in (0,1)] for v in (1,0)])
    border=[(-.014,-.02),(1.014,-.02),(1.014,1.02),(-.014,1.02),(-.014,-.02)]
    c.cord('brass',[U._badge(u,v) for u,v in border],.085,8)
    c.patch('ink',[[U._badge(u,v,.02) for u in (.37,.63)] for v in (.05,-.16)])
    c.cord('brass',[U._badge(u,-.04,.16) for u in (.4,.6)],.095,8)

def _neck(c):
    rows=[]
    for z,x,rx,ry in ((140,.3,8.7,9.6),(143,.9,8.2,8.5),(146,2.,7.1,6.73),
        (148,2.85,6.4,6.14),(150,3.84,5.92,5.58),(152,4.48,5.61,5.19),
        (154,5.,5.41,5.13),(156,5.64,5.,5.1),(159,6.11,4.6,5.),(161,6.5,4.3,4.84)):
        rows.append([(x+rx*cos(i*tau/32),ry*sin(i*tau/32),z) for i in range(32)])
    c.surface('hand',rows)


def _arm(c,s,forearm):
    # Extra turning ease at back of elbow and pinched folds at the elbow pit.
    sections = ([(86.1,4.79,4.36),(86.46,4.91,4.42),(87.6,4.81,4.32),
                 (90,4.77,4.22),(93,4.85,4.23),(96,5.1,4.42),(100,5.34,4.77),
                 (103,5.4,4.92),(105,5.29,4.78),(106.7,5.62,4.91),(107.63,5.3,4.46),
                 (109.18,5.67,4.85),(110,5.3,4.57),(112,5.2,4.69),(113.6,4.74,4.11),
                 (115.21,3.71,3.36),(116.52,2.1,2.)] if forearm else
                [(107.2,1.98,1.8),(109,4.2,3.63),(110.24,4.86,4.46),(111.63,5.29,4.9),
                 (113.26,5.58,4.99),(114.5,5.33,4.82),(115.6,5.65,4.97),
                 (117.44,5.69,5.07),(119,5.97,5.23),(121,5.82,5.27),(124,6.11,5.31),
                 (128,6.4,5.54),(133,6.81,5.77),(137,7.02,6.07),(140,6.72,5.86),
                 (142,6.1,5.42),(143.56,5.03,4.85),(145.03,3.18,3.2),
                 (145.52,1.14,1.31)])
    rows=[]
    for z,rx,ry in sections:
        t=(z-112.)/32.
        x=-(z-112.)*6/28 if forearm else 2*t-1.93*max(0.,t-.68)*3.2
        y=s*(24-(z-112.)/28 if forearm else 24-4*t-2.1*max(0.,t-.78)*4.3)
        row=[]
        for i in range(32):
            a=tau*i/32.
            ease=exp(-((z-112)/6.5)**2)
            fold=.43*cos(1.8*z+2.44*sin(a+s*.8))*ease
            fold+=.128*sin(5*a+.21*z+s*.2)+.062*sin(8*a-.18*z)
            bias=-.66*cos(a)*exp(-((z-86.)/5)**2)
            row.append((x+(rx+fold)*cos(a),y+(ry+fold)*sin(a),
                       z+.6*sin(2*a)*ease+bias))
        rows.append(row)
    c.surface('sleeve',rows)
    c.cord('lapel',[r[8 if s>0 else 24] for r in rows],.077)
    if forearm:
        c.cord('lapel',rows[1]+rows[1][:1],.114)
        for i in (2,3,4):
            x,y,z=rows[i][9 if s>0 else 23]
            axis=Vector((-.23,s,0.)).normalized()
            side=Vector((1.,s*.23,0.)).normalized()
            disk=[]
            for h,r in ((-.09,.47),(.12,.56),(.24,.46)):
                disk.append([tuple(Vector((x,y,z))+axis*h+
                          side*(r*cos(i*tau/12))+Vector((0.,0.,-s*r*sin(i*tau/12))))
                          for i in range(12)])
            c.surface('sole',disk)


def build():
    """Return costume mesh groups keyed by the bind-pose pivots used in Unreal."""
    c=U._Cut()
    _jacket(c)
    _shirt(c)
    _waist(c)
    _badge(c)
    result={'body':_meshes(c.groups,'body')}
    c=U._Cut()
    _neck(c)
    result['neck']=_meshes(c.groups,'neck')
    for s,side in _SIDES:
        for forearm,base in ((False,(2,20*s,144)),(True,(0,24*s,112))):
            c=U._Cut()
            _arm(c,s,forearm)
            key=('fore' if forearm else 'upper')+side
            result[key]=_meshes(c.groups,key,base)
        for suffix in ('','Shin','Shoe'):
            key=('left' if s<0 else 'right')+suffix
            result[key]=_meshes(U.build(key),key)
    return result


def lettering():
    """Return Blender-only raised type. Engine uses the existing UV badge shader."""
    curve=bpy.data.curves.new('ArchiveTag','FONT')
    for path in (Path('C:/Windows/Fonts/arialbd.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')):
        if path.exists():
            curve.font=bpy.data.fonts.load(str(path),check_existing=True)
            break
    curve.body='MÜZE ARŞİVİ'
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.resolution_u=3
    tmp=bpy.data.objects.new('Museum Label',curve)
    bpy.context.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    mesh=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    tmp.hide_viewport=True
    tmp.hide_render=True
    # Keep the editable type source in the file but out of the mannequin.
    mesh.materials.append(_material('ink'))
    minx=min(v.co.x for v in mesh.vertices)
    maxx=max(v.co.x for v in mesh.vertices)
    for v in mesh.vertices:
        u=.088+.824*(v.co.x-minx)/(maxx-minx)
        v.co=U._badge(u,.52-1.81*v.co.y/(maxx-minx),.048)
    mesh.update()
    label=bpy.data.objects.new('Costume_BadgeText',mesh)
    bpy.context.collection.objects.link(label)
    return [label]
