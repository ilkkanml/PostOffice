# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the corridor return sign sit flush on the first window's uprights?
"""Shared corridor geometry and a narrow editor update for existing campaign maps."""
import ShiftLayout as L

FIRST_BAY=2290
LEGEND='14    >    SALON'
SIZE=(190,5,41)
# NightAnnex.glazing: the posts project 10 + 8/2 cm into the corridor.
BOARD=(FIRST_BAY,L.AXES[1]+L.WIDTH/2-14-SIZE[1]/2,189)
TITLE=(FIRST_BAY,BOARD[1]-4,BOARD[2])


def _at(v,p):
    return max(abs(a-b) for a,b in zip((v.x,v.y,v.z),p))<.01


def align(actors,*,inspect=False):
    """Accept one matching pair in the original or centered position, never a partial pair."""
    import unreal as u
    board=[]
    title=[]
    for actor in actors:
        p=actor.get_actor_location()
        if _at(p,(2370,-222,189)) or _at(p,BOARD):
            if isinstance(actor,u.StaticMeshActor) and _at(actor.get_actor_scale3d(),[d/100 for d in SIZE]):
                if actor.static_mesh_component.get_material(0).get_name()=='MI_ebony':
                    board.append(actor)
        elif _at(p,(2370,-226,189)) or _at(p,TITLE):
            if isinstance(actor,u.TextRenderActor):
                label=actor.get_component_by_class(u.TextRenderComponent)
                if str(label.get_editor_property('text'))==LEGEND and abs(actor.get_actor_rotation().yaw+90)<.01:
                    title.append(actor)
    if len(board)!=1 or len(title)!=1:
        raise RuntimeError('Return sign mismatch: panels %d, labels %d'%(len(board),len(title)))
    pair=((board[0],BOARD),(title[0],TITLE))
    centered=[_at(a.get_actor_location(),target) for a,target in pair]
    if centered[0]!=centered[1]:
        raise RuntimeError('Return sign and text are misaligned')
    u.log('RETURN SIGN pair '+str([a.get_actor_location() for a,_ in pair]))
    if centered[0] or inspect:
        return False
    for actor,target in pair:
        actor.modify()
        actor.set_actor_location(u.Vector(*target),False,True)
    if not all(_at(a.get_actor_location(),p) for a,p in pair):
        raise RuntimeError('Return sign did not move. Map not saved.')
    return True


def update():
    """Open only the playable campaign. Write only with an explicit alignment flag."""
    import unreal as u
    from CampaignBake import DEST
    write='-AlignReturnSign' in u.SystemLibrary.get_command_line().split()
    world=u.EditorLoadingAndSavingUtils.load_map(DEST)
    if not world or world.get_name()!=DEST.rsplit('/',1)[1]:
        raise RuntimeError('Wrong campaign level')
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    changed=align(actors.get_all_level_actors(),inspect=not write)
    if changed and not u.EditorLoadingAndSavingUtils.save_map(world,DEST):
        raise RuntimeError('Could not save campaign level')
    u.log('RETURN SIGN changed='+str(changed))


if __name__=='__main__':
    update()
