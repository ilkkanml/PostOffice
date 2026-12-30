"""Editable post-office cassette. Run in a clean background Blender instance.

One Blender unit = cm. Front is -X, up is +Z. The designer works in a front
elevation (width, depth, height), rotated onto Blender's stage by the root.
Only the product collection is exported. The studio never enters the game.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from press import _solid, _outline, _finish

# sRGB, roughness, metallic, tint variation and grain. Shared with Unreal.
FINISH = {
    'Enamel': ('244D49',.40,.18,.16,.28),
    'Edge': ('305952',.36,.15,.14,.21),
    'Rim': ('173D3C',.36,.25,.095,.12),
    'Gasket': ('191D1B',.62,.08,.10,.15),
    'Brass': ('AB8047',.37,.8,.31,.19),
    'Bright': ('D5AE6A',.29,.84,.21,.14),
    'Patina': ('815D33',.44,.67,.22,.14),
    'Paper': ('E4CE9F',.81,0,.14,.31),
    'Ink': ('283330',.78,0,.08,.15),
    'Band': ('883C32',.51,.08,.12,.15),
    'Stripe': ('C8A270',.48,.26,.08,.13),
    'Steel': ('717671',.43,.76,.17,.11),
    'Rub': ('888273',.5,.58,.16,.11),
    'Rule': ('9B6949',.69,.01,.08,.12),
}
MATS={}
PARTS=[]
pi=math.pi


def collect(name):
    global layer
    layer=bpy.data.collections.new(name)
    product.children.link(layer)


def attach(name,mesh,mat,p=(0,0,0),r=(0,0,0)):
    mesh.materials.append(MATS[mat])
    obj=bpy.data.objects.new(name,mesh)
    layer.objects.link(obj)
    obj.parent=root
    obj.location=p
    obj.rotation_euler=r
    PARTS.append(obj)
    return obj


def block(name,p,d,m,r=.08,bevel=.025,s=3,rot=(0,0,0)):
    return attach(name,_solid(name,d,r,bevel,s),m,p,rot)


def profile(name,levels,mat,steps=8,closed=False):
    """Sweep tangent arcs around a pressed-metal section, including its return."""
    loops=[[(x,y+.1,z) for x,y in _outline(w,d,r,steps)] for w,d,r,z in levels]
    n=len(loops[0])
    assert all(len(row)==n for row in loops)
    v=[a for row in loops for a in row]
    f=[]
    for i in range(len(loops)-int(not closed)):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            f.append((a,b,(b+n)%len(v),(a+n)%len(v)))
    if not closed:
        f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth=closed or face.index<len(f)-2
    return attach(name,mesh,mat)


def ring(name,w,d,r,z,t,h,mat):
    rows=[(w,d,r,z),(w,d,r,z+h),(w-2*t,d-2*t,r-t,z+h),(w-2*t,d-2*t,r-t,z)]
    return profile(name,rows,mat,7,True)


def pin(name,p,diam,h,m,axis='Z',n=4):
    angle={'Y':(pi/2,0,0),'X':(0,pi/2,0),'Z':(0,0,0)}[axis]
    return block(name,p,(diam,diam,h),m,diam*.5,min(.025,h*.22),n,angle)


def rod(name,path,rad,mat):
    """Closed bent wire with a round cross-section and a continuous sweep."""
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.resolution_u=6
    curve.bevel_depth=rad
    curve.bevel_resolution=2
    curve.use_fill_caps=True
    spline=curve.splines.new('POLY')
    spline.points.add(len(path)-1)
    for v,co in zip(spline.points,path):
        v.co=(*co,1)
    obj=bpy.data.objects.new(name,curve)
    layer.objects.link(obj)
    obj.data.materials.append(MATS[mat])
    obj.parent=root
    PARTS.append(obj)


def shell():
    collect('01   /   Deep drawn shell')
    block('Foot  /  return', (0,.10,-2.92),(18.72,11.69,.16),'Rim',1.18,.066,8)
    profile('Body  /  deep draw',[
        (18.62,11.63,1.08,-2.94),(18.93,11.81,1.19,-2.91),
        (19.30,12.16,1.27,-2.80),(19.48,12.34,1.33,-2.59),
        (19.52,12.40,1.35,-2.42),(19.52,12.40,1.35,1.06),
        (19.49,12.37,1.33,1.18),(19.32,12.20,1.27,1.28)],'Enamel',10)
    block('Lower hem', (0,.1,-2.43),(19.61,12.48,.12),'Rim',1.39,.048,8)
    block('Compression line',(0,.1,1.28),(19.58,12.47,.155),'Gasket',1.34,.025,9)
    collect('02   /   Slip lid')
    profile('Lid  /  pressed channel',[
        (19.8,12.72,1.43,1.345),(19.94,12.82,1.49,1.395),
        (20.,12.88,1.50,1.49),(20.,12.88,1.50,1.535),
        (19.96,12.84,1.48,1.605),(19.87,12.75,1.43,1.655),
        (19.81,12.69,1.40,1.74),(19.81,12.69,1.40,2.19),
        (19.78,12.66,1.39,2.37),(19.66,12.54,1.33,2.52),
        (19.44,12.32,1.22,2.66),(19.09,11.97,1.10,2.746),
        (18.82,11.70,1.,2.765),(18.02,10.90,.86,2.765),
        (17.85,10.73,.81,2.735),(17.62,10.50,.71,2.635),
        (17.47,10.35,.68,2.60),(17.30,10.18,.63,2.592)],'Enamel',12)
    ring('Lid  /  painted keyline',17.04,9.92,.54,2.591,.046,.008,'Stripe')
    # Two rolled reinforcements leave an uninterrupted sliding label track.
    for sign in (-1,1):
        block('Pressed flute',(-1.65,.1+3.85*sign,2.60),(10.68,.37,.13),'Edge',.182,.061,5)
    for x,w,mat in ((5.30,1.49,'Band'),(4.38,.085,'Band'),(6.22,.085,'Band'),
                    (4.74,.043,'Stripe'),(5.86,.043,'Stripe')):
        block('Class band',(x,.1,2.605 if mat=='Band' else 2.622),(w,9.69,.021),mat,.018,.004,1)

def ageing():
    """Narrow broken contact marks on the actual curved hems, in centimetres."""
    import random
    rng=random.Random(742)
    collect('06   /   Contact wear')
    def scrape(start,end,width,project,mat):
        n=max(3,int((end-start)*17))
        v=[]
        for j in range(n+1):
            x=start+(end-start)*j/n
            center=rng.uniform(-.21,.21)*width
            h=width*rng.uniform(.38,1.)*(.04+math.sin(pi*j/n)**.65)
            v.extend([project(x,center-h),project(x,center+h)])
        f=[(i,i+2,i+3,i+1) for i in range(0,n*2,2)]
        mesh=bpy.data.meshes.new('Fine contact wear')
        mesh.from_pydata(v,[],f)
        mesh.update()
        attach('Contact',mesh,mat)
    for z,x,y,rad in ((1.513,8.50,4.94,1.505),(-2.427,8.415,4.85,1.394)):
        for sign in (-1,1):
            for j in range(9):
                a=rng.uniform(-1.55,-.31)
                b=a+rng.uniform(.045,.28)
                def curved(t,h):
                    return sign*(x+rad*math.cos(t if sign>0 else a+b-t)),.1-y+rad*math.sin(t if sign>0 else a+b-t),z+h
                scrape(a,b,rng.uniform(.009,.041),curved,rng.choice(('Rub','Steel','Rim')))
        for j in range(24):
            a=rng.choice((-1,1))*rng.uniform(1.9,7.73)
            scrape(a,a+rng.uniform(.06,.57),rng.uniform(.005,.031),
                   lambda t,h:(t,.1-y-rad,z+h),rng.choice(('Steel','Rub','Rim')))
    for j in range(17):
        a=rng.uniform(-3.0,2.4)
        z=rng.uniform(-1.63,-1.05)
        scrape(a,a+rng.uniform(.04,.37),rng.uniform(.003,.012),
               lambda t,h:(t,-6.106,z+h-(t-a)*.46),rng.choice(('Edge','Rim','Steel')))


def hardware():
    collect('03   /   Hinges')
    for x in (-5.85,5.85):
        block('Hinge leaf',(x,6.33,.63),(3.22,1.29,.12),'Patina',.17,.036,3,(pi/2,0,0))
        block('Hinge leaf / lid',(x,6.46,1.83),(3.22,.74,.15),'Brass',.1,.029,3,(pi/2,0,0))
        pin('Hinge axle',(x,6.73,1.29),.234,3.58,'Steel','X')
        for i in range(-1,2):
            pin('Hinge knuckle',(x+1.1*i,6.73,1.29),.54,1.06,'Brass' if i else 'Patina','X')
        for s in (-1,1):
            pin('Hinge rivet',(x+s,6.415,.43),.23,.085,'Bright','Y')
    collect('04   /   Over-centre catch')
    def plate(name,x,y,z,w,h,d,m,r=.1,rot=0):
        block(name,(x,y,z),(w,h,d),m,r,min(d*.35,.041),4,(pi/2+rot,0,0))
    plate('Seat',0,-6.12,-.30,3.32,2.68,.145,'Patina',.27)
    plate('Seat  /  brass',0,-6.205,-.27,3.12,2.5,.095,'Brass',.23)
    plate('Keeper plate',0,-6.341,1.968,3.36,.90,.13,'Brass',.15)
    plate('Keeper shadow',0,-6.47,1.90,1.54,.30,.22,'Patina',.08)
    plate('Keeper hook',0,-6.59,2.01,1.57,.26,.18,'Bright',.10)
    for side in (-1,1):
        for h in (-1.13,.55,1.94):
            y=-6.43 if h>1.5 else -6.285
            pin('Rivet',(1.19*side,y,h),.235,.089,'Bright','Y')
        plate('Trunnion',.835*side,-6.435,.13,.26,1.02,.465,'Patina',.12)
        pin('Axle cap',(side*1.02,-6.57,.14),.29,.153,'Bright','X')
    pin('Hinge / lever',(0,-6.57,.14),.25,2.15,'Steel','X')
    path=[]
    for x,z in ((-1.0,.03),(-1.0,1.58),(-.98,1.65),(-.90,1.71),(-.81,1.74),
                (.81,1.74),(.90,1.71),(.98,1.65),(1.,1.58),(1.,.03)):
        path.append((x,-6.63+.07*z,z))
    rod('Brass bail',path,.091,'Bright')
    plate('Lift tab',0,-6.715,-.34,1.51,1.96,.28,'Brass',.19,-.10)
    plate('Thumb relief',0,-6.877,-.83,1.31,.52,.12,'Bright',.105,-.10)
    for z in (-.932,-.816,-.70):
        plate('Grip groove',0,-6.954,z,1.035,.049,.032,'Patina',.017,-.10)
    pin('Key cup',(0,-6.87,.122),.69,.145,'Bright','Y',6)
    pin('Keyhole',(0,-6.948,.167),.236,.041,'Gasket','Y',4)
    plate('Keyway',0,-6.954,.006,.125,.239,.03,'Gasket',.032)
    # Fine worn edges close to the latch, not regular damage everywhere.
    for x,z,w in ((1.74,.18,.095),(1.84,.126,.064),(-1.73,.51,.125),
                  (-1.85,.58,.066),(-2.09,.64,.033),(1.79,-.53,.095)):
        plate('Edge scuff',x,-6.104,z,w,.029,.014,'Rub',.011,.005)


def label():
    collect('05   /   Brass slide and paper insert')
    cx,cy=-1.65,.1
    block('Recess',(cx,cy,2.637),(10.34,5.19,.099),'Gasket',.41,.032,5)
    block('Holder',(cx,cy,2.735),(10.22,5.07,.186),'Brass',.37,.048,6)
    block('Channel',(cx,cy,2.836),(8.98,4.255,.084),'Patina',.17,.021,4)
    block('Cream card',(cx,cy,2.881),(8.79,4.055,.045),'Paper',.088,.011,3)
    for s in (-1,1):
        block('Folded lip',(cx,cy+s*2.19,2.906),(9.29,.285,.188),'Bright',.127,.061,4)
        block('Guide',(cx+4.52*s,cy,2.868),(.26,4.38,.145),'Brass',.11,.044,3)
        for t in (-1,1):
            x,y=cx+s*4.86,cy+t*1.65
            pin('Eyelet',(x,y,2.85),.287,.101,'Bright')
            pin('Eyelet / bore',(x,y,2.904),.102,.017,'Patina')
        block('Rule',(cx,cy+s*1.55,2.907),(8.17,.044,.009),'Rule',.018,.003,1)
    def ink(name,x,y,w,h,angle=0):
        block(name,(cx+x,cy+y,2.911),(w,h,.012),'Ink',.016,.004,1,(0,0,angle))
    ink('Divider',-.86,0,.04,2.54)
    # Printed line art in the same mesh, legible at first-person distance.
    for s in (-1,1):
        ink('Letter',-2.42,s*.68,2.03,.091)
        ink('Letter',-2.42+s*.982,0,.095,1.37)
        ink('Fold',-2.42+s*.48,.30,1.239,.097,s*.64)
        ink('Fold',-2.42+s*.632,-.364,.891,.078,-s*.74)
    for i in range(3):
        ink('Wing',-3.75+.07*i,.46-.29*i,.52-.14*i,.089)
    # Convert locally installed letterforms to outlines, with no external font dependency.
    curve=bpy.data.curves.new('Ink master','FONT')
    curve.body='PUL'
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.space_character=1.16
    curve.resolution_u=6
    curve.size=2.7
    path=Path('C:/Windows/Fonts/georgiab.ttf')
    built_in=curve.font
    if path.exists():
        curve.font=bpy.data.fonts.load(str(path))
    tmp=bpy.data.objects.new('Type master',curve)
    glyph=bpy.data.meshes.new_from_object(tmp)
    # The saved scene uses outlines. Release the local font from the source curve.
    curve.font=built_in
    lo=[min(v.co[i] for v in glyph.vertices) for i in (0,1)]
    hi=[max(v.co[i] for v in glyph.vertices) for i in (0,1)]
    for v in glyph.vertices:
        for i,dim in enumerate((4.24,1.91)):
            v.co[i]=dim*((v.co[i]-lo[i])/(hi[i]-lo[i])-.5)
    glyph.update()
    attach('Ink  /  PUL',glyph,'Ink',(cx+1.71,cy,2.919))

def export(path,half_extents=(7,10,3)):
    """Preserve split normals and physical cm coordinates in a material-indexed UV strip."""
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    pos,norm,uv,tris=[],[],[],[]
    index={}
    flip=Matrix.Diagonal((1,-1,1,1))
    for obj in PARTS:
        temp=obj.evaluated_get(graph)
        mesh=temp.to_mesh()
        mesh.calc_loop_triangles()
        linear=flip@obj.matrix_world
        rot=linear.to_3x3()
        mat=obj.data.materials[0]
        k=list(MATS.values()).index(mat)
        # Use a planar projection per face along its dominant axis. UV coordinates
        # are in cm inside a 32 cm tile; the integer part of U selects the finish.
        coords=mesh.uv_layers.new(name='UV0')
        for poly in mesh.polygons:
            normal=rot@poly.normal
            axis=max(range(3),key=lambda i:abs(normal[i]))
            i,j=((1,2),(0,2),(1,0))[axis]
            for li in poly.loop_indices:
                v=linear@mesh.vertices[mesh.loops[li].vertex_index].co
                coords.data[li].uv=(k+.5+v[i]/32.,.5+v[j]/32.)
        if obj.type=='MESH':
            source=obj.data.uv_layers.get('UV0') or obj.data.uv_layers.new(name='UV0')
            for i,t in enumerate(coords.data):
                source.data[i].uv=t.uv
        def rounded(v):
            return tuple(round(q,6) for q in v)
        for tri in mesh.loop_triangles:
            # Handedness change here is additional to BakePressBody's UE winding.
            face=[]
            for li in reversed(tri.loops):
                p=linear@mesh.vertices[mesh.loops[li].vertex_index].co
                n=(rot@mesh.corner_normals[li].vector).normalized()
                tex=coords.data[li].uv
                key=(rounded(p),rounded(n),rounded(tex))
                if key not in index:
                    index[key]=len(pos)
                    pos.append(key[0])
                    norm.append(key[1])
                    uv.append(key[2])
                face.append(index[key])
            a,b,c=(Vector(pos[i]) for i in face)
            if (b-a).cross(c-a).length_squared>1.e-13:
                tris.append(face)
        temp.to_mesh_clear()
    bounds=[(min(v[i] for v in pos),max(v[i] for v in pos)) for i in range(3)]
    print('CASSETTE bounds',bounds,'parts',len(PARTS),'triangles',len(tris))
    for (lo,hi),h in zip(bounds,half_extents):
        assert abs(lo+h)<.08 and abs(hi-h)<.08
    assert all(.998<sum(c*c for c in n)<1.002 for n in norm)
    assert all(len({int(uv[i][0]) for i in t})==1 for t in tris)
    assert all(t[0]!=t[1]!=t[2]!=t[0] for t in tris)
    data=dict(units='cm',up='+Z',front='-X',bounds=bounds,finish=FINISH,
              mesh=dict(vertices=pos,normals=norm,uv=uv,triangles=tris))
    path.write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')


def studio(scene):
    """Neutral product stage stored outside the export collection."""
    stage=bpy.data.collections.new('Studio  /  preview only')
    scene.collection.children.link(stage)
    def place(name,data,p,target=(0,0,0)):
        obj=bpy.data.objects.new(name,data)
        stage.objects.link(obj)
        obj.location=p
        obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
        return obj
    camera=bpy.data.cameras.new('Close inspection')
    camera.lens=60
    camera.clip_start=.2
    scene.camera=place('Three quarter',camera,(-36,-23,29),(0,0,-.19))
    for name,p,color,w,h,energy in (
            ('Window',(-13,13,26),(1,.94,.82),23,21,12300),
            ('Strip',(14,-7,18),(.74,.89,1),24,6,12300),
            ('Bounce',(-23,-16,10),(1,.79,.59),17,17,5700),
            ('Side',(-6,-25,11),(.68,.79,1),8,20,3800)):
        light=bpy.data.lights.new(name,'AREA')
        light.shape='RECTANGLE'
        light.size=w
        light.size_y=h
        light.energy=energy
        light.color=color
        place(name,light,p)
    table=_solid('Charcoal felt',(180,180,1),1,.1,3)
    table.materials.append(_finish('Felt','323B3B',.94,0,.14,.3))
    base=bpy.data.objects.new('Studio table',table)
    stage.objects.link(base)
    base.location=(0,0,-3.50)
    scene.world=bpy.data.worlds.new('Ambient')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.36
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.53,.61,.75,1)
    scene.render.engine='CYCLES'
    scene.cycles.samples=16
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1440
    scene.render.resolution_y=1000
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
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
    global product,root
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--preview',action='store_true')
    opt=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    opt.output=opt.output.resolve()
    opt.data=opt.data.resolve()
    if not bpy.app.background:
        raise RuntimeError('Run in a separate Blender background process')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    product=bpy.data.collections.new('Pul kaseti  /  200 × 140 × 60 mm')
    scene.collection.children.link(product)
    root=bpy.data.objects.new('Pul kaseti',None)
    product.objects.link(root)
    root.rotation_euler[2]=-pi/2
    for k,args in FINISH.items():
        MATS[k]=_finish(k,*args)
        MATS[k].name='Kaset  /  '+k
    shell()
    hardware()
    label()
    ageing()
    export(opt.data)
    studio(scene)
    scene.render.filepath=str(opt.output.with_suffix('.png'))
    if opt.preview:
        scene.cycles.samples=4
        scene.render.resolution_percentage=64
    else:
        # Save the editable master, including only the local outlines of the type.
        scene.render.filepath='//'+opt.output.with_suffix('.png').name
        bpy.ops.wm.save_as_mainfile(filepath=str(opt.output.with_suffix('.blend')),compress=True)
        scene.render.filepath=str(opt.output.with_suffix('.png'))
    bpy.ops.render.render(write_still=True)
    print('CASSETTE render complete')


if __name__=='__main__':
    main()
