# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a fine iron grille stay legible against the backlit archive window?
"""Editor-only. Retain all 38 source bars and overlay one filtered, non-solid sheet."""
import unreal as u
import AlignmentRefresh as A
import ShiftLayout as L

TAG='ArchiveScreen03'
ROOT='/Game/Night/Surfaces'
ROOM=L.ROOMS[2]
CENTER=L.world(ROOM,195,242.35,164.5)
SCALE=(3.82,1.19,1.)
MATERIAL='M_ArchiveWire03'
CODE="""
// Position is in world centimetres. Integrate the two periodic box functions
// over the projected pixel footprint. Union at the crossings, never double darken.
float3 world=(float3)Position;
float2 cell=float2(ORIGIN_X-world.x,world.z-119.0)/float2(12.,15.);
float2 width=float2(.78/12.,.78/15.);
float2 pixel=max(fwidth(cell)*FILTER_WIDTH,float2(.0001,.0001));
float2 lo=cell+.5*(width-pixel);
float2 hi=lo+pixel;
float2 a=floor(lo)*width+min(frac(lo),width);
float2 b=floor(hi)*width+min(frac(hi),width);
float2 fill=saturate((b-a)/pixel);
float alpha=fill.x+fill.y-fill.x*fill.y;
return float4(.009,.011,.012,.97*alpha);
"""


def _surface():
    assets=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    name=MATERIAL
    path=ROOT+'/'+name
    if assets.does_asset_exist(path):
        mat=u.load_asset(path)
        if not isinstance(mat,u.Material):
            raise RuntimeError('Unexpected screen material asset')
        return mat
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,ROOT,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('two_sided',True)
    pos=edit.create_material_expression(mat,u.MaterialExpressionWorldPosition,-950,0)
    pin=u.CustomInput()
    pin.set_editor_property('input_name','Position')
    mask=edit.create_material_expression(mat,u.MaterialExpressionCustom,-670,0)
    mask.set_editor_property('inputs',[pin])
    mask.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT4)
    mask.set_editor_property('code',CODE.replace('ORIGIN_X',str(float(L.world(ROOM,0,0)[0])))
                             .replace('FILTER_WIDTH','1.65'))
    if not edit.connect_material_expressions(pos,'',mask,'Position'):
        raise RuntimeError('Missing world coordinate input')
    for alpha,output in ((False,u.MaterialProperty.MP_EMISSIVE_COLOR),(True,u.MaterialProperty.MP_OPACITY)):
        channel=edit.create_material_expression(mat,u.MaterialExpressionComponentMask,-300,160 if alpha else 0)
        for key in 'rgba':
            channel.set_editor_property(key,alpha==(key=='a'))
        if not (edit.connect_material_expressions(mask,'',channel,'') and
                edit.connect_material_property(channel,'',output)):
            raise RuntimeError('Missing opacity or tint output')
    errors=edit.recompile_material(mat)
    if errors or not assets.save_loaded_asset(mat,False):
        raise RuntimeError('Unusable grid material '+str(errors))
    return mat


def _wood():
    """Inherit the original ebony grain and tint. Only the local roughness changes."""
    parent=u.load_asset(ROOT+'/MI_ebony')
    if not parent:
        raise RuntimeError('Room 03 ebony finish is missing')
    path=ROOT+'/'+A.SCREEN_WOOD
    assets=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    exists=assets.does_asset_exist(path)
    if exists:
        wood=u.load_asset(path)
    else:
        wood=u.AssetToolsHelpers.get_asset_tools().create_asset(
            A.SCREEN_WOOD,ROOT,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        if not wood:
            raise RuntimeError('Cannot create Room 03 screen finish')
        edit.set_material_instance_parent(wood,parent)
        edit.set_material_instance_vector_parameter_value(wood,'Finish',u.LinearColor(3.,1.,0.,1.))
        edit.update_material_instance(wood)
    if not isinstance(wood,u.MaterialInstanceConstant) or wood.get_editor_property('parent')!=parent:
        raise RuntimeError('Unexpected parent for Room 03 screen finish')
    finish=edit.get_material_instance_vector_parameter_value(wood,'Finish')
    if (finish.r,finish.g,finish.b,finish.a)!=(3.,1.,0.,1.):
        raise RuntimeError('Unexpected Room 03 finish override')
    if not exists and not assets.save_loaded_asset(wood,False):
        raise RuntimeError('Cannot save Room 03 screen finish')
    return wood


def _pieces(actors):
    by_key={}
    panes=[]
    for actor in actors:
        if not isinstance(actor,u.StaticMeshActor):
            continue
        if TAG.lower() in (str(t).lower() for t in actor.tags):
            panes.append(actor)
            continue
        p=actor.get_actor_location()
        if abs(p.y-CENTER[1])<1 and abs(p.x-CENTER[0])<192:
            by_key.setdefault(A._state(actor),[]).append(actor)
    bars=[]
    posts=[]
    for kind,_,_,new,_ in A.changes():
        if kind not in ('wire','screen'):
            continue
        pair=by_key.get(tuple(A._key(v) for v in new),[])
        permitted=('MI_iron',) if kind=='wire' else ('MI_ebony',A.SCREEN_WOOD)
        if len(pair)!=1 or pair[0].static_mesh_component.get_material(0).get_name() not in permitted:
            raise RuntimeError('Expected aligned Room 03 '+kind+' at '+str(new))
        (bars if kind=='wire' else posts).append(pair[0])
    if len(bars)!=38 or len(posts)!=5 or len(panes)>1:
        raise RuntimeError('Expected 38 independent wires, five posts and at most one sheet')
    if panes:
        pane=panes[0]
        if (A._state(pane)!=(A._key(CENTER),A._key(tuple(v*100 for v in SCALE))) or
                abs(abs(pane.get_actor_rotation().roll)-90)>.01 or
                pane.static_mesh_component.get_editor_property('static_mesh').get_name()!='Plane'):
            raise RuntimeError('Unexpected transform or mesh for Room 03 screen')
    return bars,posts,panes[0] if panes else None


def _hidden(a):
    return a.get_editor_property('hidden') and not a.static_mesh_component.get_editor_property('cast_shadow')


def install(actors,*,inspect=False):
    """Attach the single two-sided lattice after AlignmentRefresh on an existing world."""
    bars,posts,pane=_pieces(actors)
    concealed=sum(_hidden(a) for a in bars)
    matte=sum(a.static_mesh_component.get_material(0).get_name()==A.SCREEN_WOOD for a in posts)
    u.log('GRID03 bars=%d concealed=%d planes=%d matte=%d'%(len(bars),concealed,int(pane is not None),matte))
    if inspect:
        return False
    wood=_wood()
    mat=_surface()
    if (pane and concealed==38 and pane.static_mesh_component.get_material(0)==mat
            and all(a.static_mesh_component.get_material(0)==wood for a in posts)):
        return False
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    if not pane:
        plane=u.load_asset('/Engine/BasicShapes/Plane')
        if not plane:
            raise RuntimeError('Standard XY plane unavailable')
        pane=editor.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*CENTER),u.Rotator(roll=90.))
        pane.set_editor_property('tags',[TAG])
        pane.static_mesh_component.set_static_mesh(plane)
        pane.set_actor_scale3d(u.Vector(*SCALE))
        pane.set_actor_enable_collision(False)
        mesh=pane.static_mesh_component
        mesh.set_collision_profile_name('NoCollision')
        mesh.set_cast_shadow(False)
        mesh.set_editor_property('affect_distance_field_lighting',False)
    if pane.static_mesh_component.get_material(0)!=mat:
        pane.modify()
        pane.static_mesh_component.modify()
        pane.static_mesh_component.set_material(0,mat)
    for post in posts:
        mesh=post.static_mesh_component
        if mesh.get_material(0)!=wood:
            post.modify()
            mesh.modify()
            mesh.set_material(0,wood)
    for actor in bars:
        if _hidden(actor):
            continue
        actor.modify()
        mesh=actor.static_mesh_component
        mesh.modify()
        mesh.set_cast_shadow(False)
        mesh.set_editor_property('affect_distance_field_lighting',False)
        mesh.set_visibility(False,False)
        actor.set_actor_hidden_in_game(True)
    bars,posts,pane=_pieces(editor.get_all_level_actors())
    if (not pane or pane.get_actor_enable_collision() or pane.static_mesh_component.get_material(0)!=mat
            or not all(a.static_mesh_component.get_material(0)==wood for a in posts)
            or not all(_hidden(a) for a in bars)):
        raise RuntimeError('Room 03 screen verification failed')
    return True


def update():
    """Only write the playable map if an explicit grid update was requested."""
    from CampaignBake import DEST
    write='-ApplyScreenGrid' in u.SystemLibrary.get_command_line().split()
    world=u.EditorLoadingAndSavingUtils.load_map(DEST)
    if not world or world.get_name()!=DEST.rsplit('/',1)[1]:
        raise RuntimeError('Wrong campaign level')
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    changed=install(editor.get_all_level_actors(),inspect=not write)
    if changed:
        install(editor.get_all_level_actors(),inspect=True)
        if not u.EditorLoadingAndSavingUtils.save_map(world,DEST):
            raise RuntimeError('Could not save the filtered Room 03 screen')
    u.log('GRID03 changed='+str(changed))


if __name__=='__main__':
    update()
