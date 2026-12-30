# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does one print survive pickup, peel and flight across all 31 pieces?
# Date: 2026-12-29
"""Material bindings only. StampPeel owns the geometry, curl and interaction."""
import unreal as u
from StampPeel import PIECES

ROOT = '/Game/Night/Stamps/'
COUNT = 416
FIRST_WONDER = 409
PER_PAGE = 64


def _load(name):
    asset = u.load_asset(ROOT + name)
    if not asset:
        raise RuntimeError('Run StampAssets.py in the editor before loading ' + name)
    return asset


class Prints:
    """Share immutable stack prints. Keep one mutable material per hand piece."""
    def __init__(self, ink):
        if len(ink) != len(PIECES):
            raise ValueError('Unexpected number of StampPeel pieces')
        self.master = _load('M_Print')
        self.pages = [_load('T_Page%d' % i) for i in range((COUNT + PER_PAGE - 1) // PER_PAGE)]
        self.cache = {}
        self.strips = []
        for (actor, x, y, _), (_, _, _, _, sx, sy, _) in zip(ink, PIECES):
            mid = self._new(actor)
            mid.set_scalar_parameter_value('Hand', 1.)
            mid.set_vector_parameter_value('XY', u.LinearColor(x, y, 0., 1.))
            mid.set_vector_parameter_value('WH', u.LinearColor(sx, sy, 0., 1.))
            self.strips.append(mid)
        self.current = None

    def _new(self, actor):
        mid = actor.static_mesh_component.create_dynamic_material_instance(0, self.master)
        if not mid:
            raise RuntimeError('Unable to instantiate M_Print')
        return mid

    def _set(self, mid, stamp_id):
        if not 0 <= stamp_id < COUNT:
            raise ValueError('Invalid stamp ID %r' % stamp_id)
        page, cell = divmod(stamp_id, PER_PAGE)
        mid.set_texture_parameter_value('Atlas', self.pages[page])
        mid.set_scalar_parameter_value('Cell', float(cell))
        mid.set_scalar_parameter_value('Holo', float(stamp_id >= FIRST_WONDER))

    def hand(self, stamp_id):
        """Update the shared hand rig only when the selected print changes."""
        if stamp_id != self.current:
            for mid in self.strips:
                self._set(mid, stamp_id)
            self.current = stamp_id

    def stack(self, actor, stamp_id):
        """Bind one print to the uppermost stamp, never to the stack body."""
        mid = self.cache.get(stamp_id)
        if mid is None or not u.SystemLibrary.is_valid(mid):
            mid = self._new(actor)
            self._set(mid, stamp_id)
            self.cache[stamp_id] = mid
        else:
            actor.static_mesh_component.set_material(0, mid)
