# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can 412 one-off stamps survive a million-letter shift without per-letter actors?
"""Allocation and sorting for design/game-brief.md and design/concepts/pullar/baski.md.

Addresses are (room, side, pile, depth from bottom). The game's existing
counts stay authoritative. Ordinary prints are computed when needed. Only
specials and returned letters that changed depth need explicit pile entries.
"""
from collections import deque
from random import Random, SystemRandom

import ShiftLayout as L


# Index ranges in the approved print catalogue, ordered by province and page.
ORDINARY = 4
PER_PAGE = 5
PAGES_PER_ROOM = (5,)*3 + (6,)*11
FIRST_WONDER = ORDINARY + PER_PAGE*sum(PAGES_PER_ROOM)
WONDER_PAIRS = ((2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13))
LAST_WONDER = FIRST_WONDER + len(WONDER_PAIRS)


def is_wonder(stamp):
    """Only the seven protected prints bypass inspection and shredding."""
    return stamp is not None and FIRST_WONDER <= stamp <= LAST_WONDER


class Stock:
    """One shift's stamp locations, unscreened province prints and protected letters."""

    def __init__(self, runs=None, seed=None):
        self.seed = SystemRandom().getrandbits(64) if seed is None else seed
        rng = Random(self.seed)
        self._desk = rng.sample(range(ORDINARY), ORDINARY)
        self._marks = {}
        self.unchecked = set()
        self.wonder_envelopes = {}
        self._distribute(rng)
        self._origins = {s: addr for s, addr in self.positions.items() if is_wonder(s)}
        if runs is not None:
            self.bind(runs)

    def _distribute(self, rng):
        # One room in each pair plus room 14. Keep seal and story order fixed.
        wonders = {rng.choice(pair): FIRST_WONDER+i for i, pair in enumerate(WONDER_PAIRS)}
        wonders[L.ROOMS[-1]['n']] = LAST_WONDER
        first = ORDINARY
        for room, pages in zip(L.ROOMS, PAGES_PER_ROOM):
            n = room['n']
            stamps = list(range(first, first+pages*PER_PAGE))
            first += len(stamps)
            if n in wonders:
                stamps.append(wonders[n])
            # Sample actual letters without replacement, including shorter piles.
            ranks = rng.sample(range(room['count']), len(stamps))
            picks = sorted(zip(ranks, stamps), reverse=True)
            offset = 0
            for side in range(room['lanes']):
                for i, (_, _, count) in enumerate(L.piles(room, side)):
                    while picks and picks[-1][0] < offset+count:
                        rank, stamp = picks.pop()
                        self._marks.setdefault((n, side, i), {})[rank-offset+1] = stamp
                    offset += count

    @property
    def positions(self):
        """Snapshot of special prints still in piles, keyed by catalogue index."""
        return {stamp: (*key, depth) for key, marks in self._marks.items()
                for depth, stamp in marks.items() if stamp >= ORDINARY}

    @property
    def wonders(self):
        """Collected Wonder IDs. Each also retains its original envelope identity."""
        return self.wonder_envelopes.keys()

    def _ordinary(self, key, count):
        if key == (0, 0, 0):
            return self._desk[(count-1) % ORDINARY]
        return hash((self.seed, key, count)) % ORDINARY

    def peek(self, room, side, pile, count):
        """Look up the current face without drawing a new position or consuming it."""
        if count <= 0:
            return None
        key = room, side, pile
        marks = self._marks.get(key)
        if marks and count in marks:
            return marks[count]
        return self._ordinary(key, count)

    def take(self, room, side, pile, count):
        """Reserve a top letter in hand immediately before the count decreases."""
        stamp = self.peek(room, side, pile, count)
        key = room, side, pile
        marks = self._marks.get(key)
        if marks and count in marks:
            del marks[count]
            if not marks:
                del self._marks[key]
        return stamp

    def restore(self, room, side, pile, count, stamp):
        """On cancel, return the same print to the top after increasing the count."""
        if count <= 0 or stamp is None or not 0 <= stamp <= LAST_WONDER:
            raise ValueError('A returned letter needs a valid depth and stamp')
        key = room, side, pile
        if stamp != self._ordinary(key, count):
            self._marks.setdefault(key, {})[count] = stamp

    def collect(self, stamp):
        """Complete a peel. Province prints still require the inspection machine."""
        if is_wonder(stamp):
            self.wonder_envelopes[stamp] = self._origins[stamp]
        elif stamp is not None and ORDINARY <= stamp < FIRST_WONDER:
            self.unchecked.add(stamp)

    def bind(self, runs):
        """Attach once before the robots start, including room 14's two lanes."""
        self._sources = {run.data: (room, run.side) for room, group in runs.items()
                         for run in group}
        self._pending = {lane: deque() for lane in self._sources}
        for lane in self._sources:
            lane.on_pickup = self._pickup
            lane.on_processed = self._processed

    def _pickup(self, cart, source, index, top, amount):
        # The room 14 cart can load from the opposite lane. The source locates
        # the letter, the receiving cart determines its place on the belt.
        key = (*self._sources[source], index)
        marks = self._marks.get(key)
        if not marks:
            return
        first = cart.delivered + cart.load + 1
        for depth in sorted(marks, reverse=True):
            if top-amount < depth <= top:
                stamp = marks.pop(depth)
                if stamp >= ORDINARY:
                    self._pending[cart].append((first+top-depth, stamp))
        if not marks:
            del self._marks[key]

    def _processed(self, cart):
        # A single simulation step can cross multiple stamps, even off camera.
        queue = self._pending[cart]
        while queue and queue[0][0] <= cart.processed:
            _, stamp = queue.popleft()
            self.collect(stamp)
