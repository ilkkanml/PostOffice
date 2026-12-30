# PROTOTYPE - NOT FOR PRODUCTION
"""Upgrade only the tagged Gişe 2 assembly in existing campaign levels."""
from math import dist
import ShiftPress as P
import ShiftPressArt as Art
from TillRefit import _geometry, _key, _point


def _previous():
    yield [((468,248,102),(188,54,8)),((468,242.5,102),(188,43,8))]
    yield [((468,222,102),(188,2,2)),((468,221.55,102),(188,2,2))]
    yield [((442,247,106.15),(132,43,.26))]
    for x in (395,549):
        yield [((x,245,54),(9,10,98))]
    for z,d,h in ((109,14,5),(112,11,4),(115,4,3)):
        yield [((396,261,z),(d,d,h))]


def _fixtures():
    # Replay build coordinates, including the open hinge. The baked Blender
    # kits replace just the tray and the shredder on this campaign map.
    targets={}

    class Positions:
        def __init__(self,s,name,origin=(0,0,0),moving=False):
            self.name,self.origin,self.i=name.lower(),origin,0

        def box(self,pos,*args):
            if self.name!='deskfeed':
                self.i+=1
                targets[self.name+'_'+str(self.i)]=tuple(x+y for x,y in zip(pos,self.origin))

        cyl=box

    Art.build(None,Positions)
    for skin in ('black','brass','chalk','teal','walnut'):
        targets['deskfeed_kit_tray_'+skin]=P.FEED_ORIGIN
    for skin in ('black','brass','ebony','iron','jade','teal'):
        targets['desktool_kit_desktop_'+skin]=P.TOOL_ORIGIN
    for k,(x,y,z) in targets.items():
        yield k,(x,y-P.SHIFT_Y,z),(x,y,z)
    for i in range(5):
        paper,stamp=Art.starter(i)
        yield 'intro'+str(i),(396,242,106.55+i*.32),paper
        yield 'stamp'+str(i),(384,247,106.74+i*.32),stamp


def align(actors,inspect=False,require_current=False):
    import unreal as u
    fixtures=list(_fixtures())
    parts=list(Art.table_parts())
    names={k for k,_,_ in fixtures}
    names.update('desk_'+str(i+1) for i in range(len(parts)))
    pieces={}
    for a in actors:
        if len(a.tags)<2 or str(a.tags[0]).lower()!='shiftprop':
            continue
        k=str(a.tags[1]).lower()
        if k in names:
            if k in pieces:
                raise RuntimeError('Duplicate press tag '+k)
            pieces[k]=a
    legacy=list(_previous())
    changes=[]
    for i,(p,d,skin,solid) in enumerate(parts,1):
        k='desk_'+str(i)
        size=(d[0],d[0],d[1]) if len(d)==2 else d
        a=pieces.get(k)
        if a is None:
            if i<=len(legacy):
                raise RuntimeError('Missing '+k)
        else:
            if a.static_mesh_component.get_material(0).get_name()!='MI_'+skin:
                raise RuntimeError('Unexpected material on '+k)
            before=_geometry(a)
            if before==(_key(p),_key(size)):
                continue
            if i>len(legacy) or before not in legacy[i-1]:
                raise RuntimeError('Unexpected table part '+k+' '+str(before))
        changes.append((k,a,p,size,solid))
    for k,old,p in fixtures:
        a=pieces[k]
        if dist(_point(a),p)<.015:
            continue
        if dist(_point(a),old)>.015:
            raise RuntimeError('Unexpected fixture '+k+' '+str((_point(a),old)))
        changes.append((k,a,p,None,False))
    u.log('PRESS FIT actors=%d pending=%d'%(len(pieces),len(changes)))
    if require_current and changes:
        raise RuntimeError('Press table update incomplete')
    if inspect or not changes:
        return False
    from ShiftBuild import tag
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    for k,a,p,size,solid in changes:
        if a is None:
            # Use the existing leg mesh and the bell base's ebony for the shoes.
            sample=pieces['desk_4'].static_mesh_component
            finish=sample if solid else pieces['desk_6'].static_mesh_component
            a=editor.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*p))
            tag(a,'Desk_'+k.split('_')[-1],False)
            mesh=a.static_mesh_component
            mesh.set_static_mesh(sample.get_editor_property('static_mesh'))
            mesh.set_material(0,finish.get_material(0))
            mesh.set_collision_enabled(finish.get_collision_enabled())
        a.modify()
        a.set_actor_location(u.Vector(*p),False,True)
        if size:
            a.set_actor_scale3d(u.Vector(*(v*.01 for v in size)))
        if dist(_point(a),p)>.015 or (size and _geometry(a)[1]!=_key(size)):
            raise RuntimeError('Rejected press transform '+k)
    return True
