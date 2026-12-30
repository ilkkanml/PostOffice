"""Export the B hands in centimetres. Store Blender key travel in UV2/3 for Unreal."""
import gzip
import json
import math
import bpy
from mathutils import Vector

TAGS=('hand','cuff','sleeve','seam','brass','trim','ring')


def group(objects, pivot):
    """Keep one UV-coded finish per vertex and a local-space XYZ morph per shape key."""
    verts,normals,uvs,tris,delta=[],[],[],[],[]
    for obj in objects:
        mesh=obj.data
        basis=obj.matrix_world.to_3x3()
        transform=basis.inverted().transposed()
        normal_sign=-1 if basis.determinant()<0 else 1
        surface=TAGS.index(mesh.materials[0].name)
        start=len(verts)
        keys=mesh.shape_keys
        mesh.calc_loop_triangles()
        for v in mesh.vertices:
            p=obj.matrix_world@v.co-pivot
            move=(basis@(keys.key_blocks[1].data[v.index].co-v.co)) if keys else Vector()
            n=(transform@v.normal).normalized()
            if n.length_squared<.94 or move.length>5.:
                raise ValueError((obj.name,v.index,n,move))
            xyz=tuple(round(x,6) for x in p)
            verts.append(xyz)
            normals.append(tuple(round(x,6) for x in n))
            delta.append(tuple(round(x,6) for x in move))
            uvs.append((round(surface+.5+.006*xyz[0],7),round(.5-xyz[1]*.008,7)))
        for tri in mesh.loop_triangles:
            idx=list(tri.vertices)
            if normal_sign<0:
                idx.reverse()
            tris.append([start+j for j in idx])
    return dict(vertices=verts,normals=normals,uv=uvs,triangles=tris,morph=delta)


def write(path, parts):
    """Write deterministic, compressed geometry to the offline importer."""
    bpy.context.view_layer.update()
    groups={name:group(objects,Vector(pivot)) for name,(objects,pivot) in parts.items()}
    for name,item in groups.items():
        travel=max(math.dist(d,(0,0,0)) for d in item['morph'])
        if travel<.5:
            raise ValueError('Lost shape key on '+name)
        print('GRIP',name,len(item['triangles']),round(travel,3))
    with path.open('wb') as file, gzip.GzipFile(filename='',fileobj=file,mode='wb',compresslevel=5,mtime=0) as stream:
        stream.write(json.dumps(dict(format='EllerB/1',cm=True,groups=groups),allow_nan=False,
                                separators=(',',':')).encode('utf8'))
