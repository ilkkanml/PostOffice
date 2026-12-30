# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player leave a courier to handle incoming mail without assigning piles?
# Date: 2026-12-28
"""Deterministic, engine-independent courier for one obstacle-free aisle."""
import math

SOURCES = ((-282.,112.), (-183.,104.), (-276.,-65.), (-165.,-45.))
DROP = (-220.,-136.)
DOCK = (-276.,192.)
CAPACITY = 3
RANGE = 1200.   # cm at full charge, including return to the dock
SPEED = 70.     # cm/s
CHARGE_TIME = 4.


class Courier:
    """A cart collects the nearest top envelope, recalculating after each action."""

    def __init__(self):
        self.x, self.y = -232., 158.
        self.yaw = -90.
        self.load = self.delivered = 0
        self.energy = 1.
        self.counts = [2, 2, 2, 1]
        self.state = 'idle'
        self.source = self.goal = None

    @property
    def charging(self):
        return self.state == 'charging'

    def start(self, x, y):
        """Place a parked robot without restarting a partially completed route."""
        if self.state == 'idle':
            self.x, self.y = float(x), float(y)
            self._next()

    def _travel(self, state, goal):
        self.state, self.goal = state, goal
        self.origin = self.x, self.y
        self.length = math.dist(self.origin, goal)
        self.start_energy = self.energy
        self.elapsed = 0.
        self.duration = max(.01, self.length/SPEED)
        self.heading = math.degrees(math.atan2(goal[1]-self.y, goal[0]-self.x))

    def _next(self):
        self.source = None
        here = (self.x, self.y)
        choices = [(math.dist(here, p), i) for i, p in enumerate(SOURCES) if self.counts[i]]
        if choices and self.load < CAPACITY:
            distance, i = min(choices)
            # Before moving, reserve the distance to deliver and get back to power.
            reserve = math.dist(SOURCES[i], DROP) + math.dist(DROP, DOCK)
            if distance + reserve + 20. <= self.energy * RANGE:
                self.source = i
                self._travel('moving', SOURCES[i])
                return
        if self.load:
            self._travel('returning', DROP)
        elif choices:
            self._travel('docking', DOCK)
        else:
            self.state = 'done'
            self.goal = None

    def _arrive(self):
        if self.state == 'moving':
            self.state, self.duration = 'loading', .60
            self.heading = 180. if self.source % 2 == 0 else 0.
        elif self.state == 'returning':
            self.state, self.duration, self.heading = 'unloading', .88, -90.
        else:
            self.state, self.duration, self.heading = 'charging', CHARGE_TIME, 90.
            self.start_energy = self.energy
        self.elapsed = 0.

    def step(self, dt):
        """Advance by seconds, carrying residual frame time across phase boundaries."""
        while dt > 0 and self.state not in ('idle', 'done'):
            span = min(dt, self.duration - self.elapsed)
            self.elapsed += span
            dt -= span
            fraction = self.elapsed / self.duration
            delta = (self.heading - self.yaw + 180.) % 360. - 180.
            self.yaw += max(-370.*span, min(370.*span, delta))
            if self.state in ('moving', 'returning', 'docking'):
                # Ease into and out of each station. Battery depends on distance, not FPS.
                q = fraction*fraction*(3.-2.*fraction)
                self.x = self.origin[0] + q*(self.goal[0]-self.origin[0])
                self.y = self.origin[1] + q*(self.goal[1]-self.origin[1])
                self.energy = self.start_energy - self.length*q/RANGE
                if self.elapsed >= self.duration:
                    self.x, self.y = self.goal
                    self._arrive()
                continue
            if self.charging:
                self.energy = self.start_energy + fraction*(1.-self.start_energy)
            if self.elapsed >= self.duration:
                if self.state == 'loading':
                    self.counts[self.source] -= 1
                    self.load += 1
                elif self.state == 'unloading':
                    self.delivered += self.load
                    self.load = 0
                else:
                    self.energy = 1.
                self._next()
