# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the campaign reuse the Studio map without editing the source?
import unreal as u
from ShiftBuild import tag
import CorridorSign
import AlignmentRefresh
import Sightlines

SRC='/Game/Night/ArchiveShiftTillNightEchoLobbyStudio'
DEST=SRC+'Campaign'


def floor_actor(actors,cube,group,i):
    a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(i%30,i//30,-1500))
    tag(a,'cp_'+group+str(i))
    sc=a.static_mesh_component
    sc.set_static_mesh(cube)
    sc.set_collision_profile_name('BlockAll')
    sc.set_cast_shadow(False)
    # Newly added proxies and controls need no individual Lumen cards.
    if i>=Sightlines.POOLS[group][0]:
        sc.set_editor_property('affect_distance_field_lighting',False)
    a.set_actor_hidden_in_game(True)
    a.set_actor_enable_collision(False)


def bake():
    world=u.EditorLoadingAndSavingUtils.load_map(SRC)
    assert world and world.get_name()==SRC.rsplit('/',1)[-1]
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    # The existing Studio source may predate the window alignment.
    CorridorSign.align(actors.get_all_level_actors())
    AlignmentRefresh.align(actors.get_all_level_actors())
    import ScreenGrid
    ScreenGrid.install(actors.get_all_level_actors())
    cube=u.load_asset('/Engine/BasicShapes/Cube')
    assert cube
    for a in actors.get_all_level_actors():
        tags=[str(t).lower() for t in a.tags]
        if 'shiftprop' in tags and len(tags)>1 and tags[1].startswith('l') and '_e_' in tags[1]:
            a.root_component.set_mobility(u.ComponentMobility.MOVABLE)
    for group,(_,n) in Sightlines.POOLS.items():
        for i in range(n):
            floor_actor(actors,cube,group,i)
    for group,n in [('story',400),('extra',600),('label',36)]:
        for i in range(n):
            label=group=='label'
            a=actors.spawn_actor_from_class(u.TextRenderActor if label else u.StaticMeshActor,u.Vector(i%30,i//30,-1500))
            tag(a,'cp_'+group+str(i))
            if label:
                t=a.get_component_by_class(u.TextRenderComponent)
                t.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
                t.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
                t.set_material(0,u.load_asset('/Game/Night/Stationery/M_ShiftType'))
            else:
                sc=a.static_mesh_component
                sc.set_static_mesh(cube)
                sc.set_collision_profile_name('BlockAll')
                sc.set_cast_shadow(False)
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
    for p,rgb,lum,radius in [((-5180,0,254),'95C9D8',135,680),((-4810,145,172),'95EFAD',32,300),((-5470,120,182),'FFC579',70,355)]:
        a=actors.spawn_actor_from_class(u.PointLight,u.Vector(*p))
        c=a.get_component_by_class(u.PointLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        c.set_attenuation_radius(radius)
        c.set_cast_shadows(False)
        c.set_light_color(u.LinearColor(*(int(rgb[i:i+2],16)/255 for i in (0,2,4)),1.))
        c.set_intensity(lum)
    assert u.EditorLoadingAndSavingUtils.save_map(world,DEST)
    u.log('CAMPAIGN map saved '+DEST)
if __name__=='__main__':
    bake()
