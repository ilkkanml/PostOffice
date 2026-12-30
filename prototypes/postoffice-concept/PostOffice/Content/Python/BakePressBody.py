# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the five registered Blender surfaces use the original desk lighting?
"""Run as -ExecutePythonScript with -PostBuild in the full editor. No level writes."""
import hashlib
import json
from pathlib import Path

import unreal as u

import PressBody as body

A = u.EditorAssetLibrary
M = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
SOURCE = Path(__file__).resolve().parents[2] / 'SourceArt' / 'Press' / 'PressBody.json'


def dynamic(group):
    """Blender and the desk share XYZ. Reverse winding and flip only texture V."""
    buffers = u.GeometryScriptSimpleMeshBuffers()
    vertices = group['vertices']
    assert len(vertices)==len(group['normals'])==len(group['uv'])
    buffers.vertices = [u.Vector(*v) for v in vertices]
    buffers.normals = [u.Vector(*v) for v in group['normals']]
    buffers.triangles = [u.IntVector(a,c,b) for a,b,c in group['triangles']]
    buffers.uv0 = [u.Vector2D(x,1.-y) for x,y in group['uv']]
    if 'morph' in group:
        # Keep UV1 free for light maps. UV2 and UV3 store the Blender finger travel in cm.
        buffers.uv1 = [u.Vector2D(x,1.-y) for x,y in group['uv']]
        buffers.uv2 = [u.Vector2D(x,y) for x,y,z in group['morph']]
        buffers.uv3 = [u.Vector2D(d[2],v[2]) for d,v in zip(group['morph'],vertices)]
    result = u.DynamicMesh()
    result.append_buffers_to_mesh(buffers)
    assert result.get_triangle_count()==len(group['triangles'])
    return result


def full_precision(settings):
    """Look up the reflected spelling of bUseFullPrecisionUVs in this editor."""
    return next(k for k in dir(settings) if k.replace('_','').lower()=='usefullprecisionuvs')


def register(key, group, *, path=None, finish=None):
    """Create or verify one mesh without overwriting previously edited packages."""
    path = path or body.ROOT + '/SM_Press_' + key
    digest = hashlib.sha256(json.dumps(group,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    tag = 'PressBodySource'
    exists = A.does_asset_exist(path)
    if exists:
        mesh = u.load_asset(path)
        if A.get_metadata_tag(mesh,tag)!=digest:
            raise RuntimeError('Source changed, existing package retained: '+path)
    else:
        options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.enable_nanite = False
        options.enable_collision = False
        options.enable_recompute_tangents = True
        options.enable_recompute_normals = False
        mesh, outcome = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            dynamic(group),path,options)
        if not mesh:
            raise RuntimeError(path+' '+str(outcome))
        A.set_metadata_tag(mesh,tag,digest)
        settings = M.get_lod_build_settings(mesh,0)
        settings.set_editor_property(full_precision(settings),True)
        M.set_lod_build_settings(mesh,0,settings)
        mat = u.load_asset(body.SURFACES+'/MI_'+(finish or ('iron' if key=='die' else key)))
        if not mat:
            raise RuntimeError('Missing surface for '+key)
        mesh.set_material(0,mat)
        if not A.save_loaded_asset(mesh,False):
            raise RuntimeError('Unable to save '+path)
    settings = M.get_lod_build_settings(mesh,0)
    assert settings.get_editor_property(full_precision(settings))
    bounds = mesh.get_bounding_box()
    for p, reduce in ((bounds.min,min),(bounds.max,max)):
        for axis,value in enumerate((p.x,p.y,p.z)):
            assert abs(value-reduce(v[axis] for v in group['vertices']))<.002,(key,axis,value)
    n = mesh.get_num_triangles(0)
    assert n==len(group['triangles']),(path,n,len(group['triangles']))
    assert u.GeometryScript_Collision.get_simple_collision_from_static_mesh(mesh).get_simple_collision_shape_count()==0
    label = 'STUDIO' if finish else 'PRESS'
    u.log('%s IMPORT %s tris=%d fullUV=1 collision=0 existing=%d'%(label,path,n,exists))
    return mesh


def build():
    if M is None:
        raise RuntimeError('StaticMeshEditorSubsystem requires the full editor (-ExecutePythonScript)')
    encoded = json.loads(SOURCE.read_text(encoding='utf-8'))
    assert (encoded['units'],encoded['up'],encoded['front'],encoded['winding'])==('cm','+Z','-Y','Blender')
    assert set(encoded['groups'])==set(body.FINISHES)
    for key in body.FINISHES:
        register(key,encoded['groups'][key])
    register('die',body.plate())
    u.log('PRESS IMPORT complete')


if __name__=='__main__':
    build()
