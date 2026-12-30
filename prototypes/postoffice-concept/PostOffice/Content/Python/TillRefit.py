# PROTOTYPE - NOT FOR PRODUCTION
"""Reposition the baked Gişe 1 group without touching the rest of the hall."""
import ShiftTillArt as T


def _key(v):
    return tuple(round(t,2) for t in v)


def _point(a):
    p=a.get_actor_location()
    return _key((p.x,p.y,p.z))


def _geometry(a):
    s=a.get_actor_scale3d()
    return _point(a),_key((100*s.x,100*s.y,100*s.z))


def _old_table():
    # Two older releases used different top depths and the same feet and felt.
    yield [((688,248,102),(113,54,8)),((688,242.5,102),(113,43,8))]
    yield [((688,222,102),(113,2,2)),((688,221.55,102),(113,2,2))]
    for x in (644,732):
        yield [((x,245,54),(10,10,98))]
        yield [((x,245,8),(11,11,8))]
    yield [((688,249,106.08),(95,46,.14))]


def _kit():
    """Tag and expected position before the coordinated move."""
    for skin in ('black','brass','chalk','ebony','goldtile','iron','jade'):
        yield 'desktillbody_kit_till_'+skin,T.KIT_ORIGIN
    yield 'desktillplate',(688,250.5,147.76)
    for i,x in enumerate((10.05,3.35,-3.35,-10.05,-10.05)):
        yield 'desktilldial'+str(i),(688+x,245.48,135.6)
    for i,(xyz,*_) in enumerate(T._moving(0.),1):
        yield 'desktillaction_'+str(i),tuple(v+w for v,w in zip(xyz,T.KIT_ORIGIN))


def align(actors,inspect=False,require_current=False):
    """Preflight both previous tabletops and the complete articulated register."""
    import unreal as u
    pieces={}
    for a in actors:
        if len(a.tags)<2 or str(a.tags[0]).lower()!='shiftprop':
            continue
        k=str(a.tags[1]).lower()
        if not k.startswith('desktill'):
            continue
        if k in pieces:
            raise RuntimeError('Duplicate till tag '+k)
        pieces[k]=a
    legacy=list(_old_table())
    changes=[]
    for i,(p,size,skin,solid) in enumerate(T.table_parts(),1):
        name='desktilltable_'+str(i)
        a=pieces.get(name)
        if a is None:
            if i<=len(legacy):
                raise RuntimeError('Missing '+name)
        else:
            if a.static_mesh_component.get_material(0).get_name()!='MI_'+skin:
                raise RuntimeError('Unexpected material on '+name)
            before=_geometry(a)
            if before==(_key(p),_key(size)):
                continue
            if i>len(legacy) or before not in legacy[i-1]:
                raise RuntimeError('Unexpected tabletop '+name+' '+str(before))
        changes.append((name,a,p,size,solid))
    for name,(x,y,z) in _kit():
        a=pieces[name]
        target=(x,y+T.SHIFT_Y,z)
        if _point(a)==_key(target):
            continue
        if _point(a)!=_key((x,y,z)):
            raise RuntimeError('Unexpected till part '+name+' '+str(_point(a)))
        changes.append((name,a,target,None,False))
    u.log('TILL FIT actors=%d pending=%d'%(len(pieces),len(changes)))
    if require_current and changes:
        raise RuntimeError('Sales table update incomplete')
    if inspect or not changes:
        return False
    from ShiftBuild import tag
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    for name,a,p,size,solid in changes:
        if a is None:
            # Duplicate the front leg or shoe including its surface and collision.
            sample=pieces['desktilltable_3' if solid else 'desktilltable_4'].static_mesh_component
            a=editor.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*p))
            tag(a,'DeskTillTable_'+name.split('_')[-1],False)
            mesh=a.static_mesh_component
            mesh.set_static_mesh(sample.get_editor_property('static_mesh'))
            mesh.set_material(0,sample.get_material(0))
            mesh.set_collision_enabled(sample.get_collision_enabled())
        a.modify()
        a.set_actor_location(u.Vector(*p),False,True)
        if size:
            a.set_actor_scale3d(u.Vector(*(v*.01 for v in size)))
        if _point(a)!=_key(p) or (size and _geometry(a)[1]!=_key(size)):
            raise RuntimeError('Till transform rejected '+name)
    return True
