# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can an editor re-import refresh any one prepared model without changing gameplay?
"""Validate every imported asset, then rebind by stable part name in the candidate map."""
from collections import Counter
import unreal as u
import NightMaterials as surfaces
from WorkshopBake import Workshop, COUNTERS

TARGET='/Game/Night/ArchiveShiftTillNightEchoLobbyStudio'


def refresh():
    """Only change mesh references in the separate Blender candidate, never the source map."""
    kit=Workshop({k:u.load_asset(surfaces.ROOT+'/MI_'+k) for k in surfaces.SWATCH})
    world=u.EditorLoadingAndSavingUtils.load_map(TARGET)
    if not world or world.get_name()!=TARGET.rsplit('/',1)[1]:
        raise RuntimeError('Candidate did not load')
    pending=[]
    groups=Counter()
    details=Counter()
    for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a,u.StaticMeshActor):
            continue
        c=a.static_mesh_component
        obj=c.get_editor_property('static_mesh')
        if not obj or not obj.get_path_name().startswith('/Game/Night/Workshop/'):
            continue
        labels=[str(t).lower() for t in a.tags]
        tag=next((t for t in labels if '_kit_' in t),None)
        if tag:
            group,finish=tag.split('_kit_')[1].split('_')
            mesh=kit.models[group][finish]
            assert c.get_material(0).get_name()=='MI_'+finish
            groups[group]+=1
        else:
            name=obj.get_name().split('_')[1]
            mesh=kit.models[name]
            details[name]+=1
        if mesh!=obj or (tag and c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION):
            pending.append((c,mesh,mesh!=obj))
    expected=Counter()
    for section in kit.index['architecture'].values():
        expected.update({k:v for k,v in section.items() if k!='_reference'})
    assert expected==details,(details,expected)
    for key in (*COUNTERS.values(),'checker','sorter','mill','belt','dock','robot'):
        copies=1 if key in COUNTERS.values() else (36 if key=='robot' else 18)
        assert groups[key]==copies*len(kit.models[key]),(key,groups[key])
    for c,mesh,changed in pending:
        c.modify()
        if changed and not c.set_static_mesh(mesh):
            raise RuntimeError(mesh.get_name())
        c.set_collision_profile_name('NoCollision')
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION,(mesh.get_name(),c.get_collision_enabled())
    u.log('STUDIO refreshed geometry %d'%sum(int(changed) for c,m,changed in pending))
    if pending and not u.EditorLoadingAndSavingUtils.save_map(world,TARGET):
        raise RuntimeError('Candidate refresh failed')
    u.log('STUDIO rechecked %d profiles, %d skins, updated %d'%(sum(details.values()),sum(groups.values()),len(pending)))


if __name__=='__main__':
    refresh()
