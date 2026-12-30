# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a single letter make the entire manual trip without changing identity?
# Date: 2026-12-29
"""One-letter heat press. Input edges, not a held key, advance the manual stops."""

# Gişe 2. Keep the authored machine pivots, handoffs and camera together.
SHIFT_Y = -12.
FRONT = 208.5
STACK = (396.,232.7,108.)
PARK = (396.,216.,106.875)
TRAY = (435.,246.+SHIFT_Y,111.)
BED = (477.,246.+SHIFT_Y,111.)
MOUTH = (532.,247.+SHIFT_Y,138.)
FOCUS = (477.,180.+SHIFT_Y,-31.,90.)
FEED_ORIGIN = (*TRAY[:2],106.3)
BODY_ORIGIN = (*BED[:2],106.3)
TOOL_ORIGIN = (*MOUTH[:2],106.)
STATION_Y = 216.+SHIFT_Y
REACH = 154.
TIMES = dict(carry=.2, place=.28, focus=.34, feed=.34, closing=.24,
             heating=.85, opening=.26, lift=.27, dispatch=.35, shred=.43,
             archive=.46, restore=.30)
NEXT = dict(place='tray', focus='feed', feed='lever', closing='heating',
            heating='opening', opening='lift', lift='peel', dispatch='shred',
            shred='restore', archive='restore', restore='idle')


def ease(t):
    """Smooth start and stop, independent of frame rate."""
    return t*t*(3.-2.*t)


class Cycle:
    """Tracks only the workstation. The stock reservation stays in Game.order."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.phase='idle'
        self.age=0.
        self.released=False

    def _start(self,phase):
        self.phase=phase
        self.age=0.
        self.released=False

    def take(self):
        assert self.phase=='idle'
        self._start('carry')

    def finish(self,protected):
        assert self.phase=='peel'
        self._start('archive' if protected else 'dispatch')

    @property
    def progress(self):
        return min(1., self.age/TIMES[self.phase]) if self.phase in TIMES else 1.

    def pose(self):
        if self.phase=='closing':
            return ease(self.progress),0.
        if self.phase=='heating':
            return 1.,self.progress
        if self.phase=='opening':
            return 1.-ease(self.progress),1.-self.progress
        return 0.,0.

    def step(self,dt,near,e,left,held):
        """Process exactly one action per input edge, even on slow frames."""
        if self.phase in NEXT:
            self.age+=dt
            while self.phase in NEXT and self.age+1e-9>=TIMES[self.phase]:
                self.age=max(0.,self.age-TIMES[self.phase])
                self.phase=NEXT[self.phase]
            self.released=not held
            return
        self.age+=dt
        if self.released and (e or left):
            if self.phase=='carry' and near and self.progress==1.:
                self._start('place')
            elif self.phase=='tray' and near and e:
                self._start('focus')
            elif self.phase=='lever':
                self._start('closing')
        self.released=not held
