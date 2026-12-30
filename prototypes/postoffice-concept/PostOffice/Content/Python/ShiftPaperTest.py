# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do paper edges remain convincing and playable down to the last letter?
"""Integration + visual, BLOCKING. -ShiftTest -PaperTest, optional -HybridTest.

In-engine prototype harness. Screenshots go to Saved/Screenshots for review
and retention in production/qa/evidence. Hybrid captures use their own names.
"""
import math
import unreal as u
import ShiftLayout as L
from ShiftTest import _shot

HYBRID='-HybridTest' in u.SystemLibrary.get_command_line()


def _capture(g,label):
    _shot(g,('Hybrid' if HYBRID else 'Paper')+label)


def _hybrid_mesh(paper,run,i):
    """Verify the assigned profile against the live component, not just the cache."""
    key=run.r['n'],run.side,i
    group,_,count=run.stock[i]
    assert count==run.data.piles[i][2] and count>0,key
    tier,variant=paper.assigned[key]
    mesh=group[0].static_mesh_component.get_editor_property('static_mesh')
    assert mesh==paper.shapes[tier][variant],key
    assert mesh.get_path_name().startswith('/Game/Night/LooseMailC/Archive/'),key
    assert group[0].static_mesh_component.get_material(0)==paper.material,key
    return tier,variant


def _hybrid_returns(g,paper,run,i):
    """Reserve the boundary letter, then cancel through the actual right-click input."""
    from PaperLayers import profile
    key=run.r['n'],run.side,i
    pile=run.data.piles[i]
    full,total=pile[2],g.total()
    before=dict(g.stock.positions)
    edges=[n for n in range(full,1,-1) if profile(n,*key)!=profile(n-1,*key)]
    assert edges,key
    try:
        for n in [full,full//2,*edges,1]:
            pile[2]=n
            run.restock(i,True)
            group,_,_=run.stock[i]
            saved=_hybrid_mesh(paper,run,i)
            assert saved==profile(n,*key)
            face,stamp=g.mix.face(*key,n),g.stock.peek(*key,n)
            g.take((run,i))
            assert g.order==(run,i) and (g.face,g.stamp)==(face,stamp)
            assert g.press.phase=='carry' and pile[2]==run.stock[i][2]==n-1
            assert g.total()==total-full+n-1
            assert group[0].get_actor_enable_collision()==(n>1)
            assert all(a.get_editor_property('hidden')==(n==1) for a in group)
            assert not any(a.get_actor_enable_collision() for a in group[1:])
            if n>1:
                assert _hybrid_mesh(paper,run,i)==profile(n-1,*key)
                assert group[1].static_mesh_component.get_material(0)==g.stack_prints[g.mix.face(*key,n-1)]
                assert group[2].static_mesh_component.get_material(0)==g.prints.cache[g.stock.peek(*key,n-1)]
            g.control(.04,{'RightMouseButton'},{'RightMouseButton'})
            assert not g.order and g.press.phase=='idle'
            assert g.total()==total-full+n and pile[2]==n
            assert _hybrid_mesh(paper,run,i)==saved
            assert group[0].get_actor_enable_collision()
            assert not any(a.get_editor_property('hidden') for a in group)
            assert group[1].static_mesh_component.get_material(0)==g.stack_prints[face]
            assert group[2].static_mesh_component.get_material(0)==g.prints.cache[stamp]
            assert g.stock.positions==before
    finally:
        if g.order==(run,i):
            g.finish_peel(True)
        pile[2]=full
        run.restock(i,True)
    u.log('HYBRID pickup and return %s full=%d thresholds=%s last=1'%(key,full,edges))


def _hybrid_checks(g,paper):
    """Check all occupied positions, including mirrored and staged archive banks."""
    checked=0
    for run in [g.lobby,*g.lines()]:
        for i in range(len(run.stock)):
            _hybrid_mesh(paper,run,i)
            checked+=1
    assert checked==2700
    _hybrid_returns(g,paper,g.lobby,477)
    _hybrid_returns(g,paper,g.runs[1][0],9)
    u.log('HYBRID verified 2700 live LooseMailC bodies, transitions, last letter and restored prints')


def _check_pile(g,run,i):
    """Dry run on the real pile. Do not spend or collect any prints."""
    pile=run.data.piles[i]
    full=pile[2]
    total=g.total()
    key=(run.r['n'],run.side,i)
    original=(g.stock.peek(*key,full),g.mix.face(*key,full))
    try:
        for count in (full//2,1,0,1,full):
            pile[2]=count
            run.restock(i,True)
            group,_,shown=run.stock[i]
            assert shown==count and g.total()==total-full+count
            assert group[0].get_actor_enable_collision()==bool(count)
            stamp=g.stock.peek(*key,count)
            face=g.mix.face(*key,count)
            if count:
                assert group[1].static_mesh_component.get_material(0)==g.stack_prints[face]
                assert group[2].static_mesh_component.get_material(0)==g.prints.cache[stamp]
            else:
                assert stamp is None and face is None
        assert (stamp,face)==original
    finally:
        pile[2]=full
        run.restock(i,True)


def _archive(g):
    """Sight down the outer edge of the first archive bank from its service aisle."""
    run=g.runs[1][0]
    x,y,_=run.position(128,601,0)
    a,b,_=run.position(*run.locate(9),0)
    g.place((x,y,-15,math.degrees(math.atan2(b-y,a-x))))


def tick(g):
    """Leave twenty frames between captures, including time for camera settling."""
    f=g.frames
    if f==8:
        g.ui=False
        g.travel(0)
    elif f==20:
        _capture(g,'Hall')
    elif f==26:
        g.place((605.,-349.,-16.,-139.))
    elif f==40:
        _capture(g,'Close')
    elif f==46:
        _archive(g)
    elif f==60:
        _capture(g,'Archive')
    elif f==66:
        g.place(L.waypoint(L.ROOMS[13],72))
    elif f==80:
        _capture(g,'Fourteen')
    elif f==86:
        g.place((127.,-18.,-25.,-130.))
    elif f==100:
        _capture(g,'Detail')
    elif f==106:
        g.place((-27.,65.,-31.,63.))
    elif f==120:
        _capture(g,'Letters')
    elif f==134:
        import ShiftRoute
        assert len(ShiftRoute.PAPER.assigned)==2700
        marks=g.stock.positions
        assert g.total()==2_000_000 and len(marks)==412
        if HYBRID:
            _hybrid_checks(g,ShiftRoute.PAPER)
        _check_pile(g,g.lobby,167)
        _check_pile(g,g.runs[1][0],9)
        assert g.total()==2_000_000 and g.stock.positions==marks
        assert g.intro==5 and not g.order and not g.stamps and not g.till.money
        u.log('PAPER gallery verified lobby and archive stock, empty pile and restored prints')
        u.SystemLibrary.execute_console_command(g.w,'Quit')
