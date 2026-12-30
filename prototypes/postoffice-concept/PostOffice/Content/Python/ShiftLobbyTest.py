# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can lobby mail reach both tills without blocking the archive?
# Date: 2026-12-29
"""Unreal integration checks for -ShiftTest -LobbyTest and optional -LobbyGallery."""
import unreal as u
import ShiftLayout as L
from StampStock import ORDINARY
from ShiftTest import _both, _drag, _finish_auto, _operate_press, _release, _shot

GALLERY = '-LobbyGallery' in u.SystemLibrary.get_command_line()
WINDOW = (460., -319., -4., -90.)


def _walk(g):
    a, b = L.AXES
    end = L.BAY_START + 40
    paths = {
        'lobby_arrival': [L.START_POSE[:2], (-125, a), (460, a)],
        'lobby_north': [(0, a), (end, a)],
        'lobby_south': [(0, b), (end, b)],
        'lobby_press': [(460, b), (460, a), (458, 139)],
        'lobby_final': [(1420, a), (1420, b), L.entry(L.ROOMS[-1])[:2]],
        'lobby_tills': [(458, 139), (680, 139), (680, 143)],
    }
    for name, path in paths.items():
        assert _both(g, path, name), name


def _stock(g, taken):
    assert g.intro == 5 and len(g.stock.positions) == 412
    assert g.stock.positions == g.lobby_marks
    assert sum(a.remain() for a in g.lines()) == 1_000_000
    assert g.lobby.remain() == 1_000_000 - taken
    assert g.total() == 2_000_000 - taken


def _tap(g, key):
    g.control(.04, {key}, {key})
    _release(g)


def _reserve(g):
    target = g.find()
    assert target and target[0] is g.lobby, (target, g.eye)
    lane, i = target
    key = (0, 1, i, lane.data.piles[i][2])
    face, stamp = g.mix.face(*key), g.stock.peek(*key)
    assert face in (0, 1, 2) and 0 <= stamp < ORDINARY
    for attempt in range(2):
        _tap(g, 'E')
        assert g.order == target and (g.face, g.stamp) == (face, stamp)
        _stock(g, 1)
        if attempt == 0:
            _tap(g, 'RightMouseButton')
            assert not g.order and not g.stamps and g.find() == target
            assert (g.mix.face(*key), g.stock.peek(*key)) == (face, stamp)
            _stock(g, 0)


def _sell(g):
    _tap(g, 'E')
    for _ in range(12):
        _release(g)
    assert g.sale.state == 'quote' and g.till.offer == 1 and not g.till.money
    _tap(g, 'E')
    for _ in range(35):
        _release(g)
    assert not g.sale.busy and g.till.money == 1 and not g.bag and not g.till.count


def tick(g):
    """Let the camera settle before each capture, pickup and service-window input."""
    f = g.frames
    if f == 12:
        g.travel(0)
    elif f == 20:
        _shot(g, 'LobbyArrival')
    elif f == 32:
        g.place((275., 6., -10., 38.))
    elif f == 40:
        _shot(g, 'LobbyCounters')
    elif f == 52:
        g.place(WINDOW)
    elif f == 60:
        _shot(g, 'LobbyStacks')
    elif f == 72:
        if GALLERY:
            u.SystemLibrary.execute_console_command(g.w, 'Quit')
            return
        g.lobby_marks = dict(g.stock.positions)
        _stock(g, 0)
        _walk(g)
        g.place(WINDOW)
    if GALLERY:
        return
    if f == 80:
        _reserve(g)
        g.place((458., 139., -24., 90.))
    elif f == 88:
        _operate_press(g)
        _drag(g, .58)
        _release(g)
        _drag(g, .44, 'E')
        assert g.peeled and g.flying and g.stamps == 1
        _finish_auto(g)
        assert g.lobby.manual == 1 and g.till.full and g.bag == {g.stamp: 1}
        _tap(g, 'E')
        assert not g.order and g.intro == 5
        g.place((680., 143., -16., 85.))
    elif f == 96:
        _sell(g)
        _stock(g, 1)
        _tap(g, 'G')
        assert not g.furnished and not g.lobby.visible
        assert _both(g, [(460, -319), (460, -485)], 'lobby_hidden')
        g.travel(0)
    elif f == 104:
        _tap(g, 'G')
        assert g.furnished and g.lobby.visible
        _stock(g, 1)
        u.log('LOBBY verified routes, one pickup/return, press, peel, sale, hiding and stock')
        u.SystemLibrary.execute_console_command(g.w, 'Quit')
