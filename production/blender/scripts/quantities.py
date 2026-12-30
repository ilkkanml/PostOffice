"""Physical cm. Make one inspection shell and light, depth-scalable paper inserts.

Run Blender in background with -- <SourceArt/Volumes> <preview.png>.
Only the editable comparison uses linked duplicates. Export one draw per insert.
"""
import sys
from math import cos,sin,pi,atan2,hypot,radians
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cassette as B

directory,preview=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
directory.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=.01
B.FINISH.update(Ivory=('F0E2C5',.8,0,.1,.2),Leaf=('DBC8AA',.76,0,.1,.2),
                EdgePaper=('AC8863',.78,0,.1,.2),Wine=('8A3831',.8,0,.1,.2),
                Marine=('315370',.84,0,.1,.2),Fern=('36635A',.78,0,.1,.2))
for name,args in B.FINISH.items():
    B.MATS[name]=B._finish(name,*args)
groups={}
def start(k):
    B.PARTS.clear()
    B.product=bpy.data.collections.new(k)
    groups[k]=B.product
    s.collection.children.link(B.product)
    B.root=bpy.data.objects.new(k,None)
    B.product.objects.link(B.root)
    B.root.rotation_euler[2]=-pi/2
    B.collect('Contents / '+k)

def finish(k,extents=()):
    B.export(directory/(k+'.json'),extents)
    s.collection.children.unlink(B.product)

def slab(tag,x,y,z,w,d,h,material,angle=0):
    # A thin sheet with crisp folds, no bevel geometry on hidden edges.
    a,b=w/2,d/2
    mesh=bpy.data.meshes.new(tag)
    mesh.from_pydata([(i,j,t) for t in (-h/2,h/2) for i,j in ((-a,-b),(a,-b),(a,b),(-a,b))],[],
       [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.update()
    return B.attach(tag,mesh,material,(x,y,z),(0,0,angle))

def shell():
    start('Sight')
    # Hollow rolled replacement for both solid caps in the old closed export.
    B.block('Returned foot',(0,.1,-2.92),(18.72,11.69,.16),'Rim',1.18,.06,5)
    B.profile('Pressed shell',[(18.75,11.74,1.2,-2.94),(19.52,12.4,1.35,-2.5),
        (19.52,12.4,1.35,1.3),(19.98,12.88,1.5,1.53),(19.78,12.66,1.39,2.36),
        (19.2,12.12,1.05,2.72),(18.96,11.84,.95,2.77),(17.6,10.4,.8,2.77),
        (17.4,10.2,.72,2.54),(17.4,10.2,.72,-1.46),(17.1,9.9,.66,-1.62)],'Enamel',8)
    B.ring('Lower hem',19.62,12.49,1.37,-2.46,.19,.11,'Rim')
    B.ring('Compression seal',19.63,12.51,1.36,1.23,.27,.16,'Gasket')
    B.ring('Sight surround',18.06,10.86,.89,2.766,.22,.082,'Brass')
    B.ring('Inside lip',17.49,10.29,.76,2.33,.16,.24,'Rim')
    B.block('Felt bed',(0,.1,-1.55),(17.18,9.98,.19),'Gasket',.61,.06,4)
    B.hardware()
    B.ageing()
    # Retain the same paper tag in a reduced brass slide on the rear bridge.
    first=len(B.PARTS)
    B.label()
    for obj in B.PARTS[first:]:
        obj.scale=(.39,.39,.60)
        x,y,z=obj.location
        obj.location=((x+1.65)*.39,4.76+(y-.1)*.39,2.75+(z-2.59)*.60)
    for side in (-1,1):
        B.block('Red service stripe',(side*9.17,.1,2.79),(.44,6.66,.055),'Band',.11,.02,3)
        for j in range(5):
            B.block('Index mark',(side*8.66,-2.9+j*1.38,2.87),(.22,.067,.035),'Bright',.022,.01,1)
    finish('Sight',(7,10,3))

def paper(x,y,w,d,depth,top,roll,levels):
    for i in range(levels):
        t=depth/levels
        q=i+int(x*23+y*11)
        edge=.018 if levels>1 else 0
        tint='Ivory' if i==levels-1 else ('Leaf','Paper','Ivory','Leaf','Ivory')[q%5]
        slab('Folio',x+edge*sin(q*17.8),y+edge*cos(q*3.2),top-depth+t*(i+.5),
             w,d,t,tint,roll+edge*sin(q*2.7))
        if i and i%2:
            slab('Deckle line',x,y,top-depth+t*i,w+.017,d+.018,t*.145,'EdgePaper',roll)

def stamp(x,y,z,q,roll):
    color=('Marine','Wine','Fern','Wine','Marine','Fern')[q%6]
    def mark(a,b,h,w,d,m,rot=0):
        slab('Postage',x+a*cos(roll)-b*sin(roll),y+a*sin(roll)+b*cos(roll),
             z+h,w,d,.006,m,roll+rot)
    mark(0,0,.004,4.16,3.27,color)
    mark(0,.19,.011,3.82,2.37,'Paper')
    mark(0,.19,.018,3.67,2.21,color)
    for j in range(8):
        mark(-1.52+j*.43,-1.31,.014,.26,.14,'Ivory')
    # An anonymous post horn and cancellation. No hidden catalogue information.
    for i in range(12):
        a=2*pi*i/12
        mark(-.42+.69*cos(a),.07+.66*sin(a),.025,.43,.13,'Paper',a+pi/2)
    mark(.47,.18,.032,1.81,.22,'Ivory',.41)
    mark(1.27,.52,.038,1.08,.22,'Ivory',1.98)
    for j in range(3):
        mark(-1.34,.37+j*.21,.044,1.64,.055,'Ink',-.28)

def insert(n):
    k='Load'+str(n)
    start(k)
    for j,(x,y) in enumerate(((0,1.81),(-5.38,1.81),(5.38,1.81),(0,-2.34),(-5.38,-2.34),(5.38,-2.34))[:n]):
        a=.034*sin(j*4.55+.3)
        t=.455-.046*(j%3)
        paper(x,y,4.98,3.79,t+.5,t,a,9 if n==6 else 1)
        stamp(x,y,t,j,a)
    finish(k)

def loose(k):
    start(k)
    if k=='Stamps':
        paper(0,0,5.4,5.6,1,.5,.0,17)
    else:
        paper(0,0,21,13,.97,.47,0,13)
        for i in (-1,1):
            for side in (-1,1):
                x,y=10.25*i,6.35*side
                dy=y+1.16
                slab('Fold',x*.5,(y-1.16)*.5,.477,hypot(x,dy),.085,.009,
                     'EdgePaper' if side==1 else 'Leaf',atan2(dy,x))
        for j in range(3):
            slab('Address',-.6-j*.36,-1.84-j*.64,.485,6.5-j*.72,.145,.009,'EdgePaper',-.019)
        if k=='Letters':
            slab('Gummed margin',7.23,3.78,.493,4.76,3.81,.012,'Ivory',-.07)
            stamp(7.23,3.78,.5,1,-.07)
    finish(k)

shell()
for n in range(1,7):
    insert(n)
for name in ('Letters','Spent','Stamps'):
    loose(name)

# Keep each state linked to the same source mesh in the study.
def instance(k,x,y,z,scale=1):
    obj=bpy.data.objects.new(k,None)
    obj.instance_type='COLLECTION'
    obj.instance_collection=groups[k]
    obj.location=(x,y,z)
    obj.scale=(1,1,scale)
    s.collection.objects.link(obj)
for y,n,h in ((23,0,0),(0,3,2.011),(-23,6,3.946)):
    instance('Sight',0,y,0)
    if n:
        instance('Load'+str(n),0,y,-1.44+h/2,h)
    instance('Letters',-16,y,-2.99+max(.15,h)/2,max(.15,h))
B.studio(s)
s.camera.location=(-61,0,69)
s.camera.rotation_euler=(Vector((-8,0,-.5))-s.camera.location).to_track_quat('-Z','Y').to_euler()
s.camera.data.lens=40
s.render.resolution_x,s.render.resolution_y=1440,674
s.cycles.samples=11
s.render.filepath=str(preview)
if not preview.with_suffix('.blend').exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(preview.with_suffix('.blend')),compress=True)
bpy.ops.render.render(write_still=True)
