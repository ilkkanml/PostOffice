# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player cancel a quote and receive exactly one payment on retry?
# Date: 2026-12-29
"""Controlled input edges for a disposable -ShiftTest -TillTest session."""
import unreal as u
from ShiftTest import _begin, _drag, _finish_auto, _shot


def input_for(game):
    """Repeat E across multiple frames to catch accidental immediate sale."""
    f=game.frames
    if f==36 or f==257:
        return {'F'}
    if f==59 or 98<=f<=127 or f==170 or 198<=f<=228 or f==247 or f==275:
        return {'E'}
    if f==139:
        return {'RightMouseButton'}
    return set()


def tick(game):
    """Check the first desk letter, route, quote, cancel, sale and next pickup."""
    f=game.frames
    t=game.till
    if f==49:
        _begin(game)
        assert game.order and not t.full
        first=game.order
        game.take((None,3))
        assert game.order==first and game.intro==4
        _drag(game,1.)
        _finish_auto(game)
        assert t.full and t.count==1 and game.stamps==1 and not t.money
        game.sold_id=game.stamp
    if f==62:
        assert game.intro==4 and game.order is None and t.count==1
        _shot(game,'TillFull')
    if f==70:
        # Sweep the actual approach between the two service windows.
        for x in range(470,689,10):
            game.pawn.set_actor_location(u.Vector(x,139.,101.),True,True)
            assert abs(game.pawn.get_actor_location().x-x)<2.,x
        game.place((680.,143.,-16.,85.))
    if f==86:
        assert not game.sale.busy and not t.offer
        _shot(game,'TillDesk')
    if f==125:
        assert t.offer==1 and t.full and not t.money
        assert game.sale.busy and game.sale.state=='quote'
        assert game.bag=={game.sold_id:1}
        _shot(game,'TillOffer')
    if f==165:
        assert not t.offer and not t.money and t.full and not game.sale.busy
        assert game.bag=={game.sold_id:1}
        assert abs(game.yaw-85.)<1. and abs(game.pitch+16.)<1.
        u.log('TILL from desk, full bag blocked, held E and cancelled sale OK')
    if f==194:
        assert t.offer==1 and game.sale.state=='quote'
    if f==210:
        assert t.money==1 and not game.bag and not t.offer
        assert game.sale.state=='paid'
        _shot(game,'TillPaid')
    if f==252:
        assert not game.sale.busy and not t.offer and not game.bag
        assert t.money==1 and game.stamps==1 and game.intro==4
        _shot(game,'TillEmpty')
    if f==282:
        assert game.order==(None,3) and game.intro==3
        assert not game.bag and t.money==1
        game.control(.04,{'RightMouseButton'},{'RightMouseButton'})
        assert game.intro==4 and not game.order and not game.bag and t.money==1
        u.log('TILL confirmed once, drawer, no empty sale, camera and next letter OK')
        u.SystemLibrary.execute_console_command(game.w,'Quit')
