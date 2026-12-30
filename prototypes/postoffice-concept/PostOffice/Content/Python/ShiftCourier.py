# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the archive's new aisles keep one automatic sorting line fed?
# Date: 2026-12-29
"""One side of a room, in centimetres. Counts stay in the caller's mutable piles.

A lane owns its cart and feed hopper. Travel is constrained to two approach
points in the clear aisle. Loading a batch represents taking multiple top
letters. Only the front stack of each pair may be picked until it is empty.
"""
import math

CAPACITY = 64       # Trial values for the room-scale simulation.
RANGE = 1800.
RESERVE = 20.
CHARGE_TIME = 3.
BELT_TIME = .26
HOPPER = CAPACITY * 2
EPS = 1e-8


class Lane:
    """Drive the cart and belt through one lane in fixed spatial coordinates."""
    capacity = CAPACITY

    def __init__(self, piles, base, speed=165.):
        if speed <= 0 or not math.isfinite(speed):
            raise ValueError('Cart speed must be finite and positive')
        self.piles = piles
        self.speed = speed
        self.dock = (315.,base+270.)
        self.drop = (315.,base+150.)
        self.x,self.y = self.dock
        self.yaw = 180.
        self.state = 'idle'
        self.powered = True
        self.energy = 1.
        self.source = self.belt = None
        self.load = self.delivered = self.processed = 0
        self.on_pickup = self.on_processed = None
        self._belt_time = self._left = 0.
        self._legs = []
        self._faces = {}
        for i,(_,y,_) in enumerate(piles):
            self._faces.setdefault(y,[]).append(i)
        for face in self._faces.values():
            face.sort(key=lambda i:-piles[i][0])

    @property
    def charging(self):
        """Whether this cart is currently taking power."""
        return self.state == 'charging'

    def _path(self, end):
        # Never cross the machine pockets diagonally. Cut across only the
        # unobstructed 2 m aisle. Between piles the cart stays on x=100.
        here = self.x,self.y
        points = []
        if self.x == 315.:
            points.append((205.,self.y))
        if end[0] == 315.:
            points.append((205.,end[1]))
        points.append(end)
        return [b for a,b in zip([here]+points,points) if a != b]

    def _plan(self):
        self.source = None
        nearest = None
        remaining = False
        if self.load < self.capacity:
            for y,face in self._faces.items():
                i = next((i for i in face if self.piles[i][2] > 0),None)
                if i is None:
                    continue
                remaining = True
                dist = (110.+math.hypot(105.,self.y-y)
                        if self.x == 315. else abs(self.y-y))
                # From this pickup to the separator, then back to the dock.
                home = math.hypot(105.,y-self.drop[1])+110.+340.
                if dist+home+RESERVE <= RANGE*self.energy+EPS:
                    candidate = (dist,i,y)
                    if nearest is None or candidate < nearest:
                        nearest = candidate
        if nearest is not None:
            _,self.source,y = nearest
            self._travel('moving',(100.,y))
        elif self.load:
            self._travel('returning',self.drop)
        elif (self.x,self.y) != self.dock:
            self._travel('docking',self.dock)
        elif remaining and self.energy < 1.:
            self._pause('charging',CHARGE_TIME,180.)
        elif remaining:
            self.state = 'blocked'  # No reachable work even at full charge.
        else:
            self.state = 'done' if self.delivered == self.processed else 'draining'

    def _travel(self,state,goal):
        self.state = state
        self._legs = self._path(goal)
        self._next_leg()

    def _next_leg(self):
        if self._legs:
            self._start = self.x,self.y
            self._goal = self._legs.pop(0)
            dx,dy = self._goal[0]-self.x,self._goal[1]-self.y
            self._distance = math.hypot(dx,dy)
            self._pause(self.state,self._distance/self.speed,
                        math.degrees(math.atan2(dy,dx)))
        elif self.state == 'moving':
            self._pause('loading',.85,180.)
        elif self.state == 'returning':
            # Waiting at a full hopper costs no travel energy. No load is lost.
            overflow = self.delivered-self.processed+self.load-HOPPER
            self._pause('unloading',max(.85,overflow*BELT_TIME-self._belt_time),0.)
        else:
            self._pause('charging',CHARGE_TIME,180.)

    def _pause(self,state,duration,heading):
        self.state = state
        self._left = self._duration = duration
        self._energy_start = self.energy
        self._heading = heading

    def load_from(self, source, index):
        """Take top letters and report their source before changing either count."""
        pile = source.piles[index]
        amount = min(pile[2], self.capacity-self.load)
        if amount and self.on_pickup:
            self.on_pickup(self, source, index, pile[2], amount)
        pile[2] -= amount
        self.load += amount

    def _finish(self):
        if self.state in ('moving','returning','docking'):
            self.x,self.y = self._goal
            self._next_leg()
            return
        if self.state == 'loading':
            self.load_from(self, self.source)
        elif self.state == 'unloading':
            self.delivered += self.load
            self.load = 0
            if self.delivered > self.processed and self.belt is None:
                self.belt = 0.
        elif self.charging:
            self.energy = 1.
        self._plan()

    def _convey(self,dt):
        if not self.powered or self.delivered == self.processed:
            return
        self._belt_time += dt
        passed = int((self._belt_time+EPS)/BELT_TIME)
        self.processed = min(self.delivered,self.processed+passed)
        if passed and self.on_processed:
            self.on_processed(self)
        if self.processed == self.delivered:
            self._belt_time = 0.
            self.belt = None
        else:
            self._belt_time = max(0.,self._belt_time-passed*BELT_TIME)
            self.belt = self._belt_time/BELT_TIME

    def step(self,dt):
        """Consume seconds, carrying unused time through path and belt events."""
        if dt <= 0 or not math.isfinite(dt):
            return
        if self.state in ('idle','blocked','done','draining'):
            self._plan()
        while dt > EPS:
            if not self.powered and self.state in ('charging','unloading'):
                return
            if self.state in ('blocked','done','draining'):
                self._convey(dt)
                if self.state == 'draining' and self.delivered == self.processed:
                    self.state = 'done'
                return
            span = min(dt,self._left)
            self._left -= span
            dt -= span
            self._convey(span)
            q = 1.-self._left/self._duration
            delta = (self._heading-self.yaw+180.)%360.-180.
            self.yaw += max(-450.*span,min(450.*span,delta))
            if self.state in ('moving','returning','docking'):
                self.x = self._start[0]+q*(self._goal[0]-self._start[0])
                self.y = self._start[1]+q*(self._goal[1]-self._start[1])
                self.energy = self._energy_start-q*self._distance/RANGE
            elif self.charging:
                self.energy = self._energy_start+q*(1.-self._energy_start)
            if self._left <= EPS:
                self._finish()
