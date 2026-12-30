# PROTOTYPE - NOT FOR PRODUCTION
# Question: Will a courier pick the nearest remaining pile and finish after charging?
# Date: 2026-12-28
"""Headless tests for the local robot trial."""
from math import dist
from Route import Courier, SOURCES, DROP, DOCK


def run(start, dt):
    cart = Courier()
    cart.step(5.0)
    assert cart.state == 'idle' and cart.load == 0 and not cart.charging
    cart.start(*start)
    pickups, deliveries, charges = [], [], 0
    elapsed = 0.
    while elapsed < 60 and cart.state != 'done':
        pos = (cart.x, cart.y)
        if cart.state == 'moving':
            target = min((dist(pos, p), i) for i, p in enumerate(SOURCES) if cart.counts[i])
            assert target[1] == cart.source
        before, charging = cart.delivered, cart.charging
        stocks = cart.counts[:]
        cart.step(dt)
        elapsed += dt
        assert 0 < cart.energy <= 1. and 0 <= cart.load <= 3
        assert min(cart.counts) >= 0 and sum(cart.counts) + cart.load + cart.delivered == 7
        if charging and cart.charging:
            assert (cart.x, cart.y) == DOCK
        if cart.charging and not charging:
            charges += 1
        if stocks != cart.counts:
            pickups.append(next(i for i in range(4) if cart.counts[i] < stocks[i]))
        if before != cart.delivered:
            deliveries.append(cart.delivered-before)
    assert cart.state == 'done' and cart.delivered == 7 and (cart.x, cart.y) == DROP
    cart.step(1.)
    assert cart.delivered == 7 and cart.load == 0 and cart.state == 'done'
    return pickups, deliveries, charges, elapsed


if __name__ == '__main__':
    for dt in (1/120, 1/60, 1/30, .07, .2):
        result = run((-232., 158.), dt)
        assert result[:3] == ([0, 0, 1, 2, 2, 3, 1], [3, 3, 1], 1), result
        print('PASS default', dt, result)
    starts = [(x,y) for x in range(-290,-164,5) for y in range(-100,161,5)]
    for xy in starts + list(SOURCES) + [DOCK, DROP]:
        run(xy, .07)
    print('PASS', len(starts)+6, 'placements conserve all seven envelopes')
