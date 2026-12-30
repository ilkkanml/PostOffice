"""Blender 4.5. Compile the PostOffice models, one editable file per machine.
Run in background, after -- pass the absolute path to the UE project directory.
"""
import ast
import json
import math
from collections import defaultdict
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'workshop'
GAME = Path(sys.argv[sys.argv.index('--')+1]).resolve()
CODE = GAME / 'Content' / 'Python'
DEST = GAME / 'SourceArt' / 'Workshop'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(CODE)]
PALETTE = next(ast.literal_eval(n.value) for n in ast.parse((CODE/'NightMaterials.py').read_text('utf-8')).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None)=='SWATCH')


def material(key):
    """Use the same albedo and BRDF parameters as the night shift."""
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat=bpy.data.materials.new(key)
    hexval,_,rough,metal,light=PALETTE[key]
    rgb=tuple((int(hexval[j:j+2],16)/255.)**2.2 for j in (1,3,5))+(1.,)
    mat.diffuse_color=rgb
    mat.metallic=metal
    mat.roughness=rough
    mat.use_nodes=True
    sock=mat.node_tree.nodes.get('Principled BSDF').inputs
    sock['Base Color'].default_value=rgb
    sock['Roughness'].default_value=rough
    sock['Metallic'].default_value=metal
    if light:
        sock['Emission Color'].default_value=rgb
        sock['Emission Strength'].default_value=light
    return mat


def rotation(rot):
    pitch,yaw,roll=rot
    return Euler(tuple(map(math.radians,(-roll,-pitch,yaw))),'XYZ')


def output(name,scene):
    """Save a self-contained scene. Keep other packages out of the file."""
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    bpy.data.libraries.write(str(OUT/(name+'.blend')),{scene},compress=True)


class Asset:
    """Collect dimensioned fabrication parts by material around a common pivot."""
    def __init__(self,name):
        self.name=name
        self.parts=defaultdict(list)
        self.count=0

    def profile(self,points,axis,low,high,mat,*,bevel=0,seg=1):
        shape=[]
        for w in (low,high):
            for u,v in points:
                p=[u,v]
                p.insert(axis,w)
                shape.append(tuple(p))
        self._prism(shape,mat,bevel,seg)

    def _prism(self,shape,mat,bevel,seg,rot=(0,0,0),centre=(0,0,0),round_edge=False):
        bm=bmesh.new()
        n=len(shape)//2
        coords=[bm.verts.new(v) for v in shape]
        bm.faces.new(coords[:n][::-1])
        bm.faces.new(coords[n:])
        for i in range(n):
            j=(i+1)%n
            bm.faces.new([coords[i],coords[j],coords[j+n],coords[i+n]])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        if bevel:
            edges=[e for e in bm.edges if not round_edge or abs(e.verts[0].co.z-e.verts[1].co.z)<1e-6]
            bmesh.ops.bevel(bm,geom=edges,offset=bevel,segments=seg,affect='EDGES',clamp_overlap=True)
        bm.normal_update()
        if not all(e.is_manifold for e in bm.edges):
            raise ValueError((self.name,mat,centre,'open solid'))
        transform=rotation(rot).to_matrix()
        origin=Vector(centre)
        bm.verts.index_update()
        verts=[tuple(origin+transform@v.co) for v in bm.verts]
        faces=[tuple(v.index for v in f.verts) for f in bm.faces]
        self.parts[mat].append((verts,faces))
        self.count+=1
        bm.free()

    def box(self,xyz,size,mat,rot=(0,0,0),solid=False,*,bevel=None,seg=2):
        a,b,c=[v*.5 for v in size]
        shape=[(x,y,z) for z in (-c,c) for x,y in ((-a,-b),(a,-b),(a,b),(-a,b))]
        self._prism(shape,mat,min(.38,min(size)*.12) if bevel is None else bevel,seg,rot,xyz)

    def cyl(self,xyz,diameter,height,mat,rot=(0,0,0),solid=False,*,bevel=None,seg=2,sides=24):
        angles=[math.tau*i/sides for i in range(sides)]
        shape=[(.5*diameter*math.cos(t),.5*diameter*math.sin(t),z) for z in (-height*.5,height*.5) for t in angles]
        self._prism(shape,mat,min(.38,min(height,diameter)*.12) if bevel is None else bevel,seg,rot,xyz,True)

    def meshes(self,scene):
        """Separate shared-material meshes, UVs per planar face and split normals."""
        root=bpy.data.collections.new(self.name)
        scene.collection.children.link(root)
        for finish,parts in sorted(self.parts.items()):
            name=self.name+'_'+finish
            points,faces=[],[]
            for vs,fs in parts:
                k=len(points)
                faces.extend(tuple(i+k for i in f) for f in fs)
                points.extend(vs)
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(points,[],faces)
            mesh.update()
            if mesh.validate():
                raise ValueError(name+' invalid topology')
            mesh.materials.append(material(finish))
            uv=mesh.uv_layers.new(name='UV0').data
            cells=math.ceil(math.sqrt(len(mesh.polygons)))
            vertices,normals,tex,triangles=[],[],[],[]
            for f in mesh.polygons:
                normal=f.normal.copy()
                span=normal.orthogonal().normalized()
                along=normal.cross(span)
                offsets=[mesh.vertices[v].co-mesh.vertices[f.vertices[0]].co for v in f.vertices]
                xy=[(p.dot(span),p.dot(along)) for p in offsets]
                xs,ys=zip(*xy)
                width=max(max(xs)-min(xs),max(ys)-min(ys))
                if width<=0 or normal.length<.99:
                    raise ValueError((name, f.index, 'degenerate face'))
                for i,(u,v) in zip(f.loop_indices,xy):
                    pair=((f.index%cells+.06+.88*(u-min(xs))/width)/cells,
                          (f.index//cells+.06+.88*(v-min(ys))/width)/cells)
                    uv[i].uv=pair
                    tex.append(pair)
                    vertices.append(points[mesh.loops[i].vertex_index])
                    normals.append(tuple(normal))
            mesh.calc_loop_triangles()
            for t in mesh.loop_triangles:
                if t.area<=1e-9:
                    raise ValueError((name,t.index,'degenerate triangle'))
                triangles.append(tuple(t.loops))
            obj=bpy.data.objects.new(name,mesh)
            root.objects.link(obj)
            obj['original_parts']=len(parts)
            obj['unreal_surface']='MI_'+finish
            yield finish,obj,dict(vertices=vertices,normals=normals,uv=tex,triangles=triangles)


def write(name,data):
    (DEST/(name+'.json')).write_text(json.dumps(data,allow_nan=False,separators=(',',':')),encoding='utf-8')


def main():
    import counter_kit,line_kit,house_kit,assembly
    OUT.mkdir(exist_ok=True)
    DEST.mkdir(parents=True,exist_ok=True)
    store={}
    def asset(name):
        if name not in store:
            store[name]=Asset(name)
        return store[name]
    origins=counter_kit.build(asset)
    line_kit.build(asset)
    fixed=set(store)
    house_kit.build(asset)
    modules=set(store)-fixed
    index=dict(units='cm',up='+Z',front='-Y',origins=origins,models={})
    building=bpy.data.scenes.new('Architecture')
    library,groups={},{}
    for name,maker in store.items():
        scene=building if name in modules else bpy.data.scenes.new(name)
        pieces={}
        for finish,obj,data in maker.meshes(scene):
            pieces[finish]=data
            if name in modules:
                assert finish=='oak'
                for axis in zip(*data['vertices']):
                    assert abs(min(axis)+50)<.004 and abs(max(axis)-50)<.004,(name,min(axis),max(axis))
                obj.location=(150*(len(library)%5),150*(len(library)//5),0)
                library[name]=obj.data
        index['models'][name]=dict(parts=maker.count,surfaces=list(pieces),
                                    triangles=sum(len(v['triangles']) for v in pieces.values()))
        if name in modules:
            groups[name]=pieces['oak']
        else:
            write(name,pieces)
            output(name,scene)
        print('CHECK',name,index['models'][name])
    output('building',building)
    write('building',groups)
    scene,summary=assembly.plan(library,material,rotation)
    output('floorplan',scene)
    index['architecture']=summary
    write('index',index)
    print('PASS',len(fixed),'models',len(modules),'architecture modules')


def frame_sources():
    """Make stand-alone working files with a framed viewport. Only our own generated scenes."""
    for key in ('tray','desktop','till','checker','sorter','mill','belt','robot','dock','building','floorplan'):
        file=OUT/(key+'.blend')
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
        bpy.context.preferences.filepaths.save_version=0
        scene=bpy.context.scene
        assert scene.name=={'building':'Architecture','floorplan':'PostOffice'}.get(key,key)
        bpy.context.view_layer.update()
        corners=[o.matrix_world@Vector(v) for o in scene.objects for v in o.bound_box]
        low=Vector(tuple(map(min,zip(*corners))))
        high=Vector(tuple(map(max,zip(*corners))))
        flat=key in ('building','floorplan','dock')
        direction=Vector((0,0,-1) if flat else ((.95,.35,-.54) if key in ('sorter','belt','checker','mill') else (-.55,1.,-.62)))
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type!='VIEW_3D':
                    continue
                view=area.spaces.active
                view.clip_end=100000.
                view.overlay.show_floor=False
                view.overlay.show_axis_x=False
                view.overlay.show_axis_y=False
                view.shading.color_type='MATERIAL'
                view.shading.show_cavity=True
                rv=view.region_3d
                rv.view_rotation=direction.to_track_quat('-Z','Y')
                rv.view_location=(high+low)*.5
                rv.view_distance=max(high-low)*(1.05 if flat else 1.45)
                rv.view_perspective='ORTHO' if flat else 'PERSP'
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,copy=True)
        print('CHECK',key,len(scene.objects),'framed')


if __name__=='__main__':
    if '--frame-only' not in sys.argv:
        main()
    frame_sources()
