"""Postal service robots. Centimetres, +X ahead, Z up, Y mirrored at export.
Rooted body, shoulder, neck and wheel axes stay editable in the Blender scene.
"""
import argparse
import json
import math
import sys
from math import pi, cos, sin, radians, sqrt
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from press import _finish, _solid

# Each surface has a physical pigment, roughness and metal fraction, in addition
# to a small local variation, microrelief and optional pilot lamp strength.
SURFACES={
    'Jade': ('245552',.36,.18,.18,.20,0),
    'Oxblood': ('87392B',.39,.15,.21,.22,0),
    'Night': ('192929',.36,.35,.16,.17,0),
    'Rubber': ('1D2021',.72,.01,.17,.28,0),
    'Tread': ('282B2B',.64,.02,.19,.22,0),
    'Brass': ('B18B54',.33,.78,.24,.15,0),
    'Edge': ('D5AB70',.27,.79,.18,.10,0),
    'Oxide': ('785336',.42,.69,.22,.17,0),
    'Steel': ('717E7E',.28,.85,.16,.13,0),
    'Black': ('101618',.53,.22,.15,.2,0),
    'Ivory': ('D6C09A',.39,.11,.12,.15,0),
    'Lens': ('122A35',.19,.38,.06,.017,0),
    'Aperture': ('060F15',.14,.13,.055,.009,0),
    'Cyan': ('458F99',.25,.23,.07,.02,.21),
    'Amber': ('C88548',.26,.2,.07,.02,.28),
    'Pilot': ('ACDED9',.31,.14,.055,.04,1.65),
    'Ready': ('6CD5AE',.32,.12,.06,.06,1.12),
    'Etch': ('A67F4D',.48,.42,.21,.16,0),
    'Parchment': ('CCAF85',.82,.01,.14,.15,0),
    'Bone': ('DDCDAF',.84,.01,.13,.16,0),
}
MATS={}
PARTS={}
MOUNTS={}
GEO={}
F=Matrix.Diagonal((1.,-1.,1.,1.))


def vec(p):
    return Vector((p[0],-p[1],p[2]))


def mount(name,p):
    """Create a named local frame for a rigid assembly."""
    global layer,joint
    layer=bpy.data.collections.new(name)
    source.children.link(layer)
    joint=bpy.data.objects.new(name+' pivot',None)
    joint.empty_display_type='PLAIN_AXES'
    joint.empty_display_size=3.
    layer.objects.link(joint)
    joint.location=vec(p)
    MOUNTS[name]=joint
    PARTS[name]=[]


def add(name,data,m,p,rotation=None):
    ob=bpy.data.objects.new(name,data)
    layer.objects.link(ob)
    if len(data.materials)==0:
        data.materials.append(MATS[m])
    ob.parent=joint
    ob.location=vec(p)-joint.location
    if rotation is not None:
        ob.rotation_euler=rotation.to_euler()
    PARTS[layer.name].append(ob)
    return ob


def R(axis,degrees):
    return Matrix.Rotation(radians(degrees),3,axis)


def block(name,p,d,m,r=.14,e=.045,s=3,axis='Z',turn=None):
    # The extrusion axis is independent of the profile radius.
    if axis=='X':
        size=(d[2],d[1],d[0])
        rot=R('Y',90)
    elif axis=='Y':
        size=(d[0],d[2],d[1])
        rot=R('X',90)
    else:
        size=d
        rot=Matrix.Identity(3)
    key=(tuple(size),r,e,s,m)
    if key not in GEO:
        GEO[key]=_solid(name,size,r,e,s)
    return add(name,GEO[key],m,p,turn@rot if turn is not None else rot)


def pin(name,p,dia,length,m,axis='Y',s=4,e=.04):
    dims=[dia]*3
    dims['XYZ'.index(axis)]=length
    return block(name,p,dims,m,dia*.5,e,s,axis)


def link(name,a,b,w,thick,m,r=.32,e=.07):
    """Rounded rigid link between actual bearings."""
    d=vec(b)-vec(a)
    mid=tuple((x+y)*.5 for x,y in zip(a,b))
    return block(name,mid,(w,thick,d.length),m,r,e,3,'Z',d.to_track_quat('Z','Y').to_matrix())


def glass(name,p,r,sag,mat):
    """Concentric convex lens with split-free radial normals."""
    v=[(sag,0,0)]
    faces=[]
    for i in range(1,6):
        a=i/5
        for k in range(32):
            t=k*pi/16
            v.append((sag*(1-a*a),r*a*cos(t),r*a*sin(t)))
            l=(i-1)*32+1
            j=l+k
            q=l+(k+1)%32
            faces.append((0,j,q) if i==1 else (j-32,j,q,q-32))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],faces)
    mesh.update()
    for f in mesh.polygons:
        f.use_smooth=True
    return add(name,mesh,mat,p)


def wheel(side):
    y=16.75*side
    mount('Tyre'+('L' if side<0 else 'R'),(0,y,8.5))
    def hub(d,t,off,m,n='Hub',s=5):
        pin(n,(0,y+off*side,8.5),d,t,m,'Y',s,.11)
    hub(16.24,5.32,0,'Rubber','Vulcanised tyre',10)
    for j in range(24):
        a=2*pi*j/24.
        block('Shoulder lug',(8.25*sin(a),y,8.5+8.25*cos(a)),(1.39,4.66,.5),
              'Tread',.21,.075,1,turn=R('Y',j*15)@R('Z',side*9))
    hub(13.3,.27,2.62,'Tread','Sidewall')
    hub(11.75,.27,2.73,'Black')
    hub(10.96,.34,2.87,'Steel')
    hub(10.29,.34,3.06,'Night')
    hub(8.23,.34,3.21,'Oxide')
    hub(7.77,.28,3.32,'Brass')
    hub(5.85,.28,3.46,'Night')
    hub(3.64,.31,3.59,'Edge')
    hub(2.32,.31,3.73,'Steel','Axle end',2)
    for j in range(6):
        a=2*pi*j/6
        pin('Nut',(3.43*sin(a),y+3.48*side,8.5+3.43*cos(a)),.57,.28,'Edge','Y',2)


def chassis(role,c):
    mail=role=='Mail'
    mount(role+'Body',(0,0,0))
    block('Underframe',(0,0,10.2),(43,27,8.7),'Night',4.1,.81,6)
    for x in (-12,12):
        pin('Axle',(x,0,8.5),4.6,34,'Steel')
    block('Rubber skirt',(0,0,14.65),(45,27,2.6),'Rubber',4.2,.68,7)
    block('Drawn pan',(0,0,19.81),(44,27.7,9.46),c,4,.88,7)
    block('Fender shadow',(0,0,18.02),(45.55,33.5,1.3),'Night',5.2,.44,7)
    block('Fender',(0,0,19.42),(45.7,34,2.23),c,5.2,.67,7)
    block('Rolled rim',(0,0,20.52),(45.3,33.82,.43),'Brass',5.2,.15,6)
    block('Top shell',(0,0,22.47),(44.9,33.55,3.79),c,5.4,.73,8)
    block('Deck trim',(0,0,24.24),(43.6,32.2,.31),'Oxide',4.99,.125,6)
    block('Deck',(0,0,24.68),(43.15,31.8,.88),'Night',4.94,.29,7)
    for s in (-1,1):
        block('Running board',(0,s*15.25,11.36),(6.35,4.35,7.59),c,1.0,.32,4,'Y')
        block('Access plate',(0,s*17.55,11.43),(4.77,.48,4.97),'Brass',.71,.155,3,'Y')
        for j in (-1,0,1):
            block('Louvre',(0,s*17.87,11.4+j*.87),(3.46,.28,.43),'Night',.2,.065,2,'Y')
    for x in (-1,1):
        block('Bumper',(x*22.06,0,12.5),(2.75,22,5.45),'Rubber',1.7,.55,5,'X')
        block('Lamp collar',(x*23.39,0,12.7),(.64,16,2.91),'Oxide',1.42,.21,4,'X')
        block('Lamp seal',(x*23.72,0,12.7),(.36,15.11,2.26),'Black',1.11,.096,3,'X')
        block('Pilot strip',(x*23.94,0,12.7),(.3,12.9,1.18),'Pilot' if x>0 else 'Ready',.55,.1,4,'X')
        for j in (-1,1):
            pin('Bumper screw',(x*23.51,j*9.23,12.5),.94,.29,'Steel','X',2)
    # Rear load nest. No letter or cassette forms part of the chassis mesh.
    if mail:
        block('Lift cabinet',(-7,0,33.25),(19.0,23.95,16.6),c,2.7,.68,6)
        block('Lift top',(-7,0,41.4),(19.8,24.87,1.26),'Brass',2.85,.39,5)
        block('Bellows',(-7,0,43.3),(17.9,22.91,2.9),'Rubber',2.48,.21,5)
        for z in (42.7,43.75):
            block('Lift lip',(-7,0,z),(18.5,23.6,.43),'Night',2.61,.164,5)
        block('Intake tray',(-7,0,45.25),(19.23,26.6,1.1),'Brass',2.2,.27,5)
        block('Tray felt',(-7,0,45.83),(17.85,24.48,.34),'Night',1.8,.12,4)
        for s in (-1,1):
            block('Guide rail',(-7,s*12.4,47.8),(15.92,1.31,5),c,.62,.19,4)
            block('Skid',(-7,s*12.4,50.35),(15.54,1.19,.41),'Brass',.51,.17,3)
        for i in range(4):
            block('Cooling louvre',(-16.59,0,30.1+1.87*i),(.52,15.3,1.01),'Night',.44,.136,2,'X')
            block('Louvre lip',(-16.86,0,30.47+1.87*i),(.49,15.1,.34),c,.13,.058,2,'X')
    else:
        block('Dispatch bed',(-2,0,26.13),(21.4,25.1,2.32),'Brass',1.91,.4,5)
        block('Lined platform',(-2,0,27.5),(20.6,23.91,1),'Night',1.82,.23,4)
        for s in (-1,1):
            block('Return rail',(-9.31,10.2*s,39.91),(2.,1.54,26),c,.69,.18,4)
            block('Rail cap',(-9.31,10.2*s,52.82),(1.99,1.54,.58),'Brass',.69,.2,3)
            block('Guard bar',(-3.03,11.93*s,29.01),(14.83,1.18,3.99),'Oxide',.48,.14,4)
        block('Crosspiece',(-9.31,0,49),(1.86,21.02,2.28),c,.85,.28,5,'X')

    # The front mast takes the load of the shoulder shaft. A narrow waist
    # exposes a sprung joint and keeps the carrier opening unobstructed.
    block('Collar foot',(14.02,0,26.31),(12,23,2.32),'Brass',2.9,.61,5)
    block('Decoupler',(14.02,0,27.36),(11.49,22,1.38),'Black',2.8,.39,5)
    block('Mast',(13.44,0,36.7),(11.43,20.43,18.4),c,2.68,1.17,7)
    block('Inspection panel',(19.04,0,36.52),(.79,16.78,13.54),'Night',2.09,.256,6,'X')
    block('Inspection panel / lip',(19.49,0,36.52),(.44,15.78,12.69),'Brass',1.79,.15,5,'X')
    block('Inspection panel / inset',(19.73,0,36.52),(.43,14.92,11.74),c,1.68,.13,5,'X')
    for z in (32.4,33.72,35.04):
        block('Vent',(19.98,0,z),(.33,10,.79),'Black',.35,.102,3,'X')
        block('Vent / folded edge',(20.14,0,z+.33),(.54,10.08,.37),'Night',.173,.08,3,'X')
    for s in (-1,1):
        for z in (31.91,40.96):
            pin('Captive screw',(20.02,s*6.1,z),.56,.24,'Edge','X',2)
    block('Trade plate',(20.04,0,38.80),(.4,9.34,4.78),'Oxide',.76,.11,4,'X')
    block('Trade plate / cream',(20.25,0,38.80),(.12,8.78,4.26),'Ivory',.59,.044,4,'X')
    if mail:
        for s in (-1,1):
            block('Letter',(20.34,0,38.8+s*1.46),(.09,5.35,.26),'Night',.08,.023,2,'X')
            block('Letter',(20.34,s*2.59,38.8),(.09,.26,3.12),'Night',.08,.023,2,'X')
            link('Fold',(20.37,s*2.52,40.22),(20.37,0,38.46),.235,.12,'Night',.048,.024)
    else:
        for z in (38.16,39.71):
            block('Cash case',(20.36,0,z),(.11,5.8,1.21),'Night',.28,.04,2,'X')
        block('Catch',(20.44,0,38.89),(.16,1.11,1.55),'Oxide',.22,.047,2,'X')
    pin('Shoulder shaft',(12.5,0,43),5.4,25.4,'Steel','Y',6)
    for sign in (-1,1):
        pin('Shaft bearing',(12.5,sign*10.72,43),8.81,2.07,'Night','Y',7)
        pin('Bearing flange',(12.5,sign*11.65,43),8.24,.61,'Brass','Y',7)
    pin('Neck socket',(13,0,46.5),13.73,2.7,'Night','Z',7,.25)
    pin('Turntable',(13,0,47.53),12.9,1.67,'Brass','Z',7,.19)
    pin('Tilt post',(13,0,51.08),8.41,8.2,'Steel','Z',6)
    for i in range(5 if mail else 3):
        pin('Neck boot',(13,0,48.97+i*1.07),10.1-i*.22,.89,'Rubber','Z',7,.29)


def head(role,c):
    mail=role=='Mail'
    h=61 if mail else 59
    mount(role+'Head',(13,0,h))
    # The cylindrical eye sockets overlap the faceplate. Each lens is convex,
    # with separate achromat, iris, inner pupil and an enamel retaining ring.
    block('Optical housing',(13,0,h),(12.79,25.74,15.64),c,4.36,1.23,9,'X')
    block('Rear cover',(6.78,0,h),(.94,23.82,13.49),'Night',3.61,.39,7,'X')
    block('Hinged rear panel',(6.42,0,h),(.78,22.88,12.6),c,3.19,.28,7,'X')
    for j in range(-2,3):
        block('Cooling fins',(5.92,0,h+j*1.69),(.57,13.36,.96),'Night',.41,.19,3,'X')
    block('Front bezel',(19.09,0,h),(.96,24.59,14.12),'Brass',3.95,.33,8,'X')
    block('Recessed face',(19.62,0,h),(.74,23.75,13.3),'Night',3.62,.27,8,'X')
    block('Optical rubber',(19.95,0,h-.09),(.34,22.9,12.3),'Black',3.57,.13,7,'X')
    block('Brow',(14.1,0,h+7.39),(14.09,25.27,1.51),c,3.12,.61,7)
    block('Brow roll',(20.94,0,h+7.1),(.54,20.58,.57),'Edge',.248,.15,4,'X')
    for sign in (-1,1):
        y=sign*5.63
        z=h-.16
        for m,x,d,t in (
            ('Oxide',20.19,10.58,.89),('Brass',20.67,10.20,.93),
            ('Edge',21.12,9.84,.35),('Night',21.31,9.22,.43),
            ('Steel',21.47,8.77,.33),('Black',21.68,8.37,.39),
            ('Oxide',21.87,7.76,.27),('Edge',22.02,7.41,.18)):
            pin('Objective / '+m,(x,y,z),d,t,m,'X',7,.064)
        glass('Lens',(22.104,y,z),3.47,.53,'Lens')
        glass('Optical iris',(22.51,y,z),2.13,.27,'Cyan' if mail else 'Amber')
        glass('Pupil',(22.714,y,z),1.90,.25,'Aperture')
        glass('Glint',(22.889,y+.76,z+.81),.267,.083,'Ivory')
        glass('Lens glint',(22.54,y+1.34,z+1.83),.137,.07,'Ivory')
        for a in (40,140,220,320):
            pin('Retainer',(21.339,y+4.77*cos(radians(a)),z+4.77*sin(radians(a))),.26,.14,'Steel','X',2)
        for off,d,m in ((12.55,8.2,'Night'),(13.12,7.82,'Brass'),(13.65,6.8,c),(14.19,4.17,'Night'),(14.53,3.04,'Steel')):
            pin('Sight motor',(12.3,sign*off,h-.08),d,1.09,m,'Y',6,.13)
        pin('Pivot head',(12.3,15.12*sign,h-.08),1.56,.35,'Brass','Y',2)
        block('Axle slot',(12.3,15.32*sign,h-.08),(1.02,.13,.22),'Night',.08,.03,2,'Y',R('Y',-28))
        block('Housing stripe',(15.1,sign*12.747,h+4.42),(6.27,.23,.41),'Ivory',.11,.05,2,'Y')
    pin('Rangefinder',(20.27,0,h-3.29),1.52,.49,'Brass','X')
    pin('Rangefinder aperture',(20.54,0,h-3.29),.88,.21,'Aperture','X')
    # Tracks on the overhead service hatch are most visible from a standing view.
    block('Service hatch seal',(12.73,0,h+8.11),(7.91,14.71,.21),'Night',1.03,.075,5)
    block('Service hatch',(12.73,0,h+8.22),(7.49,14.29,.29),c,.86,.093,5)
    for j in range(4):
        block('Air slit',(10.3+j*1.5,0,h+8.38),(.64,9.86,.11),'Black',.296,.032,2)
        block('Folded flange',(10.06+j*1.5,0,h+8.50),(.51,10.,.36),c,.244,.14,2)
    for sign in (-1,1):
        for x in (9.92,15.53):
            pin('Hatch fastener',(x,6.31*sign,h+8.4),.62,.17,'Brass','Z',2)


def arm(role,c,side):
    """The compression pad is wider on the letter arm than on the case keeper."""
    mail=role=='Mail'
    suffix='L' if side<0 else 'R'
    mount(role+'Arm'+suffix,(12.5,12.5*side,43))
    def bearing(name,px,py,pz,diameter):
        for off,k,d,t in ((0,'Night',1.,4.93),(2.51,'Brass',.94,.92),(3.0,c,.78,.68),
                          (3.42,'Oxide',.43,.44),(3.69,'Edge',.31,.37),(3.91,'Steel',.19,.22)):
            pin(name,(px,side*(py+off),pz),diameter*d,t,k,'Y',5 if d>.35 else 2,.118)
    bearing('Shoulder',12.5,14.68,43,9.11)
    ex=2.4 if mail else .39
    ez=32.4 if mail else 37.35
    ey=17.91 if mail else 20.74
    start=(12.5,side*15.6,43)
    end=(ex,side*ey,ez)
    link('Upper arm',start,end,5.86,4.53,c,1.06,.38)
    link('Web',(10.,side*18.9,41.56),(ex+1.5,side*(ey+2.23),ez+.79),1.28,1.02,'Brass',.47,.16)
    link('Strut',(13.8,side*15.4,39.5),(ex+.82,side*17.1,ez-1.39),1.55,1.59,'Steel',.73,.15)
    bearing('Elbow',ex,ey,ez,7.16)
    # Forearm and wrist are pinned to the same link. The whole arm can swing
    # about its shoulder without stretching a link or detaching a fingertip.
    wx,wy,wz=(13.5,18.83,29.0) if mail else (10.89,18.16,30.54)
    wrist=(wx,side*wy,wz)
    link('Forearm',end,wrist,4.48,4.16,'Brass',1.31,.36)
    link('Floating sleeve',end,tuple(.31*a+.69*b for a,b in zip(end,wrist)),5.05,4.56,c,1.34,.31)
    link('Pressure rod',(ex,side*ey,ez-2.36),(wx,side*wy,wz-2.14),1.07,1.04,'Steel',.51,.15)
    bearing('Wrist',wx,wy,wz,5.21)
    if mail:
        block('Separator carriage',(15.91,16.84*side,28.61),(5.23,5.87,3.26),'Night',1.02,.39,4)
        for s in (-1,1):
            block('Wide jaw',(18.87,15.33*side,28.7+s*1.83),(6.32,5.45,1.03),'Brass',.8,.32,4)
            block('Soft paper grip',(19.66,15.33*side,28.7+s*1.27),(4.53,5.15,.46),'Rubber',.58,.13,3)
    else:
        link('Bent keeper',wrist,(5.25,12.48*side,32.71),3.41,3.98,'Night',.69,.28)
        block('Keeper sleeve',(10.81,16.45*side,30.86),(4.32,5.63,4.37),'Brass',.86,.37,4)
        block('Keeper',(3.61,12.12*side,32.71),(6.41,2.51,4.84),'Brass',.78,.31,4,'Y')
        block('Felt pad',(3.61,10.6*side,32.71),(6.12,1.12,4.64),'Rubber',.77,.21,4,'Y')
        block('Guard',(7.69,11.36*side,32.72),(1.92,4.15,4.64),c,.71,.24,4)


def letters():
    """A single batched geometry for the changing paper load, scaled only in Z."""
    mount('MailLoad',(0,0,0))
    for j in range(14):
        layer_height=9.91/14.
        block('Mail bundle',(.083*sin(j*1.69),.16*cos(j*4.3),-5+(j+.5)*layer_height),
              (11.2,22,layer_height+.01),'Bone' if j%3 else 'Parchment',.12,.032,1,
              turn=R('Z',sin(j*.77)*1.24))
    block('Top envelope',(0,0,4.943),(11.2,22,.073),'Bone',.07,.028,2)
    block('Stamp edge',(-2.75,8.,4.982),(3.1,3.51,.021),'Ivory',.041,.005,2)
    block('Stamp',(-2.75,8.,4.995),(2.81,3.21,.01),'Oxblood',.041,.004,2)
    for j in range(3):
        block('Address',(1.47+j*.53,1.4,4.988),(.117,6.3-j,.013),'Etch',.04,.003,2)


def build():
    global source
    source=bpy.data.collections.new('Posta atölyesi')
    scene.collection.children.link(source)
    for m,values in SURFACES.items():
        material=_finish(m,*values[:5])
        material.name='Posta / '+m
        if values[5]:
            bs=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            bs.inputs['Emission Color'].default_value=material.diffuse_color
            bs.inputs['Emission Strength'].default_value=values[5]
        MATS[m]=material
    for role,paint in (('Mail','Jade'),('Sale','Oxblood')):
        chassis(role,paint)
        head(role,paint)
        for s in (-1,1):
            arm(role,paint,s)
    wheel(-1)
    wheel(1)
    letters()

def export(path):
    """Collapse only rigid assemblies. UV0 keeps native cm and the finish ID."""
    bpy.context.view_layer.update()
    result={}
    totals=0
    for name,objects in PARTS.items():
        vertices,normals,uv,triangles=[],[],[],[]
        index={}
        for obj in objects:
            mesh=obj.data
            matrix=F@obj.matrix_local
            orient=matrix.to_3x3()
            mat=list(MATS.values()).index(mesh.materials[0])
            coords=mesh.uv_layers.get('UV0') or mesh.uv_layers.new(name='UV0')
            # Use local face coordinates with no dependence on an actor's world position.
            for poly in mesh.polygons:
                n=poly.normal
                axis=max(range(3),key=lambda i:abs(n[i]))
                i,j=((1,2),(0,2),(0,1))[axis]
                for li in poly.loop_indices:
                    v=mesh.vertices[mesh.loops[li].vertex_index].co
                    coords.data[li].uv=(mat+.5+v[i]/64.,.5+v[j]/64.)
            mesh.calc_loop_triangles()
            for t in mesh.loop_triangles:
                face=[]
                for li in reversed(t.loops):
                    def label(v):
                        return tuple(round(x,6) for x in v)
                    key=(label(matrix@mesh.vertices[mesh.loops[li].vertex_index].co),
                         label((orient@mesh.corner_normals[li].vector).normalized()),label(coords.data[li].uv))
                    if key not in index:
                        index[key]=len(vertices)
                        vertices.append(key[0])
                        normals.append(key[1])
                        uv.append(key[2])
                    face.append(index[key])
                a,b,c=(Vector(vertices[q]) for q in face)
                if (b-a).cross(c-a).length_squared>1.e-13:
                    triangles.append(face)
        assert all(.998<sum(t*t for t in normal)<1.002 for normal in normals)
        assert all(len({int(uv[i][0]) for i in tri})==1 for tri in triangles)
        assert all(0<=st[0]<len(SURFACES) and 0<st[1]<1 for st in uv)
        result[name]=dict(vertices=vertices,normals=normals,uv=uv,triangles=triangles)
        totals+=len(triangles)
        print('ROBOT group',name,len(triangles))
    print('ROBOT total',totals)
    path.write_text(json.dumps(dict(units='cm',front='+X',up='+Z',finish=SURFACES,groups=result),
                               separators=(',',':')),encoding='utf-8')
    return result


def studio(opt):
    """Stage the actual parts in the same pose and spacing as the engine."""
    stage=bpy.data.collections.new('Studio')
    scene.collection.children.link(stage)
    def place(name,data,loc,aim=(0,0,34)):
        ob=bpy.data.objects.new(name,data)
        stage.objects.link(ob)
        ob.location=loc
        if data:
            ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
        return ob
    for idx,role in enumerate(('Mail','Sale')):
        root=place(role+' / ground',None,(-4 if idx else 3,-32 if idx==0 else 32,0))
        root.rotation_euler.z=radians(26 if idx==0 else -39)
        if role=='Sale':
            # Append the existing master for staging only. Runtime cargo is owned
            # by SalesCart. No case geometry enters the exported robot assemblies.
            source_file=Path(__file__).resolve().parents[1]/'workshop'/'pul-kaseti.blend'
            with bpy.data.libraries.load(str(source_file),link=False) as (available,loaded):
                loaded.collections=[s for s in available.collections if s.startswith('Pul kaseti  /')]
            assert len(loaded.collections)==1
            for i in range(3):
                crate=place('Dispatch preview',None,(0,0,31+6*i))
                crate.instance_type='COLLECTION'
                crate.instance_collection=loaded.collections[0]
                crate.parent=root
        for name,part in MOUNTS.items():
            if name=='MailLoad' and role=='Mail':
                part.parent=root
                part.location=vec((-7,0,52))
                part.scale.z=1.2
            elif name.startswith(role):
                part.parent=root
                if 'Head' in name:
                    part.rotation_euler.y=radians(-22)
        for side in (-1,1):
            name='Tyre'+('L' if side<0 else 'R')
            for x in (-12,12):
                if not idx and x<0:
                    obj=MOUNTS[name]
                else:
                    obj=place(role+' / axle',None,(0,0,0))
                    for original in PARTS[name]:
                        ob=original.copy()
                        bpy.data.collections[name].objects.link(ob)
                        ob.parent=obj
                obj.parent=root
                obj.location=vec((x,16.75*side,8.5))
    floor=_solid('Slate',(1200,1200,4),2,.41,3)
    floor.materials.append(_finish('Slate','303B3E',.76,.08,.22,.24))
    ob=place('Studio floor',floor,(0,0,-2.0))
    ob.rotation_euler=(0,0,0)
    camera=bpy.data.cameras.new('Workshop lens')
    camera.lens=56.
    scene.camera=place('Camera',camera,(219,-5,125),(0,0,36))
    for title,pos,tint,w,h,power in (
        ('Window',(74,-93,155),(1,.9,.74),108,110,355000),
        ('Bounce',(88,120,116),(.86,.94,1),110,130,245000),
        ('Overhead',(-74,-23,141),(.73,.85,1),172,41,424000),
        ('Grazing light',(-51,83,69),(1,.66,.41),18,104,113000),
        ('Softbox',(137,-6,63),(.92,.97,1),31,85,72100)):
        lamp=bpy.data.lights.new(title,'AREA')
        lamp.shape='RECTANGLE'
        lamp.size=w
        lamp.size_y=h
        lamp.energy=power
        lamp.color=tint
        place(title,lamp,pos)
    scene.world=bpy.data.worlds.new('Archive skylight')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.48,.59,.72,1)
    bg.inputs[1].default_value=.36
    scene.render.engine='CYCLES'
    scene.cycles.samples=5 if opt.preview else 24
    scene.cycles.max_bounces=5
    scene.cycles.use_denoising=True
    scene.render.resolution_percentage=68 if opt.preview else 100
    scene.render.resolution_x=1640
    scene.render.resolution_y=1120
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'


def main():
    global scene
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--data',type=Path,required=True)
    ap.add_argument('--preview',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background:
        raise RuntimeError('Run in a clean background session')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    build()
    export(opt.data.resolve())
    studio(opt)
    if not opt.preview:
        scene.render.filepath='//'+opt.output.with_suffix('.png').name
        bpy.ops.wm.save_as_mainfile(filepath=str(opt.output.resolve().with_suffix('.blend')),compress=True)
    scene.render.filepath=str(opt.output.resolve().with_suffix('.png'))
    bpy.ops.render.render(write_still=True)
    print('ROBOT render complete')


if __name__=='__main__':
    main()
