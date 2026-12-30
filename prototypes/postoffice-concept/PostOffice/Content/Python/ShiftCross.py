# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the right line clear the crosswise bank before the left line opens?
# Date: 2026-12-29
"""Room 14 entrance preview. Use Cross.step instead of right.step while staged.

The path around the equipment is longer than a normal aisle trip. This
preview uses 26 m of travel per charge for entrance work only. The longest
round trip is 25.52 m before the 20 cm reserve. Standard lanes stay at 18 m.
"""
import math

from ShiftCourier import BELT_TIME, CHARGE_TIME, EPS, HOPPER
from ShiftLayout import BAND, ROOMS


RANGE = 2600.
TURN_Y = 1115.       # 50 cm beyond the machine strip, 65 cm before the letters
CLEAR_X = 205.       # right-hand lane coordinates, mirrored by the view
WIDTH = ROOMS[-1]['w']


class Cross:
    """Route a fresh right cart to the last BAND entries in the left pile list."""

    def __init__(self, rightLane, leftLane):
        self.right = rightLane
        self.left = leftLane
        self.source = None
        self.active = self.remaining > 0
        self._route = self._rounds()
        self._left = 0.

    @property
    def remaining(self):
        """Letters still on the transverse bank, excluding material in flight."""
        return sum(p[2] for p in self.left.piles[-BAND:])

    def _leg(self, state, x, y):
        cart = self.right
        dx, dy = x-cart.x, y-cart.y
        length = math.hypot(dx, dy)
        if length <= EPS:
            return
        cart.state = state
        self._heading = math.degrees(math.atan2(dy, dx))
        yield length/cart.speed, (x, y), cart.energy-length/RANGE

    def _wait(self, state, duration, heading):
        cart = self.right
        cart.state = state
        self._heading = heading
        yield duration, (cart.x, cart.y), 1. if state == 'charging' else cart.energy

    def _rounds(self):
        cart = self.right
        piles = self.left.piles
        first = len(piles)-BAND
        # Approach each pair from the door, front before rear. The next
        # pair lies 14 cm farther along the same path, so a partial pickup
        # cannot increase travel beyond the farthest scheduled round trip.
        while self.remaining:
            yield from self._leg('moving', CLEAR_X, cart.dock[1])
            yield from self._leg('moving', CLEAR_X, TURN_Y)
            for j in range(BAND//2-1, -1, -1):
                for depth in (0, 1):
                    i = first+2*j+depth
                    if not piles[i][2] or cart.load >= cart.capacity:
                        continue
                    self.source = i
                    yield from self._leg('moving', WIDTH-287-14*j, TURN_Y)
                    yield from self._wait('loading', .85, -90.)
                    cart.load_from(self.left, i)
                    self.source = None
            yield from self._leg('returning', CLEAR_X, TURN_Y)
            yield from self._leg('returning', CLEAR_X, cart.drop[1])
            yield from self._leg('returning', *cart.drop)
            overflow = cart.delivered-cart.processed+cart.load-HOPPER
            yield from self._wait('unloading', max(.85, overflow*BELT_TIME-cart._belt_time), 0.)
            cart.delivered += cart.load
            cart.load = 0
            if cart.delivered > cart.processed and cart.belt is None:
                cart.belt = 0.
            yield from self._leg('docking', CLEAR_X, cart.drop[1])
            yield from self._leg('docking', CLEAR_X, cart.dock[1])
            yield from self._leg('docking', *cart.dock)
            yield from self._wait('charging', CHARGE_TIME, 180.)

    def step(self, dt):
        """Advance transfer and right belt, then resume ordinary right-aisle work."""
        if dt <= 0 or not math.isfinite(dt):
            return
        cart = self.right
        while dt > EPS and self.active:
            if self._left <= EPS:
                phase = next(self._route, None)
                if phase is None:
                    self.active = False
                    cart.state = 'idle'
                    break
                self._duration, self._end, self._charge = phase
                self._left = self._duration
                self._start = cart.x, cart.y
                self._energy = cart.energy
            if not cart.powered and cart.state in ('charging', 'unloading'):
                return
            span = min(dt, self._left)
            dt -= span
            self._left -= span
            cart._convey(span)
            q = 1.-self._left/self._duration
            delta = (self._heading-cart.yaw+180.)%360.-180.
            cart.yaw += max(-450.*span, min(450.*span, delta))
            cart.x = self._start[0]+q*(self._end[0]-self._start[0])
            cart.y = self._start[1]+q*(self._end[1]-self._start[1])
            cart.energy = self._energy+q*(self._charge-self._energy)
            if self._left <= EPS:
                cart.x, cart.y = self._end
                cart.energy = self._charge
        if not self.active:
            cart.step(dt)
