# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can all eighty-one frames share a single imported Blender surface?
"""Editor-only. The independent display level never replaces the campaign map."""
from pathlib import Path
import json
import unreal as u
import BakeCassette as palette
import BakePressBody as bake
import ProvinceGallery as gallery

def build():
    source=Path(__file__).resolve().parents[2]/'SourceArt'/'ProvinceGallery'/'Frame.json'
    data=json.loads(source.read_text(encoding='utf8'))
    assert data['units']=='cm' and [tuple(p[1:]) for p in data['seats']]==list(gallery.SEATS)
    mat=palette.material(data['finish'])
    m=bake.register('Gallery',data['mesh'],path=gallery.ROOT+'SM_Gallery',finish='chalk')
    if m.get_material(0)!=mat:
        m.set_material(0,mat)
        assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    if u.EditorAssetLibrary.does_asset_exist(gallery.LEVEL):
        u.log('EXHIBIT existing independent actor level retained')
        return
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    assert world
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    cube=u.load_asset('/Engine/BasicShapes/Cube')
    sphere=u.load_asset('/Engine/BasicShapes/Sphere')
    count=0
    for kind,limit,shape in [('frame',81,m),('name',81,cube),('stamp',405,cube),('lamp',20,sphere),('cue',1,cube)]:
        for i in range(limit):
            a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0.,0.,-1500.))
            a.set_editor_property('tags',['ProvinceDisplay',kind+str(i)])
            sc=a.static_mesh_component
            sc.set_mobility(u.ComponentMobility.MOVABLE)
            sc.set_static_mesh(shape)
            sc.set_cast_shadow(False)
            sc.set_collision_profile_name('NoCollision')
            sc.set_editor_property('affect_distance_field_lighting',False)
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            count+=1
    assert u.EditorLoadingAndSavingUtils.save_map(world,gallery.LEVEL)
    u.log('EXHIBIT saved display level '+str(count))

if __name__=='__main__':
    build()
