# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is the same printed stamp visible on the stack, curl, return and flight?
# Date: 2026-12-29
"""Controlled depths in a disposable -ShiftTest -StampTest session only."""
import unreal as u
from ShiftTest import _drag, _finish_auto, _operate_press, _release, _shot


def _capture(game,f):
    """Record one continuous peel in the actual level at a fixed 30 Hz."""
    assert not game.timer,'protected envelope entered the shredder'
    if f==0:
        room,side,i,n=game.stock.positions[409]
        game.travel(room)
        line=game.runs[room][side]
        line.data.piles[i][2]=n
        line.restock(i,True)
        game.test_target=(line,i)
    if f==8:
        game.take(game.test_target)
        _operate_press(game)
        assert game.stamp==409
    # Apply the usual input distance in small steps. Pause and resume half way.
    if 65<=f<=82 or 94<=f<=111:
        _drag(game,1.00001/36)
    if f in (83,112):
        _release(game)
    if f<135:
        _shot(game,'StampFrame%03d'%f)
    elif f==138:
        _finish_auto(game,protected=True)
        assert game.stock.wonders=={409} and not game.order
        u.log('STAMP capture complete')
        u.SystemLibrary.execute_console_command(game.w,'Quit')


def tick(game,at):
    """Exercise rare letters without changing the distribution of a normal session."""
    if '-StampCapture' in u.SystemLibrary.get_command_line():
        _capture(game,at)
        return
    index,f=divmod(at,72)
    assert not game.timer,'protected envelope entered the shredder'
    if index>=8:
        assert game.stock.wonders==set(range(409,416))
        assert not game.bag, 'a protected stamp or a cancelled letter entered the bag'
        assert game.stamps==7 and not game.order and not game.timer
        assert len(game.prints.strips)==31
        u.log('STAMP verified: 416 print IDs, province return, 7 holograms and protected envelopes, 31 pieces')
        u.SystemLibrary.execute_console_command(game.w,'Quit')
        return
    stamp=169 if not index else 408+index
    label='StampCity' if not index else 'StampWonder%02d'%index
    if f==0:
        if not index:
            assert len(game.stock.positions)==412
            for s in range(416):
                game.prints.hand(s)
                assert game.prints.current==s
        game.test_address=game.stock.positions[stamp]
        room,side,i,n=game.test_address
        game.travel(room)
        line=game.runs[room][side]
        # Expose the real envelope at its seeded depth for this test only.
        line.data.piles[i][2]=n
        line.restock(i,True)
        assert game.stock.peek(room,side,i,n)==stamp
        assert line.stock[i][0][2].static_mesh_component.get_material(0)==game.prints.cache[stamp]
    room,side,i,n=game.test_address
    line=game.runs[room][side]
    if f==4:
        game.take((line,i))
        _operate_press(game)
        assert game.stamp==game.prints.current==stamp
    if f==18:
        assert game.lift==1.
        _shot(game,label)
    if f==31 and index==1:
        _shot(game,'StampWonder01Glint')
    if f==33:
        _drag(game,.5)
        _release(game)
    if f==38:
        assert not game.peeled and game.drag==.5
        if index in (0,1,7):
            _shot(game,label+'Curl')
    if f==42:
        game.control(.04,{'RightMouseButton'},{'RightMouseButton'})
        assert game.order is None and game.stock.peek(*game.test_address)==stamp
        assert line.stock[i][0][2].static_mesh_component.get_material(0)==game.prints.cache[stamp]
        if index:
            game.take((line,i))
            _operate_press(game)
    if index and f==54:
        assert game.stamp==stamp and game.lift==1.
        _drag(game,1.)
        assert game.peeled and game.flying and game.stamps==index
        assert game.stock.wonder_envelopes[stamp]==game.test_address
        _release(game)
        game.control(.04,{'E'},{'E'})
        assert not game.timer
    if index and f==58:
        assert game.flying and game.stamps==index
        if index==1:
            _shot(game,'StampWonder01Flight')
    if index and f==70:
        _finish_auto(game,protected=True)
        assert not game.timer and not game.flying
        assert game.order is None and not game.peeled
        u.log('STAMP protected %d in room %02d'% (stamp,room))
