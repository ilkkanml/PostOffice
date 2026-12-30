# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are the Blender pieces legible from normal player height and unchanged routes?
"""Paired captures and component assertions, activated only in a separate test session."""
import math
import unreal as u
import ShiftLayout as L
from ShiftTest import _shot

SESSION=None


def views(g):
    """Identical camera transforms for both maps, with deterministic stock."""
    yield 'Hall',L.START_POSE
    yield 'Counter',(547,50,1,93)
    yield 'Desk',(464,142,-22,87)
    yield 'Till',(677,133,-21,85)
    yield 'Corridor',(2286,65,0,10)
    yield 'Bend',(L.TURN-185,-373,-2,179)
    lane=g.runs[2][0]
    base=lane.r['base']
    for name,x,y,tx,ty,pitch in (
            ('Sorter',241,146,395,155,-25),
            ('Reader',274,18,412,62,-22),
            ('Conveyor',226,370,441,311,-22),
            ('Mill',251,459,418,427,-21),
            ('Robot',203,244,315,272,-48),
            ('Dock',175,409,319,369,-38)):
        a,b,_=lane.position(x,base+y,0)
        c,d,_=lane.position(tx,base+ty,0)
        yield name,(a,b,pitch,math.degrees(math.atan2(d-b,c-a)))
    for room in L.ROOMS:
        yield 'Room%02d'%room['n'],L.waypoint(room,92)
    g.preview(False)
    yield 'Installed',L.waypoint(L.ROOMS[-1],92)


def components(g):
    """Check the existing collision volumes against the new grouped surfaces."""
    assert len(list(g.lines()))==18
    actors=g.actors
    for prefix,n in [('desktool_',6),('deskfeed_',5),('desktillbody_',7)]:
        assert sum(k.startswith(prefix+'kit_') for k in actors)==n
    for lane in g.lines():
        root='l%d_%d_'%(lane.r['n'],lane.side)
        assert len(lane.robot)==6 and len(lane.queue)==10 and len(lane.equipment)==37,root
        for suffix in ('q_25','e_2','e_25','e_38','e_57','e_86','e_100'):
            shell=actors[root+suffix].static_mesh_component
            assert not shell.get_editor_property('visible')
            active=shell.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
            assert active==(not lane.staged),(root,suffix,lane.staged,active)
        for actor,*_ in lane.robot:
            assert actor.get_actor_location().z<1
        assert lane.cargo!=lane.belt
    visual=[a for k,a in actors.items() if '_kit_' in k]
    for a in visual:
        c=a.static_mesh_component
        assert '/Night/Workshop/' in c.get_editor_property('static_mesh').get_path_name()
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    for enabled in (False,True):
        g.control(.04,{'G'},{'G'})
        g.control(.04,set(),set())
        assert g.furnished==enabled
        if not enabled:
            assert all(a.get_editor_property('hidden') for a in visual)
        else:
            assert sum(not a.get_editor_property('hidden') for a in visual)==len(visual)-43
    u.log('STUDIO verified 18 lanes, 36 carts, G, 126 hulls, %d skins'%len(visual))


def session(g):
    current=g.w.get_name().endswith('Studio')
    assert current==('-StudioNew' in u.SystemLibrary.get_command_line()),g.w.get_name()
    prefix='Workshop' if current else 'Original'
    g.pc.set_ignore_look_input(True)
    g.pc.set_ignore_move_input(True)
    g.ui=False
    if current:
        components(g)
    assert g.total()==2000000
    for name,pose in views(g):
        g.place(pose)
        for _ in range(16):
            yield
        if g.shadow_rooms:
            for room in g.shadow_rooms.rooms:
                if abs(room.centre-pose[0])<1800:
                    assert not room.hidden and all(c.is_visible() for c in room.parts)
        _shot(g,prefix+name)
        u.log('STUDIO view '+prefix+name)
        for _ in range(5):
            yield
    assert g.total()==2000000 and not g.stamps and not g.till.money
    u.log('STUDIO views complete '+prefix)
    u.SystemLibrary.execute_console_command(g.w,'Quit')


def tick(game):
    global SESSION
    if game.frames>=8:
        if SESSION is None:
            SESSION=session(game)
        next(SESSION,None)
