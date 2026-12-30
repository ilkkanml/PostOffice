# PROTOTYPE - NOT FOR PRODUCTION
# Question: How much frame time do the paper silhouettes add at identical viewpoints?
"""Fixed views, real time, no screenshots. Only used by -ShiftTest -StackPerf."""
import json
import math
import re
import time
import unreal as u
import ShiftLayout as L
import ShiftRoute

CMD=u.SystemLibrary.get_command_line()
RUN=re.search(r'-StackRun=([a-zA-Z0-9_]+)',CMD).group(1)
PILOT='-StackPilot' in CMD
WARM,MEASURE=(1.5,2.) if PILOT else (3.,8.)
VIEWS=('Hall','Close','Archive','Fourteen')
run=None


def execute(game,cmd):
    u.SystemLibrary.execute_console_command(game.w,cmd)


def setup(game):
    """Freeze movement for the benchmark pawn, leaving the regular update loop running."""
    assert game.total()==2_000_000 and len(game.stock.positions)==412
    layered=ShiftRoute.PAPER is not None
    assert layered==('-LayeredPaper' in CMD)
    if layered:
        assert len(ShiftRoute.PAPER.assigned)==2700
    game.pc.set_ignore_look_input(True)
    game.pc.set_ignore_move_input(True)
    assert game.lobby.remain()==1_000_000 and game.furnished
    settings={k:u.SystemLibrary.get_console_variable_float_value(k) for k in
              ('t.MaxFPS','r.VSync','t.IdleWhenNotForeground','r.ScreenPercentage',
               'r.DynamicRes.OperationMode','sg.ShadowQuality','sg.ViewDistanceQuality')}
    size=tuple(game.pc.get_viewport_size())
    hzb=u.SystemLibrary.get_console_variable_int_value('r.HZBOcclusion')
    u.log('STACK_CONFIG '+json.dumps(dict(run=RUN,layered=layered,hzb=hzb,
                                        visibility=bool(game.shadow_rooms),size=size,settings=settings)))
    if '-HallProfile' in CMD:
        assert layered and bool(game.shadow_rooms)==('-HallVisibility' in CMD)
    assert size==(1440,810) and settings['t.MaxFPS']==settings['r.VSync']==0
    assert settings['r.ScreenPercentage']==100 and settings['r.DynamicRes.OperationMode']==0
    lane=game.runs[1][0]
    x,y,_=lane.position(128,601,0)
    a,b,_=lane.position(*lane.locate(9),0)
    angles=[L.START_POSE,(127.,-18.,-25.,-130.),
            (x,y,-15.,math.degrees(math.atan2(b-y,a-x))),L.waypoint(L.ROOMS[13],72)]
    return list(zip(VIEWS,angles))


def route(g):
    """Sweep both ways through the portal, including the render-state changes."""
    entrance=L.ROOMS[0]
    points=[(-125.,-19.,0.), (1500.,-19.,0.), (1950.,91.,0.),
            (entrance['centre']-150,91.,0.),(entrance['centre'],91.,90.),
            (entrance['centre'],entrance['edge']+85,90.)]
    g.place(L.START_POSE)
    for _ in range(110):
        yield
    for name in ('Out','Back'):
        times=[time.perf_counter_ns()]
        before=g.shadow_rooms.count() if g.shadow_rooms else 0
        for a,b in zip(points,points[1:]):
            steps=math.ceil(math.dist(a[:2],b[:2])/7.)
            for i in range(1,steps+1):
                x,y,yaw=(v+(w-v)*i/steps for v,w in zip(a,b))
                # Exercise walking updates, not the fast-travel prefetch.
                g.pawn.set_actor_location_and_rotation(u.Vector(x,y,101),u.Rotator(yaw=yaw),False,True)
                g.pc.set_control_rotation(u.Rotator(pitch=-5,yaw=yaw))
                yield
                times.append(time.perf_counter_ns())
        end=g.shadow_rooms.count() if g.shadow_rooms else 0
        ms=sorted((b-a)*1.e-6 for a,b in zip(times,times[1:]))
        report=dict(run=RUN,leg=name,frames=len(ms),ms=sum(ms),fps=len(ms)*1000/sum(ms),
                    p99=ms[math.ceil(len(ms)*.99)-1],worst=ms[-1],
                    over33=sum(v>33 for v in ms),over50=sum(v>50 for v in ms),
                    hidden_before=before,hidden_after=end,active=g.active)
        u.log('STACK_WALK '+json.dumps(report))
        assert g.active==(1 if name=='Out' else 0)
        if g.shadow_rooms:
            assert (before>end if name=='Out' else before<end)
        points=[(x,y,yaw+180.) for x,y,yaw in reversed(points)]
        g.pc.set_control_rotation(u.Rotator(pitch=-5,yaw=points[0][2]))
        for _ in range(20):
            yield


def gallery(g,poses):
    """Compare shadows at fixed views independently from frame timing."""
    from ShiftTest import _shot
    g.ui=False
    views=poses+[('Gate',(1820.,54.,-3.,0.)),('Aisle',(2720.,91.,-2.,0.)),
                 ('Door02',L.waypoint(L.ROOMS[1],-120)),('Room12',L.waypoint(L.ROOMS[11],80))]
    for label,pose in views:
        g.place(pose)
        for _ in range(70):
            yield
        if g.shadow_rooms:
            for room in g.shadow_rooms.rooms:
                if abs(room.centre-pose[0])<1800:
                    assert not room.hidden and all(c.is_visible() for c in room.parts)
        _shot(g,RUN+label)
        for _ in range(5):
            yield
    assert g.total()==2_000_000
    u.log('STACK_COMPLETE '+RUN)
    execute(g,'Quit')


def session(g):
    """Flush each per-view CSV during the next warmup. Keep timestamp samples in memory."""
    poses=setup(g)
    if '-HallGallery' in CMD:
        yield from gallery(g,poses)
        return
    for name,pose in poses:
        g.place(pose)
        start=time.perf_counter()
        while time.perf_counter()-start<WARM:
            yield
        eye=tuple(round(a,2) for a in (*g.eye,g.pitch,g.yaw))
        execute(g,'CsvProfile STARTFILE=Stacks_'+RUN+'_'+name+'.csv')
        execute(g,'CsvProfile START')
        # Separate capture initialization from the timed window and discard its last frames.
        start=time.perf_counter()
        while time.perf_counter()-start<.3:
            yield
        before=u.SystemLibrary.get_frame_count()
        times=[time.perf_counter_ns()]
        while times[-1]-times[0]<MEASURE*1.e9:
            yield
            times.append(time.perf_counter_ns())
        frames=u.SystemLibrary.get_frame_count()-before
        assert frames==len(times)-1,(frames,len(times))
        assert eye==tuple(round(a,2) for a in (*g.eye,g.pitch,g.yaw))
        assert g.total()==2_000_000 and g.intro==5 and not g.order and g.furnished
        hidden=g.shadow_rooms.count() if g.shadow_rooms else 0
        if '-HallProfile' in CMD and name in ('Hall','Close'):
            assert bool(hidden)==('-HallVisibility' in CMD)
        for _ in range(4):
            yield
        execute(g,'CsvProfile STOP')
        intervals=sorted((b-a)*1.e-6 for a,b in zip(times,times[1:]))
        def percentile(q):
            return intervals[math.ceil(frames*q)-1]
        n=math.ceil(frames*.01)
        elapsed=sum(intervals)
        summary=dict(run=RUN,scene=name,eye=eye,hidden=hidden,frames=frames,ms=elapsed,
                     fps=frames*1000/elapsed,avg=elapsed/frames,low=1000*n/sum(intervals[-n:]),
                     p95=percentile(.95),p99=percentile(.99),worst=max(intervals))
        u.log('STACK_SAMPLE '+json.dumps(summary))
        if PILOT:
            break
    if '-HallProfile' in CMD and not PILOT:
        yield from route(g)
    start=time.perf_counter()
    while time.perf_counter()-start<1.25:
        yield
    u.log('STACK_COMPLETE '+RUN)
    execute(g,'Quit')


def tick(game):
    """Step once after the standard game tick, including during warmup."""
    global run
    if game.frames<8:
        return
    if run is None:
        run=session(game)
    next(run,None)
