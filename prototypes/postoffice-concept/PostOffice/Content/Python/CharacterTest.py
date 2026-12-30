# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do all objects and movement still work without a visible player model?
import math
import re
import unreal as u
from ShiftGuideTest import _wait
import ShiftLayout as L


def check(g):
    cmd=u.SystemLibrary.get_command_line()
    assert '-ShiftTest' in cmd and '-RestoreCampaign' not in cmd
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    c=g.campaign
    c.save_delay=99999
    yield from _wait(16)
    def sample(name):
        assert all(o.get_editor_property('hidden_in_game') and
                   not o.get_editor_property('cast_shadow') and
                   not o.get_editor_property('cast_hidden_shadow') for o in c.clerk.mannequins)
        assert all(o.get_editor_property('hidden') and not o.get_actor_enable_collision()
                   for o in c.clerk.pool)
        if 'RenderOffscreen' in cmd:
            path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+name+'.png'
            u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
    def info(label,*args):
        u.log('CLERK '+label+' '+' '.join(str(i) for i in args))
    def props(obj,names):
        values={}
        for name in names.split():
            try:
                values[name]=str(obj.get_editor_property(name))
            except Exception:
                pass
        return values
    g.guide.done=True
    g.guide.cue=None
    c.book=True
    info('pawn',g.pawn.get_class().get_name(),g.eye,g.cam.get_fov_angle())
    info('move',props(c.mover,'max_walk_speed max_walk_speed_crouched max_acceleration braking_deceleration_walking braking_friction_factor braking_friction use_separate_braking_friction ground_friction jump_z_velocity air_control max_step_height gravity_scale'))
    for obj in g.pawn.get_components_by_class(u.SkeletalMeshComponent):
        mesh=obj.get_skeletal_mesh_asset()
        info('mesh',obj.get_name(),mesh.get_name() if mesh else 'none',props(obj,'owner_no_see only_owner_see hidden_in_game cast_hidden_shadow cast_shadow visible first_person_primitive_type'))
        if mesh:
            info('slots',obj.get_material_slot_names(),[m.get_name() if m else '-' for m in obj.get_materials()])
            info('bones',[str(obj.get_bone_name(i)) for i in range(obj.get_num_bones()) if any(s in str(obj.get_bone_name(i)) for s in ('hand_','lowerarm','upperarm','neck_'))][:30])
    g.place((458,125,-45,90))
    yield from _wait(10)
    sample('Desk')
    yield from _wait(6)
    g.place((460.,-319.,-4.,-90.))
    yield from _wait(8)
    yield 'E',None
    yield from _wait(15)
    assert g.order
    sample('Held')
    yield from _wait(5)
    yield 'RightMouseButton',None
    yield from _wait(18)
    assert not g.order
    x=L.ROOMS[0]['centre']+20
    y=L.AXES[0]
    info('corridor',x,y,L.ROOMS[1]['centre'])
    g.place((x,y,-25,0))
    yield from _wait(10)
    sample('Idle')
    yield from _wait(6)
    def position():
        p=g.pawn.get_actor_location()
        return p.x,p.y,p.z
    def speed():
        v=g.pawn.get_velocity()
        return math.hypot(v.x,v.y)
    initial=position()
    high=0.
    start=g.clock
    full=0.
    captured=False
    while g.clock-start<2. and position()[0]-initial[0]<540:
        g.pawn.add_movement_input(u.Vector(1.,0.,0.),1.)
        yield None
        if not full and speed()>=.99*c.speed:
            full=g.clock-start
        high=max(high,speed())
        if not captured and g.clock-start>.46:
            sample('Walking')
            captured=True
    before=position()
    info('walk',initial,before,high,full)
    info('foot',c.clerk.steps.last,'audio',bool(c.clerk.steps.playing))
    assert c.clerk.steps.last>=0
    at=g.clock
    while speed()>1. and g.clock-at<1.:
        yield None
    info('brake',g.clock-at,math.dist(before,position()))
    assert abs(high-250.)<.5 and math.dist(before,position())<15.
    yield from _wait(12)
    for bonus,target in ((0,450.),(2,495.)):
        c.levels['walk']=bonus
        c.apply()
        assert c.speed==(275. if bonus else 250.)
        high=0.
        g.place((x,y,-10,0))
        yield from _wait(5)
        at=g.clock
        while g.clock-at<.9:
            g.pawn.add_movement_input(u.Vector(1.,0.,0.),1.)
            yield 'LeftShift',None
            high=max(high,speed())
        info('fast',bonus,high)
        assert abs(high-target)<.5
        yield from _wait(15)
        assert not c.fast and c.mover.get_editor_property('max_walk_speed')==c.speed
    c.levels['walk']=0
    c.apply()
    g.place((x,y,-78,0))
    yield from _wait(10)
    sample('Down')
    yield from _wait(8)
    at=g.clock
    while g.clock-at<.54:
        g.pawn.add_movement_input(u.Vector(1.,0.,0.),1.)
        yield None
    assert speed()>240. and c.gait.weight>.9
    sample('Stride')
    yield from _wait(10)
    g.place((458,120,-84,90))
    yield from _wait(8)
    sample('Uniform')
    yield from _wait(7)
    g.place((465,-122,-20,74))
    yield from _wait(12)
    sample('Light')
    yield from _wait(7)
    g.place((450,92,-57,90))
    yield from _wait(9)
    sample('Hands')
    yield from _wait(5)
    info('hidden',len(c.clerk.mannequins),'skeletal meshes and',len(c.clerk.pool),'visuals')
    yield from _wait(7)
    from ShiftGuideTest import _until,_E,_DRAG
    g.place((458,139,-24,90))
    yield from _wait(6)
    yield _E
    yield from _until(g,lambda:g.press.released and g.press.age>.3,'pickup')
    sample('DeskCarry')
    yield from _wait(6)
    yield _E
    yield from _until(g,lambda:g.press.phase=='tray','tray')
    yield from _wait(4)
    yield _E
    yield from _until(g,lambda:g.press.phase=='lever','lever')
    sample('Press')
    yield from _wait(5)
    yield _E
    yield from _until(g,lambda:g.press.phase=='peel' and g.ready,'peel')
    yield _DRAG
    yield from _wait(3)
    assert g.drag==.5
    sample('Curl')
    yield from _wait(5)
    yield _DRAG
    yield from _until(g,lambda:not g.order,'dispatch')
    assert g.till.count==1
    g.place((458,125,-10,90))
    c.levels['tray']=0
    c.factory.data['carry'].update(warm=[1,0,2],origin='0:0')
    yield from _wait(10)
    sample('Tray')
    yield from _wait(6)
    c.factory.data['carry'].update(warm=[],origin='')
    c.levels['case']=0
    c.trade.feed(c,[1,2,3],'desk',True,False)
    c.trade._collect(c,'desk')
    assert c.trade.data['hand']
    yield from _wait(10)
    sample('Case')
    yield from _wait(6)

