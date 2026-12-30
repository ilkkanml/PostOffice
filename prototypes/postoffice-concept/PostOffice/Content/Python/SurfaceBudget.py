# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can we keep Lumen coverage at the entrance without a larger atlas?
"""Only the two corridors' continuous, narrow, non-emissive decorations."""

MATERIALS={
    'SM_railx':{'MI_darkstone','MI_oak','MI_chalk'},
    'Cube':{'MI_brass','MI_ebony','MI_goldtile','MI_inlay'},
    'Cylinder':{'MI_iron'},
}


def is_trim(mesh,material,centre,extent):
    # World-space half extents in cm. Never select the walls, floor or soffit.
    family='SM_railx' if mesh.startswith('SM_railx_') else mesh
    return (material in MATERIALS.get(family,()) and
            2900<=extent.x<=3300 and max(extent.y,extent.z)<=8 and
            5100<=centre.x<=5400 and -510<=centre.y<=240 and 0<=centre.z<=310)


def trims(world):
    import unreal as u
    for actor in u.GameplayStatics.get_all_actors_of_class(world,u.StaticMeshActor):
        if actor.tags:
            continue
        centre,extent=actor.get_actor_bounds(False)
        if extent.x<2900:
            continue
        comp=actor.static_mesh_component
        mat=comp.get_material(0)
        mesh=comp.static_mesh
        if mesh and mat and is_trim(mesh.get_name(),mat.get_name(),centre,extent):
            yield comp


def apply(world):
    import unreal as u
    parts=list(trims(world))
    for comp in parts:
        comp.set_affect_dynamic_indirect_lighting(False)
    u.log('SURFACE budget: %d corridor trims excluded from indirect lighting'%len(parts))

