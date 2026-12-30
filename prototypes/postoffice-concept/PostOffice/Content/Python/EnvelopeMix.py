# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a million envelopes use three mixed faces without per-letter actors?
"""Visual order only. ShiftPlay and its couriers own the pile counts."""
from itertools import permutations
from random import Random, SystemRandom


_ORDERS = tuple(permutations((0, 1, 2)))
_DESK = (0, 0, 0)


class Mix:
    """Resolve a pile's top in constant time, storing only exceptional returns."""

    def __init__(self, seed=None):
        self.seed = SystemRandom().getrandbits(64) if seed is None else seed
        self._salt = Random(self.seed).getrandbits(64)
        self._returned = {}

    def _original(self, key, count):
        # Address blocks from the bottom so a robot can skip any number of draws.
        # Offset the five-letter desk so counts 5, 4 and 3 share one block.
        block, index = divmod(count - 1 + (key == _DESK), 3)
        order = hash((self._salt, key, block)) % len(_ORDERS)
        return _ORDERS[order][index]

    def face(self, room, lane, pile, count):
        """Inspect the top without consuming it. Empty piles return None."""
        if count <= 0:
            return None
        key = (room, lane, pile)
        returned = self._returned.get(key)
        if returned is not None:
            for i in range(0,len(returned),2):
                if returned[i] == count:
                    return returned[i+1]
        return self._original(key, count)

    def take(self, room, lane, pile, count):
        """Take the current face immediately before the caller decrements stock."""
        face = self.face(room, lane, pile, count)
        self.sync(room,lane,pile,count-1)
        return face

    def restore(self, room, lane, pile, count, face):
        """Restore the held face after stock increases, even if a courier drew meanwhile."""
        if count <= 0 or face not in (0, 1, 2):
            raise ValueError('Return requires a positive pile count and face 0, 1 or 2')
        key = (room, lane, pile)
        # Campaign hands can return a batch after a courier has consumed the
        # layer underneath. Retain all exceptional (depth, face) pairs in
        # descending order, including legacy two-element saves.
        self.sync(room,lane,pile,count-1)
        if face != self._original(key, count):
            self._returned[key] = (count, face) + self._returned.get(key, ())

    def sync(self, room, lane, pile, count):
        """Forget a returned top when a courier has changed the pile count."""
        key = (room, lane, pile)
        returned = self._returned.get(key)
        if returned and returned[0]>count:
            i=0
            while i<len(returned) and returned[i]>count:
                i+=2
            if i<len(returned):
                self._returned[key]=returned[i:]
            else:
                del self._returned[key]
