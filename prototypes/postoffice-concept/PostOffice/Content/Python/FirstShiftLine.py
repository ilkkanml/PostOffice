# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the first lobby line sell a complete cassette by hand, then by courier?
"""Input-only segment of the timed fresh-campaign playtest. Never imported by normal play."""
import math

from MachineStation import HEIGHT

KEY = '0:0'
# Clear aisle between the mill and charging dock, then behind the checker.
CROSS = (466, 91)
TURN = (466, -362)
OUTPUT = (188, -362)
TILL = (680, 143, -16, 85)


def _aim(d, part):
    x, y, z = d.c.floor.pose(KEY, part)
    a, b, h = d.g.eye
    yaw = math.degrees(math.atan2(y - b, x - a))
    pitch = math.degrees(math.atan2(z + HEIGHT[part] - h, math.hypot(x - a, y - b)))
    yield from d.look(pitch, yaw)


def _await(d, ready, label, timeout=10):
    deadline = d.g.clock + timeout
    while not ready():
        if d.g.clock >= deadline:
            raise RuntimeError('Timed out waiting for ' + label)
        yield from d.wait(.15)


def _observe(d, ready):
    """Allow normal transit and charging, but catch a jam independently of cart motion."""
    c = d.c
    b = c.factory.data['lines'][KEY]
    last = None
    deadline = d.g.clock + 2 * c.value('case') + 15
    while not ready():
        state = (b['done'], len(b['hopper']), len(b['ready']), c.seller.data['cycle'])
        if state != last:
            last, since = state, d.g.clock
        if not b['on'] or c.factory.tripped(0) or d.g.clock - since > 15 or d.g.clock > deadline:
            raise RuntimeError('Lobby line stalled: %s, %s, %s' %
                               (state, b['reason'], c.seller.data['mode']))
        yield from d.wait(.25)


def _manual(d):
    c, g = d.c, d.g
    trade = c.trade.data
    boxes = lambda: trade['out'].get(KEY)
    yield from d.walk(*TURN, -25, 145)
    yield from _aim(d, 'checker')
    yield from d.wait(2)
    d.shot('FirstChecker')
    yield from d.walk(*OUTPUT, -43, 90)
    yield from _aim(d, 'case')
    yield from _observe(d, lambda: boxes() and boxes()[0]['sealed'])
    box = boxes()[0]
    number, size = box['id'], box['n']
    if size != c.value('case') or box['bag'] or box['raw']:
        raise RuntimeError('Expected a full checked cassette, received %s stamps' % size)
    d.event('cassette_ready', serial=number, quantity=size)
    d.shot('FullCassette')
    yield from d.wait(.8)
    if c.stations.focus(c) != (KEY, 'case'):
        raise RuntimeError('Case outside aim cone at %s' % (g.eye,))
    yield from d.tap('E')
    yield from _await(d, lambda: trade['hand'] and trade['hand'][0]['id'] == number, 'pickup')
    d.event('cassette_pickup', serial=number, quantity=size,
            remaining=[(q['id'], q['n'], q['sealed']) for q in boxes() or ()])
    yield from d.walk(*TURN, -12, 90)
    yield from d.walk(*CROSS, -10, 15)
    yield from d.walk(*TILL)
    before = c.money
    yield from d.tap('E')
    yield from _await(d, lambda: g.sale.state == 'quote' and g.sale.armed, 'quote')
    ticket = g.sale.ticket
    if not ticket or ticket['slips'] != [number] or ticket['n'] != size:
        raise RuntimeError('Counter did not quote the carried cassette')
    d.event('cassette_quote', serial=number, quantity=size, total=ticket['total'])
    d.shot('CassetteQuote')
    yield from d.wait(1.5)
    yield from d.tap('E')
    yield from _await(d, lambda: not g.sale.busy, 'receipt')
    if trade['hand'] or str(number) in trade['transit'] or c.money - before != ticket['total']:
        raise RuntimeError('Cassette payment or ownership mismatch')
    d.event('cassette_paid', serial=number, quantity=size, amount=c.money - before)


def _delivery(d):
    c = d.c
    bot = c.seller.data
    cycle, count, money = bot['cycle'], bot['count'], c.money
    yield from _observe(d, lambda: bool(bot['slips']))
    ids = [s['id'] for s in bot['slips']]
    size = sum(c.trade.data['transit'][str(i)]['n'] for i in ids)
    d.event('courier_loaded', serials=ids, quantity=size)
    d.shot('CourierLoaded')
    yield from d.look(-42, 75)
    yield from _await(d, lambda: bot['mode'] == 'unload', 'courier at till', 15)
    d.event('courier_arrived', position=tuple(bot['pos']), serials=ids)
    if c.money != money:
        raise RuntimeError('Unexpected payment before courier reached till')
    yield from _await(d, lambda: bot['cycle'] > cycle, 'automatic counter payment')
    if (bot['count'] - count != size or c.money <= money or bot['slips']
            or any(str(i) in c.trade.data['transit'] for i in ids)):
        raise RuntimeError('Courier failed to settle delivered cassettes')
    d.event('courier_verified', cycle=bot['cycle'], serials=ids, quantity=size, amount=c.money - money)


def line(d):
    c = d.c
    b = c.factory.data['lines'][KEY]
    if c.page:
        yield from d.tap('Tab')
    yield from d.walk(*CROSS, -20, -135)
    yield from _aim(d, 'heater')
    if not b['on']:
        yield from d.tap('Tab')
        yield from d.row('Hat ve elektrik panosu')
        yield from d.wait(.7)
        yield from d.row('Hattı başlat')
        yield from d.wait(.65)
        if c.page:
            yield from d.tap('Tab')
    yield from _await(d, lambda: b['on'] and b['cart'], 'lobby robot')
    yield from _observe(d, lambda: b['done'] > 0)
    d.shot('LobbyHeater')
    d.event('belt_processing', processed=b['done'], queued=len(b['ready']))
    yield from _manual(d)
    yield from d.wait(.8)
    yield from d.buy('seller')
    if c.page:
        yield from d.tap('Tab')
    if c.level('seller') < 0:
        raise RuntimeError('Courier not purchased')
    # Watch the first physical return from just off the counter.
    yield from d.walk(625, 55, -22, 130)
    yield from _delivery(d)
    # Keep observing through the real-time cutoff. Recheck the return route,
    # the line and charging under sustained load without granting any resources.
    while True:
        yield from d.walk(*CROSS, -18, -75)
        yield from _aim(d, 'separator')
        yield from d.wait(4)
        yield from d.walk(*TURN, -16, 145)
        yield from _aim(d, 'case')
        d.event('line_inspection', processed=b['done'], queued=len(b['ready']),
                power=[cart['power'] for cart in b['cart']], reason=b['reason'])
        yield from d.wait(4)
        yield from d.walk(*CROSS, -13, 15)
        yield from d.walk(625, 55, -22, 130)
        yield from _delivery(d)
