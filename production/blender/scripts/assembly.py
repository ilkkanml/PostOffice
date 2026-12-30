"""Assemble a centimetre-scale editable reference using the actual archive builders."""
import ast
from collections import Counter
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

import NightArcade, NightAnnex, NightCounter, NightPortal
import ShiftInteriors, ShiftLayout as L, HouseParts


def corridors():
    """Read only the geometry functions. The rest of ShiftBuild depends on the editor."""
    src=Path(L.__file__).with_name('ShiftBuild.py')
    tree=ast.parse(src.read_text('utf-8'))
    tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('portal','corridors')]
    env={'NightAnnex':NightAnnex,'NightPortal':NightPortal,'L':L}
    exec(compile(tree,str(src),'exec'),env)
    return env['corridors']


def primitive(cylinder):
    data=bpy.data.meshes.new('Reference_'+str(cylinder))
    bm=bmesh.new()
    if cylinder:
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=24,radius1=50,radius2=50,depth=100)
    else:
        bmesh.ops.create_cube(bm,size=100)
    bm.to_mesh(data)
    bm.free()
    return data


def plan(library,material,rotation):
    """One linked mesh per profile plus finish, one collection per area."""
    scene=bpy.data.scenes.new('PostOffice')
    base=[primitive(False),primitive(True)]
    cache={}
    counts={}
    def collection(name):
        col=bpy.data.collections.new(name)
        scene.collection.children.link(col)
        return col

    class Hall:
        def __init__(self,scope,origin=(0,0,0),yaw=0,col=None):
            self.scope=scope
            self.o=Vector(origin)
            self.yaw=yaw
            self.r=rotation((0,yaw,0)).to_matrix()
            self.col=col or collection('Room_%02d'%scope if isinstance(scope,int) else scope)
            self.stats=counts.setdefault(str(scope),Counter())

        def shape(self,kind,p,size,m,rot,solid):
            name=HouseParts.select(self.scope,kind,p,size,m,rot,solid)
            ref=library[name] if name else base[kind]
            self.stats[name or '_reference']+=1
            key=ref.name,m
            if key not in cache:
                mesh=ref.copy()
                mesh.materials.clear()
                mesh.materials.append(material(m))
                cache[key]=mesh
            obj=bpy.data.objects.new((name or 'shell')+'_'+m,cache[key])
            obj.location=self.o+self.r@Vector(p)
            obj.rotation_euler=rotation((rot[0],rot[1]+self.yaw,rot[2]))
            obj.scale=tuple(v*.01 for v in size)
            obj['collision_reference']=solid
            self.col.objects.link(obj)

        def box(self,p,size,m,rot=(0,0,0),solid=False):
            self.shape(0,p,size,m,rot,solid)

        def cyl(self,p,d,h,m,rot=(0,0,0),solid=False):
            self.shape(1,p,(d,d,h),m,rot,solid)

        def counter(self,x,y,yaw,width):
            NightCounter.build(Hall(self.scope,self.o+self.r@Vector((x,y,0)),yaw+self.yaw,self.col),width)

        def text(self,*args,**kwargs):
            pass

        def light(self,*args,**kwargs):
            pass

    NightArcade.build(Hall('hall'),through=True,shift=True)
    corridors()(Hall('corridor'))
    for room in L.ROOMS:
        n=room['n']
        hall=Hall(n,L.world(room,0,0),180 if room['side']==1 else 0)
        ShiftInteriors.build(hall,room)
        for key in ('w','d','h','edge','lanes','slots'):
            hall.col[key]=room[key]
    assert len(counts)==16 and all(set(c)-{'_reference'} for c in counts.values())
    print('CHECK reference',sum(sum(c.values()) for c in counts.values()),'shapes')
    return scene,counts
