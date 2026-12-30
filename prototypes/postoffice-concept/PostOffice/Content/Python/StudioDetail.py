# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the new surfaces leave the flashlight, payload, belt and charging visible?
"""Isolated extra views. The courier follows its real state machine with a fixed test step."""
import math
import unreal as u
from ShiftEchoTest import place
from ShiftTest import _shot
import ShiftLayout as L

RUN=None


def hold(g,name):
    for _ in range(14):
        yield
    _shot(g,name)
    for _ in range(4):
        yield


def capture(g):
    g.ui=False
    g.pc.set_ignore_look_input(True)
    g.pc.set_ignore_move_input(True)
    for n,x,y,dx,dy,pitch,name in [(6,510,999,.17,-1,-39,'Heel'),(12,574,207,-.45,-1,-17,'Plan'),
                                  (12,574,1207,-.62,-1,-19,'Machine')]:
        place(g,n,x,y,dx,dy,pitch)
        if n==6:
            g.night.echoes.visit.seen.add(6)
            g.night.echoes.art.pose(6,3.,3.)
        for state in (False,True):
            if g.night.torch_on!=state:
                g.night.step(.01,{'T'})
            yield from hold(g,name+('On' if state else 'Off'))
            assert g.night.lights.enabled==state
    g.night.step(.01,{'T'})
    g.preview(False)
    for key in ('e_2','e_25','e_38','e_57','e_86','e_100','q_25'):
        assert g.actors['l14_0_'+key].static_mesh_component.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    g.preview(True)
    lane=g.runs[2][0]
    d=lane.data
    assert not lane.enabled
    def look(x,y,a,b,pitch):
        x0,y0,_=lane.position(x,y,0)
        x1,y1,_=lane.position(a,b,0)
        g.place((x0,y0,pitch,math.degrees(math.atan2(y1-y0,x1-x0))))
    base=lane.r['base']
    for name in ('Loading','Loaded','Delivery','Running','Charging'):
        for _ in range(12000):
            d.step(.02)
            if (d.state=={'Loading':'loading','Loaded':'returning','Delivery':'unloading','Charging':'charging'}.get(name)
                or (name=='Running' and d.belt is not None and .38<d.belt<.62)):
                break
        else:
            raise AssertionError((name,d.state,d.delivered))
        lane.render(True)
        if name in ('Loaded','Delivery'):
            assert d.load and not lane.cargo.get_editor_property('hidden')
            assert abs(lane.cargo.get_actor_location().z-(46.44+.1*d.load))<.001
        if name in ('Running','Charging','Delivery'):
            # The battery keeps a travelling cart moving. Only the grid-powered
            # conveyor, charger and unloading gate must stop on loss of power.
            before=d.belt,d.processed,d.delivered
            cart=d.energy,d._left,d.state,d.load
            d.powered=False
            d.step(1.)
            assert before==(d.belt,d.processed,d.delivered)
            if name!='Running':
                assert cart==(d.energy,d._left,d.state,d.load)
            d.powered=True
            lane.render(True)
        if name=='Running':
            look(288,base+300,435,base+300,-29)
        elif name in ('Loading','Loaded'):
            look(214,d.y+55,d.x,d.y,-43)
        else:
            look(201,d.y+39,d.x,d.y,-43)
        yield from hold(g,name)
        u.log('STUDIO detail %s state=%s load=%d'%(name,d.state,d.load))
    u.log('STUDIO detail passed beam, cargo, charge, belt and late hulls')
    u.SystemLibrary.execute_console_command(g.w,'Quit')


def tick(game):
    global RUN
    if game.frames>=8:
        if RUN is None:
            RUN=capture(game)
        next(RUN,None)
