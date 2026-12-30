# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player see every handoff at the real service window?
# Date: 2026-12-29
"""Integration + visual, BLOCKING. -ShiftTest -PressTest with optional -BodyTest.

Saved/Screenshots holds the captures for review in production/qa/evidence.
Add -LegacyPress to compare the same views against the original body.
"""
import math
import unreal as u
from ShiftTest import _sell_one, _shot
from ShiftPress import FOCUS

_ARGS=u.SystemLibrary.get_command_line()
_BODY='-BodyTest' in _ARGS
_LEGACY='-LegacyPress' in _ARGS
_PREFIX=('BeforePress' if _LEGACY else 'CurrentPress') if _BODY else 'Press'
_FINISHES=('teal','iron','brass','black','chalk')
_TIMING={'carry':.36,'tray':.32,'feed':.11,'lever':.32,'closing':.075,'heating':.58,
         'opening':.085,'peel':.16,'curl':.71,'dispatch':.16,'shred':.115}


def _position(actor,expected):
    p=actor.get_actor_location()
    actual=(p.x,p.y,p.z)
    assert math.dist(actual,expected)<.02,(actor.get_name(),actual,expected)


def _body(game,visible):
    """Check the live parts and the retired actors even after the G reveal."""
    assert game.furnished==visible
    count=40 if _LEGACY else len(_FINISHES)
    tags={'deskpress_'+str(n+1) for n in range(count)}
    assert {k for k in game.actors if k.startswith('deskpress_')}==tags
    for key in tags:
        assert game.actors[key].get_editor_property('hidden')!=visible,key
    die=game.machine.lid[0].static_mesh_component
    plate=die.get_editor_property('static_mesh').get_path_name()
    if _LEGACY:
        assert not plate.startswith('/Game/Night/PressBody/'),plate
        for key in tags:
            mesh=game.actors[key].static_mesh_component.get_editor_property('static_mesh')
            assert not mesh.get_path_name().startswith('/Game/Night/PressBody/'),key
        return
    assert plate=='/Game/Night/PressBody/SM_Press_die.SM_Press_die',plate
    assert die.get_material(0).get_name()=='MI_iron'
    for i,finish in enumerate(_FINISHES,1):
        actor=game.actors['deskpress_'+str(i)]
        assert actor.static_mesh_component.get_material(0).get_name()=='MI_'+finish,finish
        _position(actor,(477.,234.,106.3))
        scale=actor.get_actor_scale3d()
        assert math.dist((scale.x,scale.y,scale.z),(1.,1.,1.))<.0001,finish
        mesh=actor.static_mesh_component.get_editor_property('static_mesh')
        name='SM_Press_'+finish
        assert mesh.get_path_name()=='/Game/Night/PressBody/'+name+'.'+name,mesh.get_path_name()
    old=game.press_body_replaced
    assert len(old)==35 and len({a.get_name() for a in old})==35
    for a in old:
        assert a.get_editor_property('hidden') and not a.get_actor_enable_collision(),a.get_name()


def _motion(game):
    """Compare actual platen, grip, pointer and pilot against the desk's hinge."""
    m=game.machine
    closure,heat=game.press.pose()
    assert len(m.lid)==32 and math.isclose(m.last,closure)
    angle=math.radians(61.*(1.-closure))
    sn,cs=math.sin(angle),math.cos(angle)
    for part,x,y,z in ((0,0.,-12.8,.42),(25,14.6,-32.4,8.25)):
        actor=m.lid[part]
        assert not actor.get_editor_property('hidden')
        _position(actor,(477.+x,246.8+y*cs+z*sn,111.24-y*sn+z*cs))
    assert not m.needle.get_editor_property('hidden')
    _position(m.needle,(483.25-12.5*heat,217.34,111.35))
    _position(m.pilot,(459.2,218.2,111.99))
    assert m.pilot.get_editor_property('hidden')==(heat==0.),(game.press.phase,heat)


def _toggle(game):
    """Exercise the normal hide and reveal commands after the camera checks."""
    _body(game,True)
    for visible in (False,True):
        game.control(.04,{'G'},{'G'})
        game.control(.04,set(),set())
        _body(game,visible)
    _motion(game)
    u.log('PRESS BODY '+_PREFIX+' verified mesh set, G hide/reveal, hinge, dial and pilot')


def _abort_hot(game):
    """Returning a warm letter must stop the mechanism without consuming a print."""
    original=dict(game.bag)
    game.take(game.find())
    reserved=game.stamp,game.face
    for prev,button,n in [('carry','E',10),('tray','E',13),('lever','LeftMouseButton',23)]:
        for _ in range(n):
            game.control(.04,set(),set())
        assert game.press.phase==prev
        game.control(.04,{button},{button})
    for _ in range(12):
        game.control(.04,set(),set())
    assert game.press.phase=='heating'
    if _BODY:
        _motion(game)
    game.control(.04,{'RightMouseButton'},{'RightMouseButton'})
    assert game.order is None and not game.view_start and not game.press_audio
    assert game.machine.last==0. and game.press.phase=='idle'
    if _BODY:
        _motion(game)
    assert game.stamps==1 and game.intro==4 and game.bag==original
    assert reserved==(game.stock.peek(0,0,0,4),game.mix.face(0,0,0,4))
    u.log('PRESS abort during heat: camera, temperature, print and count restored')


def input_for(game):
    """The actual update loop handles transitions, transforms, timers and button release."""
    p=game.press
    if game.frames==36:
        game.seen=set()
        game.sequence=[]
        return {'F'},None
    if game.frames==55:
        return {'E'},None
    if p.phase=='carry' and p.age>.62:
        return {'LeftMouseButton'},None
    if p.phase=='tray' and p.age>.62:
        return {'E'},None
    if p.phase=='lever' and p.age>.65:
        return {'LeftMouseButton'},None
    if p.phase=='peel':
        if .34<p.age<.53 and game.drag<.5:
            return {'LeftMouseButton'},(0.,11.5)
        if p.age>.98:
            return {'E'},(0.,12.)
    return set(),None


def tick(game):
    """Check camera focus, ownership, held input and completed automatic disposal."""
    if game.frames<40:
        return
    assert game.frames<550, (game.sequence,game.press.phase)
    p=game.press
    key=p.phase
    if _BODY and key in ('closing','heating','opening'):
        _motion(game)
    if not game.sequence or game.sequence[-1]!=key:
        game.sequence.append(key)
        game.phase_started=game.clock
        u.log('PRESS '+key+' count='+str(game.stamps))
    if key=='idle' and len(game.sequence)>1:
        assert game.sequence==['idle','carry','place','tray','focus','feed','lever',
            'closing','heating','opening','lift','peel','dispatch','shred','restore','idle'],game.sequence
        assert game.order is None and not game.view_start and not game.timer
        assert game.intro==4 and game.stamps==1 and not game.flying
        assert dict(game.bag)=={game.paper[1]:1}
        if game.clock-game.phase_started>.3:
            assert math.dist(game.original, (*game.eye,game.pitch,game.yaw))<2.,(game.original,game.eye,game.pitch,game.yaw)
            u.log('PRESS verified single stamp, automatic feed, camera restored')
            _sell_one(game)
            _abort_hot(game)
            assert game.till.money==1 and not game.till.count and not game.till.offer
            if _BODY:
                assert game.seen==set(_TIMING),set(_TIMING)-game.seen
                _toggle(game)
                u.log('PRESS BODY '+_PREFIX+' requested 12 views including desk')
            u.SystemLibrary.execute_console_command(game.w,'Quit')
        return
    if game.frames==48:
        if _BODY:
            _body(game,True)
            _motion(game)
        _shot(game,_PREFIX+'Desk')
        game.original=(*game.eye,game.pitch,game.yaw)
    if key=='idle':
        return
    if key=='carry':
        game.paper=(game.order,game.stamp,game.face)
        assert not game.view_start
    assert game.paper==(game.order,game.stamp,game.face)
    if key in ('heating','lever') and p.age>.16:
        # The first-person camera sits behind the pawn's centre. Test the actual
        # view ray against the press, not the capsule's world-space coordinates.
        ray=tuple(x-y for x,y in zip((477.,234.,119.),game.eye))
        alignment=sum(x*y for x,y in zip(ray,game.look))/math.hypot(*ray)
        assert alignment>math.cos(math.radians(5)),(alignment,game.eye)
        assert math.dist((game.pitch,game.yaw),FOCUS[2:])<1.
    assert game.stamps==int(key in ('dispatch','shred','restore'))
    assert sum(game.bag.values())==game.stamps
    assert not game.timer or key=='shred'
    if key=='peel' and game.drag:
        key='curl'
    if key in _TIMING and key not in game.seen and p.age>=_TIMING[key]:
        if key=='curl':
            assert math.isclose(game.drag,.5)
        game.seen.add(key)
        _shot(game,_PREFIX+key.title())
