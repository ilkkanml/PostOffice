# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can we align only the original baked fixtures and keep the rest of the campaign?
"""One-time geometry migration for older Studio copies. The default run is read-only."""
from collections import Counter, defaultdict
import ShiftLayout as L

SCREEN_WOOD='MI_ArchiveScreenWood03'


def changes():
    """Match old and current dimensions in cm with the same origin as NightBake.Hall."""
    rows=[]
    room=None
    def box(group,mat,p,d,q=None,e=None,tag=''):
        # Both orientations in the archive use an unscaled 0 or 180 degree root.
        def where(v):
            return L.world(room,*v) if room else v
        rows.append((group,mat,(where(p),d),(where(q or p),e or d),tag.lower()))

    for r in L.ROOMS:
        x,side=r['centre'],r['side']
        y=r['edge']-side*(28 if r['n']==14 else 20)
        box('hanger','iron',(x+127,y-side*36,258),(4,82,4),(x+127,y-side*36,250),(3.4,82,4))
        if r['n']!=14:
            box('sill','tile',(x,y+side*10,-10),(190,40,20),(x,y+side*10,-10.2),(190,20,20))
        for sign in (-1,1):
            box('jamb','walnut',(x+sign*88,y+side*9,121),(16,43,242),e=(16.8,42.2,242))
            box('edge','brass',(x+sign*82,y+side*9,121),(2,46,242),e=(2,45.4,242))
    for axis in L.AXES:
        for sign in (-1,1):
            for x in (2027,2127):
                box('leaf','oak',(x,axis+sign*110,120),(10,9,236),e=(10.8,9,236.8))

    room=L.ROOMS[1]
    mid=room['d']/2
    span=room['d']-176
    for x,sign in ((0,1),(room['w'],-1)):
        box('back','black',(x+sign*1.4,mid,159),(2.2,span,248),(x+sign*2.5,mid,159))
        for i in range(10):
            box('shelf','oak' if i>1 else 'ebony',(x+sign*2.5,mid,35+i*27.5),
                (4.7,span+5,3.2),e=(5.6,span+5,3.2))
    room=L.ROOMS[2]
    for x in (4,99,194,289,386):
        box('screen','ebony',(x,242,131),(8,12,262),e=(8.8,12.8,262))
    for i in range(1,32):
        box('wire','iron',(i*12,242,164),(.52,.7,119),e=(.78,.8,119))
    for j in range(7):
        z=119+15*j
        box('wire','iron',(195,242,z),(382,.7,.52),(195,242.7,z),(382,.8,.78))

    room=L.ROOMS[6]
    box('pane','M_ArchiveMemory',(1136.15,161,267),(.26,254,326),
        (1136.15,161,309.5),(.26,254,323),'echo_pane1')
    room=L.ROOMS[7]
    mid=room['w']/2
    box('ledge','stone',(mid,13,137),(506,26,8),(mid,13,137.45))
    room=L.ROOMS[11]
    for x,y,w,d in ((72,93,144,54),(room['w']-76.5,room['d']-128.5,153,51)):
        for z in (13,room['h']-34):
            box('band','iron',(x,y,z),(w,d+7,23),e=(w+.8,d+7,23))
    for side in (-1,1):
        for off in (22,47):
            z=158+off*side
            box('rail','iron',(room['w']/2,16.5,z),(208,.6,1.5),(room['w']/2,16.85,z))
    return rows


def _key(p):
    return tuple(round(t,2) for t in p)


def _xyz(v):
    return v.x,v.y,v.z


def _size(a):
    return _key([v*100 for v in _xyz(a.get_actor_scale3d())])


def _state(a):
    return _key(_xyz(a.get_actor_location())),_size(a)


def align(actors,*,inspect=False,require_current=False):
    """Preflight every old/new identity before touching any actor. Never spawn or remove."""
    import unreal as u
    rows=changes()
    wanted={_key(p) for _,_,old,new,_ in rows for p,d in (old,new)}
    at=defaultdict(list)
    for a in actors:
        if not isinstance(a,u.StaticMeshActor):
            continue
        key=_key(_xyz(a.get_actor_location()))
        if key in wanted:
            at[key].append(a)
    tasks=[]
    seen=set()
    problems=[]
    for group,mat,old,new,tag in rows:
        material=mat if mat.startswith('M_') else 'MI_'+mat
        matches=[]
        for current,(p,d) in enumerate((old,new)):
            for a in at[_key(p)]:
                if _size(a)!=_key(d):
                    continue
                if tag and tag not in [str(t).lower() for t in a.tags]:
                    continue
                surface=a.static_mesh_component.get_material(0)
                if surface and (surface.get_name()==material or
                                (group=='screen' and surface.get_name()==SCREEN_WOOD)):
                    matches.append((a,current))
        if len(matches)!=1 or matches[0][0].get_name() in seen:
            nearby=[(a.get_name(),_size(a)) for a in at[_key(old[0])]][:4]
            problems.append((group,material,old,len(matches),nearby))
            continue
        actor,current=matches[0]
        seen.add(actor.get_name())
        if not current:
            tasks.append((group,actor,old,new))
    u.log('ALIGN candidates=%d ready=%d pending=%d invalid=%d groups=%s'%(
        len(rows),len(seen)-len(tasks),len(tasks),len(problems),dict(Counter(t[0] for t in tasks))))
    if problems:
        raise RuntimeError('ALIGN mismatches: '+str(problems[:8]))
    if require_current and tasks:
        raise RuntimeError('Some fixtures remain in their original position')
    import TillRefit
    import PressRefit
    fitted=TillRefit.align(actors,inspect,require_current)
    pressed=PressRefit.align(actors,inspect,require_current)
    if inspect or not tasks:
        return fitted or pressed
    for group,a,(before,dims),(p,d) in tasks:
        a.modify()
        if before!=p:
            a.set_actor_location(u.Vector(*p),False,True)
        if dims!=d:
            a.set_actor_scale3d(u.Vector(*(v*.01 for v in d)))
        if _state(a)!=(_key(p),_key(d)):
            raise RuntimeError('ALIGN transform rejected for '+group+' '+a.get_name())
    return True


def update():
    """Limit this editor pass to the existing playable level and require explicit apply."""
    import unreal as u
    from CampaignBake import DEST
    write='-ApplyStaticAlignment' in u.SystemLibrary.get_command_line().split()
    world=u.EditorLoadingAndSavingUtils.load_map(DEST)
    if not world or world.get_name()!=DEST.rsplit('/',1)[1]:
        raise RuntimeError('Wrong campaign level')
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    changed=align(actors.get_all_level_actors(),inspect=not write)
    if changed:
        # Reject a partially applied command before saving the level.
        align(actors.get_all_level_actors(),inspect=True,require_current=True)
        if not u.EditorLoadingAndSavingUtils.save_map(world,DEST):
            raise RuntimeError('Could not save campaign level')
    u.log('ALIGN changed='+str(changed))


if __name__=='__main__':
    update()
